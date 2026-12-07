#!/usr/bin/env bash
# Build gz_ros2_control for Gazebo Harmonic on ROS 2 Humble.
set -Eeuo pipefail
source /opt/ros/humble/setup.bash
if [[ "${ROS_DISTRO:-}" != humble ]]; then
  echo "This helper requires ROS 2 Humble." >&2
  exit 1
fi
if ! command -v gz >/dev/null 2>&1; then
  echo "Gazebo Harmonic CLI 'gz' is missing. Install the Harmonic packages first." >&2
  exit 1
fi
if ! dpkg-query -W -f='${Status}' gz-harmonic 2>/dev/null | grep -q 'install ok installed'; then
  echo "gz-harmonic is not installed. Follow SIMULATION_TESTING.md first." >&2
  exit 1
fi
WS="${GZ_ROS2_CONTROL_WS:-$HOME/gz_ros2_control_harmonic_ws}"
mkdir -p "$WS/src"
if [[ ! -d "$WS/src/gz_ros2_control/.git" ]]; then
  git clone --branch humble https://github.com/ros-controls/gz_ros2_control.git "$WS/src/gz_ros2_control"
fi
export GZ_VERSION=harmonic
rosdep install -r --from-paths "$WS/src" --ignore-src --rosdistro humble -y --skip-keys="ros_gz_bridge ros_gz_sim"
(
  cd "$WS"
  colcon build --symlink-install
)
echo
echo "Build completed. In every terminal for this Harmonic profile run:"
echo "  source /opt/ros/humble/setup.bash"
echo "  export GZ_VERSION=harmonic"
echo "  source $WS/install/setup.bash"
