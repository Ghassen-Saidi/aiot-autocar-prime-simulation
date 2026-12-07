#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd -P)"
cd "$ROOT"
PROFILE="${1:?Usage: preflight.sh <classic-humble|fortress-humble|harmonic-humble>}"
PASS=0; WARN=0; FAIL=0
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
pass(){ echo "[PASS] $*"; PASS=$((PASS+1)); }
warn(){ echo "[WARN] $*"; WARN=$((WARN+1)); }
fail(){ echo "[FAIL] $*" >&2; FAIL=$((FAIL+1)); }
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
if [[ -r "$ROS_SETUP" ]]; then source_setup_safely "$ROS_SETUP"; else fail "Missing ROS setup: $ROS_SETUP"; fi
OVERLAY_BUILT=0
if [[ -r "$ROOT/install/setup.bash" ]]; then
 source_setup_safely "$ROOT/install/setup.bash"
 OVERLAY_BUILT=1
else
 warn "Workspace overlay is not built; Xacro package lookups will be checked after colcon build."
fi
if [[ "${ROS_DISTRO:-}" == humble ]]; then pass "ROS 2 Humble sourced"; else fail "Expected ROS_DISTRO=humble, found ${ROS_DISTRO:-unset}"; fi

case "$PROFILE" in
 classic-humble)
  sim=classic
  packages=(gazebo_ros gazebo_ros2_control topic_tools controller_manager joint_state_broadcaster ros2_controllers ackermann_steering_controller slam_toolbox nav2_bringup)
  ;;
 fortress-humble)
  sim=fortress
  packages=(ros_gz_sim ros_gz_bridge gz_ros2_control topic_tools controller_manager joint_state_broadcaster ros2_controllers ackermann_steering_controller slam_toolbox nav2_bringup)
  ;;
 harmonic-humble)
  sim=harmonic
  packages=(ros_gz_sim ros_gz_bridge gz_ros2_control controller_manager joint_state_broadcaster ros2_controllers ackermann_steering_controller slam_toolbox nav2_bringup)
  ;;
 *)
  fail "Unknown profile: $PROFILE"
  exit 2
  ;;
esac

for p in "${packages[@]}"; do
 if ros2 pkg prefix "$p" >/dev/null 2>&1; then pass "ROS package: $p"; else fail "Missing ROS package: $p"; fi
done

case "$sim" in
 classic)
  if command -v gazebo >/dev/null 2>&1; then gazebo --version | head -n1; pass "Gazebo Classic executable"; else fail "gazebo executable missing"; fi
  grep -R -q 'libgazebo_ros2_control.so' "$ROOT/src/aiot_autocar_prime_sim" "$ROOT/src/aiot_autocar_prime_sim_v3_map" "$ROOT/src/aiot_autocar_prime_sim_v3_nav" && pass "Classic ros2_control plugin referenced" || fail "Classic ros2_control plugin missing"
  ;;
 fortress)
  if command -v ign >/dev/null 2>&1; then
   fort_ver="$(ign gazebo --versions 2>&1 || true)"
   echo "$fort_ver" | head -n5
   if grep -Eq '(^|[^0-9])6[.][0-9]+' <<<"$fort_ver"; then pass "Ignition Gazebo Fortress 6 detected"; else fail "Expected Fortress major 6; detected version: $fort_ver"; fi
  else fail "ign executable missing; Fortress normally exposes 'ign gazebo'"; fi
  grep -R -q 'gz_ros2_control/GazeboSimSystem' "$ROOT/src/aiot_autocar_prime_sim_v3_nav/urdf" && pass "Gazebo Sim hardware interface referenced" || fail "Gazebo Sim hardware interface missing"
  ;;
 harmonic)
  if command -v gz >/dev/null 2>&1; then gz sim --versions 2>&1 | head -n5; pass "Gazebo Sim CLI"; else fail "gz executable missing"; fi
  if dpkg-query -W -f='${Status}' gz-harmonic 2>/dev/null | grep -q 'install ok installed'; then pass "gz-harmonic installed"; else warn "gz-harmonic dpkg package not detected"; fi
  [[ "${GZ_VERSION:-}" == harmonic ]] && pass "GZ_VERSION=harmonic" || fail "GZ_VERSION=harmonic not set (source the Harmonic gz_ros2_control overlay)"
  grep -R -q 'gz_ros2_control/GazeboSimSystem' "$ROOT/src/aiot_autocar_prime_sim_v3_nav/urdf" && pass "Gazebo Sim hardware interface referenced" || fail "Gazebo Sim hardware interface missing"
  ;;
