# AIoT AutoCar Prime Simulation

ROS 2 Humble and Gazebo Classic workspace containing three related packages:

- `aiot_autocar_prime_sim` — core vehicle model and Gazebo simulation.
- `aiot_autocar_prime_sim_v3_map` — simulation and online 2D SLAM mapping.
- `aiot_autocar_prime_sim_v3_nav` — simulation, localization, and Ackermann-aware Nav2 navigation.

## Build and launch

From the repository root:

```bash
source /opt/ros/humble/setup.bash
colcon build --symlink-install
bash autocar_navigation.sh launch
```

The repository launcher uses the saved map under [`maps/`](maps/) without copying it elsewhere. Pass `map:=/absolute/path/to/map.yaml` after `launch` or `log` to use another map. When invoking `ros2 launch` directly, pass the `map` argument explicitly to use the bundled map.

See the [navigation guide](AUTOCAR_NAVIGATION_GUIDE.md) for logging, status, and timing diagnostics.
