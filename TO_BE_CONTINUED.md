# Nav2 planner failure checkpoint

## Current state

The reported `GridBased: failed to create plan, no valid path found` has been reproduced. From the initial pose, Smac can compute a path, but the vehicle does not pass the central wall opening reliably. After it reaches a footprint-lethal position, replanning to `(-3.33, 0.44)` fails. No run has completed the goal successfully.

The latest simulation was stopped after testing. There are no Gazebo, Nav2, or bridge processes left running.

## Changes saved in this checkpoint

- `prime_mapping_maze.world`: added `real_time_update_rate=1000` alongside the 1 ms physics step and real-time factor 1.0. A short timing probe measured about 3.01 seconds of simulation time over 3 seconds of wall time, with the scan about 0.02 seconds behind the clock. This reduced the earlier rapid simulation-clock advance, but later TF staleness still appeared during navigation.
- `nav2_params.yaml`: increased global and local costmap inflation from 0.25 m to 0.55 m. The car footprint has a roughly 0.33 m circumscribed radius, and previous runs put the robot at the central wall edge where the planner then reported the start cell as lethal. The larger radius has not yet been verified through a completed navigation run.
- `nav2_params.yaml`: changed Smac from Dubins to Reeds–Shepp, enabled reversing in Regulated Pure Pursuit, and allowed negative linear velocity in the velocity smoother (`-0.20 m/s`) so the planner and controller can both use reverse motion. Reeds–Shepp loaded successfully, but the goal still did not complete in the test run.
- `nav2_params.yaml`: set the controller transform tolerance to 120 seconds as an experiment. Stale `map -> odom` errors continued, including data time `110.820 s` vs transform time `81.500 s`; this setting is not a verified fix and should be reviewed or reverted before relying on it.

## Evidence from the tests

- A direct `compute_path_to_pose` from the initial location succeeded with the earlier Dubins configuration.
- Navigation then drove toward the central partition. Runs reported `RegulatedPurePursuitController detected collision ahead`, followed by planner failures. One run reported `Starting point in lethal space!` when the robot was near `(-1.95, -0.11)`; another current pose near `(-3.85, -1.83)` had no valid path back to the goal.
- With Reeds–Shepp enabled, the controller moved toward the central opening, but the `tf_help` errors for `map -> odom` returned. The latest test was interrupted before a final action result.
- One launch attempt left `map_server` inactive and AMCL unconfigured; a clean restart brought both nodes active. This startup stall was not diagnosed.

## Work still needed

1. Capture the global and local costmaps plus the planned path at the central opening, and compare the robot footprint against the map and Gazebo wall geometry.
2. Determine why the controller reports an old `map -> odom` transform while a separate TF probe sees current transforms. Do not treat the 120-second tolerance as the fix.
3. Verify whether the 0.55 m inflation and Reeds–Shepp/reverse configuration can navigate through the opening without entering a lethal footprint cell.
4. Revert any experimental setting that does not improve a repeatable end-to-end run, then rerun the exact goal until it succeeds.

## Resume command

```bash
git switch codex/to-be-continued
```

