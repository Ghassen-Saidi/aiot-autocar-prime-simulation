#!/usr/bin/env python3
"""Live monitor for topic graph, QoS, /clock, and exact-scan-stamp TF."""
import argparse, json, subprocess, time
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
from rclpy.time import Time
from rclpy.clock import ClockType
from rclpy.qos import qos_profile_sensor_data, QoSProfile, ReliabilityPolicy, DurabilityPolicy
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan, JointState
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist, TwistStamped
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer, TransformListener, LookupException, ConnectivityException, ExtrapolationException

NAV_NODES={"/robot_state_publisher","/controller_manager","/amcl","/map_server","/controller_server","/planner_server","/bt_navigator","/behavior_server","/smoother_server","/waypoint_follower","/velocity_smoother","/lifecycle_manager_navigation","/nav2_cmd_vel_to_ackermann_relay"}
MAP_NODES={"/robot_state_publisher","/controller_manager","/slam_toolbox"}
TOPICS={
 "/clock":"rosgraph_msgs/msg/Clock","/scan":"sensor_msgs/msg/LaserScan",
 "/tf":"tf2_msgs/msg/TFMessage","/tf_static":"tf2_msgs/msg/TFMessage",
 "/joint_states":"sensor_msgs/msg/JointState",
 "/ackermann_steering_controller/odometry":"nav_msgs/msg/Odometry",
 "/ackermann_steering_controller/tf_odometry":"tf2_msgs/msg/TFMessage"
}
NAV_TOPICS={"/map":"nav_msgs/msg/OccupancyGrid","/cmd_vel":"geometry_msgs/msg/Twist",
 "/ackermann_steering_controller/reference":"geometry_msgs/msg/TwistStamped"}
SERVICES={"/controller_manager/list_controllers"}

def stamp_ns(s): return int(s.sec)*1000000000+int(s.nanosec)

