#include "isolette_cpp_pkg/user_headers/operator_interface_operator_interface_src.hpp"
#include "isolette_cpp_pkg/base_headers/enum_converter.hpp"

#include <chrono>

// This file will not be overwritten if HAMR codegen is rerun

// Port of the Rust operator interface (operator_interface_operator_interface_app.rs):
// a set-point simulation that moves the lower set point between 97 and 99 and the
// upper one between 99 and 102, one step every 6th dispatch.
//
// Divergence from Rust: at the upper trajectory's lower bound the Rust code assigns
// the set point (`self.upper_desired_temp = 1`) instead of the trajectory. This port
// implements the intended reversal (`upper_desired_temp_trajectory = 1`).

namespace {
    using SetPoints = isolette_cpp_pkg_interfaces::msg::SetPoints;
    using Temp = isolette_cpp_pkg_interfaces::msg::Temp;

    // Initial value of the simulated temperature display (as in the Rust solution)
    constexpr int32_t initial_display_temp_degrees = 98;

    long long monoNs() {
        return std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now().time_since_epoch()).count();
    }

    SetPoints toSetPoints(int32_t lower, int32_t upper) {
        SetPoints sp;
        sp.lower.degrees.data = lower;
        sp.upper.degrees.data = upper;
        return sp;
    }
}

//=================================================
//  I n i t i a l i z e    E n t r y    P o i n t
//=================================================
void operator_interface_operator_interface::initialize()
{
    LOG_INFO("Initialize Entry Point invoked");

    lower_desired_temp = 98;
    upper_desired_temp = 101;
    lower_desired_temp_trajectory = -1;
    upper_desired_temp_trajectory = 1;
    activations_until_update = 5;
    put_desired_temp(toSetPoints(lower_desired_temp, upper_desired_temp));

    // Display Temperature: the display starts at 98. The generated default for the
    // display_temp input is 0; override it so that the display reads 98 until the
    // thermostat's first value arrives.
    temp_on_display = initial_display_temp_degrees;
    Temp initial;
    initial.degrees.data = initial_display_temp_degrees;
    init_display_temp(initial);
}

//=================================================
//  C o m p u t e    E n t r y    P o i n t
//=================================================
void operator_interface_operator_interface::timeTriggered()
{
    dispatch++;

    if (activations_until_update > 0) {
        activations_until_update = activations_until_update - 1;
    } else {
        lower_desired_temp = lower_desired_temp + lower_desired_temp_trajectory;
        if (lower_desired_temp >= 99) {
            lower_desired_temp_trajectory = -1;
        } else if (lower_desired_temp <= 97) {
            lower_desired_temp_trajectory = 1;
        }
        upper_desired_temp = upper_desired_temp + upper_desired_temp_trajectory;
        if (upper_desired_temp >= 102) {
            upper_desired_temp_trajectory = -1;
        } else if (upper_desired_temp <= 99) {
            upper_desired_temp_trajectory = 1;  // the Rust code has `upper_desired_temp = 1` here
        }
        activations_until_update = 5;
    }

    put_desired_temp(toSetPoints(lower_desired_temp, upper_desired_temp));

    // Display Temperature: simulate output to the operator's screen
    temp_on_display = get_display_temp()->degrees.data;
    LOG_INFO("Temp on Display: %d", temp_on_display);

    LOG_INFO("REC dispatch=%lld mono_ns=%lld lower=%d upper=%d display=%d",
             static_cast<long long>(dispatch), monoNs(), lower_desired_temp, upper_desired_temp,
             temp_on_display);
}
