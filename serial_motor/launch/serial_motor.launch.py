from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    robot_name = LaunchConfiguration("robot_name")

    return LaunchDescription([
        DeclareLaunchArgument("robot_name", default_value="fastbot"),
        DeclareLaunchArgument("serial_port", default_value="/dev/arduino_nano"),
        DeclareLaunchArgument("baud_rate", default_value="57600"),
        DeclareLaunchArgument("loop_rate", default_value="30"),
        DeclareLaunchArgument("encoder_cpr", default_value="2550"),
        DeclareLaunchArgument("wheel_separation", default_value="0.12"),
        Node(
            package="serial_motor",
            executable="motor_driver",
            name="serial_motor_driver",
            namespace=robot_name,
            parameters=[{
                "robot_name": robot_name,
                "serial_port": LaunchConfiguration("serial_port"),
                "baud_rate": LaunchConfiguration("baud_rate"),
                "loop_rate": LaunchConfiguration("loop_rate"),
                "encoder_cpr": LaunchConfiguration("encoder_cpr"),
                "wheel_separation": LaunchConfiguration("wheel_separation"),
            }],
            output="screen",
        ),
    ])