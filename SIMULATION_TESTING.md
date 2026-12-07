# AutoCar Prime — Gazebo Harmonic with ROS 2 Humble

## Identify and install the Harmonic integration

First identify the actual Gazebo release on this machine:

\`\`\`bash
bash scripts/simulation_diagnostics/detect_simulator.sh
\`\`\`

Harmonic should report Gazebo Sim major version 8 and the \`gz sim\` executable.

This is a non-default Humble/Gazebo pairing. Use a clean ROS environment. The official instructions call for the Harmonic packages below; they conflict with the normal Humble/Fortress `ros_gz` package set:

```bash
sudo apt-get update
sudo apt-get install gz-harmonic ros-humble-ros-gzharmonic ros-humble-ros-gzharmonic-bridge
```

Build `gz_ros2_control` for Harmonic using the helper:

```bash
source /opt/ros/humble/setup.bash
bash scripts/simulation_diagnostics/build_harmonic_control_overlay.sh
```

In each terminal used to run this branch, source the overlay:

```bash
source /opt/ros/humble/setup.bash
export GZ_VERSION=harmonic
source ~/gz_ros2_control_harmonic_ws/install/setup.bash
```

## Test

```bash
bash scripts/simulation_diagnostics/test_harmonic_humble.sh preflight
bash scripts/simulation_diagnostics/test_harmonic_humble.sh monitor nav
bash scripts/simulation_diagnostics/test_harmonic_humble.sh monitor mapping
bash scripts/simulation_diagnostics/test_harmonic_humble.sh session nav map:=/absolute/path/to/maps/prime_map.yaml
```

The session action performs preflight, static checks, build, launch and live monitoring. Use `session mapping` to test SLAM Toolbox. Reports are saved under `logs/sim_diagnostics`.

This branch bridges Gazebo Harmonic transport types (`gz.msgs.*`), uses Gazebo Sim's `gz_ros2_control` system and sensors, and does not use Gazebo Classic plugins. Do not source the Fortress bridge overlay in this terminal.

The live monitor tests /clock uniqueness and monotonicity, /scan timestamps, exact-stamp `odom -> laser_link` TF, node/service discovery, topic types and QoS, controller odometry and the Ackermann command subscriber. It also makes a read-only call to \`/controller_manager/list_controllers\` to verify that both the Ackermann and joint-state controllers are active. A green preflight is not a successful runtime test; complete the Nav2 goal test and retain the diagnostic reports.
