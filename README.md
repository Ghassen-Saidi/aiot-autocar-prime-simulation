# AIoT AutoCar Prime Simulation — ROS 2 Humble / Gazebo Fortress

This branch migrates the AIoT AutoCar Prime simulation to Gazebo Sim (formerly Ignition Gazebo). It contains three related packages:

- `aiot_autocar_prime_sim` — core vehicle model and simulator bringup.
- `aiot_autocar_prime_sim_v3_map` — online 2D SLAM Toolbox mapping.
- `aiot_autocar_prime_sim_v3_nav` — localization and Ackermann-aware Nav2 navigation.

## Build

Source ROS 2 Humble, install the matching Gazebo Sim integration, and build:

```bash
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

For Fortress, install `ros-humble-ros-gz` and `ros-humble-gz-ros2-control`. For Harmonic, use the separate Harmonic packages and source-built `gz_ros2_control` documented in `SIMULATION_TESTING.md`; do not mix them with the Fortress package set.

## Test before navigating

```bash
bash scripts/simulation_diagnostics/test_fortress_humble.sh preflight
bash scripts/simulation_diagnostics/test_fortress_humble.sh session nav map:=/absolute/path/to/maps/prime_map.yaml
```

Use `session mapping` to run SLAM mapping. Runtime diagnostics are saved under `logs/sim_diagnostics` and inspect `/clock`, `/scan`, timestamp regressions, exact-stamp `odom -> laser_link` TF, controller odometry, node/service discovery, topic types, QoS and command-path connectivity.

This branch is not a runtime pass certificate. Complete the live diagnostics and a repeatable Nav2 goal on the actual Gazebo host before treating the simulator combination as working.
