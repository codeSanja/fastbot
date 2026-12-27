import time
from threading import Lock

import rclpy
import serial
from rclpy.node import Node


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

    def send_command(self, command):
        with self.mutex:
            self.conn.write((command + "\r").encode())
            reply = self.conn.read_until(b"\r").decode().strip()
        if not reply:
            self.get_logger().warning(f"No answer to command: {command}")
        return reply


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