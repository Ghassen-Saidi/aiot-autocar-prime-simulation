# AIoT AutoCar Prime Simulation

ROS 2 Humble and Gazebo Classic workspace containing three related packages:

- `aiot_autocar_prime_sim` — core vehicle model and Gazebo simulation.
- `aiot_autocar_prime_sim_v3_map` — simulation and online 2D SLAM mapping.
- `aiot_autocar_prime_sim_v3_nav` — simulation, localization, and Ackermann-aware Nav2 navigation.

## Build

From the repository root, source ROS 2 Humble and build the workspace:

```bash
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
```

The saved navigation map is included under [`maps/`](maps/) as `prime_map.yaml` and `prime_map.pgm`. The navigation launch scripts expect a copy at `/home/friday/maps/prime_map.yaml` by default; copy the bundled files there or use the package launch arguments to select a different map where supported.

For the navigation launch, logging, stop, and status commands, see [AUTOCAR_NAVIGATION_GUIDE.md](AUTOCAR_NAVIGATION_GUIDE.md).
