#!/usr/bin/env bash
source /opt/ros/humble/setup.bash
source /home/friday/ros2_ws/install/setup.bash
set -u

stamp="$(date +%Y%m%d_%H%M%S)"
run_dir="${HOME}/ros2_ws/logs/navigation_${stamp}"
bag_dir="${run_dir}/rosbag"
ros_log_dir="${run_dir}/ros_logs"
mkdir -p "$run_dir" "$ros_log_dir"

export ROS_LOG_DIR="$ros_log_dir"

topics=(
  /clock
  /tf
  /tf_static
  /scan
  /map
  /map_updates
  /amcl_pose
  /initialpose
  /goal_pose
  /plan
  /global_costmap/costmap
  /local_costmap/costmap
  /cmd_vel_nav
  /cmd_vel
  /ackermann_steering_controller/reference
  /ackermann_steering_controller/odometry
  /joint_states
  /navigate_to_pose/_action/feedback
  /navigate_to_pose/_action/status
  /navigate_to_pose/_action/goal
  /navigate_to_pose/_action/result
  /navigate_to_pose/_action/cancel
)

echo "Logging run to: $run_dir"
echo "Starting rosbag recorder..."
ros2 bag record -o "$bag_dir" --use-sim-time "${topics[@]}" \
  >"${run_dir}/rosbag_record.log" 2>&1 &
bag_pid=$!

cleanup() {
  trap - INT TERM EXIT
  echo "Stopping navigation launch and rosbag..."
  kill -INT "$bag_pid" 2>/dev/null || true
  wait "$bag_pid" 2>/dev/null || true
}
trap cleanup INT TERM EXIT

sleep 2
echo "Starting simulation, Nav2, and RViz..."
ros2 launch aiot_autocar_prime_sim_v3_nav simulation_navigation_rviz.launch.py \
  map:="${HOME}/maps/prime_map.yaml" 2>&1 | tee "${run_dir}/launch.log"
