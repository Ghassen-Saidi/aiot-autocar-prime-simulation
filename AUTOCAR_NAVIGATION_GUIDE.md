# AutoCar Prime navigation guide

Run from the repository root after building with `colcon build --symlink-install` in a ROS 2 Humble environment.

## Launch

```bash
bash autocar_navigation.sh launch
bash autocar_navigation.sh log
```

Both commands start Gazebo, the robot, controllers, Nav2, AMCL, and RViz, and use the bundled `maps/prime_map.yaml` by default. Both accept ROS launch arguments, for example:

```bash
bash autocar_navigation.sh log gui:=false map:=/absolute/path/to/map.yaml
```

`gui:=false` disables the Gazebo client, not RViz. Keep a custom map YAML and its referenced image together. Set `WORKSPACE_DIR` if the built overlay is elsewhere, or `ROS_SETUP` if the Humble setup file is not `/opt/ros/humble/setup.bash`.

The `log` command creates a unique `navigation_*` directory under the workspace's `logs/` directory. Set `AUTOCAR_LOG_DIR` to choose a different base directory. It captures launch output, recorder output, and a rosbag that includes `/clock`, `/scan`, `/tf`, `/tf_static`, raw Ackermann odometry and odometry TF, AMCL pose, and navigation topics. Use Ctrl+C in the launch terminal to stop the session and let the recorder finalize.

## Diagnose scan timing

```bash
bash autocar_navigation.sh status
```

For [issue #1](https://github.com/Ghassen-Saidi/aiot-autocar-prime-simulation/issues/1), start a fresh `log` run, wait for AMCL to become active, send a goal in RViz, and preserve `launch.log` and the bag. Do not reset Gazebo time or start SLAM Toolbox while running AMCL. Compare `/scan.header.stamp` against the available `odom -> base_footprint` TF samples around a drop. Compare the controller's private `tf_odometry` samples with the same edge on `/tf`, and check that `/clock` does not jump backward. A latest-transform lookup alone does not establish that a scan can be transformed at its timestamp.

The expected TF ownership is AMCL for `map -> odom`, the Ackermann controller via its relay for `odom -> base_footprint`, and `robot_state_publisher` for the fixed LiDAR transform. A publisher count on `/tf` is not an edge ownership check: several nodes legitimately publish different edges there. Use `ros2 topic info -v /clock` to inspect its publishers and verify only one simulator or clock source is running.

Prefer Ctrl+C in the original launch terminal. The legacy `bash autocar_navigation.sh stop` command matches processes by name and may stop unrelated ROS/Gazebo sessions on the same host.
