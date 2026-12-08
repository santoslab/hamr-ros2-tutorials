# This file will not be overwritten if HAMR codegen is rerun

ROS2_PKG     := isolette_cpp_pkg
SOURCE_ROS   := source /opt/ros/$${ROS_DISTRO}/setup.bash
# The workspace path is single-quoted, since this line runs inside bash -c "...": a path with
# spaces must reach the inner shell as one word.
SOURCE_LOCAL := source '$(CURDIR)/install/setup.bash'

# Extra rcl arguments appended to every `ros2 run` of launch-terminals, e.g.
#   make launch-terminals ROS_ARGS="--ros-args -p log_file_name:=uros-demo.txt"
# Node parameters must be declared by the node before a value here takes effect.
ROS_ARGS ?=

# The terminal program `make launch-terminals` opens one window per node in:
# gnome-terminal (the default) or terminator, e.g.
#   make launch-terminals NODE_TERMINAL=terminator
# `make launch` needs no terminal program.
NODE_TERMINAL ?= gnome-terminal
TERMINAL_EXEC_gnome-terminal := --
TERMINAL_EXEC_terminator     := --no-dbus -x
TERMINAL_BG_terminator       := &
TERMINAL_EXEC = $(TERMINAL_EXEC_$(NODE_TERMINAL))
TERMINAL_BG   = $(TERMINAL_BG_$(NODE_TERMINAL))

.PHONY: all build launch launch-py launch-xml launch-terminals run stop clean check-ros2 check-terminal

# `make` only builds; `make launch` or `make launch-terminals` brings the system up
all: build

check-ros2:
	@test -n "$${ROS_DISTRO}" || { echo "ERROR: ROS_DISTRO is not set. Source a ROS2 installation first (e.g., source /opt/ros/jazzy/setup.bash)."; exit 1; }
	@test -f "/opt/ros/$${ROS_DISTRO}/setup.bash" || { echo "ERROR: /opt/ros/$${ROS_DISTRO}/setup.bash not found."; exit 1; }

build: check-ros2
	bash -c "$(SOURCE_ROS) && colcon build && $(SOURCE_LOCAL)"

check-terminal:
	@test -n "$(TERMINAL_EXEC)" || { echo "ERROR: NODE_TERMINAL=$(NODE_TERMINAL) is not supported; use gnome-terminal or terminator, or run 'make launch', which needs no terminal program."; exit 1; }
	@command -v $(NODE_TERMINAL) >/dev/null 2>&1 || { echo "ERROR: $(NODE_TERMINAL) is not installed.  Run 'make launch', which starts all nodes in this terminal, or set NODE_TERMINAL to gnome-terminal or terminator."; exit 1; }

# Starts every node in a terminal window of its own; `make stop` sends SIGTERM to processes
# matching their command lines (see the readme)
launch-terminals: check-terminal build
	$(NODE_TERMINAL) --title="[ROS2] temp_sensor_temp_sensor_exe" $(TERMINAL_EXEC) bash -c "$(SOURCE_ROS) && $(SOURCE_LOCAL) && ros2 run $(ROS2_PKG) temp_sensor_temp_sensor_exe $(ROS_ARGS); exec bash" $(TERMINAL_BG)
	$(NODE_TERMINAL) --title="[ROS2] operator_interface_operator_interface_exe" $(TERMINAL_EXEC) bash -c "$(SOURCE_ROS) && $(SOURCE_LOCAL) && ros2 run $(ROS2_PKG) operator_interface_operator_interface_exe $(ROS_ARGS); exec bash" $(TERMINAL_BG)
	$(NODE_TERMINAL) --title="[ROS2] thermostat_thermostat_exe" $(TERMINAL_EXEC) bash -c "$(SOURCE_ROS) && $(SOURCE_LOCAL) && ros2 run $(ROS2_PKG) thermostat_thermostat_exe $(ROS_ARGS); exec bash" $(TERMINAL_BG)
	$(NODE_TERMINAL) --title="[ROS2] heat_source_heat_source_exe" $(TERMINAL_EXEC) bash -c "$(SOURCE_ROS) && $(SOURCE_LOCAL) && ros2 run $(ROS2_PKG) heat_source_heat_source_exe $(ROS_ARGS); exec bash" $(TERMINAL_BG)
	@echo "Nodes launched. 'make stop' sends SIGTERM to processes matching their command lines."

# Deprecated: the former name of launch-terminals
run: launch-terminals
	@echo "Note: 'make run' is deprecated; use 'make launch-terminals'."

# Arguments passed to `ros2 launch`, e.g.
#   make launch LAUNCH_ARGS="log_file:=run1.txt joystick_dev:=/dev/input/by-id/<pad>-joystick"
# `ros2 launch --show-args $(BRINGUP_PKG) $(LAUNCH_FILE).launch.py` lists what the file
# accepts.  Unlike ROS_ARGS above these are launch arguments, not rcl arguments: they are
# declared by the launch file and reach a node through its parameters.
#
# Device arguments take a by-id path rather than /dev/input/jsN, which is assigned in
# connection order and moves across replugs; `ls /dev/input/by-id` lists them.  Every
# argument also needs a non-empty value -- `name:=` is rejected as malformed -- so an
# argument whose value should be empty has to be changed in the launch file instead.
LAUNCH_ARGS ?=

# Which launch file to run.  Isolette_System_Instance brings up the whole system on this host;
# Isolette_System_Instance_ros2 brings up only the ROS2 half, for when the micro-ROS nodes run on
# hardware and the agent is reachable elsewhere.
LAUNCH_FILE ?= Isolette_System_Instance

BRINGUP_PKG := $(ROS2_PKG)_bringup

# Both formats are generated from the same model and launch the same system; pick
# whichever you prefer to hand-edit.  Either runs every node from one launch file in
# this terminal, with all nodes' output here; Ctrl-C stops them.
launch: build
	bash -c "$(SOURCE_ROS) && $(SOURCE_LOCAL) && ros2 launch $(BRINGUP_PKG) $(LAUNCH_FILE).launch.py $(LAUNCH_ARGS)"

# Alias of launch
launch-py: launch

launch-xml: build
	bash -c "$(SOURCE_ROS) && $(SOURCE_LOCAL) && ros2 launch $(BRINGUP_PKG) $(LAUNCH_FILE).launch.xml $(LAUNCH_ARGS)"

stop:
	-pkill -f 'ros2 run $(ROS2_PKG) temp_sensor_temp_sensor_exe' 2>/dev/null || true
	-pkill -f 'ros2 run $(ROS2_PKG) operator_interface_operator_interface_exe' 2>/dev/null || true
	-pkill -f 'ros2 run $(ROS2_PKG) thermostat_thermostat_exe' 2>/dev/null || true
	-pkill -f 'ros2 run $(ROS2_PKG) heat_source_heat_source_exe' 2>/dev/null || true

clean:
	rm -rf build install log