class Monitor(Node):
 def __init__(self,a):
  super().__init__("autocar_simulation_live_monitor")
  self.a=a; self.mode=a.mode; self.started=time.monotonic()
  self.nodes_required=NAV_NODES if a.mode=="nav" else MAP_NODES
  self.topics=dict(TOPICS)
  if a.mode=="nav": self.topics.update(NAV_TOPICS)
  # rclpy.node.Node exposes a read-only `services` property, so keep the
  # expected service set under a distinct name.
  self.required_services=set(SERVICES if a.mode=="nav" else {"/controller_manager/list_controllers"})
  self.clock_ns=None; self.prev_clock=None; self.scan_ns=None; self.scan_frame=""
  self.last_clock=None; self.last_scan=None; self.last_tf=None; self.last_joint=None; self.last_odom=None; self.last_cmd=None
  self.counts={"clock":0,"scan":0,"tf":0,"joint_states":0,"odometry":0,"commands":0}
  self.clock_regressions=0; self.scan_regressions=0; self.future_scans=0
  self.reference_stamp_ns=None; self.reference_regressions=0; self.reference_future=0; self.reference_stale=0; self.reference_frame_errors=0
  self.tf_status="waiting for first /scan"; self.checked_scan=None; self.map_tf_status="waiting for first /scan"; self.checked_map_scan=None
  self.params={}; self.param_check=0.0
  self.service_probe="not yet checked"; self.service_probe_wall=0.0
  self.action_probe="not yet checked"; self.action_probe_wall=0.0
  self.buffer=Buffer(cache_time=Duration(seconds=30.0), node=self)
  self.listener=TransformListener(self.buffer,self,spin_thread=False)
  self.dir=Path(a.report_dir).expanduser().resolve(); self.dir.mkdir(parents=True,exist_ok=True)
  self.log=(self.dir/"live_diagnostics.jsonl").open("a",encoding="utf-8")
  self.out=(self.dir/"live_diagnostics.txt").open("a",encoding="utf-8")
  self.create_subscription(Clock,"/clock",self.clock_cb,10)
  self.create_subscription(LaserScan,"/scan",self.scan_cb,qos_profile_sensor_data)
  self.create_subscription(TFMessage,"/tf",self.tf_cb,100)
  sq=QoSProfile(depth=100,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL)
  self.create_subscription(TFMessage,"/tf_static",self.tf_cb,sq)
  self.create_subscription(JointState,"/joint_states",self.joint_cb,qos_profile_sensor_data)
  self.create_subscription(Odometry,"/ackermann_steering_controller/odometry",self.odom_cb,qos_profile_sensor_data)
  self.create_subscription(Twist,"/cmd_vel",self.cmd_cb,10)
  self.create_subscription(TwistStamped,"/ackermann_steering_controller/reference",self.cmd_cb,10)
  self.create_timer(a.interval,self.report) # node has wall time; deliberately no use_sim_time

 def event(self,level,msg,**d):
  self.log.write(json.dumps({"wall_time":time.time(),"level":level,"message":msg,**d},default=str)+"\n"); self.log.flush()
 def clock_cb(self,m):
  v=stamp_ns(m.clock)
  if self.prev_clock is not None and v<self.prev_clock:
   self.clock_regressions+=1; self.event("ERROR","/clock moved backwards",before=self.prev_clock,after=v)
  self.prev_clock=self.clock_ns=v; self.last_clock=time.monotonic(); self.counts["clock"]+=1
 def scan_cb(self,m):
  v=stamp_ns(m.header.stamp)
  if self.scan_ns is not None and v<self.scan_ns:
   self.scan_regressions+=1; self.event("ERROR","/scan stamp regressed",before=self.scan_ns,after=v)
  self.scan_ns=v; self.scan_frame=m.header.frame_id; self.last_scan=time.monotonic(); self.counts["scan"]+=1
  if self.clock_ns is not None and v>self.clock_ns+int(self.a.future_tolerance*1e9):
   self.future_scans+=1; self.event("ERROR","scan timestamp is ahead of /clock",scan_ns=v,clock_ns=self.clock_ns)
 def tf_cb(self,_): self.last_tf=time.monotonic(); self.counts["tf"]+=1
 def joint_cb(self,_): self.last_joint=time.monotonic(); self.counts["joint_states"]+=1
 def odom_cb(self,_): self.last_odom=time.monotonic(); self.counts["odometry"]+=1
 def cmd_cb(self,msg):
  self.last_cmd=time.monotonic(); self.counts["commands"]+=1
  if isinstance(msg,TwistStamped):
   value=stamp_ns(msg.header.stamp)
   if self.reference_stamp_ns is not None and value<self.reference_stamp_ns:
    self.reference_regressions+=1
    self.event("ERROR","Ackermann command stamp regressed",previous=self.reference_stamp_ns,current=value)
   self.reference_stamp_ns=value
   if msg.header.frame_id!="base_footprint":
    self.reference_frame_errors+=1
    self.event("ERROR","Ackermann reference frame_id mismatch",expected="base_footprint",actual=msg.header.frame_id)
   if self.clock_ns is not None:
    delta=value-self.clock_ns
    if delta>int(self.a.future_tolerance*1e9):
     self.reference_future+=1
     self.event("ERROR","Ackermann command is future-dated relative to /clock",reference_ns=value,clock_ns=self.clock_ns,delta_ms=delta/1e6)
    elif -delta>500_000_000:
     self.reference_stale+=1
     self.event("ERROR","Ackermann command stamp exceeds controller reference_timeout",age_ms=(-delta)/1e6,timeout_ms=500)
 def endpoints(self,t):
  try: return self.get_publishers_info_by_topic(t),self.get_subscriptions_info_by_topic(t)
  except Exception: return [],[]
 def qos_issues(self,pubs,subs):
  issues=set()
  for p in pubs:
   for s in subs:
    pr=str(p.qos_profile.reliability).lower(); sr=str(s.qos_profile.reliability).lower()
    pd=str(p.qos_profile.durability).lower(); sd=str(s.qos_profile.durability).lower()
    if "best_effort" in pr and "reliable" in sr: issues.add("BEST_EFFORT pub -> RELIABLE sub")
    if "volatile" in pd and "transient_local" in sd: issues.add("VOLATILE pub -> TRANSIENT_LOCAL sub")
  return sorted(issues)
 def query_sim_time(self,nodes):
  now=time.monotonic()
  if now-self.param_check<self.a.parameter_period: return
  self.param_check=now
  watch={"/robot_state_publisher","/controller_manager","/amcl","/map_server","/controller_server","/planner_server","/bt_navigator","/behavior_server","/smoother_server","/waypoint_follower","/velocity_smoother","/nav2_cmd_vel_to_ackermann_relay","/slam_toolbox","/rviz2"}
  for n in sorted(set(nodes)&watch):
   try:
    r=subprocess.run(["ros2","param","get",n,"use_sim_time"],capture_output=True,text=True,timeout=2)
    s=r.stdout+r.stderr
    if r.returncode==0 and "Boolean value is: True" in s: self.params[n]="true"
    elif r.returncode==0 and "Boolean value is: False" in s: self.params[n]="false"
    elif r.returncode!=0: self.params[n]="unavailable"
   except subprocess.TimeoutExpired: self.params[n]="query-timeout"
 def probe_controller_manager(self):
  now=time.monotonic()
  if self.mode!="nav" or now-self.started<self.a.startup_grace or now-self.service_probe_wall<25.0: return
  self.service_probe_wall=now
  try:
   result=subprocess.run(
    ["ros2","service","call","/controller_manager/list_controllers",
     "controller_manager_msgs/srv/ListControllers","{}"],
    capture_output=True,text=True,timeout=4.0)
   output=(result.stdout+" "+result.stderr).replace("\\n"," ")
   if result.returncode!=0 or "response:" not in output:
    self.service_probe="FAIL: list_controllers did not return a service response: "+output[-180:]
    self.event("ERROR","controller-manager service probe failed",output=output[-400:])
    return
   def is_active(name):
    marker="name: "+name
    pos=output.find(marker)
    if pos<0: return False
    section=output[pos:pos+220]
    return "state: active" in section
   ackermann=is_active("ackermann_steering_controller")
   joints=is_active("joint_state_broadcaster")
   if ackermann and joints:
    self.service_probe="PASS: list_controllers responded; Ackermann and joint-state controllers are active"
   else:
    self.service_probe="FAIL: list_controllers responded but expected controllers are not both active (ackermann="+str(ackermann)+", joint_state="+str(joints)+")"
    self.event("ERROR","expected controllers not active",ackermann_active=ackermann,joint_state_active=joints,output=output[-500:])
  except subprocess.TimeoutExpired:
   self.service_probe="FAIL: controller-manager list_controllers call timed out"
   self.event("ERROR","controller-manager service call timed out")
  except Exception as exc:
   self.service_probe="FAIL: service probe exception: "+str(exc)[:180]
   self.event("ERROR","controller-manager service probe exception",error=str(exc))

 def check_tf(self):
  if self.scan_ns is None or not self.scan_frame: return "waiting for scan"
  if self.checked_scan==self.scan_ns: return self.tf_status
  self.checked_scan=self.scan_ns
  try:
   self.buffer.lookup_transform(self.a.odom_frame,self.scan_frame,
      Time(nanoseconds=self.scan_ns,clock_type=ClockType.ROS_TIME),timeout=Duration(seconds=0.01))
   self.tf_status="PASS: odom -> scan frame at exact /scan stamp"
  except (LookupException,ConnectivityException,ExtrapolationException) as e:
   self.tf_status=f"FAIL: {type(e).__name__}: {str(e)[:160]}"
   self.event("ERROR","exact scan-stamp TF lookup failed",target=self.a.odom_frame,source=self.scan_frame,stamp_ns=self.scan_ns,error=self.tf_status)
  return self.tf_status
 def check_map_tf(self):
  if self.scan_ns is None or not self.scan_frame: return "waiting for first scan"
  if self.checked_map_scan==self.scan_ns: return self.map_tf_status
  self.checked_map_scan=self.scan_ns
  try:
   self.buffer.lookup_transform("map",self.scan_frame,
      Time(nanoseconds=self.scan_ns,clock_type=ClockType.ROS_TIME),
      timeout=Duration(seconds=0.01))
   self.map_tf_status="PASS: map -> scan frame at exact /scan stamp"
  except (LookupException,ConnectivityException,ExtrapolationException) as e:
   self.map_tf_status=f"FAIL: {type(e).__name__}: {str(e)[:160]}"
   self.event("ERROR","exact scan-stamp map TF lookup failed",target="map",source=self.scan_frame,
              stamp_ns=self.scan_ns,error=self.map_tf_status)
  return self.map_tf_status

 def probe_nav_action(self):
  now=time.monotonic()
  if self.mode!="nav" or now-self.started<self.a.startup_grace or now-self.action_probe_wall<15.0: return
  self.action_probe_wall=now
  try:
   result=subprocess.run(["ros2","action","list"],capture_output=True,text=True,timeout=3.0)
   actions={line.strip() for line in result.stdout.splitlines()}
   if result.returncode==0 and "/navigate_to_pose" in actions:
    self.action_probe="PASS: /navigate_to_pose action server discovered"
   else:
    self.action_probe="FAIL: /navigate_to_pose action server missing; actions="+", ".join(sorted(actions))
    self.event("ERROR","Nav2 NavigateToPose action server missing",actions=sorted(actions))
  except subprocess.TimeoutExpired:
   self.action_probe="FAIL: ros2 action list timed out"
   self.event("ERROR","Nav2 action discovery timed out")

 def report(self):
  now=time.monotonic(); uptime=now-self.started; grace=uptime<self.a.startup_grace
  nodes=sorted(f"{ns.rstrip('/')}/{n}".replace("//","/") for n,ns in self.get_node_names_and_namespaces())
  node_set=set(nodes); service_set={s for s,_ in self.get_service_names_and_types()}
  missing_nodes=sorted(self.nodes_required-node_set); missing_services=sorted(self.required_services-service_set)
  self.query_sim_time(nodes); self.probe_controller_manager(); self.probe_nav_action(); tf=self.check_tf(); map_tf=self.check_map_tf(); checks=[]
  def add(level,msg): checks.append((level,msg))
  if self.last_clock is None: add("WARN" if grace else "FAIL","/clock has no messages")
  elif now-self.last_clock>self.a.stale_timeout: add("FAIL","/clock is stalled")
  else: add("PASS",f"/clock active at {self.clock_ns} ns")
  if self.last_scan is None: add("WARN" if grace else "FAIL","/scan has no messages")
  elif now-self.last_scan>self.a.stale_timeout: add("FAIL","/scan is stalled")
  else: add("PASS",f"/scan active frame_id={self.scan_frame}")
  if self.clock_regressions: add("FAIL",f"/clock went backwards {self.clock_regressions} times")
  if self.scan_regressions: add("FAIL",f"/scan stamps regressed {self.scan_regressions} times")
  if self.future_scans: add("FAIL",f"{self.future_scans} future-dated scans")
  if self.reference_regressions: add("FAIL",f"Ackermann command stamp regressed {self.reference_regressions} times")
  if self.reference_future: add("FAIL",f"{self.reference_future} future-dated Ackermann commands")
  if self.reference_stale: add("FAIL",f"{self.reference_stale} Ackermann commands exceeded the 0.5 s controller timeout")
  if self.reference_frame_errors: add("FAIL",f"{self.reference_frame_errors} Ackermann commands used a frame other than base_footprint")
  if self.scan_ns is not None:
   add("PASS" if tf.startswith("PASS") else ("WARN" if grace else "FAIL"),tf)
   add("PASS" if map_tf.startswith("PASS") else ("WARN" if grace else "FAIL"),map_tf)
  add("WARN" if missing_nodes and grace else ("FAIL" if missing_nodes else "PASS"),
      "Missing nodes: "+", ".join(missing_nodes) if missing_nodes else "required nodes discovered")
  add("WARN" if missing_services and grace else ("FAIL" if missing_services else "PASS"),
      "Missing services: "+", ".join(missing_services) if missing_services else "required services discovered")
  topic_info=dict(self.get_topic_names_and_types()); rows=[]; errors=[]
  for t,expected in self.topics.items():
   types=topic_info.get(t,[]); pubs,subs=self.endpoints(t); qos=self.qos_issues(pubs,subs)
   rows.append({"topic":t,"types":types,"expected":expected,"publishers":len(pubs),"subscribers":len(subs),"qos":qos})
   if not types: errors.append(t+": MISSING")
   elif expected not in types: errors.append(t+f": expected {expected}; got {types}")
   if qos: errors.append(t+": QoS mismatch "+", ".join(qos))
  add("WARN" if errors and grace else ("FAIL" if errors else "PASS"),
      "Topic graph: "+"; ".join(errors) if errors else "topic names/types/QoS consistent")
  cp,_=self.endpoints("/clock")
  if len(cp)>1: add("FAIL",f"multiple /clock publishers: {len(cp)}")
  if self.mode=="nav":
   if self.action_probe!="not yet checked":
    add("PASS" if self.action_probe.startswith("PASS:") else ("WARN" if grace else "FAIL"),self.action_probe)
   if self.service_probe!="not yet checked":
    add("PASS" if self.service_probe.startswith("PASS:") else "FAIL",self.service_probe)
   rp,rs=self.endpoints("/ackermann_steering_controller/reference")
   if not rs: add("FAIL","Ackermann reference has no subscriber: wrong controller name or remapping")
   elif not rp: add("WARN","Ackermann reference subscriber exists; no command publisher yet (send a Nav2 goal)")
   else: add("PASS","Ackermann reference publisher/subscriber connected")
  if self.last_odom is None and not grace: add("FAIL","controller odometry has no data")
  bad=[n for n,v in self.params.items() if v=="false"]
  if bad: add("FAIL","use_sim_time=false: "+", ".join(bad))
  totals={k:sum(1 for level,_ in checks if level==k) for k in ("PASS","WARN","FAIL")}
  lines=[f"[{lev}] {msg}" for lev,msg in checks]
  lines.append("[DATA] "+json.dumps(self.counts))
  for x in rows: lines.append(f"[TOPIC] {x['topic']} type={x['types'] or 'MISSING'} pub={x['publishers']} sub={x['subscribers']} qos={x['qos'] or 'ok/unknown'}")
  output=f"\n=== AutoCar live monitor {self.mode} uptime={uptime:.1f}s clock={self.clock_ns} ===\n"+"\n".join(lines)+f"\nTOTAL {totals}\n"
  print(output,flush=True); self.out.write(output); self.out.flush()
  self.log.write(json.dumps({"wall_time":time.time(),"totals":totals,"checks":checks,"topics":rows,"missing_nodes":missing_nodes,"missing_services":missing_services,"use_sim_time":self.params,"service_probe":self.service_probe,"action_probe":self.action_probe,"odom_scan_tf":self.tf_status,"map_scan_tf":self.map_tf_status,"ackermann_reference_stamp_ns":self.reference_stamp_ns,"ackermann_reference_regressions":self.reference_regressions,"ackermann_reference_future":self.reference_future,"ackermann_reference_stale":self.reference_stale})+"\n"); self.log.flush()
 def close(self): self.log.close(); self.out.close()

def main():
 p=argparse.ArgumentParser()
 p.add_argument("--mode",choices=("nav","mapping"),default="nav")
 p.add_argument("--report-dir",default="logs/sim_diagnostics")
 p.add_argument("--interval",type=float,default=5.0)
 p.add_argument("--startup-grace",type=float,default=25.0)
 p.add_argument("--stale-timeout",type=float,default=4.0)
 p.add_argument("--future-tolerance",type=float,default=0.10)
 p.add_argument("--parameter-period",type=float,default=20.0)
 p.add_argument("--odom-frame",default="odom")
 a=p.parse_args(); rclpy.init(); n=Monitor(a)
 print("Live diagnostics active. Wall timer remains active if /clock freezes.",flush=True)
 try: rclpy.spin(n)
 except KeyboardInterrupt: pass
 finally: n.close(); n.destroy_node(); rclpy.shutdown()

if __name__=="__main__": main()
