import math
import time
from threading import Lock

import rclpy
import serial
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from serial_motor_msgs.msg import EncoderVals, MotorVels


class MotorDriver(Node):

    def __init__(self):
        super().__init__("motor_driver")

        self.declare_parameter("serial_port", "/dev/arduino_nano")
        self.declare_parameter("baud_rate", 57600)
        self.declare_parameter("loop_rate", 30)
        self.declare_parameter("encoder_cpr", 2550)
        self.declare_parameter("wheel_diameter", 0.065)
        self.declare_parameter("wheel_separation", 0.12)
        self.declare_parameter("robot_name", "fastbot")

        self.serial_port = self.get_parameter("serial_port").value
        self.baud_rate = self.get_parameter("baud_rate").value
        self.loop_rate = self.get_parameter("loop_rate").value
        self.encoder_cpr = self.get_parameter("encoder_cpr").value
        self.wheel_radius = self.get_parameter("wheel_diameter").value / 2
        self.wheel_separation = self.get_parameter("wheel_separation").value
        self.robot_name = self.get_parameter("robot_name").value

        self.mutex = Lock()
        self.conn = serial.Serial(self.serial_port, self.baud_rate, timeout=1.0)
        time.sleep(2.0)

        reply = self.send_command("r")
        self.get_logger().info(f"Connected to {self.serial_port}, reset: {reply}")

        self.last_left = 0
        self.last_right = 0
        self.last_time = time.time()
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0

        self.create_subscription(Twist, "cmd_vel", self.cmd_vel_callback, 10)
        self.vels_pub = self.create_publisher(MotorVels, "motor_vels", 10)
        self.encoder_pub = self.create_publisher(EncoderVals, "encoder_vals", 10)
        self.odom_pub = self.create_publisher(Odometry, "odom", 10)
        self.create_timer(0.1, self.timer_callback)

    def send_command(self, command):
        with self.mutex:
            try:
                self.conn.reset_input_buffer()
                self.conn.write((command + "\r").encode())
                reply = self.conn.read_until(b"\r").decode(errors="replace").strip()
            except serial.SerialException as error:
                self.get_logger().warning(f"Serial problem: {error}")
                return ""
        if not reply:
            self.get_logger().warning(f"No answer to command: {command}")
        return reply

    def cmd_vel_callback(self, msg):
        v = msg.linear.x
        w = msg.angular.z

        left_speed = v - w * self.wheel_separation / 2
        right_speed = v + w * self.wheel_separation / 2

        left_rad = left_speed / self.wheel_radius
        right_rad = right_speed / self.wheel_radius

        scale = self.encoder_cpr / (2 * math.pi) / self.loop_rate
        left_counts = round(left_rad * scale)
        right_counts = round(right_rad * scale)

        self.send_command(f"m {left_counts} {right_counts}")

    def timer_callback(self):
        words = self.send_command("e").split()
        try:
            left, right = (int(word) for word in words)
        except ValueError:
            self.get_logger().warning(f"Bad encoder reply: {words}")
            return

        now = time.time()
        dt = now - self.last_time
        rad_per_tick = 2 * math.pi / self.encoder_cpr

        vels = MotorVels()
        vels.mot_1_rad_sec = (left - self.last_left) * rad_per_tick / dt
        vels.mot_2_rad_sec = (right - self.last_right) * rad_per_tick / dt
        self.vels_pub.publish(vels)

        encoders = EncoderVals()
        encoders.mot_1_enc_val = left
        encoders.mot_2_enc_val = right
        self.encoder_pub.publish(encoders)

        meters_per_tick = rad_per_tick * self.wheel_radius
        left_distance = (left - self.last_left) * meters_per_tick
        right_distance = (right - self.last_right) * meters_per_tick
        self.publish_odometry(left_distance, right_distance, dt)

        self.last_left = left
        self.last_right = right
        self.last_time = now

    def publish_odometry(self, left_distance, right_distance, dt):
        distance = (left_distance + right_distance) / 2
        turn = (right_distance - left_distance) / self.wheel_separation

        self.theta += turn
        self.x += distance * math.cos(self.theta)
        self.y += distance * math.sin(self.theta)

        odom = Odometry()
        odom.header.stamp = self.get_clock().now().to_msg()
        odom.header.frame_id = f"{self.robot_name}_odom"
        odom.child_frame_id = f"{self.robot_name}_base_link"
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.orientation.z = math.sin(self.theta / 2)
        odom.pose.pose.orientation.w = math.cos(self.theta / 2)
        odom.twist.twist.linear.x = distance / dt
        odom.twist.twist.angular.z = turn / dt
        self.odom_pub.publish(odom)


def main(args=None):
    rclpy.init(args=args)
    node = MotorDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.conn.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()