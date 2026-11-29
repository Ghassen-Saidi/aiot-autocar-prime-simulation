# AutoCar Prime navigation guide

Open a terminal and run:

```bash
cd /home/friday/ros2_ws
chmod +x autocar_navigation.sh
```

## Launch without recording

```bash
./autocar_navigation.sh launch
```

This starts Gazebo, the robot, controllers, Nav2, AMCL, the saved map, and RViz. RViz is started after Nav2 so that simulation time and localization TF are available.

The default map is:

```text
/home/friday/maps/prime_map.yaml
```

The repository includes the matching map files in [`maps/`](maps/). If `/home/friday/maps/` does not already contain them, copy both `maps/prime_map.yaml` and `maps/prime_map.pgm` there before launching navigation.

## Launch with logging

```bash
./autocar_navigation.sh log
```

Logs are saved under:

```text
/home/friday/ros2_ws/logs/navigation_YYYYMMDD_HHMMSS/
```

The recording includes `/cmd_vel_nav`, `/cmd_vel`, stamped Ackermann commands, joint states, odometry, LiDAR, TF, map, AMCL pose, plans, costmaps, and Nav2 action feedback.

Press `Ctrl+C` once to stop the launch and finalize the rosbag.

## Stop everything

```bash
./autocar_navigation.sh stop
```

This stops Gazebo, RViz, Nav2, AMCL, controllers, relays, teleoperation, and rosbag recorders. Existing logs and bags are preserved.

## Check status

```bash
./autocar_navigation.sh status
```

To verify the command chain manually:

```bash
ros2 topic echo /cmd_vel
ros2 topic echo /ackermann_steering_controller/reference
ros2 topic echo /joint_states
ros2 topic echo /ackermann_steering_controller/odometry
```

The controller uses a safety timeout, so commands must be continuously published. Do not press Gazebo's `Reset Time` button while Nav2 or RViz is running.
