<!-- This file will not be overwritten if HAMR codegen is rerun -->

# isolette — ROS2 Workspace

## Table of Contents

- [Quick Start](#quick-start)
- [Application Code](#application-code)
- [Manual Steps](#manual-steps)
  - [Build](#build)
  - [Run](#run)

| Node | Package | Dispatch |
|---|---|---|
| `temp_sensor_temp_sensor_exe` | `isolette_cpp_pkg` | Periodic |
| `operator_interface_operator_interface_exe` | `isolette_cpp_pkg` | Periodic |
| `thermostat_thermostat_exe` | `isolette_cpp_pkg` | Periodic |
| `heat_source_heat_source_exe` | `isolette_cpp_pkg` | Periodic |

## Quick Start

| Target | Description |
|---|---|
| `make build` | Build the ROS2 packages |
| `make` | Same as `make build` |
| `make launch` | Build, then bring the system up with `ros2 launch` (Python launch file) in this terminal |
| `make launch-xml` | Same as `make launch`, using the XML launch file |
| `make launch-terminals` | Build, then start each node in a terminal window of its own |
| `make stop` | Send SIGTERM to processes whose command line matches the nodes' `ros2 run` commands; the match is not limited to this workspace or ROS domain |
| `make clean` | Remove build artifacts |

`make launch` and `make launch-terminals` both bring up the whole system.  `launch` runs
one launch file in the foreground, with every node's output in this terminal; Ctrl-C
stops it.  `launch-terminals` opens a window per node in `NODE_TERMINAL`
(`gnome-terminal`, the default, or `terminator`); `make stop` sends SIGTERM to
processes whose command line matches the nodes (see the table), and child processes
whose own command line does not match can keep running.  `make run`, its former name,
still works.  Set launch arguments with `LAUNCH_ARGS`:

```bash
make launch LAUNCH_ARGS="log_file:=run1.txt"
make launch-terminals NODE_TERMINAL=terminator
```

## Application Code

Each node's behavior goes in its user file, which codegen creates once and never
overwrites:

| Node | User code |
|---|---|
| `temp_sensor_temp_sensor` | `src/isolette_cpp_pkg/src/user_code/temp_sensor_temp_sensor_src.cpp` |
| `operator_interface_operator_interface` | `src/isolette_cpp_pkg/src/user_code/operator_interface_operator_interface_src.cpp` |
| `thermostat_thermostat` | `src/isolette_cpp_pkg/src/user_code/thermostat_thermostat_src.cpp` |
| `heat_source_heat_source` | `src/isolette_cpp_pkg/src/user_code/heat_source_heat_source_src.cpp` |

- Each rclcpp node's class is declared in
  `src/isolette_cpp_pkg/include/isolette_cpp_pkg/user_headers/<node>_src.hpp`.  Regenerating
  rewrites that header except the block between its markers, where your own declarations
  (fields, helper methods) go.
- Everything under `base_code/` and `base_headers/` -- the base classes, which hold the ports and
  the dispatch, and the runners -- is regenerated on every run: do not edit it.
- What a node package needs beyond the generated code goes between the markers of its
  `package.xml` (`<depend>`) and `CMakeLists.txt` (`find_package`, extra sources and
  libraries); codegen preserves those blocks.

## Manual Steps

The Makefile targets automate the following steps.

### Build

```bash
source /opt/ros/$ROS_DISTRO/setup.bash
colcon build
source install/setup.bash
```

### Run

Each terminal requires:

```bash
source /opt/ros/$ROS_DISTRO/setup.bash && source install/setup.bash
```

```bash
# temp_sensor_temp_sensor
ros2 run isolette_cpp_pkg temp_sensor_temp_sensor_exe

# operator_interface_operator_interface
ros2 run isolette_cpp_pkg operator_interface_operator_interface_exe

# thermostat_thermostat
ros2 run isolette_cpp_pkg thermostat_thermostat_exe

# heat_source_heat_source
ros2 run isolette_cpp_pkg heat_source_heat_source_exe
```
