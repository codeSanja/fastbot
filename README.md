## Video

[Watch the FastBot working with ROS 2](https://drive.google.com/file/d/1B-1QhOY8BzTKVd7X3OoXPhBRKlpJJDI4/view?usp=sharing)

# FastBot

ROS 2 Humble packages that start the FastBot robot: motors, LiDAR, camera and robot model.

## Hardware

| Part | Connection |
|---|---|
| Raspberry Pi 4 | Ubuntu Server 22.04, ROS 2 Humble |
| Arduino Nano with `ROSArduinoBridge` | USB, `/dev/arduino_nano`, 57600 baud |
| L298N and two motors with encoders | Arduino Nano |
| LSLiDAR N10 | USB, `/dev/lslidar` |
| Raspberry Pi camera | Ribbon cable, `/dev/video0` |

## Packages

| Package | Purpose |
|---|---|
| `fastbot_bringup` | Starts everything with one launch file |
| `serial_motor` | Motor driver, talks to the Arduino Nano over USB |
| `serial_motor_msgs` | Messages for the motor driver |
| `lslidar_driver`, `lslidar_msgs` | LSLiDAR N10 driver |
| `v4l2_camera` | Raspberry Pi camera driver |
| `fastbot_description` | Robot model, TF and RViz config |

The LiDAR and camera drivers are included in this repository. `v4l2_camera` is version 0.6.2 from https://gitlab.com/boldhearts/ros2_v4l2_camera (Apache License 2.0).

## 1. Install the dependencies

Run this on the robot. ROS 2 Humble must already be installed.

```bash
sudo apt update
sudo apt install -y git ros-dev-tools libpcap-dev libpcl-dev python3-serial v4l-utils \
  ros-humble-pcl-conversions ros-humble-diagnostic-updater ros-humble-pluginlib \
  ros-humble-ament-cmake-ros ros-humble-camera-info-manager ros-humble-cv-bridge \
  ros-humble-image-transport ros-humble-image-transport-plugins \
  ros-humble-xacro ros-humble-robot-state-publisher ros-humble-joint-state-publisher \
  ros-humble-teleop-twist-keyboard
```

## 2. Set fixed USB names

```bash
sudo tee /etc/udev/rules.d/99-fastbot.rules << 'EOF'
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", SYMLINK+="arduino_nano"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="55d4", SYMLINK+="lslidar"
EOF
sudo udevadm control --reload-rules
sudo udevadm trigger
sudo usermod -aG dialout $USER
```

Log out and in again, then check:

```bash
ls -l /dev/arduino_nano /dev/lslidar
```

If a device is missing, compare its ID in `lsusb` with the rules above.

## 3. Turn on the camera

Set these two values in `/boot/firmware/config.txt`. `start_x=1` goes under `[all]` at the end of the file:

```text
camera_auto_detect=0

[all]
start_x=1
```

Restart with `sudo reboot`, then check. The driver name must be `bm2835 mmal`:

```bash
v4l2-ctl -D
```

## 4. Download and build

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone https://github.com/codeSanja/fastbot.git
cd ~/ros2_ws
MAKEFLAGS=-j1 colcon build --executor sequential
source install/setup.bash
```

The build uses one job at a time to save memory on the Raspberry Pi.

## 5. Start the robot

```bash
ros2 launch fastbot_bringup bringup.launch.xml
```

## 6. Test

| Part | Topic | Command |
|---|---|---|
| Motors | `/fastbot/cmd_vel` | `ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args --remap cmd_vel:=/fastbot/cmd_vel` |
| Odometry | `/fastbot/odom` | `ros2 topic echo /fastbot/odom` |
| LiDAR | `/fastbot/scan` | `ros2 topic echo /fastbot/scan` |
| Camera | `/fastbot_camera/image_raw` | `ros2 topic echo /fastbot_camera/image_raw --no-arr` |

Lift the wheels off the ground for the first motor test.

## 7. See the robot in RViz

Run this on a computer that can see the robot's topics and has this repository built:

```bash
rviz2 -d ~/ros2_ws/src/fastbot/fastbot_description/rviz/fastbot.rviz
```

## Launch arguments

| Argument | Default | Meaning |
|---|---|---|
| `robot_name` | `fastbot` | Namespace of the robot |
| `serial_port` | `/dev/arduino_nano` | Port of the Arduino Nano |
| `baud_rate` | `57600` | Speed of the serial connection |
| `loop_rate` | `30` | PID loops per second on the Nano |
| `encoder_cpr` | `2550` | Encoder ticks per wheel turn |
| `wheel_separation` | `0.12` | Distance between the wheels in meters |

## Messages you can ignore

- `Failed getting value for control ... Permission denied`: the camera still works.
- `Unable to open camera calibration file`: the camera is not calibrated, which is fine here.
- `io features related to pcap will be disabled`: appears during the build. The LiDAR uses USB.