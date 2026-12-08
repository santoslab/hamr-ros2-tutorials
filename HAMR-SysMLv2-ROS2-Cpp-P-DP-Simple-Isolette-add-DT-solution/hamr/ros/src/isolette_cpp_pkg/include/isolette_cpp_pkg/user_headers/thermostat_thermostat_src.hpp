#include "isolette_cpp_pkg/base_headers/thermostat_thermostat_base_src.hpp"

// Content between markers will be preserved if codegen is rerun

class thermostat_thermostat : public thermostat_thermostat_base
{
public:
    thermostat_thermostat();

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
    // Thermostat state (mirrors the Rust component's lastCmd)
    uint8_t lastCmd = isolette_cpp_pkg_interfaces::msg::OnOff::ON_OFF_OFF;
    int64_t dispatch = 0;
    // Display Temperature: set once the first in-range sensor reading has arrived
    bool sensorSeen = false;

    // Additions within these tags will be preserved when re-running Codegen
};
