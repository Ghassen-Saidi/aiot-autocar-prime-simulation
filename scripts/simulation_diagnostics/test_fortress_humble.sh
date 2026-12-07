#!/usr/bin/env bash
set -Eeuo pipefail
HERE="$(cd "$(dirname "$0")" && pwd -P)"
ROOT="$(cd "$HERE/../.." && pwd -P)"
cd "$ROOT"
PROFILE="fortress-humble"
ACTION="${1:-preflight}"
if (($#)); then shift; fi
# ROS-generated setup scripts may reference unset variables. Source them with nounset disabled.
source_setup_safely(){
 local setup_file="$1"
 set +u
 source "$setup_file"
 local status=$?
 set -u
 return "$status"
}
ROS_SETUP="${ROS_SETUP:-/opt/ros/humble/setup.bash}"
if [[ -r "$ROS_SETUP" ]]; then source_setup_safely "$ROS_SETUP"; else echo "Missing ROS setup: $ROS_SETUP" >&2; exit 1; fi
if [[ -r "$ROOT/install/setup.bash" ]]; then source_setup_safely "$ROOT/install/setup.bash"; fi
STAMP="$(date +%Y%m%d_%H%M%S)"
export AUTOCAR_DIAG_DIR="${AUTOCAR_DIAG_DIR:-$ROOT/logs/sim_diagnostics/$PROFILE-$STAMP}"
mkdir -p "$AUTOCAR_DIAG_DIR"
case "$ACTION" in
 preflight) exec "$HERE/preflight.sh" "$PROFILE" ;;
 monitor)
  MODE="${1:-nav}"
  exec python3 "$HERE/live_monitor.py" --mode "$MODE" --report-dir "$AUTOCAR_DIAG_DIR"
  ;;
 session)
  MODE="${1:-nav}"
  if (($#)); then shift; fi
  "$HERE/preflight.sh" "$PROFILE"
  python3 "$HERE/static_check.py" --profile "$PROFILE"
  if [[ "${AUTOCAR_SKIP_BUILD:-0}" != 1 ]]; then colcon build --symlink-install; source_setup_safely "$ROOT/install/setup.bash"; fi
  python3 "$HERE/live_monitor.py" --mode "$MODE" --report-dir "$AUTOCAR_DIAG_DIR" >"$AUTOCAR_DIAG_DIR/monitor.log" 2>&1 &
  MPID=$!
  cleanup(){ kill -INT "$MPID" 2>/dev/null || true; wait "$MPID" 2>/dev/null || true; }
  trap cleanup EXIT INT TERM
  echo "Diagnostics folder: $AUTOCAR_DIAG_DIR"
  if [[ "$MODE" == mapping ]]; then
   ros2 launch aiot_autocar_prime_sim_v3_map mapping.launch.py "$@" 2>&1 | tee "$AUTOCAR_DIAG_DIR/launch.log"
  elif [[ "$MODE" == nav ]]; then
   ros2 launch aiot_autocar_prime_sim_v3_nav simulation_navigation_rviz.launch.py "$@" 2>&1 | tee "$AUTOCAR_DIAG_DIR/launch.log"
  else
   echo "Mode must be nav or mapping" >&2; exit 2
  fi
  ;;
 *) echo "Usage: $0 [preflight|monitor [nav|mapping]|session [nav|mapping] [launch args...]]" >&2; exit 2 ;;
esac
