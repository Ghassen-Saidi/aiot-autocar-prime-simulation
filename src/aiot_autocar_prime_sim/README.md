# AIoT AutoCar Prime — ROS 2 Humble / Gazebo Harmonic

This is an engineering-approximation model of the Hanback Electronics AIoT AutoCar Prime. It is not an official Hanback CAD model. The manufacturer's published outer envelope and mass are used as targets; wheel geometry, internal frame dimensions, axle geometry and sensor mounting coordinates remain estimates until physically measured.

## Manufacturer specifications represented

The Hanback Prime datasheet lists a **600 x 340 x 220 mm** envelope, **6 kg** mass, four wheels, rear geared motors, servo steering, a pan/tilt camera mount, a Sony IMX219 camera with 160-degree field of view, a 360-degree 12 m LiDAR operating at 10 Hz, an MPU6050N six-axis IMU, front/rear LEDs and a voltage/current meter.

Manufacturer datasheet: <https://hanback.com/wp-content/uploads/2020/12/AIoT-AutoCar-Prime-Series_e_v2.pdf>

## Model dimensions and reference frames

| Parameter | Value | Confidence |
|---|---:|---|
| Overall length | 600 mm | Manufacturer envelope target |
| Overall width | 340 mm | Manufacturer envelope target |
| Overall height | 220 mm | Manufacturer envelope target |
| Total mass | 6.000 kg | Manufacturer value; link mass allocation is estimated |
| Wheelbase | 360 mm | Estimate |
| Wheel track, centre-to-centre | 290 mm | Estimate |
| Wheel radius | 68 mm | Estimate |
| Wheel width | 45 mm | Estimate |
| Central lower plate | 440 x 200 x 12 mm | Model design dimension |
| Upper deck | 400 x 200 x 10 mm | Model design dimension |
| Bumper width | 340 mm | Model envelope target |

The 200 mm central frame leaves the tyres outside the plates. With a 290 mm wheel track and 45 mm tyre width, the inner tyre faces are 245 mm apart, leaving approximately 22.5 mm clearance from each side of the 200 mm-wide frame to the inner tyre face.

The 600 mm length comes from the front/rear bumper envelope. Tyre outer width is approximately 335 mm; the bumpers define the 340 mm overall target.

### Coordinate frames

- `base_footprint`: ground-projected vehicle centre, intended to sit at `z=0`.
- `base_link`: axle-centre frame, fixed 68 mm above `base_footprint` (wheel radius).
- `laser_link`: LiDAR scan-plane frame. Its joint origin is `(-0.135, 0, 0.150)` relative to `base_link`.

Therefore the LiDAR frame is **150 mm above `base_link` and 218 mm above the ground** when `base_footprint` is spawned at ground level (`base_link` is 68 mm above it). This is the revised simulation mounting height, not a manufacturer-confirmed mounting measurement. Confirm it against the physical vehicle before using real sensor extrinsics.

The LiDAR link origin is on the scan plane; the visible sensor casing extends downward from it, and the riser now runs from the deck top (75 mm above `base_link`) to the 150 mm scan plane. The camera pan/tilt pivot was lowered from 90 mm to 85 mm above `base_link`. With the current estimated camera geometry and full +/-0.52 rad tilt range, the uppermost camera visual is approximately 146 mm above `base_link`, leaving about 4 mm vertical clearance below the scan plane. The `/scan` message uses `laser_link` as its frame.

### Camera and gimbal

The camera has separate pan and tilt revolute joints:

- `camera_pan_joint`: vertical axis, estimated limits +/-1.30 rad.
- `camera_tilt_joint`: lateral axis, estimated limits +/-0.52 rad.
- `camera_link` and `camera_optical_frame` move with the gimbal.

The joint limits are provisional and should be replaced with the actual servo travel limits. The camera's 160-degree horizontal field of view is manufacturer-specified.

## Mass and inertia accounting

| Link group | Mass |
|---|---:|
| Main frame, battery, electronics, motors and fixed details (`base_link`) | 4.840 kg |
| Four wheels (0.220 kg each) | 0.880 kg |
| Two front steering knuckles (0.040 kg each) | 0.080 kg |
| LiDAR | 0.050 kg |
| Pan link | 0.040 kg |
| Tilt link | 0.040 kg |
| Camera | 0.040 kg |
| IMU | 0.030 kg |
| **Total** | **6.000 kg** |

Wheel inertia uses a solid-cylinder equivalent with radius 68 mm, width 45 mm and mass 0.220 kg:

- Around the wheel axle (Y): `Iyy = 0.5 * m * r^2 = 0.000508640 kg m^2`.
- Around X and Z: `Ixx = Izz = m * (3*r^2 + width^2) / 12 = 0.000291445 kg m^2`.

This is a consistent first approximation, not a measured inertia of the real spoked/rubber wheel. The mass and inertia distribution should be replaced with CAD-derived values when available.

## Model features

