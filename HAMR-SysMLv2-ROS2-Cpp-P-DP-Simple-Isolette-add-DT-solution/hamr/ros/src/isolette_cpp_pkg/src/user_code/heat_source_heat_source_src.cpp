#include "isolette_cpp_pkg/user_headers/heat_source_heat_source_src.hpp"
#include "isolette_cpp_pkg/base_headers/enum_converter.hpp"

// This file will not be overwritten if HAMR codegen is rerun

// Port of the Rust heat source (heat_source_heat_source_app.rs): a mock that logs
// the heater state it is commanded to.

namespace {
    using OnOff = isolette_cpp_pkg_interfaces::msg::OnOff;
}

//=================================================
//  I n i t i a l i z e    E n t r y    P o i n t
//=================================================
void heat_source_heat_source::initialize()
{
    LOG_INFO("Initialize Entry Point invoked");

    heater_state = OnOff::ON_OFF_OFF;

    // The generated default for heat_control is a default-constructed OnOff, whose
    // value 0 is ON_OFF_ONN. Override it so that the heater reads Off until the
    // thermostat's first command arrives.
    OnOff off;
    off.on_off = OnOff::ON_OFF_OFF;
    init_heat_control(off);
}

//=================================================
//  C o m p u t e    E n t r y    P o i n t
//=================================================
void heat_source_heat_source::timeTriggered()
{
    heater_state = get_heat_control()->on_off;
    LOG_INFO("Heater state: %s", heater_state == OnOff::ON_OFF_ONN ? "On" : "Off");
}
