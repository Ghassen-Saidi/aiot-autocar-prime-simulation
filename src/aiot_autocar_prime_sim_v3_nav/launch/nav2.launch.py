"""Launch Nav2 localization + navigation on an already running simulation.

Do not run this together with slam.launch.py or mapping.launch.py: AMCL and
SLAM Toolbox would both try to publish the map -> odom transform.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_nav')
    nav2_bringup_share = get_package_share_directory('nav2_bringup')

    map_file = LaunchConfiguration('map')
    use_sim_time = LaunchConfiguration('use_sim_time')
    auto_global_localization = LaunchConfiguration('auto_global_localization')

    nav2_params = os.path.join(pkg_share, 'config', 'nav2_params.yaml')
    bringup_launch = os.path.join(nav2_bringup_share, 'launch', 'bringup_launch.py')

    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(bringup_launch),
        launch_arguments={
            'map': map_file,
            'use_sim_time': use_sim_time,
            'params_file': nav2_params,
            'use_composition': 'False',
            'autostart': 'True',
        }.items(),
    )

    # Nav2's velocity smoother publishes Twist on /cmd_vel. Convert it to a
    # simulation-time TwistStamped for the modern Ackermann controller topic.
    cmd_vel_relay = Node(
        package='aiot_autocar_prime_sim_v3_nav',
        executable='cmd_vel_to_twist_stamped.py',
        name='nav2_cmd_vel_to_ackermann_relay',
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen',
    )

    # AMCL's lifecycle activation only creates the filter; it does not perform
    # global localization. Run the service-based initializer after Nav2's
    # lifecycle manager has activated AMCL and the map/sensor are available.
    auto_localization = Node(
        package='aiot_autocar_prime_sim_v3_nav',
        executable='auto_amcl_global_localization.sh',
        name='auto_amcl_global_localization',
        output='screen',
        condition=IfCondition(auto_global_localization),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'map',
            default_value=os.path.expanduser('~/maps/prime_map.yaml'),
            description='Full path to the map YAML saved with nav2_map_server map_saver_cli.',
        ),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use the Gazebo simulation clock.',
        ),
        DeclareLaunchArgument(
            'auto_global_localization',
            default_value='false',
            description='Use random global AMCL localization instead of the known simulator start pose.',
        ),
        cmd_vel_relay,
        nav2_bringup,
        auto_localization,
    ])
