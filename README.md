# HAMR ROS 2 Tutorials

This repository provides tutorials and small examples for developing ROS 2 systems with the HAMR high-assurance model-driven development environment ([HAMR web site](https://hamr.sireum.org)). HAMR generates a ROS 2 (Jazzy) colcon workspace from a SysMLv2 model; you write the component behavior in C++.

The tutorials follow the HAMR SysMLv2/Rust tutorials in [hamr-tutorials](https://github.com/santoslab/hamr-tutorials) and use the same models, so the two platforms can be compared.

## Contents

### HAMR SysMLv2 with ROS 2 C++ Components Tutorials

- Tutorial: Modifying an Existing HAMR SysMLv2/ROS 2 system (working with the Simple Isolette example)
  - Part 1: [Modifying an existing HAMR SysMLv2 model](./HAMR-SysMLv2-ROS2-Tutorials-Exercises/Ex-Simple-Isolette-ROS2-add-DT/01-Ex-Simple-Isolette-ROS2-add-Display-Temp-model.md) (adding a Display Temperature feature to the Simple Isolette model) — *draft*
  - Part 2: [Re-running code generation and modifying existing HAMR ROS 2 C++ components](./HAMR-SysMLv2-ROS2-Tutorials-Exercises/Ex-Simple-Isolette-ROS2-add-DT/02-Ex-Simple-Isolette-ROS2-add-Display-Temp-code.md) (adding code for the Display Temperature feature, running the system, and observing it with `rqt_graph` and the `ros2` tools) — *draft*

### HAMR SysMLv2 with ROS 2 C++ Components Examples

The folder naming follows `hamr-tutorials`: `P` = periodic thread components, `DP` = data ports only. Each example can also be downloaded on its own as a zip file from [`zips`](./zips).

- [HAMR-SysMLv2-ROS2-Cpp-P-DP-Example](./HAMR-SysMLv2-ROS2-Cpp-P-DP-Example): the Simple Isolette, the starting point for the tutorial above.
  - The behavior mirrors the Rust example `HAMR-SysMLv2-Rust-seL4-P-DP-Example`, with three deliberate differences, each documented in the component's source file:
    - the temperature sensor is a **closed-loop environment simulation**: it subscribes to the heater-command topic, so the air warms while the heater is on and cools while it is off (0.25 °F per 1 s dispatch, starting at 100 °F);
    - the operator interface fixes a bug in the Rust set-point simulation (`self.upper_desired_temp = 1` where `self.upper_desired_temp_trajectory = 1` is meant);
    - the thermostat checks its GUMBO assumptions at run time and keeps its last command while they do not hold, which covers the startup period before ROS discovery delivers the first inputs.
- [HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution](./HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution): the solution of the tutorial above, adding a Display Temperature port from the thermostat to the operator interface. Its model matches the Rust solution `HAMR-SysMLv2-Rust-seL4-P-DP-Simple-Isolette-add-DT-solution` apart from the platform line.

## Requirements

- Ubuntu 24.04 with ROS 2 Jazzy (desktop), or the Jazzy VM image (see the [setup page](./setup.md), *draft*)
- [Sireum](https://sireum.org), with `SIREUM_HOME` set: for now built from source, as the [setup page](./setup.md) describes

## Building and running an example

```bash
export ROS_DOMAIN_ID=42   # any value 1-101 that nobody else on your network uses
cd HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/hamr/ros
make launch               # builds, then starts every node in this terminal; Ctrl-C stops it
```

To regenerate the workspace after a model change, run `sysmlv2/bin/run-hamr.cmd` from the example's folder.

## Continuous integration

CI (`.github/workflows`) builds Sireum from kekinian master, then runs `bin/build.cmd` on Ubuntu 24.04 with ROS 2 Jazzy. For each example, the script regenerates the workspace from the model and checks that the user code is unchanged, builds it, runs it for 5 minutes and checks the run (`bin/validate_isolette.py --regen`), then rebuilds its zip. Changes that pass are pushed to a branch, which the workflow rebases onto `main`. `bin/build.cmd zip-only` rebuilds just the zips, for example after editing an example by hand.

## Checking a run

`bin/check_isolette.py` checks the behavior of a Simple Isolette run from its log: the thermostat follows its GUMBO requirements, the temperature stays within the thermostat's assumed range of 95-104 °F, the heater switches at least three times each way, and the operator interface's set points follow the expected sequence. Capture the log from before the launch, and let the system run for at least 5 minutes after the last of the sensor, thermostat and operator interface logs its first dispatch:

```bash
cd HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/hamr/ros
make launch 2>&1 | tee -i /tmp/isolette.log    # Ctrl-C after about 6 minutes; -i keeps tee writing
../../../bin/check_isolette.py /tmp/isolette.log
```

To build, run and check an example in one step, use `bin/validate_isolette.py`. It builds the workspace, launches it on its own `ROS_DOMAIN_ID` with DDS discovery limited to this machine, waits for every node, takes one sample from each data topic, captures the 5-minute observation window, checks that every node is still running, shuts the system down, and runs the checker. `--regen` regenerates the workspace first (needs `SIREUM_HOME`) and checks that your code is unchanged. The domain is random unless you pass `--domain-id`; give runs that overlap on one machine distinct values. The isolation settings apply to the default DDS middleware, not to Zenoh:

```bash
bin/validate_isolette.py HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/hamr/ros
```

It exits 0 when everything passes, 1 when a behavioral check fails, and 2 when the run itself fails (build, startup, a topic probe, capture, shutdown, an unreadable log) or is interrupted (Ctrl-C). In every case it shuts the system down before exiting, and reports any process that survives. The log goes to the workspace's `log/` folder unless you pass `--log`.
