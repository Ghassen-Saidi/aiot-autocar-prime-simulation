#!/usr/bin/env bash

# Initialize AMCL without requiring an RViz 2D Pose Estimate click.
# This deliberately waits for a live map, scan, and active AMCL lifecycle node
# so a service call cannot race Nav2 startup. Source ROS before enabling
# nounset: Humble's setup script references optional environment variables.
source /opt/ros/humble/setup.bash
WORKSPACE_ROOT="${WORKSPACE_ROOT:-/home/friday/ros2_ws}"
source "${WORKSPACE_ROOT}/install/setup.bash"
set -euo pipefail

log() {
  echo "[AUTO-AMCL] $*"
}

wait_for_active_amcl() {
  for _ in $(seq 1 120); do
    if ros2 lifecycle get /amcl 2>/dev/null | grep -q 'active'; then
      return 0
    fi
    sleep 0.5
  done
  return 1
}

wait_for_topic_message() {
  local topic="$1"
  for _ in $(seq 1 60); do
    if timeout 3s ros2 topic echo "$topic" --once >/dev/null 2>&1; then
      return 0
    fi
    sleep 0.5
  done
  return 1
}

wait_for_service() {
  local service="$1"
  for _ in $(seq 1 60); do
    if ros2 service list 2>/dev/null | grep -Fxq "$service"; then
      return 0
    fi
    sleep 0.5
  done
  return 1
}

log "Waiting for active AMCL..."
if ! wait_for_active_amcl; then
  log "ERROR: AMCL did not become active."
  exit 1
fi

log "Waiting for map and LiDAR data..."
if ! wait_for_topic_message /map; then
  log "ERROR: No map message received."
  exit 1
fi
if ! wait_for_topic_message /scan; then
  log "ERROR: No LiDAR message received."
  exit 1
fi

if ! wait_for_service /reinitialize_global_localization; then
  log "ERROR: AMCL global-localization service is unavailable."
  exit 1
fi

log "Distributing AMCL particles across the free map..."
ros2 service call /reinitialize_global_localization std_srvs/srv/Empty "{}"

# A stationary robot may not cross update_min_d/update_min_a. Explicitly ask
# AMCL to process several scans so the initial particle cloud can converge.
if wait_for_service /request_nomotion_update; then
  for _ in 1 2 3 4 5; do
    sleep 0.25
    ros2 service call /request_nomotion_update std_srvs/srv/Empty "{}" >/dev/null
  done
fi

if ! wait_for_topic_message /amcl_pose; then
  log "ERROR: AMCL did not publish a pose after global initialization."
  exit 1
fi

log "Global localization initialized and /amcl_pose is available. Inspect the pose before sending a goal."
