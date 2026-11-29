import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_nav')
    # Use the complete navigation RViz layout with the saved map, costmaps,
    # plans, TF, robot model, LiDAR, initial-pose, and goal tools.
    rviz_file = os.path.join(pkg_share, 'rviz', 'nav2_navigation.rviz')
    use_sim_time = LaunchConfiguration('use_sim_time')

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use the Gazebo simulation clock for all display nodes.',
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_file],
            parameters=[{'use_sim_time': use_sim_time}],
            output='screen',
        ),
    ])
