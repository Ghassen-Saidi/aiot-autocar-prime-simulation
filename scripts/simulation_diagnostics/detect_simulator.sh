#!/usr/bin/env bash
# Identify the installed simulator generation without changing the environment.
set +e
echo "=== ROS environment ==="
echo "ROS_DISTRO=${ROS_DISTRO:-unset}"
if command -v ros2 >/dev/null 2>&1; then
  for p in ros_gz_sim ros_gz_bridge gz_ros2_control gazebo_ros gazebo_ros2_control; do
    printf "%-24s" "$p"
    ros2 pkg prefix "$p" 2>/dev/null || echo "not found"
  done
else
  echo "ros2 CLI not found (source /opt/ros/humble/setup.bash first)"
fi
echo
echo "=== Gazebo Classic ==="
if command -v gazebo >/dev/null 2>&1; then gazebo --version; else echo "gazebo: not installed"; fi
echo
echo "=== Ignition CLI (Fortress and older naming) ==="
if command -v ign >/dev/null 2>&1; then
  ign gazebo --versions 2>&1
  echo "ign path: $(command -v ign)"
else echo "ign: not installed"; fi
echo
echo "=== Gazebo CLI (Garden / Harmonic and later naming) ==="
if command -v gz >/dev/null 2>&1; then
  gz sim --versions 2>&1
  echo "gz path: $(command -v gz)"
else echo "gz: not installed"; fi
echo
echo "=== Installed release packages ==="
for p in gz-fortress gz-harmonic ros-humble-ros-gz ros-humble-ros-gzharmonic ros-humble-ros-gzharmonic-bridge ros-humble-gz-ros2-control; do
  dpkg-query -W -f='${Package} ${Version} ${Status}\n' "$p" 2>/dev/null
done
echo
echo "Interpretation:"
echo "- Ignition Gazebo Fortress normally reports major version 6 and uses 'ign gazebo'."
echo "- Gazebo Harmonic normally reports major version 8 and uses 'gz sim'."
echo "- Send the complete output when choosing the branch; the command name alone is not enough."
