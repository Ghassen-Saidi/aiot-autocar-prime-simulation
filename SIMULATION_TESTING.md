# AutoCar Prime simulator branch test matrix

| Branch | ROS | Simulator | Purpose |
|---|---|---|---|
| simulation/gazebo-classic-humble | Humble | Gazebo Classic 11 | Legacy baseline |
| simulation/gazebo-fortress-humble | Humble | Gazebo Fortress | Preferred Gazebo Sim pairing for Humble |
| simulation/gazebo-harmonic-humble | Humble | Gazebo Harmonic | Experimental pairing; use Harmonic ROS bridge packages and build gz_ros2_control with GZ_VERSION=harmonic |

Humble + Fortress is the recommended Gazebo pairing for Humble. Humble + Harmonic is possible but non-default and requires a distinct ROS/Gazebo package set plus a Harmonic-built control overlay. Do not mix the Harmonic packages with the default Humble/Fortress packages in one environment. Garden is not a current supported-release target and is not a primary branch.

Upstream:
- https://gazebosim.org/docs/harmonic/ros_installation/
- https://control.ros.org/humble/doc/gz_ros2_control/doc/index.html
- https://github.com/gazebosim/ros_gz

## What is checked

Preflight checks the ROS distro, packages, simulator executable, simulator-specific control plugin, Xacro expansion for all three models, optional check_urdf validation, and colcon package discovery.

The live monitor uses wall time so it continues running if Gazebo /clock freezes. It checks /clock publisher count and monotonicity, /scan activity and timestamps relative to /clock, exact-time odom -> scan-frame TF lookup, required ROS nodes and services, topic names and types, endpoint counts, common incompatible QoS combinations, controller odometry, Ackermann reference connectivity, and use_sim_time on key nodes.

## Usage

```bash
bash scripts/simulation_diagnostics/test_classic_humble.sh preflight
bash scripts/simulation_diagnostics/test_classic_humble.sh monitor
bash scripts/simulation_diagnostics/test_classic_humble.sh session map:=/absolute/path/to/prime_map.yaml
```

On the matching branches use test_fortress_humble.sh or test_harmonic_humble.sh. The session action performs preflight, builds the workspace, starts the full navigation launch and monitors it concurrently. Ctrl+C stops the session. Use AUTOCAR_SKIP_BUILD=1 to skip building or AUTOCAR_DIAG_DIR=/path/to/report to select a report folder.

Each run records launch.log, monitor.log, live_diagnostics.txt and live_diagnostics.jsonl under logs/sim_diagnostics.

For a fair comparison keep the same world, map, spawn pose, Nav2 parameters and initial localization. Do not reset simulation time while Nav2 is running. A passing build or opened GUI is not a successful test: require live clock/scan, exact-stamp TF, correct use_sim_time, controller command path connectivity and a repeatable Nav2 goal.
