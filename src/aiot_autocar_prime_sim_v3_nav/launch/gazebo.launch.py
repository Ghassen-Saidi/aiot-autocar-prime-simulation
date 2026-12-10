"""Gazebo Fortress bringup for aiot_autocar_prime_sim_v3_nav (ROS 2 Humble)."""
import os
import re
import subprocess
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, TimerAction
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, FindExecutable
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def reject_existing_sim_clock(_context):
    """Prevent two simulator launches from publishing competing /clock data."""
    try:
        result = subprocess.run(
            ['ros2', 'topic', 'info', '/clock', '--verbose'],
            capture_output=True,
            text=True,
            timeout=5.0,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f'Could not check for an existing /clock publisher: {exc}') from exc

    match = re.search(r'Publisher count:\s*(\d+)', result.stdout)
    if match and int(match.group(1)) > 0:
        raise RuntimeError(
            'A /clock publisher is already active. Stop the previous simulation '
            'with Ctrl+C in its launch terminal before starting another one. '
            'Running two Gazebo sessions together makes ROS time jump and clears TF buffers.'
        )
    if result.returncode != 0 and 'Unknown topic' not in result.stdout + result.stderr:
        raise RuntimeError(
            'Could not verify /clock publisher state before launching Gazebo: '
            f'{(result.stdout + result.stderr).strip()}'
        )
    return []

def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_nav')
    gz_share = get_package_share_directory('ros_gz_sim')
    model_file = os.path.join(pkg_share, 'urdf', 'aiot_autocar_prime.urdf.xacro')
    default_world = os.path.join(pkg_share, 'worlds', 'prime_mapping_maze.world')
    world = LaunchConfiguration('world')
    gui = LaunchConfiguration('gui')
    use_sim_time = LaunchConfiguration('use_sim_time')
    enable_camera = LaunchConfiguration('enable_camera')
    enable_imu = LaunchConfiguration('enable_imu')
    spawn_x = LaunchConfiguration('spawn_x')
    spawn_y = LaunchConfiguration('spawn_y')
    spawn_z = LaunchConfiguration('spawn_z')
    spawn_yaw = LaunchConfiguration('spawn_yaw')

    robot_description = ParameterValue(
        Command([
            FindExecutable(name='xacro'), ' ', model_file,
            ' enable_camera:=', enable_camera,
            ' enable_imu:=', enable_imu,
        ]),
        value_type=str,
    )

    gz_launch = os.path.join(gz_share, 'launch', 'gz_sim.launch.py')
    gazebo_gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gz_launch),
        launch_arguments={'gz_args': ['-r -v 3 ', world]}.items(),
        condition=IfCondition(gui),
    )
    gazebo_headless = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gz_launch),
        launch_arguments={'gz_args': ['-r -s -v 3 ', world]}.items(),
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
            '-x', spawn_x, '-y', spawn_y, '-z', spawn_z, '-Y', spawn_yaw,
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
        OpaqueFunction(function=reject_existing_sim_clock),
        DeclareLaunchArgument('world', default_value=default_world, description='Gazebo Fortress maze world.'),
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('enable_camera', default_value='false'),
        DeclareLaunchArgument('enable_imu', default_value='false'),
        DeclareLaunchArgument('spawn_x', default_value='2.0'),
        DeclareLaunchArgument('spawn_y', default_value='-2.0'),
        DeclareLaunchArgument('spawn_z', default_value='0.0'),
        DeclareLaunchArgument('spawn_yaw', default_value='0.0'),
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
