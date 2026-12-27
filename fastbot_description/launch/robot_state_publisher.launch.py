import os

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def launch_setup(context, *args, **kwargs):
    robot_name = LaunchConfiguration("robot_name").perform(context)
    robot_file = LaunchConfiguration("robot_file").perform(context)

    description_topic = "/" + robot_name + "_robot_description"
    joint_states_topic = "/" + robot_name + "/joint_states"

    robot_path = os.path.join(
        get_package_share_directory("fastbot_description"),
        "models", "urdf", robot_file,
    )
    robot_xml = xacro.process_file(
        robot_path, mappings={"robot_name": robot_name}
    ).toxml()

    remappings = [
        ("/robot_description", description_topic),
        ("/joint_states", joint_states_topic),
    ]

    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name=robot_name + "_robot_state_publisher",
        parameters=[{"use_sim_time": False, "robot_description": robot_xml}],
        remappings=remappings,
        output="screen",
    )

    joint_state_publisher_node = Node(
        package="joint_state_publisher",
        executable="joint_state_publisher",
        name=robot_name + "_joint_state_publisher",
        remappings=remappings,
        output="screen",
    )

    return [robot_state_publisher_node, joint_state_publisher_node]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("robot_name", default_value="fastbot"),
        DeclareLaunchArgument("robot_file", default_value="fastbot_multi.xacro"),
        OpaqueFunction(function=launch_setup),
    ])