cmake_minimum_required(VERSION 3.8)
project(isolette_cpp_pkg)

# Content between markers will be preserved if codegen is rerun

# Export compile commands (build/isolette_cpp_pkg/compile_commands.json with colcon's default
# layout) for editors' include paths, unless the build sets CMAKE_EXPORT_COMPILE_COMMANDS itself
if("${CMAKE_EXPORT_COMPILE_COMMANDS}" STREQUAL "")
    set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
endif()

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(isolette_cpp_pkg_interfaces REQUIRED)

# Additions within these tags will be preserved when re-running Codegen

# Additions within these tags will be preserved when re-running Codegen

include_directories(include)

add_executable(temp_sensor_temp_sensor_exe src/base_code/temp_sensor_temp_sensor_runner.cpp src/user_code/temp_sensor_temp_sensor_src.cpp src/base_code/temp_sensor_temp_sensor_base_src.cpp src/base_code/enum_converter.cpp)
ament_target_dependencies(temp_sensor_temp_sensor_exe rclcpp isolette_cpp_pkg_interfaces)

add_executable(operator_interface_operator_interface_exe src/base_code/operator_interface_operator_interface_runner.cpp src/user_code/operator_interface_operator_interface_src.cpp src/base_code/operator_interface_operator_interface_base_src.cpp src/base_code/enum_converter.cpp)
ament_target_dependencies(operator_interface_operator_interface_exe rclcpp isolette_cpp_pkg_interfaces)

add_executable(thermostat_thermostat_exe src/base_code/thermostat_thermostat_runner.cpp src/user_code/thermostat_thermostat_src.cpp src/base_code/thermostat_thermostat_base_src.cpp src/base_code/enum_converter.cpp)
ament_target_dependencies(thermostat_thermostat_exe rclcpp isolette_cpp_pkg_interfaces)

add_executable(heat_source_heat_source_exe src/base_code/heat_source_heat_source_runner.cpp src/user_code/heat_source_heat_source_src.cpp src/base_code/heat_source_heat_source_base_src.cpp src/base_code/enum_converter.cpp)
ament_target_dependencies(heat_source_heat_source_exe rclcpp isolette_cpp_pkg_interfaces)

install(TARGETS
    temp_sensor_temp_sensor_exe
    operator_interface_operator_interface_exe
    thermostat_thermostat_exe
    heat_source_heat_source_exe
    DESTINATION lib/${PROJECT_NAME}
)

ament_package()
