#include "module.hpp"
#include "stage.hpp"
#include <cassert>
#include <map>
using namespace outdoor;
int main() {
    static_assert((previewSlots-baselineSlots)*(96000+2944)<=deviceTransfer-0x16C000,"Actor reserve too small");
    for (auto sound:effects) assert(sharedEffect(sound));
    assert(!sharedEffect(0x06000006) && !sharedEffect(0x1000887));
    assert(villageSound(0x200016,0,true,deviceTransfer));
    assert(!villageSound(0x200016,0,true,deviceTransfer-1));
    assert(!villageSound(0x200016,0,false,deviceTransfer));
    assert(!villageSound(0x200016,3,true,deviceTransfer));
    assert(!villageSound(0x26,0,true,deviceTransfer));
    assert(powerStates(0xC9DCD4,0xC99E08,0xC7984C)==3);
    assert(powerStates(0xC9DCD4,0xC9A09C,0xC79D18,true)==2);
    assert(!powerStates(0xC9DCD4,0xC9A09C,0xC79D18,false));
    assert(!powerStates(0xC9DCD4,0xC9A09C,0xC79D1C,true));
    assert(nextPower(2,0,true)==1 && nextPower(2,1,true)<0);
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
    std::map<uint32_t,uint32_t> image={{0x100050,0xA10A03E4},{0x952CB4,0},
        {0x952CA8,0},{0x952C48,0},{0x953390,0}};
    for (auto w:budget) assert(image.emplace(w.site,w.before).second);
    const auto original=image;
    uint32_t fail=0;
    auto match=[&](uint32_t addr,uint32_t word){ return image.at(addr)==word; };
    auto write=[&](uint32_t addr,uint32_t word){ if (addr!=fail) image.at(addr)=word; };
    for (auto w:budget) {
        fail=w.site;
        assert(!reserveModules(match,write) && image==original);
    }
    assert(!budgetReady(match));
    for (auto w:budget) {
        auto partial=[&](uint32_t addr,uint32_t value) {
            image.at(addr)=addr==w.site && value==w.after ? value^1 : value;
        };
        assert(!reserveModules(match,partial) && image==original);
    }
    fail=0;
    for (auto pair:original) {
        image[pair.first]^=1;
        auto changed=image;
        assert(!reserveModules(match,write) && image==changed);
        image=original;
    }
    assert(reserveModules(match,write));
    for (auto w:budget) assert(image.at(w.site)==w.after);
    assert(budgetReady(match));
    for (auto w:budget) {
        image[w.site]=w.before;
        assert(!budgetReady(match));
        image[w.site]=w.after;
    }
    assert(!reserveModules(match,write));
}
