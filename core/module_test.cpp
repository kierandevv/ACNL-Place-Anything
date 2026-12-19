#include "module.hpp"
#include "stage.hpp"
#include <cassert>
#include <map>
using namespace outdoor;
int main() {
    constexpr unsigned base=0xC73000,tv=base+0x2ACD4;
    static_assert(arenaBytes+2*graphicsMetadata<=baselineSlots*(modelBytes+workBytes)+deviceTransfer-0x16C000,"Actor reserve too small");
    // Both descriptor placements must fit after the startup transfer.
    for (unsigned cap=1;cap<=previewSlots;++cap) {
        const auto bytes=descriptorBytes(cap);
        const unsigned count=unsigned(useOffline(cap,0))+unsigned(useOffline(cap,1));
        assert(count*bytes+256<=36*1024+descriptorTransfer);
        const auto total=arenaBytes+2*graphicsMetadata-descriptorTransfer;
        assert(modelBudget(cap,true)+(2-count)*bytes<=total);
        assert(modelBudget(cap,false)+2*bytes<=total);
    }
    assert(monitorActor(tv,base+0x268D0));
    assert(!monitorActor(tv,base+0x268D4));
    assert(!monitorActor(0,base+0x268D0));
    assert(compassTurn(tv,base+0x2663C,base+0x6010,base+0x5F98));
    assert(!compassTurn(tv,base+0x26638,base+0x6010,base+0x5F98));
    assert(!compassTurn(tv,base+0x2663C,base+0x6014,base+0x5F98));
    assert(!compassTurn(tv,base+0x2663C,base+0x6010,base+0x5F94));
    assert(!compassTurn(0,base+0x2663C,base+0x6010,base+0x5F98));
    assert(musicBoxMethod(tv,base+0x2A268,base+0x17834));
    assert(!musicBoxMethod(tv,base+0x2A268,base+0x17838));
    assert(!musicBoxMethod(tv,base+0x2A264,base+0x17834));
    assert(!musicBoxMethod(0,base+0x2A268,base+0x17834));
    for (unsigned i=0;i<256;++i)
        assert(musicBoxNext(i)==(i==1 ? 2 : i==3 || i==7 ? 4 : i==5 ? 6 : -1));
    // Campfire and fireplace use the generic two-state switch indoors.
    assert(family(2)==Family::Switch && !momentary(2));
    assert(powerStates(tv,base+0x2B764,base+0x1E434)==2);
    assert(powerStates(tv,base+0x26E08,base+0x684C)==3);
    assert(motorStart(7,3,0,1));
    assert(!motorPower(0x2C2A,0) && !motorPower(0x2C3F,0) && !motorPower(0x309C,0));
    assert(motorPower(0x2B3C,0) && motorPower(0x2C7B,0));
    assert(motorPower(0x2C2A,2) && !motorPower(0x2B3C,1));
    assert(!motorStart(7,3,1,2) && !motorStart(7,3,2,0));
    assert(!motorStart(7,2,0,1) && !motorStart(2,3,0,1));
    assert(nextPower(2,1)==0 && nextPower(2,0)==1);
    assert(effectSwitch(tv,base+0x27DDC,base+0xA3A0,61));
    assert(!effectSwitch(tv,base+0x27DDC,base+0xA3A0,62));
    assert(momentary(62) && !momentary(61));
    assert(flushMethod(tv,base+0x27DDC,base+0xA3A0));
    assert(!flushMethod(tv,base+0x27DDC,base+0xA3A4));
    assert(!flushMethod(tv,base+0x27DD8,base+0xA3A0));
    assert(!flushMethod(0,base+0x27DDC,base+0xA3A0));
    assert(!effectSwitch(tv,base+0x27DDC,base+0xA3A4,61));
    assert(!effectActor(tv,base+0x27DE0,61));
    assert(!effectActor(unresolved,unresolved-0x2ACD4+0x27DDC,61));
    assert(passiveDecoration(1,0x0e,0));
    assert(!passiveDecoration(1,0x16,0) && !passiveDecoration(1,0x26,0));
    assert(!passiveDecoration(1,0,0x100) && !passiveDecoration(2,0,0));
    assert(passiveDecoration(1,0,0x100,true));
    assert(family(0)==Family::Unknown && family(86)==Family::Unknown);
    assert(poseStates(10)==4 && poseOffset(tv,base+0x2883C,base+0xDBE8,10)==0x834);
    assert(!poseOffset(tv,base+0x2883C,base+0xDBE8,9));
    assert(!poseOffset(tv,base+0x2883C,base+0xDBEC,10));
    assert(momentary(5) && momentary(51));
    assert(powerStates(tv,base+0x2568C,base+0x4448,true)==2);
    assert(powerStates(tv,base+0x29800,base+0x168A4,true)==2);
    assert(!powerStates(tv,base+0x2568C,base+0x168A4,true));
    assert(!powerStates(tv,base+0x29800,base+0x4448,true));
    assert(!powerStates(tv,base+0x2568C,base+0x4448));
    assert(momentary(3) && momentary(4) && !momentary(2) && !momentary(9));
    assert(poseOffset(tv,base+0x2B4B0,base+0x1E0AC,8)==0x83C);
    assert(poseOffset(tv,base+0x2B210,base+0x1DB54,9)==0x834);
    assert(!poseOffset(tv,base+0x2B210,base+0x1DB54,8));
    assert(!poseOffset(tv,base+0x2B210,base+0x1E0AC,9));
    assert(powerStates(tv,base+0x27620,base+0x9B94)==2);
    assert(!powerStates(tv,base+0x27620,base+0x9B98));
    assert(!powerStates(tv,base+0x27624,base+0x9B94));
    assert(!powerStates(tv,base+0x27620,base+0x9B94,true));
    assert(powerStates(tv,base+0x268D0,base+0x6198)==2);
    assert(!powerStates(tv,base+0x268D0,base+0x619C));
    for (unsigned kind=57; kind<=60; ++kind) {
        assert(passiveClock(kind,0x572D44));
        assert(!passiveClock(kind,0x572D48));
    }
    assert(!passiveClock(46,0x572D44));
    assert(passiveCompass(tv,base+0x2663C,base+0x1E434,46));
    assert(!passiveCompass(tv,base+0x2663C,base+0x1E434,1));
    assert(!passiveCompass(tv,base+0x2B764,base+0x1E434,46));
    assert(!passiveCompass(tv,base+0x2663C,base+0x1E438,46));
    assert(savedPose(1)==1 && savedPose(3)==2 && !savedPose(0) && !savedPose(2));
    assert(poseTarget(10,3,1,4)==0 && poseTarget(10,1,2,4)==2);
    assert(poseTarget(10,3,2,4)<0 && poseTarget(10,1,1,4)<0);
    assert(poseTarget(10,2,1,4)<0 && poseTarget(10,1,3,4)<0);
    assert(poseTarget(8,3,1,4)==1 && poseTarget(48,2,2,5)==4);
    assert(transitionPending(2,3,false) && !transitionPending(1,3,false));
    assert(!transitionPending(2,2,false) && !transitionPending(255,4,true));
    assert(transitionPending(0,4,true) && !transitionPending(1,4,true));
    assert(transitionPending(3,5,true) && !transitionPending(4,5,true));
    assert(poseRequest(1,0)==2 && poseRequest(3,0)==0);
    assert(poseRequest(1,2)==3 && poseRequest(3,1)==1);
    assert(poseRequest(3,2)<0 && poseRequest(1,1)<0);
    assert(poseRequest(0,0)<0 && poseRequest(2,0)<0 && poseRequest(1,3)<0);
    assert(poseOffset(tv,base+0x25E48,base+0x49FC,42)==0x8DC);
    assert(poseOffset(tv,base+0x2830C,base+0xCEFC,48)==0x836);
    assert(!poseOffset(tv,base+0x2830C,base+0xCEFC,42));
    assert(poseRequest(2,0,5)==3 && poseRequest(4,0,5)==0);
    assert(poseRequest(2,2,5)==4 && poseRequest(4,1,5)==2);
    assert(poseRequest(1,0,5)<0 && poseRequest(3,0,5)<0);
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
