# HAMR Exercise: Adding a Display Temperature to a ROS 2 System (Part 2 - ROS 2 C++ code)

**Purpose**: This exercise introduces the code that HAMR generates for ROS 2, in particular the generated APIs for port communication, and how to observe a running HAMR system with the ROS 2 tools.

You start from the updated model (with the `display_temp` ports and connections) that you produced in Part 1, and:
 - rerun the HAMR code generator;
 - see what the generator changed, and what it left alone;
 - navigate the generated C++ code and the application code;
 - change the application code of two nodes to provide the display temperature function;
 - build the workspace and run the system;
 - observe the new data flow with `rqt_graph` and the `ros2` command-line tools.

## Prerequisites and Resources

Before working through this exercise, you should have:

* completed Part 1 of this exercise, and gone through its prerequisites;
* some familiarity with ROS 2 nodes and topics, `colcon build`, and `ros2 launch`. The ROS 2 [Beginner: CLI tools](https://docs.ros.org/en/jazzy/Tutorials/Beginner-CLI-Tools.html) tutorials cover enough.

## Exercise Overview

This exercise continues with the Simple Isolette. At the end of Part 1, you had changed the architecture to add the `display_temp` feature, as shown in the diagram below.

![Simple Isolette (after refactoring)](images/simple-isolette-after.png)

In this exercise, you:
- update the Thermostat node so that it sends the `current_temp` value it receives out of the `display_temp` port;
- update the Operator Interface node so that it reads the temperature from the `display_temp` port and shows it on a simulated display;
- run the system and confirm the new behavior.

The Rust version of this exercise also adds unit tests for the two components, using test infrastructure that HAMR generates for Rust. HAMR does not generate tests for ROS 2 C++ nodes, so in this exercise you check your work by running the system and observing it instead.

## Solution Files

The completed models and code from Parts 1 and 2 of this exercise are in the folder [`HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution`](../../HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution) of this repository, or in this [zip file](../../zips/HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution.zip). Try each activity on your own first, then compare your result with the solution.

## Activity 1 - Rerunning HAMR Code Generation

As in Part 1, the *project folder* is your copy of `HAMR-SysMLv2-ROS2-Cpp-P-DP-Example`, and paths are relative to it unless they say otherwise. Code paths such as `src/user_code/...` and `include/...` are relative to the C++ package, `hamr/ros/src/isolette_cpp_pkg`.

* **Task:** Run HAMR code generation on your updated model.

The model carries its code generation configuration in a comment on the first line of `Isolette.sysml`:

```
//@ HAMR: --platform ros2 --ros2-nodes-language Cpp --package-name isolette --output-dir ../../hamr
```

The options select the ROS 2 platform with nodes written in C++. They name the generated ROS 2 packages after `isolette` (for example `isolette_cpp_pkg`), and put the generated output in the `hamr` folder next to `sysmlv2` (the path `../../hamr` is relative to the folder of `Isolette.sysml`). On the ROS 2 platform, HAMR puts the colcon workspace in the `ros` subfolder of the output folder, so the workspace is `hamr/ros`.

You can run code generation in either of two ways:
- In VS Code, with the `sysmlv2` folder (or the project folder) open, as in Part 1, save your model files, then, with `Isolette.sysml` open in the editor, run the "HAMR SysML CodeGen" command from the command palette. A menu titled "HAMR CodeGen Target" asks for the target platform: choose `ros2`. Code generation then uses the configuration line above, whose `--platform` matches.
- From a terminal, save your model files, then run the script that comes with the project, in the project folder:

  ```
  bash sysmlv2/bin/run-hamr.cmd
  ```

  The script calls `sireum hamr sysml codegen` with the same options as the configuration line. It needs `SIREUM_HOME` to be set.

As code generation runs, it lists the files it writes. In VS Code, successful code generation ends with the message:

```
info: Code generation successful!
```

The terminal script prints its list in a different form (lines starting with `- Wrote:`) and no final message; check that it ends without an error.

HAMR does not overwrite the files that are meant for you to edit. The Makefile and the workspace readme are written only once: the script's list says "File exists, will not overwrite" for them. The application code files (described below) are kept as they are, and in the user headers your additions between the markers are kept. Activity 2 shows how to confirm this with git.

## Activity 2 - Commit the Results of Code Generation to Git and Observe the Results

* **Task:** Commit and push the changes that code generation made to your project.

Take some time to browse the changes. From 7 lines of model changes, HAMR updated five generated C++ files in the `isolette_cpp_pkg` package:

| File | What changed |
|---|---|
| `include/isolette_cpp_pkg/base_headers/thermostat_thermostat_base_src.hpp` | a new `put_display_temp` API and a publisher for it |
| `src/base_code/thermostat_thermostat_base_src.cpp` | the publisher's creation, and the body of `put_display_temp` |
| `include/isolette_cpp_pkg/base_headers/operator_interface_operator_interface_base_src.hpp` | new `get_display_temp` and `init_display_temp` APIs, and a subscription |
| `src/base_code/operator_interface_operator_interface_base_src.cpp` | the subscription's creation, and the bodies of the new APIs |
| `src/base_code/operator_interface_operator_interface_runner.cpp` | a default value for the new input port |

The package's files fall into two groups, and it is important to know which files are yours:

- **Generated code, which you don't edit.** These are the files in `base_code/` and `base_headers/`, the message definitions in the `isolette_cpp_pkg_interfaces` package, and the launch files in the `isolette_cpp_pkg_bringup` package. HAMR rewrites them every time it runs. Each one starts with:

  ```cpp
  // Do not edit this file as it will be overwritten if HAMR codegen is rerun
  ```

- **Application code, which is yours.** These are the files in `src/user_code/` (one `<node>_src.cpp` per node) and the headers in `include/isolette_cpp_pkg/user_headers/`. HAMR creates the `.cpp` files once and never overwrites them. It regenerates the user headers, but keeps what you write between their two marker comments:

  ```cpp
  // Additions within these tags will be preserved when re-running Codegen
  ```

  Put your own declarations only between these markers, and *do not delete the markers*. HAMR regenerates the rest of the header from the model.

Look at the new thermostat API in `thermostat_thermostat_base_src.hpp`:

```cpp
    void put_heat_control(isolette_cpp_pkg_interfaces::msg::OnOff msg);
    void put_display_temp(isolette_cpp_pkg_interfaces::msg::Temp msg);
```

and at its implementation in `thermostat_thermostat_base_src.cpp`:

```cpp
    thermostat_thermostat_display_temp_publisher_ = this->create_publisher<isolette_cpp_pkg_interfaces::msg::Temp>(
        "operator_interface_operator_interface_display_temp",
        1);
```

```cpp
void thermostat_thermostat_base::put_display_temp(isolette_cpp_pkg_interfaces::msg::Temp msg)
{
    thermostat_thermostat_display_temp_publisher_->publish(msg);
}
```

The `put_` call publishes the message on a ROS 2 topic right away; the subscribers receive it asynchronously. The topic is named after the port at the end of the connection: the operator interface's `display_temp` port. The SysMLv2 data type `Temp` became the ROS 2 message type `isolette_cpp_pkg_interfaces/msg/Temp`, defined in the interfaces package.

On the operator interface side, the base class subscribes to the same topic. Each message that arrives replaces the stored value, and `get_display_temp` returns the latest one:

```cpp
void operator_interface_operator_interface_base::handle_display_temp(const isolette_cpp_pkg_interfaces::msg::Temp::SharedPtr msg)
{
    display_temp_msg_holder = msg;
}

isolette_cpp_pkg_interfaces::msg::Temp::SharedPtr operator_interface_operator_interface_base::get_display_temp() {
    return display_temp_msg_holder;
}
```

This is how HAMR implements a **data port** on ROS 2. A data port always holds a value: the latest message the node has processed. The value persists until a newer one is processed, and reading it does not consume it. A data port is not a queue.

A data port must hold a value even before the first message arrives. The generated runner, which defines the node's constructor and `main`, gives each input data port a default value, then calls your `initialize` entry point:

```cpp
operator_interface_operator_interface::operator_interface_operator_interface() : operator_interface_operator_interface_base()
{
    // Default values for incoming data ports; initialize() may override them
    init_display_temp(isolette_cpp_pkg_interfaces::msg::Temp());

    // Invoke initialize entry point
    initialize();
```

A default-constructed `Temp` has `degrees` 0. You will come back to this in Activity 4.

## Activity 3 - Updating the Functionality of the Thermostat

Open `hamr/ros/src/isolette_cpp_pkg/src/user_code/thermostat_thermostat_src.cpp`. This is the thermostat's application code.

To edit the C++ code in VS Code, open the project folder (`code .` in it). Its `.vscode/settings.json` points the C/C++ extension at `hamr/ros/build/compile_commands.json`, which every build writes, for the include paths. Until you rebuild (Activity 5), the extension does not know the new message types and APIs that code generation just added, and may underline them; the build itself is not affected.

HAMR application code is organized into "entry points":
* `initialize` is called once, when the node starts;
* `timeTriggered` is the compute entry point of a periodic thread. The generated base class calls it on a ROS 2 timer, once per period (1 second here).

You update both methods.

* **Task:** Update the body of the `initialize` entry point.

Every HAMR component should initialize its output data ports, so you need to put an initial value on the `display_temp` port. (On ROS 2, this first message is published while the node is still starting, usually before discovery has connected it to the operator interface, so the operator interface may never receive it. Activity 4 covers that side.) The thermostat doesn't know the current temperature yet: in HAMR (following AADL), the initialize entry point does not read input ports. It only initializes local state and sets initial values on output ports. Pick a value in the expected temperature range.

You might rightly think that, for safety, we don't want the thermostat to act on an arbitrary value: more generally, its view of the environment should match the actual state of the environment. Real systems, including the full Isolette, typically have an initialization mode. They run several cycles until actual sensor values have flowed through the whole system and the control has settled. We set that aside here and choose an initial value in the expected range: 98 °F.

It's best to introduce a constant for the initial value. The thermostat already declares some constants in the anonymous namespace at the top of the file:

```cpp
namespace {
    using OnOff = isolette_cpp_pkg_interfaces::msg::OnOff;

    // GUMBO: Temp_Lower_Bound() and Temp_Upper_Bound()
    constexpr int32_t Temp_Lower_Bound = 95;
    constexpr int32_t Temp_Upper_Bound = 104;
```

Add a constant for the initial display temperature in the same place:

```cpp
    // Initial value for the display temperature
    constexpr int32_t initial_display_temp_degrees = 98;
```

The existing `initialize` method is:

```cpp
void thermostat_thermostat::initialize()
{
    LOG_INFO("Initialize Entry Point invoked");

    // REQ_THERM_1: the heat is initially Off
    lastCmd = OnOff::ON_OFF_OFF;
    OnOff cmd;
    cmd.on_off = lastCmd;
    put_heat_control(cmd);

    // The incoming data ports keep their generated defaults until the first
    // messages arrive; the assumption check in timeTriggered handles them.

    LOG_INFO("REC init mono_ns=%lld cmd=%s", monoNs(), onOffName(cmd.on_off));
}
```

The `put_heat_control` call initializes the `heat_control` output port. The new `display_temp` port needs a similar initialization. The degrees value goes into a `Temp` message, which HAMR generated from the `Temp` definition in the model's `Isolette_Data_Model` package. In the message, the field `degrees` is itself a structure, whose value is in `data`. Add the following lines after the `put_heat_control` call:

```cpp
    // Display Temperature: initialize the display
    isolette_cpp_pkg_interfaces::msg::Temp display;
    display.degrees.data = initial_display_temp_degrees;
    put_display_temp(display);
```

Leave the `LOG_INFO("REC ...")` lines in place, here and in the other nodes. They record each step for the behavior checker (Activity 7).

* **Task:** Update the compute entry point (`timeTriggered`) so that it sends the current temperature out of the `display_temp` port.

Here is the start and end of the existing method:

```cpp
void thermostat_thermostat::timeTriggered()
{
    dispatch++;

    const int32_t currentTemp = get_current_temp()->degrees.data;
    const auto desired = get_desired_temp();
    ...
    OnOff cmd;
    cmd.on_off = currentCmd;
    put_heat_control(cmd);
    lastCmd = currentCmd;
```

The method reads the current temperature from the `current_temp` input port near the top, but keeps only its degrees value. To forward the whole message, keep the message too. Replace the line that reads `currentTemp` with:

```cpp
    const auto current = get_current_temp();
    const int32_t currentTemp = current->degrees.data;
```

`get_current_temp` returns a `std::shared_ptr` to the latest message, so `current` keeps the message alive for the rest of the method.

Then forward it with `put_display_temp`, next to the other `put_` call. A `put_` call publishes right away. To keep the read/compute/write pattern readable, though, we place the `put_` calls together at the end of the entry point. Add the following after `lastCmd = currentCmd;`:

```cpp
    // Display Temperature: show the current temperature on the operator interface.
    // Until the first in-range sensor reading arrives, current_temp still holds its
    // generated default (0), so the display keeps its initial 98 instead. From then on
    // every reading is shown, including an out-of-range one.
    if (inRange(currentTemp)) {
        sensorSeen = true;
    }
    if (sensorSeen) {
        put_display_temp(*current);
    }
```

and declare `sensorSeen` in the thermostat's user header, `include/isolette_cpp_pkg/user_headers/thermostat_thermostat_src.hpp`, between the markers, after the existing members:

```cpp
    // Display Temperature: set once the first in-range sensor reading has arrived
    bool sensorSeen = false;
```

Why not simply call `put_display_temp(*current)` on every dispatch, as the Rust solution does? The two platforms start up differently:

- **On seL4**, the system that HAMR generates for Microkit runs every component's initialize entry point before any compute entry point. By the thermostat's first compute, the temperature sensor's initial value is already on `current_temp`.
- **On ROS 2**, each node starts on its own, and its timer begins at once. Messages flow only after DDS discovery has connected the publishers to the subscribers, which can take a moment. Until then, an input data port holds the default that the runner gave it, so `current_temp` reads 0 °F. Forwarding that value would put 0 on the caregiver's display.

The `sensorSeen` flag waits until a dispatch sees the first in-range reading, and from then on forwards every reading. The existing code handles the same startup period for the heater command: the thermostat checks its GUMBO assumptions (temperatures within 95-104 °F, lower set point at most the upper one) and keeps its last command while they don't hold. The display is kept separate from that check, so a real reading is still shown while the command is held.

You have now implemented the new display temperature function in the Thermostat.

## Activity 4 - Updating the Functionality of the Operator Interface

Open `hamr/ros/src/isolette_cpp_pkg/src/user_code/operator_interface_operator_interface_src.cpp` and its header, `include/isolette_cpp_pkg/user_headers/operator_interface_operator_interface_src.hpp`.

In this activity you add code that gets the temperature to show from the `display_temp` input port and posts it to a simulated display. A small embedded device might encode the temperature and write it to an LCD through GPIO. In a ROS 2 system, a separate UI node might subscribe to the value and draw it on a screen.

We simulate both the display's state and its output:
 - a member variable holds the most recently received temperature;
 - a log message shows that value.

* **Task:** Add a member variable that holds the temperature on the display.

The header's markers already hold the state that the set-point simulation uses:

```cpp
    // Additions within these tags will be preserved when re-running Codegen
    // Set-point simulation state (mirrors the Rust component)
    int32_t lower_desired_temp = 98;
    int32_t upper_desired_temp = 101;
    int32_t lower_desired_temp_trajectory = -1;
    int32_t upper_desired_temp_trajectory = 1;
    int32_t activations_until_update = 5;
    int64_t dispatch = 0;

    // Additions within these tags will be preserved when re-running Codegen
```

After `activations_until_update`, add:

```cpp
    // Simulated temperature display on the operator interface screen
    int32_t temp_on_display = 98;
```

In the source file, add the message type and a constant for the initial value to the anonymous namespace at the top:

```cpp
    using Temp = isolette_cpp_pkg_interfaces::msg::Temp;

    // Initial value of the simulated temperature display
    constexpr int32_t initial_display_temp_degrees = 98;
```

* **Task:** Initialize the display in the `initialize` entry point.

You may wonder why the display needs initializing again, when the member already starts at 98. HAMR follows the AADL standard and has a distinct `initialize` entry point, which HAMR's runtime calls. The `initialize` entry point carries out the component's initialization in the sense of the model: local state, and output data ports. C++ member initializers run when the object is constructed, outside HAMR's control. So a HAMR C++ developer has two notions of initialization:
 - C++ language-level initialization of members;
 - HAMR's `initialize` entry point, which is the complete and canonical initialization of the component.

This leads to some redundant initialization code, as you can see from the set-point variables, which `initialize` sets again.

On ROS 2 there is one more thing to initialize. As you saw in Activity 2, the runner gives the `display_temp` input port a default of 0 °F before calling `initialize`. Until the thermostat's first message arrives, `get_display_temp` returns that default. The generated `init_display_temp` API exists for this case: it lets `initialize` replace the default with a better starting value.

At the end of `initialize`, after `put_desired_temp(...)`, add:

```cpp
    // Display Temperature: the display starts at 98. The generated default for the
    // display_temp input is 0; override it so that the display reads 98 until the
    // thermostat's first value arrives.
    temp_on_display = initial_display_temp_degrees;
    Temp initial;
    initial.degrees.data = initial_display_temp_degrees;
    init_display_temp(initial);
```

* **Task:** Update the `timeTriggered` method to update the simulated display.

In `timeTriggered`, after the `put_desired_temp(...)` call and before the `LOG_INFO("REC ...")` line, add:

```cpp
    // Display Temperature: simulate output to the operator's screen
    temp_on_display = get_display_temp()->degrees.data;
    LOG_INFO("Temp on Display: %d", temp_on_display);
```

This code:
- gets the latest `Temp` message from the input port;
- stores its degrees value in the member variable that simulates the display;
- logs the displayed temperature.

`LOG_INFO` is a macro from the generated base header. It logs through the node's ROS 2 logger, so the message carries the node's name.

This completes the update of the Operator Interface. (In the solution, the operator interface's `REC` line also logs `display=`. That addition is optional.)

## Activity 5 - Building the Workspace

* **Task:** Build the workspace.

Open a terminal, set up ROS 2, and build in the workspace folder:

```
source /opt/ros/jazzy/setup.bash
cd hamr/ros
make build
```

`make build` runs `colcon build` (in the workspace folder, `hamr/ros`). You can also run `colcon build` yourself. The build compiles the three packages and should end with:

```
Summary: 3 packages finished
```

If the compiler reports an error, compare your changes with the snippets above, then with the solution.

## Activity 6 - Running the System

* **Task:** Run the system.

First, make sure that your terminal has a `ROS_DOMAIN_ID` set. By default, every ROS 2 system uses domain 0 and discovers the other nodes on the local network, so on a shared network your nodes would see other people's nodes, and the reverse. Pick a value from 1 to 101 that nobody else on your network uses, and set it in every terminal you use for this exercise (or once in `~/.bashrc`):

```
export ROS_DOMAIN_ID=42
```

Then launch the system from the workspace folder:

```
make launch
```

`make launch` first runs `make build` (`colcon` rebuilds only what changed), then starts every node from the generated launch file, all in this terminal (Ctrl-C stops them). It runs:

```
ros2 launch isolette_cpp_pkg_bringup Isolette_System_Instance.launch.py
```

The launch output interleaves the four nodes' log messages. The nodes start and run their `initialize` entry points:

```
[INFO] [launch]: Default logging verbosity is set to INFO
[INFO] [temp_sensor_temp_sensor_exe-1]: process started with pid [163948]
[INFO] [operator_interface_operator_interface_exe-2]: process started with pid [163949]
[INFO] [thermostat_thermostat_exe-3]: process started with pid [163950]
[INFO] [heat_source_heat_source_exe-4]: process started with pid [163951]
[operator_interface_operator_interface_exe-2] [INFO] [1796758544.908665097] [operator_interface_operator_interface]: Initialize Entry Point invoked
...
```

Then, every second, each node runs `timeTriggered`. Look for the operator interface's new messages:

```
[operator_interface_operator_interface_exe-2] [INFO] [1796758545.909878871] [operator_interface_operator_interface]: Temp on Display: 98
[operator_interface_operator_interface_exe-2] [INFO] [1796758546.909127204] [operator_interface_operator_interface]: Temp on Display: 100
[operator_interface_operator_interface_exe-2] [INFO] [1796758547.908971086] [operator_interface_operator_interface]: Temp on Display: 100
[operator_interface_operator_interface_exe-2] [INFO] [1796758549.909013773] [operator_interface_operator_interface]: Temp on Display: 99
```

With the supplied simulation, the display shows 98 until the thermostat's first readings arrive, then follows the simulated air temperature, which starts at 100 °F. It should not show 0. Let the system run for a few minutes: the temperature falls with the heater off, the thermostat turns the heater on when it drops below the lower set point (the heat source logs `Heater state: On`), and the temperature climbs again.

Optionally, `make launch-terminals NODE_TERMINAL=terminator` starts each node in a Terminator window of its own (Terminator must be installed), so you can watch each node's output separately. `make stop` stops those nodes.

## Activity 7 - Observing the Architecture and the Traffic

Leave the system running, and open a second terminal in the project folder. Set it up the same way, with the same `ROS_DOMAIN_ID`, and also source the workspace, so that the ROS 2 tools know the generated message types:

```
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=42      # the same value as in the first terminal
cd hamr/ros
source install/setup.bash
```

* **Task:** Compare the running system with the model.

List the nodes:

```
$ ros2 node list
/heat_source_heat_source
/operator_interface_operator_interface
/temp_sensor_temp_sensor
/thermostat_thermostat
```

There is one node per thread, named `<process instance>_<thread instance>`.

List the topics with their message types:

```
$ ros2 topic list -t
/heat_source_heat_source_heat_control [isolette_cpp_pkg_interfaces/msg/OnOff]
/operator_interface_operator_interface_display_temp [isolette_cpp_pkg_interfaces/msg/Temp]
/parameter_events [rcl_interfaces/msg/ParameterEvent]
/rosout [rcl_interfaces/msg/Log]
/thermostat_thermostat_current_temp [isolette_cpp_pkg_interfaces/msg/Temp]
/thermostat_thermostat_desired_temp [isolette_cpp_pkg_interfaces/msg/SetPoints]
```

There is one topic per connection path in the model, each named after the port at the end of its path. Your Part 1 change added `/operator_interface_operator_interface_display_temp`. (`/parameter_events` and `/rosout` are standard ROS 2 topics, not part of the model.)

Look at the two nodes you changed:

```
$ ros2 node info /thermostat_thermostat
/thermostat_thermostat
  Subscribers:
    /parameter_events: rcl_interfaces/msg/ParameterEvent
    /thermostat_thermostat_current_temp: isolette_cpp_pkg_interfaces/msg/Temp
    /thermostat_thermostat_desired_temp: isolette_cpp_pkg_interfaces/msg/SetPoints
  Publishers:
    /heat_source_heat_source_heat_control: isolette_cpp_pkg_interfaces/msg/OnOff
    /operator_interface_operator_interface_display_temp: isolette_cpp_pkg_interfaces/msg/Temp
    /parameter_events: rcl_interfaces/msg/ParameterEvent
    /rosout: rcl_interfaces/msg/Log
  ...
```

```
$ ros2 node info /operator_interface_operator_interface
/operator_interface_operator_interface
  Subscribers:
    /operator_interface_operator_interface_display_temp: isolette_cpp_pkg_interfaces/msg/Temp
    /parameter_events: rcl_interfaces/msg/ParameterEvent
  Publishers:
    /parameter_events: rcl_interfaces/msg/ParameterEvent
    /rosout: rcl_interfaces/msg/Log
    /thermostat_thermostat_desired_temp: isolette_cpp_pkg_interfaces/msg/SetPoints
  ...
```

The thermostat's input ports are its subscribers, and its output ports are its publishers. The same holds for the operator interface.

Watch the display temperature as it is sent:

```
$ ros2 topic echo /operator_interface_operator_interface_display_temp
degrees:
  data: 98
---
```

The value shown is an example. A new message arrives about every second (Ctrl-C stops `ros2 topic echo`).

* **Task:** View the graph of nodes and topics.

Run:

```
rqt_graph
```

In the window, choose "Nodes/Topics (all)", and click the refresh button if a node is missing. Uncheck the "Hide" options if they hide topics you expect. Compare the graph with the architecture figure at the top of this page. Every connection path in the model appears as a topic between two nodes, including your new `display_temp` path.

You will also see one edge in the running graph that is **not** in the model: the temperature sensor subscribes to the heater command topic, `/heat_source_heat_source_heat_control`. This edge is the simulated physics ("the heater warms the air"), not part of the system's software. The temperature sensor is a mock of the real sensor, and peeking at the heater command is how it simulates the air temperature. In the Rust/seL4 version, partitioning allows only the channels in the model, so the Rust sensor cannot do this. Its simulated temperature ignores the heater. ROS 2 lets any node in the same domain subscribe to any topic, given a matching name and type, unless access control (SROS 2) is set up. So it is up to the developer to keep the running system faithful to the model.

* **Task (optional):** Check a whole run.

The `hamr-ros2-tutorials` repository (the one these instructions come from, not your copy of the project) has `bin/check_isolette.py`, which checks a run's log against selected requirements of the system. For example, it checks that the thermostat follows its GUMBO requirements and that the temperature stays within 95-104 °F. It does not check the display. The repository's [README](../../README.md#checking-a-run) explains how to capture a log and check it, and how `bin/validate_isolette.py` builds, runs and checks a workspace in one step: pass it your project's `hamr/ros` folder.

When you are done, stop the system with Ctrl-C in the terminal running `make launch`.

## Activity 8 - Commit the Completed Code

* **Task:** Commit the completed code (and push, if your repository has a remote). Only the application code should have changed: `thermostat_thermostat_src.cpp` and `operator_interface_operator_interface_src.cpp` in `user_code/`, and `thermostat_thermostat_src.hpp` and `operator_interface_operator_interface_src.hpp` in `user_headers/`. The `build`, `install` and `log` folders should not show up, thanks to your `.gitignore`.

View the git log to compare the code you changed by hand with the code that HAMR generated for you.
