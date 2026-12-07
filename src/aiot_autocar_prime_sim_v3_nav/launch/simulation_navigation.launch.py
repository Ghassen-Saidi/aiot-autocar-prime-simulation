"""Start Gazebo Fortress, the AIoT AutoCar Prime, and Nav2 navigation."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_nav')

    world = LaunchConfiguration('world')
    gui = LaunchConfiguration('gui')
    enable_camera = LaunchConfiguration('enable_camera')
    enable_imu = LaunchConfiguration('enable_imu')
    map_file = LaunchConfiguration('map')
    use_sim_time = LaunchConfiguration('use_sim_time')
    spawn_x = LaunchConfiguration('spawn_x')
    spawn_y = LaunchConfiguration('spawn_y')
    spawn_z = LaunchConfiguration('spawn_z')
    spawn_yaw = LaunchConfiguration('spawn_yaw')

    gazebo_launch = os.path.join(pkg_share, 'launch', 'gazebo.launch.py')
    nav2_launch = os.path.join(pkg_share, 'launch', 'nav2.launch.py')

    simulation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gazebo_launch),
        launch_arguments={
            'world': world,
            'gui': gui,
            'enable_camera': enable_camera,
            'enable_imu': enable_imu,
            'use_sim_time': use_sim_time,
            'spawn_x': spawn_x,
            'spawn_y': spawn_y,
            'spawn_z': spawn_z,
            'spawn_yaw': spawn_yaw,
        }.items(),
    )

    navigation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(nav2_launch),
        launch_arguments={
            'map': map_file,
            'use_sim_time': use_sim_time,
        }.items(),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(pkg_share, 'worlds', 'prime_mapping_maze.world'),
            description='Gazebo Fortress world file (must match the world used to create the map).',
        ),
        DeclareLaunchArgument(
            'gui', default_value='true',
            description='Start the Gazebo graphical client.',
        ),
        DeclareLaunchArgument(
            'enable_camera', default_value='false',
            description='Enable the camera sensor (not used by Nav2; adds simulation load).',
        ),
        DeclareLaunchArgument(
            'enable_imu', default_value='false',
            description='Enable the IMU sensor (not fused by this Nav2 configuration).',
        ),
        DeclareLaunchArgument('spawn_x', default_value='2.0', description='Robot spawn X in the maze world.'),
        DeclareLaunchArgument('spawn_y', default_value='-2.0', description='Robot spawn Y in the maze world.'),
        DeclareLaunchArgument('spawn_z', default_value='0.0', description='Robot spawn Z.'),
        DeclareLaunchArgument('spawn_yaw', default_value='0.0', description='Robot initial yaw in radians.'),
        DeclareLaunchArgument(
            'map',
            default_value=os.path.expanduser('~/maps/prime_map.yaml'),
            description='Saved occupancy map YAML for AMCL and Nav2.',
        ),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use the Gazebo simulation clock.',
        ),
        simulation,
        # gazebo.launch.py spawns the robot at 4 s, then starts the drive
        # controller at 9 s. Wait for odom TF and /scan before Nav2/AMCL.
        TimerAction(period=18.0, actions=[navigation]),
    ])
