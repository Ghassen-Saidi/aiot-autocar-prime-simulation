#!/usr/bin/env bash
WORKSPACE_DIR="/home/friday/ros2_ws"
PACKAGE="aiot_autocar_prime_sim_v3_nav"

source /opt/ros/humble/setup.bash
source "${WORKSPACE_DIR}/install/setup.bash"
set -u

usage() {
  cat <<'EOF'
Usage:
  ./autocar_navigation.sh launch   Start Gazebo, Nav2, and RViz
  ./autocar_navigation.sh log      Start the simulation with rosbag logging
  ./autocar_navigation.sh stop     Stop simulation, Nav2, RViz, and loggers
  ./autocar_navigation.sh status   Show important ROS node/topic status
EOF
}

case "${1:-}" in
  launch)
    exec ros2 launch "${PACKAGE}" simulation_navigation_rviz.launch.py \
      map:="${HOME}/maps/prime_map.yaml"
    ;;
  log)
    exec ros2 run "${PACKAGE}" run_navigation_with_logging.sh
    ;;
  stop)
    exec ros2 run "${PACKAGE}" stop_navigation_simulation.sh
    ;;
  status)
    echo "--- nodes ---"
    ros2 node list | sort
    echo "--- lifecycle ---"
    for node in amcl controller_server planner_server bt_navigator velocity_smoother; do
      printf '%-22s' "${node}"
      ros2 lifecycle get "/${node}" 2>/dev/null | tail -1 || true
    done
    echo "--- command topics ---"
    ros2 topic info /cmd_vel 2>/dev/null | sed -n '1,12p'
    ros2 topic info /ackermann_steering_controller/reference 2>/dev/null | sed -n '1,12p'
    echo "--- RViz simulation time ---"
    ros2 param get /rviz use_sim_time 2>/dev/null || true
    ;;
  *)
    usage
    exit 1
    ;;
esac
