# HAMR Exercise: Adding a Display Temperature to a ROS 2 System (Part 1 - SysMLv2 model)

**Purpose**: This exercise introduces the basics of HAMR SysMLv2 models and how to work with them in VS Code. You start from a model of the Simple Isolette system and:
 - open an existing HAMR SysMLv2 model;
 - navigate the model's files;
 - change the model by adding new ports and connections;
 - run the HAMR type checker to check that the model is well-formed.

Your changes add ports that let the Thermostat send the current temperature to the Operator Interface, which shows it on its display. The display is simulated, so you won't do any UI programming.

The starting files also include a complete ROS 2 C++ implementation of the system. In Part 2, you rerun HAMR code generation to update that implementation with the infrastructure code for the new ports. Then you add application logic to the Thermostat and Operator Interface nodes to provide the new display function, run the system, and watch the new data flow with the ROS 2 tools.

This exercise is the ROS 2 counterpart of the HAMR SysMLv2/Rust exercise [Adding a Display Temperature](https://github.com/santoslab/hamr-tutorials/blob/main/HAMR-SysMLv2-Rust-Tutorials-Exercises/Ex-Simple-Isolette-add-DT/01-Ex-Simple-Isolette-add-Display-Temp-model.md) in `hamr-tutorials`. The model changes are identical. What differs is the code generation target (ROS 2 nodes written in C++, instead of Rust components on the seL4 microkernel), and with it the application code and how you check it.

## Prerequisites and Resources

### Lectures/Documentation

Before working through this exercise, you should have gone through the following HAMR lectures, or read the equivalent [documentation](https://hamr.sireum.org/hamr-doc/):

* HAMR Overview - Overall Concepts and Modeling
* HAMR Semantic Concepts and Architecture Building Blocks
* HAMR CodeIVE for SysMLv2 (working with SysMLv2 models for HAMR)

Some familiarity with ROS 2 helps in Part 2: nodes, topics, publishers and subscribers, `colcon`, and `ros2 launch`. The ROS 2 [Beginner: CLI tools](https://docs.ros.org/en/jazzy/Tutorials/Beginner-CLI-Tools.html) tutorials cover enough.

### Environment

You need:
- ROS 2 Jazzy (desktop), installed in `/opt/ros/jazzy`, with `colcon` and a C++ compiler;
- `rqt_graph` and a graphical desktop, for one activity in Part 2;
- Sireum (for now built from source), with `SIREUM_HOME` set;
- VS Code with the Sireum extension.

The [setup page](../../setup.md) (*draft*) describes how to get all of these, starting from a Jazzy VM image.

### Using a Git Repository

Create your own git repository to hold your work. Then you can easily see the changes that you make and the changes that HAMR makes to the system. These instructions assume that you have such a repository. If you choose not to use one, skip the parts of the exercise about committing and viewing results in git.

## Exercise Overview

This exercise is based on the "Simple Isolette" system used in a number of other HAMR tutorials and examples. The starting files (SysMLv2 models and a ROS 2 C++ implementation) provide a simple implementation of this idealized system. The starting system has the following HAMR architecture.

![Simple Isolette (before refactoring)](images/simple-isolette-before.png)

The system controls the air temperature in an infant incubator called the "Isolette".

* **The OperatorInterface** is the caregiver's (nurse's) user interface. The caregiver enters a desired air temperature range for the Isolette, and the OperatorInterface sends the range (a lower bound and an upper bound, in one structure) to the Thermostat. It is a mock component that uses a simple simulation to generate temperature ranges.
* **The TempSensor** senses the air temperature in the Isolette and sends it to the Thermostat. It is a mock component that simulates the air temperature: the air warms by 0.25 °F per second while the heater is on and cools while it is off.
* **The Thermostat** compares the current temperature with the desired range and sends an On/Off command to the heat source. It is a fully implemented, though simple, component that implements the typical "control laws" of a thermostat. In the model, these laws are formalized as GUMBO contracts. HAMR's ROS 2 code generator does not translate GUMBO contracts, so they are not used in this exercise, but they are still worth reading. The C++ Thermostat checks the contracts' assumptions about its inputs at run time.
* **The HeatSource** controls the heating element. A full system would have a driver for the hardware interface of the heating element (and one for the temperature sensor). In this implementation, the interaction with the driver is mocked up.

Each of the four threads is wrapped in a Process component. On the seL4 platform, each process becomes a separate protection domain. On the ROS 2 platform, HAMR generates one ROS 2 node per thread, running as its own operating-system process. Each node is named `<process instance>_<thread instance>`, for example `thermostat_thermostat`. Each port connection becomes a ROS 2 topic.

In the current architecture, the caregiver has entered a desired temperature range but has no way to see the current temperature in the Isolette, which is a safety issue.

Your task in this exercise is to change the architecture so that the Thermostat forwards the current temperature to the Operator Interface, which shows it to the caregiver. We call this information the "display temperature".

The figure below shows the architecture of the updated system. In Part 1, you change the SysMLv2 models to produce this architecture. In Part 2, you update the C++ implementation to provide the matching behavior.

![Simple Isolette (after refactoring)](images/simple-isolette-after.png)

The updated architecture adds four ports, which carry the communication across all the thread and process boundaries, and three connections. You add these to the SysMLv2 model in Part 1.

## Starting Files

The starting project (the SysMLv2 models and the ROS 2 C++ implementation) is in the folder [`HAMR-SysMLv2-ROS2-Cpp-P-DP-Example`](../../HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/) of this repository. Instead of cloning or downloading the whole repository, you can also download just this folder as a [zip file](../../zips/HAMR-SysMLv2-ROS2-Cpp-P-DP-Example.zip). Copy this folder (the *folder* itself, not just its contents) into your personal git repository. In these instructions, the *project folder* is your copy of this folder, and paths are relative to it unless they say otherwise. If your copy of `hamr/ros` contains `build`, `install` or `log` folders (left by an earlier build), delete them. Then, before your first commit, add these lines to your repository's `.gitignore` (create it if needed), so that the build outputs you produce in Part 2 stay out of git:

```
**/hamr/ros/build/
**/hamr/ros/install/
**/hamr/ros/log/
```

The folder contains:
- `sysmlv2/`: the SysMLv2 models (`isolette-simple/`, where all the files you edit in Part 1 are), the AADL libraries the models use (`aadl-lib/`), and `bin/run-hamr.cmd`, a script that runs HAMR code generation;
- `hamr/ros/`: the ROS 2 colcon workspace that HAMR generated from the models, with the C++ application code already filled in;
- `requirements/`: the system's requirements.

Open the `sysmlv2` subfolder in VS Code to work on Part 1 (for example, `code sysmlv2` in the project folder). Opening the whole project folder also works.

**Open only one project.** HAMR's type checking and code generation read every SysML file in the folders open in VS Code. If the open folder contains more than one project (for example, the root of this tutorial repository, which holds both the starting project and the solution), HAMR finds each project's copy of the AADL libraries and reports their definitions as duplicates. Open a single project's folder, or its `sysmlv2` folder, instead.

Use VS Code to make the changes below to the model and to run the HAMR type checker.

As you work, you may consult the documentation on SysMLv2 and the CodeIVE in the [HAMR documentation](https://hamr.sireum.org/hamr-doc/).

## Solution Files

The completed models and code from Parts 1 and 2 of this exercise are in the folder [`HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution`](../../HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution) of this repository, or in this [zip file](../../zips/HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution.zip). Try each activity on your own first, then compare your result with the solution. Before you start Part 2, check your updated SysML files against the solution's: code generation in Part 2 depends on them.

The [solution video for the Rust version of Part 1](https://drive.google.com/file/d/1GzoQmxeQd72UV8O71Yg7af8jNdXG9dVL/view?usp=sharing) is a useful guide to the model edits, which are the same here. The editor and the platform setup in the video differ.

## Activity 0 - Commit the Starting Files to a Git Repository

To understand what HAMR does for you (and its benefits), it helps to see, as file diffs, which changes to the models and code you make yourself and which ones HAMR makes for you.

* **Task:** After copying the starting files and adding the `.gitignore` lines as described above, commit them to your personal git repository (and push, if it has a remote).

## Activity 1 - Add Ports to the Operator Interface Thread and Process

* **Task:** In `Isolette_Software.sysml`, add an input data port `display_temp` of type `Temp` (already declared in the model) to the operator interface thread. The port receives the temperature to show on the operator interface. The intent is that on each activation, the operator interface reads the `display_temp` port and puts its value on the display.

* **Task:** Add a similar port to the `OperatorInterface_Process` component in `Isolette.sysml`.

Note: on the ROS 2 platform, the thread port declaration gives the operator interface's application code a `get_display_temp` API call. The process port declaration describes the process boundary that the data crosses. On seL4, this boundary is a protection domain with read access to a shared memory region. On ROS 2, it is the node's subscription to a topic.

## Activity 2 - Add Ports to the Thermostat Thread and Process

* **Task:** In `Isolette_Software.sysml`, add an output data port `display_temp` to the thermostat thread. The port sends the temperature to show on the operator interface. The intent is that on each activation, the thermostat forwards the `current_temp` input from the temperature sensor through the `display_temp` output port to the operator interface.

* **Task:** Add a similar port to the `Thermostat_Process` component in `Isolette.sysml`.

Note: on the ROS 2 platform, the thread port declaration gives the thermostat's application code a `put_display_temp` API call, which publishes on the topic.

## Activity 3 - Make Connections Between the New Ports

* **Task:** In `OperatorInterface_Process`, add an internal connection from the process's `display_temp` input port to the input port of the contained operator interface thread. You can name the connection something like `dt`, short for "display temp".

* **Task:** In `Thermostat_Process`, add an internal connection from the `display_temp` output port of the contained thermostat thread to the output port of the `Thermostat_Process`.

* **Task:** In `Isolette_System`, add a connection from the `display_temp` output port of the `Thermostat_Process` instance `thermostat` to the input port of the `OperatorInterface_Process` instance `operator_interface`.

Note: on the ROS 2 platform, the three connections together form one path from the thermostat's `put_display_temp` call to the operator interface's `get_display_temp` call. HAMR generates a single topic for that path, named after the port at its end: `operator_interface_operator_interface_display_temp`. On seL4, the same path is a one-way channel between two protection domains through a shared memory region.

## Activity 4 - Run HAMR Type Check on the Models

* **Task:** Save your model files. Then, in VS Code, run the "HAMR SysML Type Check" command from the command palette (type "HAMR" to find it) to check that the models are well-formed before code generation. Make sure that no problems are reported.

You can also run the type checker from a terminal, in the `sysmlv2` folder:

```
$SIREUM_HOME/bin/sireum hamr sysml tipe --sourcepath .
```

It ends with:

```
Well-formed!
```

## Activity 5 - Commit the Completed Model Files

* **Task:** Commit the file changes to your git repository (and push, if it has a remote), with a commit message such as "Simple Isolette add DT - Part 1 - Models completed". So far the only changes should be in `sysmlv2/isolette-simple/Isolette.sysml` and `sysmlv2/isolette-simple/Isolette_Software.sysml`. Use `git diff` (or a git application) to view the changes. Leaving comments aside, you added 7 lines: 4 port declarations and 3 connections. The solution also adds a comment line above each.

Part 2 starts from these models: [Adding a Display Temperature to a ROS 2 System (Part 2 - ROS 2 C++ code)](02-Ex-Simple-Isolette-ROS2-add-Display-Temp-code.md).
