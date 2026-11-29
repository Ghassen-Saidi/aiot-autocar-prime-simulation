import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.substitutions import Command, FindExecutable
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_map')
    model_file = os.path.join(pkg_share, 'urdf', 'aiot_autocar_prime.urdf.xacro')
    rviz_file = os.path.join(pkg_share, 'rviz', 'aiot_autocar_prime.rviz')

    robot_description = ParameterValue(
        Command([FindExecutable(name='xacro'), ' ', model_file]),
        value_type=str,
    )

    return LaunchDescription([
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description}],
            output='screen',
        ),
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            output='screen',
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_file],
            output='screen',
        ),
    ])
