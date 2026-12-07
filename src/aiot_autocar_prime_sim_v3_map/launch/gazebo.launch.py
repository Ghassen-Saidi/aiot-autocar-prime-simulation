"""Gazebo Fortress bringup for aiot_autocar_prime_sim_v3_map (ROS 2 Humble)."""
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, FindExecutable
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_map')
    gz_share = get_package_share_directory('ros_gz_sim')
    model_file = os.path.join(pkg_share, 'urdf', 'aiot_autocar_prime.urdf.xacro')
    default_world = os.path.join(pkg_share, 'worlds', 'empty.world')
    world = LaunchConfiguration('world')
    gui = LaunchConfiguration('gui')
    use_sim_time = LaunchConfiguration('use_sim_time')

    robot_description = ParameterValue(
        Command([
            FindExecutable(name='xacro'), ' ', model_file,
        ]),
        value_type=str,
    )

    gz_launch = os.path.join(gz_share, 'launch', 'gz_sim.launch.py')
    gazebo_gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gz_launch),
        launch_arguments={'gz_args': ['-r --force-version 6 -v 3 ', world]}.items(),
        condition=IfCondition(gui),
    )
    gazebo_headless = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gz_launch),
        launch_arguments={'gz_args': ['-r -s --force-version 6 -v 3 ', world]}.items(),
        condition=UnlessCondition(gui),
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description, 'use_sim_time': use_sim_time}],
    )

    # Fortress transports use ignition.msgs.*. Keep /clock one-way from Gazebo
    # into ROS so every consumer receives the same simulation time source.
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='ros_gz_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock',
            '/scan@sensor_msgs/msg/LaserScan[ignition.msgs.LaserScan',
            '/camera/image@sensor_msgs/msg/Image[ignition.msgs.Image',
            '/camera/camera_info@sensor_msgs/msg/CameraInfo[ignition.msgs.CameraInfo',
            '/imu@sensor_msgs/msg/Imu[ignition.msgs.IMU',
        ],
        output='screen',
    )

    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'aiot_autocar_prime',
            '-z', '0.0',
        ],
        output='screen',
    )

    ackermann_tf_relay = Node(
        package='topic_tools',
        executable='relay',
        name='ackermann_tf_relay',
        arguments=['/ackermann_steering_controller/tf_odometry', '/tf'],
        output='screen',
    )
    joint_state_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager'],
        output='screen',
    )
    ackermann_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['ackermann_steering_controller', '--controller-manager', '/controller_manager'],
        output='screen',
    )
    camera_gimbal_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['camera_gimbal_controller', '--controller-manager', '/controller_manager'],
        output='screen',
    )

    return LaunchDescription([
        DeclareLaunchArgument('world', default_value=default_world, description='Gazebo Fortress world.'),
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        gazebo_gui,
        gazebo_headless,
        robot_state_publisher,
        bridge,
        ackermann_tf_relay,
        TimerAction(period=4.0, actions=[spawn_robot]),
        TimerAction(period=7.0, actions=[joint_state_spawner]),
        TimerAction(period=9.0, actions=[ackermann_spawner]),
        TimerAction(period=11.0, actions=[camera_gimbal_spawner]),
    ])
