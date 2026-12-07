# AIoT AutoCar Prime — ROS 2 Humble / Gazebo Fortress / 2D SLAM

This package is a separate SLAM-enabled copy of `aiot_autocar_prime_sim`. The source package is not modified. It retains the robot model, Gazebo Fortress simulation, LiDAR, IMU, camera and Ackermann controller, and adds an online asynchronous SLAM Toolbox configuration plus dedicated launch files.

The model is an engineering approximation, not an official Hanback CAD model. Several dimensions and sensor mounting coordinates are estimated and should be measured before transferring the setup to the physical vehicle.

## What was added or changed in this package

- New package name: `aiot_autocar_prime_sim_v3_map`.
- Package-qualified references in launch files and the URDF were renamed to the new package.
- `ackermann_steering_controller.base_frame_id` is set to `base_footprint`. The URDF has `base_footprint` as its root and a fixed `base_footprint -> base_link` joint. This avoids giving `base_link` two TF parents when the controller publishes odometry TF.
- Added `config/mapper_params_online_async.yaml`, configured for `/scan`, `laser_link`, `odom`, `base_footprint`, 5 cm map cells, and the LiDAR's 0.15–12 m range.
- Added `launch/slam.launch.py` to start SLAM when Gazebo is already running.
- Added `launch/mapping.launch.py` to start Gazebo and then SLAM in one command.

## Required environment

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Fortress and `ros_gz_sim` and `ros_gz_bridge`
- `gz_ros2_control`
- `slam_toolbox`

This is the Gazebo Fortress variant. It uses Gazebo Sim plugins, the ROS-Gazebo bridge, and gz_ros2_control.

## Install dependencies

```bash
sudo apt update
sudo apt install -y \
  ros-humble-xacro \
  ros-humble-robot-state-publisher \
  ros-humble-joint-state-publisher-gui \
  ros-humble-rviz2 \
  ros-humble-ros-gz \
  ros-humble-gz-ros2-control \
  ros-humble-ros2-control \
  ros-humble-ros2-controllers \
  ros-humble-position-controllers \
  ros-humble-ackermann-steering-controller \
  ros-humble-tf2-tools \
  ros-humble-slam-toolbox
```

For saving a standard `.pgm` + `.yaml` occupancy map with Nav2's map saver, also install:

```bash
sudo apt install -y ros-humble-nav2-map-server
```

## Put the package in the workspace

Extract or copy this directory into the ROS 2 workspace's `src` directory. For example:

```bash
mkdir -p ~/ros2_ws/src
# Copy aiot_autocar_prime_sim_v3_map into ~/ros2_ws/src/
```

The package directory must be:

```text
~/ros2_ws/src/aiot_autocar_prime_sim_v3_map/
```

The original `aiot_autocar_prime_sim` package can remain in `src`; this is a separate package with a distinct ROS package name.

## Build

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install --packages-select aiot_autocar_prime_sim_v3_map
source install/setup.bash
```

Run `source ~/ros2_ws/install/setup.bash` in every new terminal before using this package.

## Start simulation and SLAM together

```bash
ros2 launch aiot_autocar_prime_sim_v3_map mapping.launch.py
```

This starts Gazebo, spawns the robot, starts the controllers, and starts asynchronous SLAM after a 14-second startup delay. The delay allows the robot and its controllers to initialize before SLAM starts consuming scans and TF.

To choose another world:

```bash
ros2 launch aiot_autocar_prime_sim_v3_map mapping.launch.py \
  world:=/absolute/path/to/your_world.world
```

## Start the simulation and SLAM separately

Terminal 1 — Gazebo and robot:

```bash
ros2 launch aiot_autocar_prime_sim_v3_map gazebo.launch.py
```

Terminal 2 — after the robot is spawned and its controllers are active:

```bash
ros2 launch aiot_autocar_prime_sim_v3_map slam.launch.py use_sim_time:=true
```

## Expected data flow and TF tree

```text
Gazebo LiDAR sensor
      |
      v
    /scan  (sensor_msgs/msg/LaserScan, frame_id: laser_link)
      |
      v
  SLAM Toolbox  <----- TF: odom -> base_footprint
      |                               ^
      |                               |
      |                       Ackermann odometry
      v
    /map
      |
      +---- TF: map -> odom

Robot fixed transforms from robot_state_publisher:
base_footprint -> base_link -> laser_link
                              -> imu_link
```

The intended complete TF tree is:

```text
map
└── odom                         (published by SLAM Toolbox)
    └── base_footprint           (published by Ackermann controller)
        └── base_link            (fixed URDF joint)
            ├── laser_link       (fixed URDF joint)
            └── imu_link         (fixed URDF joint)
