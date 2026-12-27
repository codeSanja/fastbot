cmake_minimum_required(VERSION 3.8)
project(serial_motor_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/EncoderVals.msg"
  "msg/MotorVels.msg"
  "msg/MotorCommands.msg"
)

ament_package()