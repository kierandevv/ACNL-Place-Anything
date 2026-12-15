#include "module.hpp"
#include <cassert>
using namespace outdoor;
int main() {
    assert(!linkedTable(0x7B1C68) && !linkedTable(0x7B1C70));
    assert(!linkedMethod(0xE1A04000) && !linkedMethod(0x7B1C68));
    assert(!linkedTable(0) && !linkedMethod(0));
    assert(linkedTable(0xB99000+0x2ACCC+8));
    assert(linkedMethod(0x520668));
    assert(useStageBuffer(true,0x727446,4096,0x148000));
    assert(!useStageBuffer(true,0x727446,4096,0x147FFF));
    assert(!useStageBuffer(false,0x727446,4096,0x200000));
    assert(!useStageBuffer(true,0x7268744F,4096,0x200000));
}