- Narrow layered frame with bottom plate, four standoffs and upper deck.
- Visible battery and controller PCB between the plates.
- Front/rear bumper, front axle, steering-servo housing, rear motor/gearbox details.
- Spoked wheel visuals; simplified cylindrical tyre collision geometry for stable contact.
- Front/rear lamps, rear voltage/current meter and four sensor/expansion blocks.
- Raised LiDAR with scan-plane frame at 150 mm above `base_link`; the riser collision and visual geometries reach the new scan plane.
- Camera gimbal pivot lowered 5 mm to clear the LiDAR plane through the current full tilt range.
- Two-axis camera pan/tilt controlled through `ros2_control`.
- 360-degree LiDAR `/scan` at 10 Hz, nominal 12 m range and 400 samples per revolution (0.9-degree step).
- Wide-angle camera in `/camera` namespace, 160-degree horizontal FOV.
- IMU `/imu` at 100 Hz.
- Ackermann steering controller with rear-wheel traction.

Per-link URDF materials are retained; there is no Gazebo material override on `base_link`.

## Target environment

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Harmonic (`ros_gz_sim` and `ros_gz_bridge`)
- `gz_ros2_control`

This is the Gazebo Harmonic variant. Use the repository-root SIMULATION_TESTING.md for simulator-specific installation and test instructions.

## Install dependencies

```bash
sudo apt update
sudo apt install -y \
  ros-humble-xacro \
  ros-humble-robot-state-publisher \
  ros-humble-joint-state-publisher-gui \
  ros-humble-rviz2 \
  ros-humble-ros-gzharmonic \
  ros-humble-ros-gzharmonic-bridge \
  ros-humble-ros2-control \
  ros-humble-ros2-controllers \
  ros-humble-position-controllers \
  ros-humble-ackermann-steering-controller
```

## Build

Place this package at `~/ros2_ws/src/aiot_autocar_prime_sim`, then run:

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install --packages-select aiot_autocar_prime_sim
source install/setup.bash
```

## Launch Gazebo

```bash
ros2 launch aiot_autocar_prime_sim gazebo.launch.py
```

The model is spawned with `base_footprint` at `z=0`. The fixed joint places `base_link` 68 mm above ground, so the wheel centres are at axle height and the tyres touch the ground.

## Validate frames and sensors

```bash
ros2 run tf2_ros tf2_echo base_footprint laser_link
ros2 topic echo /scan --once
ros2 topic echo /imu --once
ros2 topic list | grep camera
```

Expected LiDAR transform (approximately):

```text
Translation: x=-0.135, y=0.000, z=0.218   # metres from base_footprint
Rotation:    0, 0, 0
```

Expected `/scan` header frame: `laser_link`.

## Drive the vehicle

```bash
ros2 topic pub -r 10 \
  /ackermann_steering_controller/reference_unstamped \
  geometry_msgs/msg/Twist \
  "{linear: {x: 0.25}, angular: {z: 0.20}}"
```

Stop:

```bash
ros2 topic pub --once \
  /ackermann_steering_controller/reference_unstamped \
  geometry_msgs/msg/Twist \
  "{linear: {x: 0.0}, angular: {z: 0.0}}"
```

## Move the camera pan/tilt

The command order is `[pan, tilt]`, in radians:

```bash
ros2 topic pub --once \
  /camera_gimbal_controller/commands \
  std_msgs/msg/Float64MultiArray \
  "{data: [0.6, 0.2]}"
```

Return to centre:

```bash
ros2 topic pub --once \
  /camera_gimbal_controller/commands \
  std_msgs/msg/Float64MultiArray \
  "{data: [0.0, 0.0]}"
```

Check controllers:

```bash
ros2 control list_controllers
```

## RViz-only model preview

```bash
ros2 launch aiot_autocar_prime_sim display.launch.py
```

## Important limitations before navigation integration

1. Wheelbase, track, wheel size, steering limits and all mounting coordinates are not manufacturer CAD measurements.
2. The LiDAR Z is 150 mm above `base_link` (218 mm above ground). This is an estimated simulation mount height; measure the physical unit before using real-robot extrinsics.
3. The 6 kg total is enforced by the current link mass allocation; the fixed components are lumped into `base_link`, so the centre of mass is only approximate.
4. Wheel inertia is a solid-cylinder equivalent; actual tyre/rim/spoke inertia will differ.
5. Run the package on the target ROS 2 Humble/Gazebo Harmonic machine and inspect contact, controller loading, `/scan`, `/imu` and camera topics before relying on it. Syntax checks do not replace a Gazebo runtime test.


## LiDAR-to-camera clearance correction (v0.3.0)

This revision fixes the camera intersecting the 360-degree LiDAR scan plane. The LiDAR joint is at `z=0.150 m` relative to `base_link`; its riser visual and collision cylinders are both centred at `z=0.1125 m` with `0.075 m` length, so they terminate exactly at the scan plane. The camera pan pivot is lowered by 5 mm to `z=0.085 m`. The current gimbal and camera geometry then remains below the scan plane throughout the configured `-0.52 ... +0.52 rad` tilt range. Do not change only the LiDAR joint: keep the riser and camera mount values together.

Expected transform after launch:

```text
base_footprint -> laser_link
  x = -0.135 m
  y =  0.000 m
  z =  0.218 m
```
