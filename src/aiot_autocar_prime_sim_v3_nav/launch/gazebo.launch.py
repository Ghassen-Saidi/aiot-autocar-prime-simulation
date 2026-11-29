import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, FindExecutable
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_share = get_package_share_directory('aiot_autocar_prime_sim_v3_nav')
    gazebo_ros_share = get_package_share_directory('gazebo_ros')

    model_file = os.path.join(pkg_share, 'urdf', 'aiot_autocar_prime.urdf.xacro')
    default_world = os.path.join(pkg_share, 'worlds', 'empty.world')

    world = LaunchConfiguration('world')
    gui = LaunchConfiguration('gui')
    enable_camera = LaunchConfiguration('enable_camera')
    enable_imu = LaunchConfiguration('enable_imu')
    use_sim_time = LaunchConfiguration('use_sim_time')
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

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_ros_share, 'launch', 'gazebo.launch.py')
        ),
        launch_arguments={'world': world, 'gui': gui}.items(),
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': use_sim_time,
        }],
    )

    # ros2_controllers' Ackermann steering controller publishes its odometry
    # transform on a private topic. Forward that TFMessage to the global /tf
    # topic so tf2 and SLAM Toolbox can consume odom -> base_footprint.
    ackermann_tf_relay = Node(
        package='topic_tools',
        executable='relay',
        name='ackermann_tf_relay',
        arguments=[
            '/ackermann_steering_controller/tf_odometry',
            '/tf',
        ],
        output='screen',
    )

    # base_footprint is the URDF root and is spawned on the ground plane.
    spawn_robot = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', 'robot_description',
            '-entity', 'aiot_autocar_prime',
            '-x', spawn_x,
            '-y', spawn_y,
            '-z', spawn_z,
            '-Y', spawn_yaw,
        ],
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
        DeclareLaunchArgument(
            'world', default_value=default_world,
            description='Gazebo Classic world file',
        ),
        DeclareLaunchArgument(
            'gui', default_value='true',
            description='Start the Gazebo graphical client.',
        ),
        DeclareLaunchArgument(
            'enable_camera', default_value='true',
            description='Enable the simulated camera sensor and ROS image stream.',
        ),
        DeclareLaunchArgument(
            'enable_imu', default_value='true',
            description='Enable the simulated IMU sensor and ROS data stream.',
        ),
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('spawn_x', default_value='0.0', description='Robot spawn X in world frame.'),
        DeclareLaunchArgument('spawn_y', default_value='0.0', description='Robot spawn Y in world frame.'),
        DeclareLaunchArgument('spawn_z', default_value='0.0', description='Robot spawn Z in world frame.'),
        DeclareLaunchArgument('spawn_yaw', default_value='0.0', description='Robot initial yaw in radians.'),
        gazebo,
        robot_state_publisher,
        ackermann_tf_relay,
        TimerAction(period=4.0, actions=[spawn_robot]),
        TimerAction(period=7.0, actions=[joint_state_spawner]),
        TimerAction(period=9.0, actions=[ackermann_spawner]),
        TimerAction(period=11.0, actions=[camera_gimbal_spawner]),
    ])
