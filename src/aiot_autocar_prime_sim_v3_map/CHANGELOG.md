# Changelog

## 0.4.0

- Forked as `aiot_autocar_prime_sim_v3_map` without modifying the original package.
- Added asynchronous online SLAM Toolbox configuration and standalone/combined launch files.
- Configured SLAM for `/scan`, `laser_link`, `odom`, and `base_footprint`.
- Changed Ackermann controller TF child frame to `base_footprint` to match the URDF tree.
