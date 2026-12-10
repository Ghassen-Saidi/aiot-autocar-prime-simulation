"""Start the complete AutoCar Prime navigation simulation with RViz.

Startup order:
  1. Gazebo, robot, sensors, controllers, and odometry TF
  2. Nav2 map server, AMCL, costmaps, planner, and controller
  3. RViz after Nav2 has had time to publish the map and localization TF
"""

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

    simulation_launch = os.path.join(
        pkg_share, 'launch', 'simulation_navigation.launch.py'
    )
    display_launch = os.path.join(pkg_share, 'launch', 'display.launch.py')

    simulation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(simulation_launch),
        launch_arguments={
            'world': world,
            'gui': gui,
            'enable_camera': enable_camera,
            'enable_imu': enable_imu,
            'map': map_file,
            'use_sim_time': use_sim_time,
            'spawn_x': spawn_x,
            'spawn_y': spawn_y,
            'spawn_z': spawn_z,
            'spawn_yaw': spawn_yaw,
        }.items(),
    )

    rviz = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(display_launch),
        launch_arguments={'use_sim_time': use_sim_time}.items(),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(pkg_share, 'worlds', 'prime_mapping_maze.world'),
            description='Gazebo world that must match the saved map.',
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
        DeclareLaunchArgument(
            'map',
            default_value=os.path.expanduser('~/maps/prime_map.yaml'),
            description='Saved occupancy-grid map YAML.',
        ),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use Gazebo simulation time for Nav2 and RViz.',
        ),
        DeclareLaunchArgument('spawn_x', default_value='2.0'),
        DeclareLaunchArgument('spawn_y', default_value='-2.0'),
        DeclareLaunchArgument('spawn_z', default_value='0.0'),
        DeclareLaunchArgument('spawn_yaw', default_value='0.0'),
        simulation,
        # simulation_navigation starts Nav2 after 18 s. Give Gazebo, the drive
        # controller, AMCL, and their dynamic TF streams time to become
        # available before RViz subscribes to the first LaserScan messages.
        TimerAction(period=35.0, actions=[rviz]),
    ])
