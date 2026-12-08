#include "isolette_cpp_pkg/user_headers/thermostat_thermostat_src.hpp"
#include "isolette_cpp_pkg/base_headers/enum_converter.hpp"

#include <chrono>

// This file will not be overwritten if HAMR codegen is rerun

// Port of the Rust thermostat (HAMR-SysMLv2-Rust-seL4-P-DP-Example,
// thermostat_thermostat_app.rs). The control law is the model's GUMBO
// requirements REQ_THERM_1 to REQ_THERM_4.
//
// One addition: the thermostat checks its GUMBO assumptions on every dispatch.
// In Microkit every initialize entry point runs before any compute, so the Rust
// thermostat's first compute sees valid inputs. ROS has no such phase: until
// DDS discovery delivers the first messages, the incoming data ports hold their
// generated defaults (temperature 0, set points 0/0). While the assumptions do
// not hold, the thermostat keeps its last command.

namespace {
    using OnOff = isolette_cpp_pkg_interfaces::msg::OnOff;

    // Initial value for the display temperature (as in the Rust solution)
    constexpr int32_t initial_display_temp_degrees = 98;

    // GUMBO: Temp_Lower_Bound() and Temp_Upper_Bound()
    constexpr int32_t Temp_Lower_Bound = 95;
    constexpr int32_t Temp_Upper_Bound = 104;

    const char *onOffName(uint8_t v) {
        return v == OnOff::ON_OFF_ONN ? "On" : "Off";
    }

    long long monoNs() {
        return std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now().time_since_epoch()).count();
    }

    bool inRange(int32_t t) {
        return Temp_Lower_Bound <= t && t <= Temp_Upper_Bound;
    }
}

//=================================================
//  I n i t i a l i z e    E n t r y    P o i n t
//=================================================
void thermostat_thermostat::initialize()
{
    LOG_INFO("Initialize Entry Point invoked");

    // REQ_THERM_1: the heat is initially Off
    lastCmd = OnOff::ON_OFF_OFF;
    OnOff cmd;
    cmd.on_off = lastCmd;
    put_heat_control(cmd);

    // Display Temperature: initialize the display
    isolette_cpp_pkg_interfaces::msg::Temp display;
    display.degrees.data = initial_display_temp_degrees;
    put_display_temp(display);

    // The incoming data ports keep their generated defaults until the first
    // messages arrive; the assumption check in timeTriggered handles them.

    LOG_INFO("REC init mono_ns=%lld cmd=%s", monoNs(), onOffName(cmd.on_off));
}

//=================================================
//  C o m p u t e    E n t r y    P o i n t
//=================================================
void thermostat_thermostat::timeTriggered()
{
    dispatch++;

    const auto current = get_current_temp();
    const int32_t currentTemp = current->degrees.data;
    const auto desired = get_desired_temp();
    const int32_t lower = desired->lower.degrees.data;
    const int32_t upper = desired->upper.degrees.data;

    // GUMBO assumptions: ASSM_CT_Range, ASSM_LDT_LE_UDT, and set points in range
    const bool assumptionsHold =
        inRange(currentTemp) && inRange(lower) && inRange(upper) && lower <= upper;

    const uint8_t before = lastCmd;
    uint8_t currentCmd = lastCmd;
    if (assumptionsHold) {
        if (currentTemp > upper) {
            currentCmd = OnOff::ON_OFF_OFF;   // REQ_THERM_3
        } else if (currentTemp < lower) {
            currentCmd = OnOff::ON_OFF_ONN;   // REQ_THERM_2
        }                                     // REQ_THERM_4: otherwise unchanged
    } else {
        LOG_WARN("assumption not met: current_temp=%d lower=%d upper=%d; keeping %s",
                 currentTemp, lower, upper, onOffName(lastCmd));
    }

    OnOff cmd;
    cmd.on_off = currentCmd;
    put_heat_control(cmd);
    lastCmd = currentCmd;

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

    LOG_INFO("REC dispatch=%lld mono_ns=%lld ct=%d lower=%d upper=%d last=%s cmd=%s assm=%s",
             static_cast<long long>(dispatch), monoNs(), currentTemp, lower, upper,
             onOffName(before), onOffName(currentCmd), assumptionsHold ? "ok" : "not_met");
}
