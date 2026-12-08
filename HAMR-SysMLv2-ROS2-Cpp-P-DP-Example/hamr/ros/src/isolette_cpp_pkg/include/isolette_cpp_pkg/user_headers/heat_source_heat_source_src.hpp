#include "isolette_cpp_pkg/base_headers/heat_source_heat_source_base_src.hpp"

// Content between markers will be preserved if codegen is rerun

class heat_source_heat_source : public heat_source_heat_source_base
{
public:
    heat_source_heat_source();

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
    // Heater simulation state (mirrors the Rust component)
    uint8_t heater_state = isolette_cpp_pkg_interfaces::msg::OnOff::ON_OFF_OFF;

    // Additions within these tags will be preserved when re-running Codegen
};
