# HAMR ROS 2 Tutorials

This repository provides tutorials and small examples for developing ROS 2 systems with the HAMR high-assurance model-driven development environment ([HAMR web site](https://hamr.sireum.org)). HAMR generates a ROS 2 (Jazzy) colcon workspace from a SysMLv2 model; you write the component behavior in C++.

The tutorials follow the HAMR SysMLv2/Rust tutorials in [hamr-tutorials](https://github.com/santoslab/hamr-tutorials) and use the same models, so the two platforms can be compared.

## Contents

### HAMR SysMLv2 with ROS 2 C++ Components Tutorials

- Tutorial: Modifying an Existing HAMR SysMLv2/ROS 2 system (working with the Simple Isolette example)
  - Part 1: Modifying an existing HAMR SysMLv2 model (adding a Display Temperature feature to the Simple Isolette model) — *in preparation*
  - Part 2: Re-running code generation and modifying existing HAMR ROS 2 C++ components — *in preparation*

### HAMR SysMLv2 with ROS 2 C++ Components Examples

The folder naming follows `hamr-tutorials`: `P` = periodic thread components, `DP` = data ports only.

- [HAMR-SysMLv2-ROS2-Cpp-P-DP-Example](./HAMR-SysMLv2-ROS2-Cpp-P-DP-Example): the Simple Isolette, the starting point for the tutorial above.
  - The behavior mirrors the Rust example `HAMR-SysMLv2-Rust-seL4-P-DP-Example`, with three deliberate differences, each documented in the component's source file:
    - the temperature sensor is a **closed-loop environment simulation**: it subscribes to the heater-command topic, so the air warms while the heater is on and cools while it is off (0.25 °F per 1 s dispatch, starting at 100 °F);
    - the operator interface fixes a bug in the Rust set-point simulation (`self.upper_desired_temp = 1` where `self.upper_desired_temp_trajectory = 1` is meant);
    - the thermostat checks its GUMBO assumptions at run time and keeps its last command while they do not hold, which covers the startup period before ROS discovery delivers the first inputs.

## Requirements

- Ubuntu 24.04 with ROS 2 Jazzy (desktop), or the Jazzy VM image (see the setup page, *in preparation*)
- The latest [Sireum](https://sireum.org) release, with `SIREUM_HOME` set

## Building and running an example

```bash
export ROS_DOMAIN_ID=42   # any value 1-101 that nobody else on your network uses
cd HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/hamr/ros
make launch               # builds, then starts every node in this terminal; Ctrl-C stops it
```

To regenerate the workspace after a model change, run `sysmlv2/bin/run-hamr.cmd` from the example's folder.

## Checking a run

`bin/check_isolette.py` checks the behavior of a Simple Isolette run from its log: the thermostat follows its GUMBO requirements, the temperature stays within the thermostat's assumed range of 95-104 °F, the heater switches at least three times each way, and the operator interface's set points follow the expected sequence. Capture the log from before the launch, and let the system run for at least 5 minutes after the last node starts:

```bash
cd HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/hamr/ros
make launch 2>&1 | tee -i /tmp/isolette.log    # Ctrl-C after about 6 minutes; -i keeps tee writing
../../../bin/check_isolette.py /tmp/isolette.log
```
