#!/usr/bin/env python3

import rclpy
from geometry_msgs.msg import Twist, TwistStamped
from rclpy.node import Node


class CmdVelToTwistStamped(Node):
    """Convert Nav2's unstamped velocity command to controller input."""

    def __init__(self):
        super().__init__('cmd_vel_to_twist_stamped')
        self.publisher = self.create_publisher(
            TwistStamped,
            '/ackermann_steering_controller/reference',
            10,
        )
        self.subscription = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.handle_cmd_vel,
            10,
        )

    def handle_cmd_vel(self, message: Twist):
        stamped = TwistStamped()
        stamped.header.stamp = self.get_clock().now().to_msg()
        stamped.header.frame_id = 'base_footprint'
        stamped.twist = message
        self.publisher.publish(stamped)


def main(args=None):
    rclpy.init(args=args)
    node = CmdVelToTwistStamped()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
