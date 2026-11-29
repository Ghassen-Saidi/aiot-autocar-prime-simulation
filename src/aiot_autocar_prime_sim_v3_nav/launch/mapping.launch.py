import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_nav')

    world = LaunchConfiguration('world')
    use_sim_time = LaunchConfiguration('use_sim_time')
    spawn_x = LaunchConfiguration('spawn_x')
    spawn_y = LaunchConfiguration('spawn_y')
    spawn_z = LaunchConfiguration('spawn_z')
    spawn_yaw = LaunchConfiguration('spawn_yaw')

    gazebo_launch = os.path.join(pkg_share, 'launch', 'gazebo.launch.py')
    slam_params = os.path.join(pkg_share, 'config', 'mapper_params_online_async.yaml')

    simulation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gazebo_launch),
        launch_arguments={
            'world': world,
            'use_sim_time': use_sim_time,
            'spawn_x': spawn_x,
            'spawn_y': spawn_y,
            'spawn_z': spawn_z,
            'spawn_yaw': spawn_yaw,
        }.items(),
    )

    slam_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[slam_params, {'use_sim_time': use_sim_time}],
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(pkg_share, 'worlds', 'prime_mapping_maze.world'),
            description='Gazebo Classic world file (defaults to the included 10x10 obstacle maze).',
        ),
        DeclareLaunchArgument('spawn_x', default_value='2.0', description='Robot spawn X in the maze world.'),
        DeclareLaunchArgument('spawn_y', default_value='-2.0', description='Robot spawn Y in the maze world.'),
        DeclareLaunchArgument('spawn_z', default_value='0.0', description='Robot spawn Z.'),
        DeclareLaunchArgument('spawn_yaw', default_value='0.0', description='Robot initial yaw in radians.'),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use the Gazebo simulation clock.',
        ),
        simulation,
        # gazebo.launch.py starts the robot and controllers over its first 11 s.
        # Delay SLAM startup so /scan and odom -> base_footprint are available.
        TimerAction(period=14.0, actions=[slam_node]),
    ])
