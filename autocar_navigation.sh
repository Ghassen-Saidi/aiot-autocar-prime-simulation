#!/usr/bin/env bash

usage() {
  cat <<'EOF'
Usage:
  ./autocar_navigation.sh launch [ROS launch arguments]
  ./autocar_navigation.sh log    [ROS launch arguments]
  ./autocar_navigation.sh stop
  ./autocar_navigation.sh status

Defaults: workspace is this script's directory; map is maps/prime_map.yaml.
Overrides: WORKSPACE_DIR, ROS_SETUP, AUTOCAR_MAP, AUTOCAR_LOG_DIR.
EOF
}

action=${1:-}
case "$action" in
  -h|--help) usage; exit 0 ;;
  launch|log|stop|status) shift ;;
  *) usage >&2; exit 2 ;;
esac

repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)" || exit 1
WORKSPACE_DIR="${WORKSPACE_DIR:-$repo_dir}"
ROS_SETUP="${ROS_SETUP:-/opt/ros/humble/setup.bash}"
PACKAGE=aiot_autocar_prime_sim_v3_nav

autocar_source() {
  if [[ ! -r "$1" ]] || ! source "$1"; then
    printf 'Cannot load ROS setup: %s\n' "$1" >&2
    return 1
  fi
}

autocar_source "$ROS_SETUP" || exit 1
autocar_source "$WORKSPACE_DIR/install/setup.bash" || {
  printf 'Build the workspace first: colcon build --symlink-install\n' >&2
  exit 1
}
set -u

case "$action" in
  launch|log)
    map_file="${AUTOCAR_MAP:-$repo_dir/maps/prime_map.yaml}"
    launch_args=()
    for arg in "$@"; do
      case "$arg" in
        map:=*) map_file=${arg#map:=} ;;
        *) launch_args+=("$arg") ;;
      esac
    done
    if [[ ! -f "$map_file" || ! -r "$map_file" ]]; then
      printf 'Map YAML not found or not readable: %s\n' "$map_file" >&2
      exit 1
    fi
    map_file="$(realpath -- "$map_file")" || exit 1
    if [[ "$action" == launch ]]; then
      exec ros2 launch "$PACKAGE" simulation_navigation_rviz.launch.py \
        "map:=$map_file" "${launch_args[@]}"
    fi
    export AUTOCAR_LOG_DIR="${AUTOCAR_LOG_DIR:-$WORKSPACE_DIR/logs}"
    exec ros2 run "$PACKAGE" run_navigation_with_logging.sh \
      "map:=$map_file" "${launch_args[@]}"
    ;;
  stop)
    exec ros2 run "$PACKAGE" stop_navigation_simulation.sh
    ;;
  status)
    echo '--- nodes ---'
    ros2 node list | sort
    echo '--- lifecycle ---'
    for node in amcl controller_server planner_server bt_navigator velocity_smoother; do
      printf '%-22s' "$node"
      ros2 lifecycle get "/$node" 2>/dev/null | tail -1 || true
    done
    echo '--- simulation time ---'
    for node in /controller_manager /robot_state_publisher /amcl /rviz; do
      printf '%-24s' "$node"
      ros2 param get "$node" use_sim_time 2>/dev/null || printf 'unavailable\n'
    done
    echo '--- topic publishers and subscribers ---'
    for topic in /clock /scan /tf /tf_static /ackermann_steering_controller/tf_odometry /cmd_vel /ackermann_steering_controller/reference; do
      printf '\n%s\n' "$topic"
      ros2 topic info "$topic" 2>/dev/null || printf 'unavailable\n'
    done
    ;;
esac
