#!/usr/bin/env bash
# Run in a sourced ROS 2 Humble workspace (the repository wrapper does this).
set -uo pipefail

if ! command -v ros2 >/dev/null; then
  echo 'Source ROS 2 Humble and the workspace overlay before running this script.' >&2
  exit 1
fi

stamp="$(date +%Y%m%d_%H%M%S)" || exit 1
log_root="${AUTOCAR_LOG_DIR:-$HOME/ros2_ws/logs}"
mkdir -p -- "$log_root" || exit 1
run_dir="$(mktemp -d -- "$log_root/navigation_${stamp}_XXXXXX")" || exit 1
bag_dir="$run_dir/rosbag"
export ROS_LOG_DIR="$run_dir/ros_logs"
mkdir -- "$ROS_LOG_DIR" || exit 1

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
  /ackermann_steering_controller/tf_odometry
  /joint_states
  /navigate_to_pose/_action/feedback
  /navigate_to_pose/_action/status
)

bag_pid=''
cleanup() {
  if [[ -n "$bag_pid" ]]; then
    echo 'Stopping rosbag recorder...'
    kill -TERM "$bag_pid" 2>/dev/null || true
    wait "$bag_pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Logging run to: $run_dir"
echo 'Starting rosbag recorder...'
ros2 bag record -o "$bag_dir" --use-sim-time --include-hidden-topics "${topics[@]}" \
  >"$run_dir/rosbag_record.log" 2>&1 &
bag_pid=$!

sleep 2
if ! kill -0 "$bag_pid" 2>/dev/null; then
  wait "$bag_pid" 2>/dev/null
  bag_status=$?
  bag_pid=''
  printf 'Rosbag recorder exited before launch (status %s). See %s\n' \
    "$bag_status" "$run_dir/rosbag_record.log" >&2
  exit 1
fi

echo 'Starting simulation, Nav2, and RViz...'
ros2 launch aiot_autocar_prime_sim_v3_nav simulation_navigation_rviz.launch.py \
  "$@" 2>&1 | tee "$run_dir/launch.log"
