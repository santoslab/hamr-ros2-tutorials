#include "isolette_cpp_pkg/base_headers/operator_interface_operator_interface_base_src.hpp"

// Content between markers will be preserved if codegen is rerun

class operator_interface_operator_interface : public operator_interface_operator_interface_base
{
public:
    operator_interface_operator_interface();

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
    // Set-point simulation state (mirrors the Rust component)
    int32_t lower_desired_temp = 98;
    int32_t upper_desired_temp = 101;
    int32_t lower_desired_temp_trajectory = -1;
    int32_t upper_desired_temp_trajectory = 1;
    int32_t activations_until_update = 5;
    // Simulated temperature display on the operator interface screen
    int32_t temp_on_display = 98;
    int64_t dispatch = 0;

    // Additions within these tags will be preserved when re-running Codegen
};
