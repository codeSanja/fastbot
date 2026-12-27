import math
import time
from threading import Lock

import rclpy
import serial
from geometry_msgs.msg import Twist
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

        self.serial_port = self.get_parameter("serial_port").value
        self.baud_rate = self.get_parameter("baud_rate").value
        self.loop_rate = self.get_parameter("loop_rate").value
        self.encoder_cpr = self.get_parameter("encoder_cpr").value
        self.wheel_radius = self.get_parameter("wheel_diameter").value / 2
        self.wheel_separation = self.get_parameter("wheel_separation").value

        self.mutex = Lock()
        self.conn = serial.Serial(self.serial_port, self.baud_rate, timeout=1.0)
        time.sleep(2.0)

        reply = self.send_command("r")
        self.get_logger().info(f"Connected to {self.serial_port}, reset: {reply}")

        self.last_left = 0
        self.last_right = 0
        self.last_time = time.time()

        self.create_subscription(Twist, "cmd_vel", self.cmd_vel_callback, 10)
        self.vels_pub = self.create_publisher(MotorVels, "motor_vels", 10)
        self.encoder_pub = self.create_publisher(EncoderVals, "encoder_vals", 10)
        self.create_timer(0.1, self.timer_callback)

    def send_command(self, command):
        with self.mutex:
            self.conn.write((command + "\r").encode())
            reply = self.conn.read_until(b"\r").decode().strip()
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
        if len(words) != 2:
            return
        left, right = int(words[0]), int(words[1])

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

        self.last_left = left
        self.last_right = right
        self.last_time = now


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