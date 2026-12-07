#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd -P)"
PROFILE="$1"; PASS=0; WARN=0; FAIL=0
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
pass(){ echo "[PASS] $*"; PASS=$((PASS+1)); }
warn(){ echo "[WARN] $*"; WARN=$((WARN+1)); }
fail(){ echo "[FAIL] $*" >&2; FAIL=$((FAIL+1)); }
ROS_SETUP="${ROS_SETUP:-/opt/ros/humble/setup.bash}"
if [[ -r "$ROS_SETUP" ]]; then source "$ROS_SETUP"; else fail "Missing ROS setup: $ROS_SETUP"; fi
if [[ -r "$ROOT/install/setup.bash" ]]; then source "$ROOT/install/setup.bash"; else warn "Workspace overlay is not built; run colcon build."; fi
if [[ "${ROS_DISTRO:-}" == humble ]]; then pass "ROS 2 Humble sourced"; else fail "Expected ROS_DISTRO=humble, found ${ROS_DISTRO:-unset}"; fi
case "$PROFILE" in
 classic-humble) sim=classic; packages=(gazebo_ros gazebo_ros2_control controller_manager joint_state_broadcaster ros2_controllers ackermann_steering_controller slam_toolbox nav2_bringup) ;;
 fortress-humble) sim=fortress; packages=(ros_gz_sim ros_gz_bridge gz_ros2_control controller_manager joint_state_broadcaster ros2_controllers ackermann_steering_controller slam_toolbox nav2_bringup) ;;
 harmonic-humble) sim=harmonic; packages=(ros_gz_sim ros_gz_bridge gz_ros2_control controller_manager joint_state_broadcaster ros2_controllers ackermann_steering_controller slam_toolbox nav2_bringup) ;;
 *) fail "Unknown profile: $PROFILE"; exit 2 ;;
esac
for p in "${packages[@]}"; do
 if ros2 pkg prefix "$p" >/dev/null 2>&1; then pass "ROS package $p"; else fail "Missing ROS package $p"; fi
done
case "$sim" in
 classic)
  if command -v gazebo >/dev/null 2>&1; then gazebo --version | head -n1; pass "Gazebo Classic CLI"; else fail "gazebo executable missing"; fi
  grep -R -q 'libgazebo_ros2_control.so' "$ROOT/src/aiot_autocar_prime_sim" "$ROOT/src/aiot_autocar_prime_sim_v3_map" "$ROOT/src/aiot_autocar_prime_sim_v3_nav" && pass "Classic control plugin configured" || fail "Classic control plugin missing"
  ;;
 fortress)
  if command -v ign >/dev/null 2>&1; then ign gazebo --versions 2>&1 | head -n5 || true; pass "Ignition CLI"; else fail "ign executable missing"; fi
  grep -R -q 'gz_ros2_control/GazeboSimSystem' "$ROOT/src/aiot_autocar_prime_sim_v3_nav/urdf" && pass "Gazebo Sim ros2_control configured" || fail "Gazebo Sim control plugin missing"
  ;;
 harmonic)
  if command -v gz >/dev/null 2>&1; then gz sim --versions 2>&1 | head -n5 || true; pass "Gazebo Sim CLI"; else fail "gz executable missing"; fi
  if dpkg-query -W -f='${Status}' gz-harmonic 2>/dev/null | grep -q 'install ok installed'; then pass "gz-harmonic installed"; else warn "Could not verify gz-harmonic with dpkg"; fi
  [[ "${GZ_VERSION:-}" == harmonic ]] && pass "GZ_VERSION=harmonic" || warn "Set GZ_VERSION=harmonic and source the Harmonic control overlay"
  grep -R -q 'gz_ros2_control/GazeboSimSystem' "$ROOT/src/aiot_autocar_prime_sim_v3_nav/urdf" && pass "Gazebo Sim ros2_control configured" || fail "Gazebo Sim control plugin missing"
  ;;
esac
if [[ "$sim" != classic ]]; then
 if grep -R -E -q 'libgazebo_ros2_control\.so|libgazebo_ros_ray_sensor\.so|gazebo_ros2_control/GazeboSystem' "$ROOT/src/aiot_autocar_prime_sim" "$ROOT/src/aiot_autocar_prime_sim_v3_map" "$ROOT/src/aiot_autocar_prime_sim_v3_nav"; then fail "Classic-only plugin references remain"; else pass "No Classic-only plugin references"; fi
fi
models=("$ROOT/src/aiot_autocar_prime_sim/urdf/aiot_autocar_prime.urdf.xacro" "$ROOT/src/aiot_autocar_prime_sim_v3_map/urdf/aiot_autocar_prime.urdf.xacro" "$ROOT/src/aiot_autocar_prime_sim_v3_nav/urdf/aiot_autocar_prime.urdf.xacro")
for model in "${models[@]}"; do
 out="$TMP/$(basename "$(dirname "$(dirname "$model")")").urdf"; args=()
 if grep -q 'xacro:arg name="enable_camera"' "$model"; then args+=(enable_camera:=false enable_imu:=false); fi
 if xacro "$model" "${args[@]}" >"$out" 2>"$TMP/xacro.err"; then
  pass "Xacro expansion: ${model#"$ROOT"/}"
  if command -v check_urdf >/dev/null 2>&1; then
   check_urdf "$out" >/dev/null 2>&1 && pass "URDF tree valid: $(basename "$model")" || fail "check_urdf failed: $model"
  else warn "check_urdf not installed; Xacro only was tested"; fi
 else fail "Xacro failed: $model"; cat "$TMP/xacro.err" >&2; fi
done
colcon list >/dev/null 2>&1 && pass "colcon workspace discovery" || fail "colcon list failed"
echo "Preflight: $PASS pass, $WARN warning, $FAIL fail"
(( FAIL == 0 ))

for world in "$ROOT/src/aiot_autocar_prime_sim/worlds/empty.world" "$ROOT/src/aiot_autocar_prime_sim_v3_map/worlds/empty.world" "$ROOT/src/aiot_autocar_prime_sim_v3_nav/worlds/prime_mapping_maze.world"; do
 if [[ "$sim" == fortress ]]; then sdf_cmd=ign; else sdf_cmd=gz; fi
 if command -v "$sdf_cmd" >/dev/null 2>&1 && "$sdf_cmd" sdf -k "$world" >/dev/null 2>&1; then pass "SDF parses: $world"; else fail "SDF validation failed with $sdf_cmd: $world"; fi
done
python3 "$ROOT/scripts/simulation_diagnostics/static_check.py" --profile "$PROFILE" || fail "Static repository checks failed"
