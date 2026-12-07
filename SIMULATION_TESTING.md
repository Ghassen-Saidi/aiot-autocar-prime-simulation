# AutoCar Prime — simulator branch testing

| Branch | ROS | Simulator | Purpose |
|---|---|---|---|
| simulation/gazebo-classic-humble | Humble | Gazebo Classic 11 | Existing baseline |
| simulation/gazebo-fortress-humble | Humble | Gazebo Fortress | Recommended Gazebo Sim pairing for Humble |
| simulation/gazebo-harmonic-humble | Humble | Gazebo Harmonic | Experimental Humble pairing, with separately installed Harmonic ROS bridge and a Harmonic-built gz_ros2_control |
| simulation/gazebo-ignition | Humble | Fortress-compatible Gazebo Sim | Alias for computers whose "Ignition Gazebo" installation is Fortress |

Humble + Fortress is the recommended combination. Humble + Harmonic is possible, but it is non-default and requires a separate ROS/Gazebo package set. The Harmonic bridge packages conflict with the default Humble/Fortress ros_gz packages. Gazebo's Humble compatibility table marks Fortress as recommended and Harmonic as possible with caution. See the official compatibility and control installation docs:
- https://gazebosim.org/docs/fortress/ros_installation/
- https://control.ros.org/humble/doc/gz_ros2_control/doc/index.html
- https://gazebosim.org/docs/fortress/sensors/
- https://gazebosim.org/docs/fortress/ros2_integration/

## What the test system checks

**Preflight:** ROS distro and package dependencies; simulator executable; simulator-specific ros2_control plugin wiring; Xacro expansion for all three vehicle models; optional check_urdf validation; SDF parser validation; Python launch and Bash syntax; and profile-specific bridge/plugin names.

**Live monitor:** Uses wall-clock scheduling so it keeps reporting when simulation time freezes. It monitors /clock publisher count, clock regressions and stalls; /scan activity, timestamp regressions and future-dated scans; availability of odom -> scan-frame TF at the exact /scan header timestamp; required nodes and services; expected topic names/types; publisher/subscriber counts and common QoS incompatibilities; controller odometry and command topic connectivity; use_sim_time on key nodes; and an actual read-only \`/controller_manager/list_controllers\` service call that verifies the Ackermann and joint-state controllers are active.

## Fortress install and run

Identify the installed simulator before choosing this branch:

\`\`\`bash
bash scripts/simulation_diagnostics/detect_simulator.sh
\`\`\`

For Fortress, the detector should show Ignition Gazebo major version 6 and the \`ign gazebo\` executable.

```bash
sudo apt update
sudo apt install ros-humble-ros-gz ros-humble-gz-ros2-control
source /opt/ros/humble/setup.bash
bash scripts/simulation_diagnostics/test_fortress_humble.sh preflight
bash scripts/simulation_diagnostics/test_fortress_humble.sh monitor nav
bash scripts/simulation_diagnostics/test_fortress_humble.sh monitor mapping
```

Full navigation or mapping session (preflight, build, launch, live monitoring):

```bash
bash scripts/simulation_diagnostics/test_fortress_humble.sh session nav map:=/absolute/path/to/maps/prime_map.yaml
bash scripts/simulation_diagnostics/test_fortress_humble.sh session mapping
```

## Harmonic install notes

Harmonic on Humble uses the separate packages `gz-harmonic`, `ros-humble-ros-gzharmonic`, and `ros-humble-ros-gzharmonic-bridge`. Build `gz_ros2_control` against Harmonic with `GZ_VERSION=harmonic`; see the official docs above and the branch helper script `build_harmonic_control_overlay.sh`. Do not mix the Harmonic packages and Fortress packages in one environment.

## Interpreting results

Each run writes launch.log, monitor.log, live_diagnostics.txt and machine-readable live_diagnostics.jsonl into `logs/sim_diagnostics/<profile>-<timestamp>`. Preflight is a gate before launch; live monitor is a runtime gate. A green window or successful colcon build does not count as a successful navigation test. Require live /clock and /scan, successful exact-stamp TF, correct use_sim_time, active Ackermann controller, and a repeatable Nav2 goal.

The GitHub Actions workflow checks source syntax and static plugin wiring. GitHub-hosted CI does not have this robot's ROS/Gazebo runtime and therefore cannot prove sensor timing, TF behavior, physics, or Nav2 goal completion. Those checks must run on the actual Ubuntu machine.