esac

if [[ "$sim" != classic ]]; then
 if grep -R -E -q 'libgazebo_ros2_control\.so|libgazebo_ros_ray_sensor\.so|libgazebo_ros_camera\.so|libgazebo_ros_imu_sensor\.so|gazebo_ros2_control/GazeboSystem' "$ROOT/src/aiot_autocar_prime_sim" "$ROOT/src/aiot_autocar_prime_sim_v3_map" "$ROOT/src/aiot_autocar_prime_sim_v3_nav"; then
  fail "Gazebo Classic plugin references remain in Gazebo Sim model"
 else
  pass "No Gazebo Classic plugin references remain in simulation packages"
 fi
fi

models=("$ROOT/src/aiot_autocar_prime_sim/urdf/aiot_autocar_prime.urdf.xacro" "$ROOT/src/aiot_autocar_prime_sim_v3_map/urdf/aiot_autocar_prime.urdf.xacro" "$ROOT/src/aiot_autocar_prime_sim_v3_nav/urdf/aiot_autocar_prime.urdf.xacro")
if [[ "$OVERLAY_BUILT" == 1 ]]; then
 for model in "${models[@]}"; do
  out="$TMP/$(basename "$(dirname "$(dirname "$model")")").urdf"; args=()
  if grep -q 'xacro:arg name="enable_camera"' "$model"; then args+=(enable_camera:=false enable_imu:=false); fi
  if xacro "$model" "${args[@]}" >"$out" 2>"$TMP/xacro.err"; then
   pass "Xacro expands: ${model#"$ROOT"/}"
   if command -v check_urdf >/dev/null 2>&1; then
    if check_urdf "$out" >/dev/null 2>&1; then pass "URDF tree valid: $(basename "$model")"; else fail "check_urdf rejected $model"; fi
   else warn "check_urdf not installed; Xacro expansion only was checked"; fi
  else fail "Xacro failed: $model"; sed -n '1,25p' "$TMP/xacro.err" >&2; fi
 done
else
 warn "Skipped Xacro expansion: build and source this workspace, then rerun preflight."
fi

worlds=("$ROOT/src/aiot_autocar_prime_sim/worlds/empty.world" "$ROOT/src/aiot_autocar_prime_sim_v3_map/worlds/empty.world" "$ROOT/src/aiot_autocar_prime_sim_v3_nav/worlds/empty.world" "$ROOT/src/aiot_autocar_prime_sim_v3_nav/worlds/prime_mapping_maze.world")
for world in "${worlds[@]}"; do
 if [[ "$sim" == fortress || "$sim" == harmonic ]]; then
  sdf_cmd=ign
  [[ "$sim" == harmonic ]] && sdf_cmd=gz
  if "$sdf_cmd" sdf -k "$world" >/dev/null 2>"$TMP/sdf.err"; then
   pass "SDF validates: ${world#"$ROOT"/}"
  elif grep -q 'Tried to use callback in sdf::findFile(), but the callback is empty' "$TMP/sdf.err" && python3 - "$world" <<'PY'
import sys, xml.etree.ElementTree as ET
ET.parse(sys.argv[1])
PY
  then
   warn "SDF XML parses: ${world#"$ROOT"/}; standalone $sdf_cmd sdf cannot resolve model:// includes without Gazebo runtime resource callback. URI resolution is deferred to simulator launch test."
  else
   fail "SDF validation failed: $world"
   sed -n '1,15p' "$TMP/sdf.err" >&2
  fi
 else
  if python3 - "$world" <<'PY'
import sys, xml.etree.ElementTree as ET
ET.parse(sys.argv[1])
PY
  then pass "World XML parses: ${world#"$ROOT"/}"; else fail "World XML invalid: $world"; fi
 fi
done

if colcon list >/dev/null 2>&1; then pass "colcon discovers workspace packages"; else fail "colcon list failed"; fi
if python3 "$ROOT/scripts/simulation_diagnostics/static_check.py" --profile "$PROFILE"; then pass "Static repository/profile checks"; else fail "Static repository/profile checks failed"; fi

echo
echo "Preflight totals: $PASS passed, $WARN warning(s), $FAIL failed"
(( FAIL == 0 ))
