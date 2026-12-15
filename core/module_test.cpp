#include "module.hpp"
#include <cassert>
using namespace outdoor;
int main() {
    assert(villageSound(0x200016,0,true,0x180000));
    assert(!villageSound(0x200016,0,true,0x17FFFF));
    assert(!villageSound(0x200016,0,false,0x180000));
    assert(!villageSound(0x200016,3,true,0x180000));
    assert(!villageSound(0x26,0,true,0x180000));
    assert(routeAudio(0xC800,0x110000));
    assert(!routeAudio(0xC800,0x10FFFF));
    assert(!routeAudio(0x6800,0x110000));
    assert(powerStates(0xC9DCD4,0xC99E08,0xC7984C)==3);
    assert(powerStates(0xC9DCD4,0xC9A09C,0xC79D18,0x2BA3)==2);
    assert(!powerStates(0xC9DCD4,0xC9A09C,0xC79D18,0x2B22));
    assert(!powerStates(0xC9DCD4,0xC9A09C,0xC79D1C,0x2BA3));
    assert(nextPower(2,0,0x2BA3)==1 && nextPower(2,1,0x2BA3)<0);
    assert(powerStates(0xC9DCD4,0xC9DCD4,0xC8F954)==2);
    assert(nextPower(2,0)==1 && nextPower(2,1)==0);
    assert(nextPower(3,0)==1 && nextPower(3,1)==2);
    assert(nextPower(3,2)<0 && nextPower(0,0)<0 && nextPower(2,255)<0);
    assert(!linkedTable(0x7B1C68) && !linkedTable(0x7B1C70));
    assert(!linkedMethod(0xE1A04000) && !linkedMethod(0x7B1C68));
    assert(!linkedTable(0) && !linkedMethod(0));
    assert(linkedTable(0xB99000+0x2ACCC+8));
    assert(linkedMethod(0x520668));
    assert(powerStates(0xC9DCD4,0xC9DCD4,0xC8F954));
    assert(powerStates(0xC9DCD4,0xC98BB4,0xC776FC));
    assert(powerStates(0xC9DCD4,0xC9E764,0xC91434));
    assert(!powerStates(0xC9DCD4,0xC9E764,0xC776FC));
    assert(!powerStates(0xC9DCD4,0xC98BB4,0xC8F954));
    assert(!powerStates(0xC9DCD4,0xC9DCD4,unresolved));
    assert(!powerStates(unresolved,unresolved,0));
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
