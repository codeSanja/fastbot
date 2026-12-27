# FastBot

ROS 2 Humble packages that start the FastBot robot: motors, LiDAR, camera and robot model.

## Packages

| Package | Purpose |
|---|---|
| `fastbot_bringup` | Starts everything with one launch file |
| `serial_motor` | Motor driver, talks to the Arduino Nano over USB |
| `serial_motor_msgs` | Messages for the motor driver |
| `lslidar_driver`, `lslidar_msgs` | LSLiDAR N10 driver |
| `fastbot_description` | Robot model and TF |

The camera uses the `v4l2_camera` package, installed with apt.

## Install

```bash
sudo apt update
sudo apt install -y libpcap-dev libpcl-dev python3-serial \
  ros-humble-pcl-conversions ros-humble-diagnostic-updater ros-humble-pluginlib \
  ros-humble-v4l2-camera ros-humble-image-transport-plugins \
  ros-humble-xacro ros-humble-robot-state-publisher ros-humble-joint-state-publisher \
  ros-humble-teleop-twist-keyboard
```

## Download and build

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone https://github.com/codeSanja/fastbot.git
cd ~/ros2_ws
colcon build
source install/setup.bash
```

## Start the robot

```bash
ros2 launch fastbot_bringup bringup.launch.xml
```

## Test

| Part | Command |
|---|---|
| Motors | `ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args --remap cmd_vel:=/fastbot/cmd_vel` |
| LiDAR | `ros2 topic echo /fastbot/scan` |
| Camera | `ros2 topic echo /fastbot_camera/image_raw` |