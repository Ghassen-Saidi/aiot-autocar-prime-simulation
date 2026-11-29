#!/usr/bin/env bash
set -u

echo "Stopping AutoCar Prime simulation, navigation, RViz, and loggers..."

patterns=(
  'ros2 launch aiot_autocar_prime_sim_v3_nav'
  'simulation_navigation_rviz.launch.py'
  'simulation_navigation.launch.py'
  'gzserver'
  'gzclient'
  'rviz2'
  'teleop_twist_keyboard'
  'cmd_vel_to_twist_stamped.py'
  'ros2 bag record'
  'nav2_cmd_vel_to_ackermann_relay'
  'ackermann_tf_relay'
  'robot_state_publisher'
  'controller_server'
  'planner_server'
  'bt_navigator'
  'behavior_server'
  'velocity_smoother'
  'waypoint_follower'
  'map_server'
  'amcl'
  'slam_toolbox'
  'lifecycle_manager'
)

stop_matching() {
  local pattern="$1"
  local pids
  pids="$(pgrep -f "$pattern" || true)"
  for pid in $pids; do
    [ "$pid" = "$$" ] && continue
    kill -TERM "$pid" 2>/dev/null || true
  done
}

for pattern in "${patterns[@]}"; do
  stop_matching "$pattern"
done

sleep 3

for pattern in "${patterns[@]}"; do
  pids="$(pgrep -f "$pattern" || true)"
  for pid in $pids; do
    [ "$pid" = "$$" ] && continue
    kill -KILL "$pid" 2>/dev/null || true
  done
done

echo "Simulation processes stopped. Existing log and rosbag files were preserved."
