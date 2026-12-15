#include "module.hpp"
#include <cassert>
using namespace outdoor;
int main() {
    assert(!linkedTable(0x7B1C68) && !linkedTable(0x7B1C70));
    assert(!linkedMethod(0xE1A04000) && !linkedMethod(0x7B1C68));
    assert(!linkedTable(0) && !linkedMethod(0));
    assert(linkedTable(0xB99000+0x2ACCC+8));
    assert(linkedMethod(0x520668));
    assert(dllBytes(originalInstruction)+originalNet==0x3CD800);
    assert(0x400A8+transfer >= fileBytes+4096);
    uint32_t dll=originalInstruction, net=originalNet;
    bool busy=true, fail=true;
    auto match=[&](uint32_t addr,uint32_t word) {
        if (addr==dllSite) return word==dll;
        if (addr==netSite) return word==net;
        if (addr==0x952CB4) return !busy;
        return true;
    };
    auto write=[&](uint32_t addr,uint32_t word) {
        if (addr==netSite) net=word;
        else if (!fail) dll=word;
        assert(dllBytes(dll)+net<=0x3CD800);
    };
    assert(!reserveModules(match,write));
    busy=false;
    assert(!reserveModules(match,write));
    assert(dll==originalInstruction && net==originalNet);
    fail=false;
    assert(reserveModules(match,write));
    assert(dll==expandedInstruction && net==adjustedNet);
    assert(!reserveModules(match,write));
}
