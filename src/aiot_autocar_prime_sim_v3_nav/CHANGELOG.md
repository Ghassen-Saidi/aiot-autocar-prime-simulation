## 0.5.1
- Added terminal arrow-key teleoperation for manual SLAM mapping.
- Space sends a zero-velocity stop command; q exits cleanly.

# Changelog

## 0.5.0

- Added an Ackermann-specific Nav2 configuration using Smac Hybrid-A* in Dubins mode and Regulated Pure Pursuit.
- Added AMCL localization on saved occupancy maps, LiDAR obstacle costmaps, and a robot-specific behavior tree without spin-in-place or reverse recovery.
- Added standalone Nav2 and combined Gazebo + Nav2 launch files, plus a Nav2 RViz profile.
- Added a velocity relay from Nav2 `/cmd_vel` to the Ackermann controller `reference_unstamped` input.


## 0.4.0

- Forked as `aiot_autocar_prime_sim_v3_nav` without modifying the original package.
- Added asynchronous online SLAM Toolbox configuration and standalone/combined launch files.
- Configured SLAM for `/scan`, `laser_link`, `odom`, and `base_footprint`.
- Changed Ackermann controller TF child frame to `base_footprint` to match the URDF tree.
