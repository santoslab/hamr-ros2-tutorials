// Needed by the member declarations in the user header
#include <atomic>
#include "isolette_cpp_pkg_interfaces/msg/on_off.hpp"

#include "isolette_cpp_pkg/user_headers/temp_sensor_temp_sensor_src.hpp"
#include "isolette_cpp_pkg/base_headers/enum_converter.hpp"

#include <chrono>

// This file will not be overwritten if HAMR codegen is rerun

// ENVIRONMENT SIMULATION, NOT SYSTEM SOFTWARE.
//
// The Rust sensor (temp_sensor_temp_sensor_app.rs) is open-loop: a triangle
// wave 96 -> 103 -> 96 that never looks at the heater, because each seL4
// partition can use only the modeled channels. This sensor closes the loop so
// that a run shows whether the thermostat keeps the temperature safe: it peeks
// at the heater-command topic (one extra subscription, not in the model, which
// shows up as an extra edge in rqt_graph), and the air warms while the heater
// is on and cools while it is off.
//
// Rate 0.25 F per 1 s dispatch, starting at 100 F; see the tutorial design
// (section 5.3) for why these values keep the temperature within 95..104.

namespace {
    using OnOff = isolette_cpp_pkg_interfaces::msg::OnOff;
    using Temp = isolette_cpp_pkg_interfaces::msg::Temp;

    // The heater-command topic the thermostat publishes to (from the generated code)
    constexpr const char *HeatControlTopic = "heat_source_heat_source_heat_control";

    long long monoNs() {
        return std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now().time_since_epoch()).count();
    }

    // Round half up to whole degrees: floor(x + 0.5), with x = q / 4 and q >= 0
    int32_t publishedDegrees(int64_t q) {
        return static_cast<int32_t>((q + 2) / 4);
    }

    Temp toTemp(int32_t degrees) {
        Temp t;
        t.degrees.data = degrees;
        return t;
    }
}

//=================================================
//  I n i t i a l i z e    E n t r y    P o i n t
//=================================================
void temp_sensor_temp_sensor::initialize()
{
    LOG_INFO("Initialize Entry Point invoked");

    quarterDegrees = 400;  // 100.00 F, the middle of the safe range
    heaterOn = false;      // assume Off until the first command arrives (REQ_THERM_1)

    // The peek: an extra subscription to the thermostat's heater command.
    // Same QoS depth as the generated publisher.
    heaterPeek_ = this->create_subscription<OnOff>(
        HeatControlTopic, 1,
        [this](const OnOff::SharedPtr msg) {
            heaterOn = (msg->on_off == OnOff::ON_OFF_ONN);
        });

    put_current_temp(toTemp(publishedDegrees(quarterDegrees)));
}

//=================================================
//  C o m p u t e    E n t r y    P o i n t
//=================================================
void temp_sensor_temp_sensor::timeTriggered()
{
    dispatch++;

    const bool on = heaterOn;
    quarterDegrees += on ? 1 : -1;  // +/- 0.25 F
    const int32_t published = publishedDegrees(quarterDegrees);
    put_current_temp(toTemp(published));

    LOG_INFO("REC dispatch=%lld mono_ns=%lld x=%.2f pub=%d heat=%s",
             static_cast<long long>(dispatch), monoNs(),
             static_cast<double>(quarterDegrees) / 4.0, published, on ? "On" : "Off");
}
