#!/usr/bin/env bash
set -Eeuo pipefail
HERE="$(cd "$(dirname "$0")" && pwd -P)"
PROFILE="fortress-humble"
ACTION="${1:-preflight}"
if (($#)); then shift; fi
STAMP="$(date +%Y%m%d_%H%M%S)"
export AUTOCAR_DIAG_DIR="${AUTOCAR_DIAG_DIR:-$PWD/logs/sim_diagnostics/$PROFILE-$STAMP}"
mkdir -p "$AUTOCAR_DIAG_DIR"
case "$ACTION" in
 preflight) exec "$HERE/preflight.sh" "$PROFILE" ;;
 monitor) exec python3 "$HERE/live_monitor.py" --mode nav --report-dir "$AUTOCAR_DIAG_DIR" ;;
 session)
  "$HERE/preflight.sh" "$PROFILE"
  if [[ "${AUTOCAR_SKIP_BUILD:-0}" != 1 ]]; then colcon build --symlink-install; source install/setup.bash; fi
  python3 "$HERE/live_monitor.py" --mode nav --report-dir "$AUTOCAR_DIAG_DIR" >"$AUTOCAR_DIAG_DIR/monitor.log" 2>&1 &
  MPID=$!
  cleanup(){ kill -INT "$MPID" 2>/dev/null || true; wait "$MPID" 2>/dev/null || true; }
  trap cleanup EXIT INT TERM
  echo "Diagnostics folder: $AUTOCAR_DIAG_DIR"
  ros2 launch aiot_autocar_prime_sim_v3_nav simulation_navigation_rviz.launch.py "$@" 2>&1 | tee "$AUTOCAR_DIAG_DIR/launch.log"
  ;;
 *) echo "Usage: $0 [preflight|monitor|session] [launch args...]" >&2; exit 2 ;;
esac
