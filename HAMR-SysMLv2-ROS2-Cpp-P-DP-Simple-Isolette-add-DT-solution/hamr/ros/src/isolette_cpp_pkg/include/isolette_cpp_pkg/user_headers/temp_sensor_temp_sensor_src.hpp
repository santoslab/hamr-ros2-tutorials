#include "isolette_cpp_pkg/base_headers/temp_sensor_temp_sensor_base_src.hpp"

// Content between markers will be preserved if codegen is rerun

class temp_sensor_temp_sensor : public temp_sensor_temp_sensor_base
{
public:
    temp_sensor_temp_sensor();

private:
    //=================================================
    //  I n i t i a l i z e    E n t r y    P o i n t
    //=================================================
    void initialize();

    //=================================================
    //  C o m p u t e    E n t r y    P o i n t
    //=================================================
    void timeTriggered();

    //=================================================
    //  Include any additional declarations here
    //=================================================
    // Additions within these tags will be preserved when re-running Codegen
    // ENVIRONMENT SIMULATION, not system software (see temp_sensor_temp_sensor_src.cpp).
    // Air temperature in quarter degrees F (400 = 100.00 F), so the 0.25 F steps are exact.
    int64_t quarterDegrees = 400;
    int64_t dispatch = 0;
    // Latest heater command seen on the heat-control topic; read by the timer thread and
    // written by the subscription callback, which can run on another executor thread.
    std::atomic<bool> heaterOn{false};
    rclcpp::Subscription<isolette_cpp_pkg_interfaces::msg::OnOff>::SharedPtr heaterPeek_;

    // Additions within these tags will be preserved when re-running Codegen
};
