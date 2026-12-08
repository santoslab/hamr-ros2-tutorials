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

    LOG_INFO("REC dispatch=%lld mono_ns=%lld lower=%d upper=%d",
             static_cast<long long>(dispatch), monoNs(), lower_desired_temp, upper_desired_temp);
}
