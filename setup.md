# Setting Up the Environment for the HAMR ROS 2 Tutorials

*Draft. Steps marked "(to verify)" have not been checked in the VS Code window yet.*

The tutorials need:
- Ubuntu 24.04 with ROS 2 Jazzy (desktop), `colcon` and a C++ compiler;
- `rqt_graph` and a graphical desktop;
- [Sireum](https://sireum.org), which includes HAMR, with `SIREUM_HOME` set. For now it must be built from source (section 3);
- VS Code with the Sireum extensions (SysML v2 editing and HAMR commands) and a ROS 2 extension (C++ editing).

This page describes the quickest way to get all of these: a ready-made virtual machine image with Ubuntu, ROS 2 and VS Code, to which you add Sireum. Instructions for a native Ubuntu installation and for a Docker container will follow.

## 1. Get the Virtual Machine Image

The image runs Ubuntu 24.04 with ROS 2 Jazzy desktop, VS Code, Terminator and gnome-terminal, and runs in VMware: VMware Fusion on a Mac, VMware Workstation on Windows or Linux. There are two versions. Download the one that matches your computer's processor from its Google Drive folder:
- **amd64**, for Intel and AMD computers: [amd64 image](https://drive.google.com/drive/folders/1L4dJwqVEjbQ0xhfh7V7dmU1zATVVlhlC?usp=drive_link);
- **arm64**, for Apple Silicon Macs and other ARM computers: [arm64 image](https://drive.google.com/drive/folders/1_8WENy2vxfHA9Aw5Q8OXY5ejUUtqjsPQ?usp=drive_link).

The image is large. To import it:
1. Download the zip file from the folder, and unzip it. It contains a single file, the image (`.ova`).
2. In VMware, choose **File > Open...**, and select the `.ova` file.
3. Start the VM, and log in as user `ros2`, password `ros2`. The readme in each Drive folder has these details too.

Open a terminal in the VM. All the commands on this page run in the VM.

## 2. Set Up ROS 2 in Every Terminal

Every terminal that builds, runs or inspects the system needs the ROS 2 environment and a ROS domain ID. Add both to `~/.bashrc`, so that every new terminal gets them: Terminator, gnome-terminal, and the VS Code integrated terminal.

The commands below add a line to `~/.bashrc` only if it is not there yet, so you can run them again safely. To change a value later, edit `~/.bashrc` instead.

**Source ROS 2.** If `~/.bashrc` does not already source ROS 2, add it:

```bash
grep -q '^source /opt/ros/jazzy/setup.bash' ~/.bashrc || echo 'source /opt/ros/jazzy/setup.bash' >> ~/.bashrc
```

**Choose a ROS domain ID.** By default, every ROS 2 system uses domain 0, and its nodes discover the nodes on other machines of the local network that also use domain 0. On a shared network (a lab, a university), `ros2 node list` and `rqt_graph` would show other people's nodes, and other people's tools would see yours. To keep your system separate, choose a domain ID from 1 to 101 that nobody else on your network uses. If you are in a class, your instructor may assign the numbers. (A domain ID separates systems; it does not make them private or secure.) Add it after the line that sources ROS 2, replacing `42` with your number:

```bash
grep -q '^export ROS_DOMAIN_ID=' ~/.bashrc || echo 'export ROS_DOMAIN_ID=42' >> ~/.bashrc
```

Open a new terminal and check both:

```bash
echo $ROS_DISTRO $ROS_DOMAIN_ID
```

It should print `jazzy` and your number. Every process that should see your system must use the same domain ID. A terminal without it falls back to domain 0: it does not see your system, and may show other people's nodes instead.

## 3. Install Sireum

The tutorials use Sireum, which includes HAMR.

**For now, build Sireum from source.** The HAMR ROS 2 code generation these tutorials rely on is newer than the latest Sireum release (4.20261021.b1efad5d). Until a release includes it, build Sireum from its source repository. You need `git` and a network connection; the build downloads its own Java and Scala tools, and takes a while:

```bash
mkdir -p $HOME/Applications
git clone --recursive https://github.com/sireum/kekinian $HOME/Applications/Sireum
$HOME/Applications/Sireum/bin/build.cmd setup
```

*(Maintainer note: kekinian master has the needed ROS 2 codegen changes since kekinian 7f53cae1, which points to hamr/codegen 966b7c3b (data-port defaults, c7717255, and the compile-commands export) and runtime 66c8b111 (the `sireum setup vscode` fix). A clone of master, as above, gets them. Still to add: the build time and disk space measured on the VM.)*

To update a source build later:

```bash
cd $HOME/Applications/Sireum
git pull --recurse-submodules
bin/build.cmd setup
```

**Later, install a release instead.** Once a Sireum release includes the needed changes, this page will name it, and you will install it with the Linux "Installer script" command from the [Sireum Getting Started page](https://sireum.org/getting-started/). Don't use the current release (4.20261021.b1efad5d) for these tutorials. Note that the installer replaces whatever is in its target folder, including a source build.

**Set `SIREUM_HOME`.** Either way, add it to `~/.bashrc`, and open a new terminal:

```bash
grep -q '^export SIREUM_HOME=' ~/.bashrc || echo 'export SIREUM_HOME=$HOME/Applications/Sireum' >> ~/.bashrc
```

The tutorials call Sireum as `$SIREUM_HOME/bin/sireum`, so it does not need to be on your `PATH`.

**Check:**

```bash
$SIREUM_HOME/bin/sireum
```

It prints Sireum's banner, with the build number, and its list of modes, including `hamr`.

## 4. Set Up VS Code

The VM's VS Code needs:
- the Sireum extension and the Sireum SysML v2 extension (SysIDE), for editing the models and running HAMR type checking and code generation;
- a ROS 2 extension, for editing the C++ code.

If the VM's VS Code has Microsoft's ROS extension, which is deprecated (since July 2025), uninstall it first, so that two ROS extensions don't both run:

```bash
code --uninstall-extension ms-iot.vscode-ros
```

Sireum installs its extensions into an existing VS Code with one command, which can add other extensions too. With VS Code installed from Ubuntu's `code` package, as in the VM, its installation folder is `/usr/share/code`:

```bash
$SIREUM_HOME/bin/sireum setup vscode --existing-install /usr/share/code --vscode-marketplace --extensions Ranch-Hand-Robotics.rde-pack
```

It installs:
- the Sireum extension (`sireum.vscode-extension`) and the Sireum SysML v2 extension (`sireum.sysml-v2`);
- `Ranch-Hand-Robotics.rde-pack`, the Robotics Developer Environment, which brings the ROS 2 extension (`ranch-hand-robotics.rde-ros-2`) and a URDF editor. It replaces Microsoft's ROS extension.

Then quit VS Code completely (close all its windows). From now on, **start VS Code from a terminal** that has the settings of section 2 and 3, for example `code .` in the folder you want to open. VS Code then inherits the ROS 2 environment and `SIREUM_HOME`, which the extensions and the integrated terminal need. A VS Code that was already running keeps its old environment.

## 5. Check the Setup

Get the tutorials: clone the repository into your home folder. Then build and run the base project:

```bash
cd ~
git clone https://github.com/santoslab/hamr-ros2-tutorials.git
cd hamr-ros2-tutorials/HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/hamr/ros
make launch
```

After a few seconds, the four nodes log a message every second. Stop them with Ctrl-C.

Then check the editor (to verify):
- from a new terminal (which starts in your home folder), open the models with `code hamr-ros2-tutorials/HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/sysmlv2`, open `isolette-simple/Isolette.sysml`, and check that the SysML v2 syntax is highlighted. Open a single project like this, not the repository root: HAMR reads every SysML file in the open folders, and the root holds two projects, whose AADL libraries would be reported as duplicate definitions;
- run "HAMR SysML Type Check" from the command palette (type "HAMR" to find it). It should report no problems;
- open the project folder with `code hamr-ros2-tutorials/HAMR-SysMLv2-ROS2-Cpp-P-DP-Example`, after the `make launch` above has built it, and open one of the C++ files in `hamr/ros/src/isolette_cpp_pkg/src/user_code/`: the `#include` lines are not underlined, including those of the generated message headers, and code completion works for `rclcpp`. The C/C++ extension reads the include paths from `hamr/ros/build/compile_commands.json`, which every build writes; the project's `.vscode/settings.json` points it there, and limits the extension's symbol index (`.vscode/browse.vc.db`) to the workspace's `src` folder, instead of all of `/usr/include`, which would take about 1 GB. If you open another folder, or before the first build, the `#include` lines of the message headers are underlined, but the code still builds.

You are ready to start [Part 1 of the tutorial](HAMR-SysMLv2-ROS2-Tutorials-Exercises/Ex-Simple-Isolette-ROS2-add-DT/01-Ex-Simple-Isolette-ROS2-add-Display-Temp-model.md).