```

There must be exactly one parent for each TF child frame. In particular, the Ackermann controller should publish `odom -> base_footprint`, not `odom -> base_link`, because `base_link` already has `base_footprint` as its parent in the URDF.

## Verify before debugging SLAM

Open another sourced terminal and run:

```bash
ros2 topic hz /scan
ros2 topic echo /scan --once
ros2 topic echo /clock --once
ros2 topic echo /ackermann_steering_controller/odometry --once
```

The LiDAR should publish around 10 Hz. Check the scan's `header.frame_id`; it should be `laser_link`.

Check the odometry and fixed transforms:

```bash
ros2 run tf2_ros tf2_echo odom base_footprint
ros2 run tf2_ros tf2_echo base_footprint base_link
ros2 run tf2_ros tf2_echo base_link laser_link
```

Then check that SLAM is publishing:

```bash
ros2 topic hz /map
ros2 run tf2_ros tf2_echo map odom
```

If `/scan` is publishing but SLAM reports that it cannot transform the scan into the base frame, inspect the `laser_link` and `base_footprint` transforms first. If `odom -> base_footprint` is missing, check whether the Ackermann controller is active and whether `enable_odom_tf` is true.

## View the map in RViz

Start RViz in another sourced terminal:

```bash
ros2 run rviz2 rviz2
```

Set **Fixed Frame** to `map`, then add:

- **Map** display, topic `/map`.
- **LaserScan** display, topic `/scan`.
- **TF** display.
- **RobotModel** display, description topic `/robot_description` if needed.

The scan should be aligned with the robot and the occupancy map should build as the vehicle moves. You can also use the included RViz profile as a starting point:

```bash
ros2 launch aiot_autocar_prime_sim_v3_map display.launch.py
```

The display-only launch is intended for model preview; for viewing the live SLAM map, set RViz's Fixed Frame to `map` and add `/map` and `/scan` displays.

## Drive the vehicle for mapping

Example forward-and-turn command:

```bash
ros2 topic pub -r 10 \
  /ackermann_steering_controller/reference_unstamped \
  geometry_msgs/msg/Twist \
  "{linear: {x: 0.20}, angular: {z: 0.20}}"
```

Stop:

```bash
ros2 topic pub --once \
  /ackermann_steering_controller/reference_unstamped \
  geometry_msgs/msg/Twist \
  "{linear: {x: 0.0}, angular: {z: 0.0}}"
```

Drive slowly and make overlapping passes. Try not to rotate in place: this is an Ackermann-steered vehicle and does not have differential-drive kinematics.

## Save the occupancy map

Create a directory for exported maps:

```bash
mkdir -p ~/maps
```

After exploring the area, save the occupancy grid:

```bash
ros2 run nav2_map_server map_saver_cli -f ~/maps/prime_map \
  --ros-args -p use_sim_time:=true
```

Expected outputs:

```text
~/maps/prime_map.yaml
~/maps/prime_map.pgm
```

SLAM Toolbox also supports serializing its pose graph for later continuation or localization. That is separate from saving the standard occupancy image/map pair. See the SLAM Toolbox documentation for its serialize-map service and localization mode.

## Parameter tuning

The initial values are starting points, not robot-calibrated values:

| Parameter | Initial value | Meaning |
|---|---:|---|
| `resolution` | `0.05` m | 5 cm per occupancy-grid cell |
| `min_laser_range` | `0.15` m | Matches the simulated LiDAR minimum range |
| `max_laser_range` | `12.0` m | Matches the simulated LiDAR maximum range |
| `minimum_travel_distance` | `0.15` m | Insert a scan node after modest translation |
| `minimum_travel_heading` | `0.15` rad | Insert a scan node after modest rotation |
| `minimum_time_interval` | `0.2` s | Minimum interval between processed scans |
| `map_update_interval` | `1.0` s | Occupancy-map publication interval |

If CPU usage or scan processing backlog becomes excessive, increase `minimum_time_interval` or `minimum_travel_distance` gradually. If the map is sparse, inspect TF and scan matching before lowering thresholds further.

## Important limitations

1. SLAM Toolbox is a **2D** SLAM system. It assumes the LiDAR scan plane remains approximately level. Significant pitch and roll over uneven ground can distort a 2D map; this package does not yet compensate the scan using IMU attitude.
2. The IMU topic is provided by the simulation, but this package does not fuse IMU data with wheel odometry. A later integration can add `robot_localization` and feed its filtered `odom -> base_footprint` transform to SLAM Toolbox. Do not run two publishers for the same TF edge.
3. The Ackermann model, wheel odometry, wheelbase, steering limits and sensor extrinsics are approximations. Validate the transform and odometry behavior in Gazebo before drawing conclusions about SLAM quality.
4. This package has been statically checked for XML, YAML, Python syntax and package references in the build container. It has not been run inside your Ubuntu 22.04 / ROS 2 Humble / Gazebo Fortress environment; runtime verification remains necessary.

## Original model information

The inherited robot model and its dimensions, mass assumptions, sensor locations, camera gimbal and Gazebo plugins are documented in the original `aiot_autocar_prime_sim` README and URDF. The revised LiDAR scan-plane height remains 150 mm above `base_link` (218 mm above `base_footprint` at ground level).
