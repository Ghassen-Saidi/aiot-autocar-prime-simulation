import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_map')

    world = LaunchConfiguration('world')
    use_sim_time = LaunchConfiguration('use_sim_time')

    gazebo_launch = os.path.join(pkg_share, 'launch', 'gazebo.launch.py')
    slam_params = os.path.join(pkg_share, 'config', 'mapper_params_online_async.yaml')

    simulation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gazebo_launch),
        launch_arguments={
            'world': world,
            'use_sim_time': use_sim_time,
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
            default_value=os.path.join(pkg_share, 'worlds', 'empty.world'),
            description='Gazebo Classic world file.',
        ),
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
