# AIoT AutoCar Prime — ROS 2 Humble / Gazebo Fortress / SLAM + Nav2

This package is a separate SLAM-enabled copy of `aiot_autocar_prime_sim`. The source package is not modified. It retains the robot model, Gazebo Fortress simulation, LiDAR, IMU, camera and Ackermann controller, and includes online asynchronous SLAM Toolbox plus an Ackermann-aware Nav2 navigation setup. The default mapping world is a self-contained static 10 m × 10 m obstacle maze adapted and recentered from the `room_with_walls_1 / room_with_walls_10x10` environment listed in [yojuna/robot_worlds](https://github.com/yojuna/robot_worlds).

The model is an engineering approximation, not an official Hanback CAD model. Several dimensions and sensor mounting coordinates are estimated and should be measured before transferring the setup to the physical vehicle.

## What was added or changed in this package

- New package name: `aiot_autocar_prime_sim_v3_nav`.
- Package-qualified references in launch files and the URDF were renamed to the new package.
- `ackermann_steering_controller.base_frame_id` is set to `base_footprint`. The URDF has `base_footprint` as its root and a fixed `base_footprint -> base_link` joint. This avoids giving `base_link` two TF parents when the controller publishes odometry TF.
- Added `config/mapper_params_online_async.yaml`, configured for `/scan`, `laser_link`, `odom`, `base_footprint`, 5 cm map cells, and the LiDAR's 0.15–12 m range.
- Added `launch/slam.launch.py` to start SLAM when Gazebo is already running.
- Added `launch/mapping.launch.py` to start Gazebo and then SLAM in one command. It defaults to the included static obstacle maze and spawns the robot at a safe starting pose (`x=2.0`, `y=-2.0`).
- Added `config/nav2_params.yaml`, an Ackermann-compatible Nav2 setup using Smac Hybrid-A* (Dubins), Regulated Pure Pursuit, AMCL, static/global and rolling/local costmaps, and a conservative initial speed limit.
- Added `behavior_trees/navigate_to_pose_ackermann.xml`; it replans continuously and uses only costmap-clearing/wait recovery (no spin-in-place or reverse recovery).
- Added `launch/nav2.launch.py` for Nav2 on an already-running Gazebo simulation and `launch/simulation_navigation_rviz.launch.py` to start Gazebo, Nav2, and RViz together. Nav2's smoothed velocity output is relayed to the Ackermann controller command topic.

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
  ros-humble-slam-toolbox \
  ros-humble-navigation2 \
  ros-humble-nav2-bringup \
  ros-humble-topic-tools
```

For saving a standard `.pgm` + `.yaml` occupancy map with Nav2's map saver, also install:

```bash
sudo apt install -y ros-humble-nav2-map-server
```

## Put the package in the workspace

Extract or copy this directory into the ROS 2 workspace's `src` directory. For example:

```bash
mkdir -p ~/ros2_ws/src
# Copy aiot_autocar_prime_sim_v3_nav into ~/ros2_ws/src/
```

The package directory must be:

```text
~/ros2_ws/src/aiot_autocar_prime_sim_v3_nav/
```

The original `aiot_autocar_prime_sim` package can remain in `src`; this is a separate package with a distinct ROS package name.

## Build

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install --packages-select aiot_autocar_prime_sim_v3_nav
source install/setup.bash
```

Run `source ~/ros2_ws/install/setup.bash` in every new terminal before using this package.

## Default obstacle world for mapping

The package includes `worlds/prime_mapping_maze.world`, a static indoor test layout derived from the 10×10 room-with-walls concept in `yojuna/robot_worlds`. It has a 10 m × 10 m perimeter and six internal wall segments. The world uses only primitive SDF box geometry, so it does not need the upstream repository's external model assets or `GAZEBO_MODEL_PATH` setup. The robot starts in the open southeast section at `(x=2.0, y=-2.0, yaw=0.0)`. The starting location is clear of the internal partitions and leaves room for the car-like robot to drive forward and explore.

## Start simulation and SLAM together

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav mapping.launch.py
```

This starts Gazebo in the included obstacle maze, spawns the robot at `(2.0, -2.0)`, starts the controllers, and starts asynchronous SLAM after a 14-second startup delay. The delay allows the robot and its controllers to initialize before SLAM starts consuming scans and TF.

To change the robot's initial position or heading in this maze:

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav mapping.launch.py \
  spawn_x:=2.0 spawn_y:=-2.0 spawn_yaw:=0.0
```

To choose another world:

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav mapping.launch.py \
  world:=/absolute/path/to/your_world.world \
  spawn_x:=0.0 spawn_y:=0.0 spawn_yaw:=0.0
```

## Start the simulation and SLAM separately

Terminal 1 — Gazebo and robot:

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav gazebo.launch.py \
  world:=$(ros2 pkg prefix aiot_autocar_prime_sim_v3_nav)/share/aiot_autocar_prime_sim_v3_nav/worlds/prime_mapping_maze.world \
  spawn_x:=2.0 spawn_y:=-2.0 spawn_yaw:=0.0
```

Terminal 2 — after the robot is spawned and its controllers are active:

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav slam.launch.py use_sim_time:=true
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
ros2 launch aiot_autocar_prime_sim_v3_nav display.launch.py
```

The display-only launch is intended for model preview; for viewing the live SLAM map, set RViz's Fixed Frame to `map` and add `/map` and `/scan` displays.

## Drive the vehicle for mapping

Example forward-and-turn command:

```bash
ros2 topic pub -r 10 \
  /ackermann_steering_controller/reference \
  geometry_msgs/msg/TwistStamped \
  "{linear: {x: 0.20}, angular: {z: 0.20}}"
```

Stop:

```bash
ros2 topic pub --once \
  /ackermann_steering_controller/reference \
  geometry_msgs/msg/TwistStamped \
  "{header: {frame_id: base_footprint}, twist: {linear: {x: 0.0}, angular: {z: 0.0}}}"
```

Drive slowly and make overlapping passes. Try not to rotate in place: this is an Ackermann-steered vehicle and does not have differential-drive kinematics.

## Arrow-key teleoperation during mapping

Start the mapping simulation first:

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav mapping.launch.py
```

Open a **second terminal**, source the workspace, and run the arrow-key driver:

```bash
source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run aiot_autocar_prime_sim_v3_nav arrow_key_teleop
```

Keep the teleoperation terminal focused. Controls:

| Key | Command |
|---|---|
| Up arrow | Forward at 0.15 m/s |
| Down arrow | Reverse at 0.10 m/s |
| Left arrow | Forward left curve |
| Right arrow | Forward right curve |
| Space | Stop immediately |
| `q` | Stop and quit |

The node publishes stamped `geometry_msgs/msg/TwistStamped` messages to
`/ackermann_steering_controller/reference` at 20 Hz. Left and right
are curved driving commands, not in-place rotations. Commands remain active
until another key is pressed; press **Space** whenever you want to stop. The
controller's 0.5-second command timeout also stops the vehicle if the teleop
node exits unexpectedly.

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


### Obstacle-world source

The obstacle layout is a compact, self-contained adaptation of the 10×10 room-with-walls layout documented in `yojuna/robot_worlds` (`worlds/room_with_walls_1/room_with_walls_10x10`). The upstream collection also documents more asset-heavy environments (small house, office, bookstore, hospital and factory); those rely on external model assets and resource paths, so the primitive wall maze is the more reliable first world for checking LiDAR, TF and SLAM.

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

## Nav2 autonomous navigation (saved-map workflow)

Nav2 is configured for this robot's Ackermann steering, not for a differential-drive base. The URDF/controller parameters specify a 0.360 m wheelbase and a maximum front steering angle of +/-0.55 rad, giving an ideal minimum turning radius of approximately 0.587 m. The initial planner radius is rounded up to 0.60 m for margin.

### 1. Install Nav2 dependencies

```bash
sudo apt update
sudo apt install -y \
  ros-humble-navigation2 \
  ros-humble-nav2-bringup \
  ros-humble-topic-tools
```

Rebuild after copying this package into `~/ros2_ws/src`:

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install --packages-select aiot_autocar_prime_sim_v3_nav
source install/setup.bash
```

### 2. Create a map first

Use the existing SLAM workflow to map the world. Do not launch Nav2 at the same time as SLAM Toolbox in mapping mode.

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav mapping.launch.py
```

Drive the vehicle with the Ackermann command topic as described above, then save the map:

```bash
mkdir -p ~/maps
ros2 run nav2_map_server map_saver_cli -f ~/maps/prime_map \
  --ros-args -p use_sim_time:=true
```

This produces `~/maps/prime_map.yaml` and `~/maps/prime_map.pgm`.

### 3. Start Gazebo, Nav2, and RViz with the saved map

Stop the SLAM/mapping launch first. Then run the same world and initial spawn position used to create the map:

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav simulation_navigation_rviz.launch.py \
  map:=$HOME/maps/prime_map.yaml
```

RViz starts 35 seconds after simulation startup, giving the drive controller,
AMCL, and their TF streams time to initialize before RViz subscribes. A first
scan can still be discarded if it arrives before RViz receives its matching TF;
the scan-stamp TF check passed on subsequent scans in the fresh launch.

Run only one simulator launch at a time. Stop an existing simulation with
Ctrl+C in its launch terminal before starting another; the Gazebo launch now
refuses to start when a `/clock` publisher is already active, since competing
simulation clocks make TF buffers jump backward and clear their history.

If Gazebo and the robot are already running, launch only Nav2 in another sourced terminal:

```bash
ros2 launch aiot_autocar_prime_sim_v3_nav nav2.launch.py \
  map:=$HOME/maps/prime_map.yaml
```

The launch starts the Nav2 map server and AMCL for localization, then the planner, controller, costmaps, behavior tree navigator and velocity smoother. It also relays the smoothed `/cmd_vel` Twist to:

```text
/ackermann_steering_controller/reference
```

The relay is required because the robot's existing Ackermann controller does not subscribe to Nav2's default command topic directly.

### 4. Send a navigation goal

When RViz opens with the included navigation configuration, use:

1. Set the **Fixed Frame** to `map` if it is not already set.
2. The simulator uses the saved map's known start pose automatically; wait for the robot pose and LiDAR scan to align with the map.
3. Use **Nav2 Goal** to click a reachable destination and set its approximate final heading.
4. For an unknown start, launch with `auto_global_localization:=true`, then allow the robot to move and verify `/amcl_pose` before navigating.

The robot should move forward while steering through an arc. It must not spin in place. Start with short goals in a clear, mapped area.

### 5. Verify the interfaces if Nav2 does not move

Run these commands in a terminal that has sourced the workspace:

```bash
ros2 topic hz /scan
ros2 topic echo /ackermann_steering_controller/odometry --once
ros2 control list_controllers
ros2 run tf2_ros tf2_echo odom base_footprint
ros2 run tf2_ros tf2_echo map odom
ros2 topic info /cmd_vel
ros2 topic info /ackermann_steering_controller/reference
```

Expected conditions:

- `/scan` publishes `sensor_msgs/msg/LaserScan` with `header.frame_id: laser_link`.
- `ackermann_steering_controller` is `active` and publishes odometry.
- `odom -> base_footprint` exists from the Ackermann controller (via the TF relay already in `gazebo.launch.py`).
- `map -> odom` exists from AMCL. Do not run SLAM Toolbox simultaneously, because it would also publish `map -> odom`.
- Nav2's `/cmd_vel` output is connected by the relay to the Ackermann controller input.

### Ackermann-specific tuning notes

- The global planner is `SmacPlannerHybrid` with the forward-only `DUBIN` motion model. It plans paths with a minimum turning radius of 0.60 m rather than sharp grid corners.
- The local controller is `RegulatedPurePursuitController`; `use_rotate_to_heading: false` and `allow_reversing: false` are intentional. The behavior tree does not invoke Spin or BackUp recoveries.
- The initial desired speed is 0.25 m/s and the smoother caps it at 0.30 m/s. Increase these only after testing steering response and braking in simulation.
- The initial footprint encloses the wheel radius and wheel track with a small margin. Measure the actual chassis/tire envelope and tune both costmap footprints before using a physical robot.
- AMCL uses Nav2's differential motion model as an approximation for the available wheel-odometry motion update. It is not a mathematically exact Ackermann motion model. The current package also does not fuse the simulated IMU with wheel odometry; that can be added later with `robot_localization`, taking care to keep only one publisher for `odom -> base_footprint`.

## Important limitations

1. SLAM Toolbox is a **2D** SLAM system. It assumes the LiDAR scan plane remains approximately level. Significant pitch and roll over uneven ground can distort a 2D map; this package does not yet compensate the scan using IMU attitude.
2. The IMU topic is provided by the simulation, but this package does not fuse IMU data with wheel odometry. A later integration can add `robot_localization` and feed its filtered `odom -> base_footprint` transform to SLAM Toolbox. Do not run two publishers for the same TF edge.
3. The Ackermann model, wheel odometry, wheelbase, steering limits and sensor extrinsics are approximations. Validate the transform and odometry behavior in Gazebo before drawing conclusions about SLAM quality.
4. The Nav2 additions have been checked for YAML/XML syntax and Python launch-file compilation. They have not been built or run inside your Ubuntu 22.04 / ROS 2 Humble / Gazebo Fortress environment; a ROS 2 build and simulation test are still required.

## Original model information

The inherited robot model and its dimensions, mass assumptions, sensor locations, camera gimbal and Gazebo plugins are documented in the original `aiot_autocar_prime_sim` README and URDF. The revised LiDAR scan-plane height remains 150 mm above `base_link` (218 mm above `base_footprint` at ground level).
