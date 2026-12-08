# Content between markers will be preserved if codegen is rerun

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

# LAUNCH PREAMBLE - additions within these tags will be preserved when re-running Codegen
# Add imports and helper functions here, e.g.
#     from launch.actions import TimerAction
#
#     def delayed(action, seconds):
#         return TimerAction(period=float(seconds), actions=[action])
# LAUNCH PREAMBLE - additions within these tags will be preserved when re-running Codegen


def generate_launch_description():
    ld = LaunchDescription()

    # LAUNCH ARGUMENTS - additions within these tags will be preserved when re-running Codegen
    # Declare launch arguments here, e.g.
    #     log_file = LaunchConfiguration("log_file")
    #     ld.add_action(DeclareLaunchArgument("log_file", default_value="uros-demo.txt"))
    # then reference them from a node's config block:
    #     parameters=[{"log_file_name": log_file}],
    # LAUNCH ARGUMENTS - additions within these tags will be preserved when re-running Codegen

    temp_sensor_temp_sensor_node = Node(
        package="isolette_cpp_pkg",
        executable="temp_sensor_temp_sensor_exe",
        # LAUNCH CONFIG temp_sensor_temp_sensor - additions within these tags will be preserved when re-running Codegen
        # LAUNCH CONFIG temp_sensor_temp_sensor - additions within these tags will be preserved when re-running Codegen
    )
    # LAUNCH OVERRIDE temp_sensor_temp_sensor - additions within these tags will be preserved when re-running Codegen
    # Rebind temp_sensor_temp_sensor_node here to replace the declaration above, e.g.
    #     temp_sensor_temp_sensor_node = Node(package="...", executable="...")
    # LAUNCH OVERRIDE temp_sensor_temp_sensor - additions within these tags will be preserved when re-running Codegen
    ld.add_action(temp_sensor_temp_sensor_node)

    operator_interface_operator_interface_node = Node(
        package="isolette_cpp_pkg",
        executable="operator_interface_operator_interface_exe",
        # LAUNCH CONFIG operator_interface_operator_interface - additions within these tags will be preserved when re-running Codegen
        # LAUNCH CONFIG operator_interface_operator_interface - additions within these tags will be preserved when re-running Codegen
    )
    # LAUNCH OVERRIDE operator_interface_operator_interface - additions within these tags will be preserved when re-running Codegen
    # Rebind operator_interface_operator_interface_node here to replace the declaration above, e.g.
    #     operator_interface_operator_interface_node = Node(package="...", executable="...")
    # LAUNCH OVERRIDE operator_interface_operator_interface - additions within these tags will be preserved when re-running Codegen
    ld.add_action(operator_interface_operator_interface_node)

    thermostat_thermostat_node = Node(
        package="isolette_cpp_pkg",
        executable="thermostat_thermostat_exe",
        # LAUNCH CONFIG thermostat_thermostat - additions within these tags will be preserved when re-running Codegen
        # LAUNCH CONFIG thermostat_thermostat - additions within these tags will be preserved when re-running Codegen
    )
    # LAUNCH OVERRIDE thermostat_thermostat - additions within these tags will be preserved when re-running Codegen
    # Rebind thermostat_thermostat_node here to replace the declaration above, e.g.
    #     thermostat_thermostat_node = Node(package="...", executable="...")
    # LAUNCH OVERRIDE thermostat_thermostat - additions within these tags will be preserved when re-running Codegen
    ld.add_action(thermostat_thermostat_node)

    heat_source_heat_source_node = Node(
        package="isolette_cpp_pkg",
        executable="heat_source_heat_source_exe",
        # LAUNCH CONFIG heat_source_heat_source - additions within these tags will be preserved when re-running Codegen
        # LAUNCH CONFIG heat_source_heat_source - additions within these tags will be preserved when re-running Codegen
    )
    # LAUNCH OVERRIDE heat_source_heat_source - additions within these tags will be preserved when re-running Codegen
    # Rebind heat_source_heat_source_node here to replace the declaration above, e.g.
    #     heat_source_heat_source_node = Node(package="...", executable="...")
    # LAUNCH OVERRIDE heat_source_heat_source - additions within these tags will be preserved when re-running Codegen
    ld.add_action(heat_source_heat_source_node)

    return ld
