#!/usr/bin/env python3
"""Fast, simulator-independent repository checks for a Gazebo/ROS profile."""
import argparse
import ast
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
PACKAGES=[
 "src/aiot_autocar_prime_sim/package.xml",
 "src/aiot_autocar_prime_sim_v3_map/package.xml",
 "src/aiot_autocar_prime_sim_v3_nav/package.xml",
]
MODELS=[
 "src/aiot_autocar_prime_sim/urdf/aiot_autocar_prime.urdf.xacro",
 "src/aiot_autocar_prime_sim_v3_map/urdf/aiot_autocar_prime.urdf.xacro",
 "src/aiot_autocar_prime_sim_v3_nav/urdf/aiot_autocar_prime.urdf.xacro",
]
WORLDS=[
 "src/aiot_autocar_prime_sim/worlds/empty.world",
 "src/aiot_autocar_prime_sim_v3_map/worlds/empty.world",
 "src/aiot_autocar_prime_sim_v3_nav/worlds/empty.world",
 "src/aiot_autocar_prime_sim_v3_nav/worlds/prime_mapping_maze.world",
]
def read(path): return (ROOT/path).read_text(encoding="utf-8")
def require(condition,message):
 if not condition: raise RuntimeError(message)
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--profile",required=True,choices=("classic-humble","fortress-humble","harmonic-humble"))
 profile=p.parse_args().profile
 for path in PACKAGES+MODELS+WORLDS:
  ET.parse(ROOT/path)
  print("[XML PASS]",path)
 for path in ROOT.glob("src/**/launch/*.py"):
  ast.parse(path.read_text(encoding="utf-8"),filename=str(path))
  print("[PY PASS]",path.relative_to(ROOT))
 ast.parse(read(Path("scripts/simulation_diagnostics/live_monitor.py")) if False else
           (ROOT/"scripts/simulation_diagnostics/live_monitor.py").read_text(encoding="utf-8"))
 for path in (ROOT/"scripts/simulation_diagnostics").glob("*.sh"):
  subprocess.run(["bash","-n",str(path)],check=True)
 for path in (ROOT/"scripts/simulation_diagnostics").glob("test_*.sh"):
  subprocess.run(["bash","-n",str(path)],check=True)
 deps=[]
 for path in PACKAGES:
  root=ET.parse(ROOT/path).getroot()
  deps.append({e.text for e in root.findall("exec_depend")})
 all_source="\n".join(read(p) for p in MODELS)
 all_launch="\n".join(path.read_text(encoding="utf-8") for path in ROOT.glob("src/**/launch/gazebo.launch.py"))
 all_world="\n".join(read(p) for p in WORLDS)
 if profile=="classic-humble":
  require(any("gazebo_ros" in d for d in deps),"Classic gazebo_ros dependencies missing")
  require("gazebo_ros2_control/GazeboSystem" in all_source,"Classic ros2_control plugin missing")
 else:
  for d in deps:
   require({"ros_gz_sim","ros_gz_bridge","gz_ros2_control"}.issubset(d),
           "Gazebo Sim dependencies missing from one package.xml")
  require("gz_ros2_control/GazeboSimSystem" in all_source,"Gazebo Sim hardware plugin missing")
  for old in ("libgazebo_ros2_control.so","libgazebo_ros_ray_sensor.so",
              "libgazebo_ros_camera.so","libgazebo_ros_imu_sensor.so",
              "gazebo_ros2_control/GazeboSystem","spawn_entity.py"):
   require(old not in all_source+all_launch,"Classic-only reference remains: "+old)
  require("<gz_frame_id>laser_link</gz_frame_id>" in all_source,"LiDAR frame ID is not configured")
  require("<topic>/scan</topic>" in all_source,"LiDAR topic is not configured")
  require("gz_ros2_control-system" in all_source,"Gazebo Sim control system plugin missing")
  require("gz-sim-sensors-system" in all_world if profile=="harmonic-humble"
          else "libignition-gazebo-sensors-system.so" in all_world,
          "Gazebo Sensors system missing from world files")
  if profile=="fortress-humble":
   require("ignition.msgs.Clock" in all_launch,"Fortress transport type must use ignition.msgs")
  else:
   require("gz.msgs.Clock" in all_launch,"Harmonic transport type must use gz.msgs")
   require("ignition.msgs." not in all_launch,"Harmonic launch contains Fortress message types")
 print("[PASS] profile-specific simulator wiring:",profile)
 print("[PASS] XML, Python, Bash and profile checks completed")
 return 0
if __name__=="__main__":
 try: sys.exit(main())
 except Exception as exc:
  print("[FAIL]",exc,file=sys.stderr); sys.exit(1)
