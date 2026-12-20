#include "stage.hpp"
#include <cassert>
#include <initializer_list>
using namespace outdoor;
int main() {
    // Three native baseline slots are independent of the expansion.
    assert(roomOnStage(baselineSlots-1,0));
    for (unsigned count : {baselineSlots, 16u, 32u}) {
        assert(!roomOnStage(count,89248));
        assert(!roomOnStage(count,96*1024-1));
        assert(roomOnStage(count,96*1024));
    }
    // A private allocation policy belongs only to a fresh native model
    // heap. Do not overwrite a preconfigured or foreign allocator.
    for (const bool split : {false,true}) {
        const auto bytes=modelBudget(32,split);
        uint8_t mode=0;
        assert(!selectSmallestFit(24,bytes,bytes,expHeapType,0,mode));
        assert(!selectSmallestFit(33,bytes,bytes,expHeapType,0,mode));
        assert(!selectSmallestFit(32,bytes-4,bytes,expHeapType,0,mode));
        assert(!selectSmallestFit(32,0,0,expHeapType,0,mode));
        assert(!selectSmallestFit(32,bytes,bytes,expHeapType+4,0,mode));
        assert(!selectSmallestFit(32,bytes,bytes,expHeapType,1,mode));
        assert(mode==0 && selectSmallestFit(32,bytes,bytes,expHeapType,0,mode));
        assert(mode==1 && !selectSmallestFit(32,bytes,bytes,expHeapType,0,mode));
        mode=2;
        assert(!selectSmallestFit(32,bytes,bytes,expHeapType,0,mode) && mode==2);
    }
    for (unsigned shift:{0u,40u}) {
        const auto entry=bitmapMethod+shift;
        constexpr uint32_t code[]={0xe3510032,0xe2800ffd,0x23a00000,0x2a000003,
            0xe7d001a1,0xe2011007,0xe1a00130,0xe2000001,0xe12fff1e};
        unsigned fault=0;
        auto match=[&](uint32_t addr,uint32_t value) {
            if (addr==fault) return false;
            if (addr==modelTable+8) return value==entry;
            return addr>=entry && addr-entry<sizeof(code) && !(addr&3) &&
                   value==code[(addr-entry)/4];
        };
        assert(verifiedBitmap(40,match)==entry);
        assert(verifiedBitmap(0,match)==(shift?0:entry));
        assert(!verifiedBitmap(4,match));
        fault=modelTable+8;
        assert(!verifiedBitmap(40,match));
        for (fault=entry;fault<entry+sizeof(code);fault+=4)
            assert(!verifiedBitmap(40,match));
    }
    // A density trial may borrow from the stage only after the primary
    // has moved out. Keep the original admission margin and a page buffer.
    constexpr auto reserve=secondaryBytes+secondaryReserve+poolAllowance;
    constexpr auto delta=secondaryBytes-compactBytes;
    assert(!extraBudget(24,maxModels,reserve) && !extraBudget(33,maxModels,reserve));
    assert(!extraBudget(32,minModels,reserve-1));
    assert(extraBudget(32,minModels,reserve)==secondaryBytes);
    constexpr auto fallback=fallbackBytes+secondaryReserve+poolAllowance;
    constexpr auto small=smallFallbackBytes+secondaryReserve+poolAllowance;
    constexpr auto tight=tightFallbackBytes+secondaryReserve+poolAllowance;
    constexpr auto tableSpace=tablePoolBytes+structureReserve+4096;
    assert(!tablePoolFits(31,tableSpace));
    assert(!tablePoolFits(32,tableSpace-1));
    assert(tablePoolFits(32,tableSpace));
    constexpr auto high=extendedTables+structureReserve+4096;
    constexpr auto middle=middleTables+structureReserve+4096;
    assert(tableBudget(tableSpace)==tablePoolBytes);
    assert(tableBudget(tableSpace+4095)==tablePoolBytes);
#ifdef OUTDOOR_SPARE_TRIAL
    assert(tableBudget(tableSpace+4096)==narrowTables);
    assert(tableBudget(middle-1)==narrowTables);
    constexpr auto routed=routingBudget(narrowTables);
    assert(routed==tablePoolBytes);
    assert(routingBudget(0)==0 && routingBudget(tablePoolBytes)==tablePoolBytes);
    assert(routingBudget(middleTables)==middleTables && routingBudget(extendedTables)==extendedTables);
    assert(extraBudget(32,routed,tight)==tightFallbackBytes);
    assert(earlyNarrowBank(routed,tightFallbackBytes,27,170*1024,tight));
    assert(tableRouting(routed,tvFallbackBytes));
    assert(tableRouting(routed,tvRoomyBytes));
    assert(spareCandidate(routed,tightFallbackBytes,tight,16,true));
#else
    assert(tableBudget(middle-1)==tablePoolBytes);
#endif
    assert(tableBudget(middle)==middleTables);
    assert(tableBudget(high-1)==middleTables);
    assert(extraBudget(32,middleTables,small)==smallFallbackBytes);
    assert(extraBudget(32,middleTables,tight)==tightFallbackBytes);
    assert(!extraBudget(31,middleTables,small));
    assert(tableRouting(middleTables,tvFallbackBytes));
    assert(tableRouting(middleTables,tvRoomyBytes));
    assert(!tableRouting(middleTables,compactBytes));
    assert(earlyTableBank(middleTables,tightFallbackBytes,27,1,148*1024-1,tvRoomyOpening-1));
    assert(!earlyTableBank(middleTables,tightFallbackBytes,27,1,tableSwitch,tvRoomyOpening));
    constexpr auto fullTV=tightFallbackBytes+secondaryReserve+nextTVBytes+poolAllowance;
    constexpr auto narrowStart=tightFallbackBytes+secondaryReserve+poolAllowance;
    assert(earlyNarrowBank(tablePoolBytes,tightFallbackBytes,27,176*1024-1,narrowStart));
    assert(earlyNarrowBank(tablePoolBytes,tightFallbackBytes,27,130048,fullTV-1));
    assert(!earlyNarrowBank(tablePoolBytes,tightFallbackBytes,26,130048,narrowStart));
    assert(!earlyNarrowBank(tablePoolBytes,tightFallbackBytes,27,176*1024,narrowStart));
    assert(!earlyNarrowBank(tablePoolBytes,tightFallbackBytes,27,130048,narrowStart-1));
    assert(!earlyNarrowBank(tablePoolBytes,tightFallbackBytes,27,130048,fullTV));
    assert(!earlyNarrowBank(middleTables,tightFallbackBytes,27,130048,narrowStart));
    assert(!earlyNarrowBank(tablePoolBytes,smallFallbackBytes,27,130048,narrowStart));
    assert(tableRouting(tablePoolBytes,tvRoomyBytes));
    assert(tableRouting(tablePoolBytes,tvFallbackBytes));
    assert(earlyWideBank(middleTables,tightFallbackBytes,26,174808,tvRoomyOpening));
    assert(earlyWideBank(middleTables,tightFallbackBytes,26,176*1024-1,fullTV-1));
    assert(!earlyWideBank(middleTables,tightFallbackBytes,26,176*1024,fullTV-1));
    assert(!earlyWideBank(middleTables,tightFallbackBytes,25,174808,tvRoomyOpening));
    assert(!earlyWideBank(middleTables,tightFallbackBytes,26,174808,tvRoomyOpening-1));
    assert(!earlyWideBank(middleTables,tightFallbackBytes,26,174808,fullTV));
    assert(!earlyWideBank(extendedTables,tightFallbackBytes,26,174808,tvRoomyOpening));
    assert(!earlyWideBank(middleTables,smallFallbackBytes,26,174808,tvRoomyOpening));
    constexpr auto smallStart=smallFallbackBytes+secondaryReserve+poolAllowance;
    constexpr auto smallEnd=fallbackBytes+secondaryReserve+poolAllowance;
    assert(!earlyWideBank(middleTables,smallFallbackBytes,26,174808,smallStart-1));
    assert(earlyWideBank(middleTables,smallFallbackBytes,26,174808,smallStart));
    assert(earlyWideBank(middleTables,smallFallbackBytes,26,174808,smallEnd-1));
    assert(!earlyWideBank(middleTables,smallFallbackBytes,26,174808,smallEnd));
    assert(!earlyWideBank(tablePoolBytes,smallFallbackBytes,26,174808,smallStart));
    assert(!earlyWideBank(middleTables,smallFallbackBytes,25,174808,smallStart));
    assert(earlyTableBank(middleTables,tightFallbackBytes,27,1,tableSwitch,tvRoomyOpening,true));
    assert(earlyTableBank(middleTables,tightFallbackBytes,27,1,tableSwitch,fullTV-1,true));
    assert(!earlyTableBank(middleTables,tightFallbackBytes,27,1,tableSwitch,fullTV,true));
    assert(!earlyTableBank(middleTables,tightFallbackBytes,27,0,tableSwitch,tvRoomyOpening,true));
    assert(!earlyTableBank(middleTables,tightFallbackBytes,27,1,148*1024,fullTV-1,true));
    assert(!earlyTableBank(middleTables,tightFallbackBytes,27,1,148*1024,tvRoomyOpening-1));
    assert(!earlyTableBank(middleTables,tightFallbackBytes,26,1,tableSwitch,tvRoomyOpening-1));
    assert(!earlyTableBank(middleTables,tightFallbackBytes,27,0,tableSwitch,tvRoomyOpening-1));
    assert(!earlyTableBank(extendedTables,tightFallbackBytes,27,1,tableSwitch,tvRoomyOpening-1));
    assert(!earlyTableBank(middleTables,smallFallbackBytes,27,1,tableSwitch,tvRoomyOpening-1));
    assert(tableBudget(high)==extendedTables);
    assert(extraBudget(32,extendedTables,small)==smallFallbackBytes);
    assert(!extraBudget(31,extendedTables,small));
    assert(!tableRouting(maxModels,smallFallbackBytes));
    assert(!tableRouting(tablePoolBytes,tightFallbackBytes));
    for (auto bytes : {tightFallbackBytes,smallFallbackBytes,tvFallbackBytes,tvRoomyBytes})
        assert(tableRouting(extendedTables,bytes));
    assert(!tableRouting(extendedTables,compactBytes));
    assert(needsExtra(tightFallbackBytes,tableSwitch-1,[]{return true;},false,extendedTables));
    assert(!needsExtra(tightFallbackBytes,tableSwitch,[]{return true;},false,extendedTables));
    assert(extraBudget(32,tablePoolBytes,small)==smallFallbackBytes);
    assert(!extraBudget(31,tablePoolBytes,small));
    assert(!lateTVBudget(tablePoolBytes,tightFallbackBytes,tight));
    assert(needsExtra(smallFallbackBytes,tableSwitch-1,[]{return true;},false,tablePoolBytes));
    assert(!needsExtra(smallFallbackBytes,tableSwitch,[]{return true;},false,tablePoolBytes));
    assert(!needsExtra(smallFallbackBytes,tableSwitch-1,[]{return false;},false,tablePoolBytes));
    assert(!needsExtra(tightFallbackBytes,128*1024,[]{return true;},false,tablePoolBytes));
    assert(extraBudget(32,singlePoolLimit,tight)==tightFallbackBytes);
    assert(!extraBudget(31,singlePoolLimit,tight));
    assert(!lateTVBudget(maxModels,tightFallbackBytes,tight));
    assert(!lateTVBudget(singlePoolLimit,smallFallbackBytes,small));
    assert(lateTVBudget(singlePoolLimit,tightFallbackBytes,tight));
    assert(!lateTVBudget(singlePoolLimit,tightFallbackBytes,tight+nextTVBytes));
    assert(earlySwitch(31,128*1024-1) && !earlySwitch(31,128*1024));
    assert(earlySwitch(26,replacementRoom-1) && !earlySwitch(26,replacementRoom));
    assert(needsExtra(tightFallbackBytes,132*1024-1,[]{return true;},true));
    assert(!needsExtra(tightFallbackBytes,132*1024,[]{return true;},true));
    assert(!needsExtra(tightFallbackBytes,128*1024,[]{return false;},true));
    unsigned scans=0;
    auto powered=[&](){ ++scans; return true; };
    assert(reserveTV(smallFallbackBytes,small,powered)==smallFallbackBytes);
    assert(reserveTV(tightFallbackBytes,tight+nextTVBytes,powered)==tightFallbackBytes);
    assert(!scans);
    assert(reserveTV(tightFallbackBytes,367776,[]{return false;})==tightFallbackBytes);
    assert(reserveTV(tightFallbackBytes,367776,powered)==tvRoomyBytes);
    assert(reserveTV(tightFallbackBytes,363680,powered)==tvFallbackBytes && scans==2);
    constexpr auto tvEdge=tvRoomyBytes+secondaryReserve+nextTVBytes+32;
    assert(reserveTV(tightFallbackBytes,tvEdge-1,powered)==tvFallbackBytes);
    assert(reserveTV(tightFallbackBytes,tvEdge,powered)==tvRoomyBytes);
    assert(!extraBudget(32,maxModels,tight-1));
    assert(!extraBudget(32,reducedModels,tight));
    assert(!extraBudget(32,reducedModels,small-1));
    assert(extraBudget(32,reducedModels,small)==smallFallbackBytes);
    assert(!extraBudget(31,reducedModels,small));
    assert(!extraBudget(32,reducedModels-8192,small));
    assert(extraBudget(32,reducedModels,reserve-1)==balancedBytes);
    assert(extraBudget(32,reducedModels,reserve)==secondaryBytes);
    constexpr auto balanced=balancedBytes+secondaryReserve+poolAllowance;
    for (auto primary : {reducedModels,reducedWithPage}) {
        assert(!extraBudget(31,primary,balanced));
        assert(extraBudget(32,primary,balanced-1)==smallFallbackBytes);
        assert(extraBudget(32,primary,balanced)==balancedBytes);
        assert(extraBudget(32,primary,reserve-1)==balancedBytes);
        assert(extraBudget(32,primary,reserve)==secondaryBytes);
    }
    assert(extraBudget(32,maxModels,balanced)==smallFallbackBytes);
    assert(switchThreshold(balancedBytes)==replacementRoom);
    assert(!needsExtra(balancedBytes,modelBytes,[]{return false;}));
    assert(needsExtra(balancedBytes,modelBytes,[]{return true;}));
    assert(!needsExtra(balancedBytes,128*1024,[]{return true;}));
    assert(extraBudget(32,maxModels,tight)==tightFallbackBytes);
    assert(extraBudget(32,maxModels,small-1)==tightFallbackBytes);
    assert(extraBudget(32,maxModels,small)==smallFallbackBytes);
    assert(extraBudget(32,maxModels,fallback-1)==smallFallbackBytes);
    for (unsigned cap=24;cap<32;++cap)
        assert(!extraBudget(cap,maxModels,fallback-1));
    for (auto opening : {396448u,396192u}) {
        const auto bytes=extraBudget(32,maxModels,opening);
        assert(bytes==smallFallbackBytes && opening-bytes>=secondaryReserve+poolAllowance);
    }
    for (auto bytes : {tightFallbackBytes,smallFallbackBytes,fallbackBytes}) {
        unsigned probes=0;
        auto crowded=[&](){ ++probes; return true; };
        assert(needsExtra(bytes,modelBytes-1,crowded));
        assert(!needsExtra(bytes,128*1024,crowded));
        assert(probes==0);
        assert(needsExtra(bytes,128*1024-1,crowded) && probes==1);
        assert(needsExtra(bytes,modelBytes,crowded) && probes==2);
        assert(!needsExtra(bytes,modelBytes,[]{return false;}));
    }
    assert(!extraBudget(31,maxModels,reserve-delta-1));
    assert(!extraBudget(32,reducedModels-8192,reserve-delta-1));
    assert(extraBudget(32,reducedModels,reserve-delta-1)==balancedBytes);
    assert(extraBudget(32,maxModels,fallback)==fallbackBytes);
    assert(extraBudget(32,maxModels,reserve-delta-1)==fallbackBytes);
    for (auto bytes : {compactBytes,secondaryBytes}) {
        const auto threshold=switchThreshold(bytes);
        assert(!needsExtra(bytes,threshold,[]{return true;}));
        assert(needsExtra(bytes,threshold-1,[]{return false;}));
    }
    assert(extraBudget(25,maxModels,reserve-delta)==compactBytes);
    assert(extraBudget(32,maxModels,reserve+delta-1)==compactBytes);
    assert(extraBudget(32,maxModels,reserve+delta)==secondaryBytes);
    {
        constexpr uint32_t main=100, extra=200;
        uint32_t banks[nativeSlots]{};
        uint8_t bits[7]{};
        auto bank=[&](unsigned i)->uint32_t& { return banks[i]; };
        for (auto& b:banks) b=main;
        ModelRouting route{};
        assert(route.valid(main,nativeSlots,0,bits,bank));
        assert(!route.route(main,nativeSlots,0,bits,bank));
        banks[1]=extra;
        assert(!route.valid(main,nativeSlots,0,bits,bank));
        banks[1]=main;
        route.extra=extra;
        route.bytes=fallbackBytes;
        assert(route.choose(31,0,modelBytes-1,fallbackBytes,false));
        assert(!route.choose(31,0,modelBytes,modelBytes-1,true));
        route.bytes=smallFallbackBytes;
        assert(route.choose(31,0,121544,130224,false));
        assert(route.choose(31,0,replacementRoom-1,replacementRoom,false));
        assert(!route.choose(31,0,replacementRoom,replacementRoom,false));
        assert(!route.choose(31,0,replacementRoom-1,replacementRoom-1,false));
        assert(!route.choose(31,1,121544,130224,false));
        assert(route.preferMatchingModels());
        assert(!route.select(31,0,113368,117936,bits,bank));
        route.balanceLast=true;
        assert(route.select(31,0,113368,117936,bits,bank));
        assert(!route.select(30,0,113368,117936,bits,bank));
        assert(!route.select(31,1,113368,117936,bits,bank));
        assert(route.select(31,0,modelBytes,replacementRoom-1,bits,bank));
        route.secondary=true;
        assert(!route.select(31,0,117936,113368,bits,bank));
        assert(route.select(31,0,replacementRoom,113368,bits,bank));
        assert(!route.select(31,0,modelBytes,modelBytes-1,bits,bank));
        assert(route.select(31,1,117936,113368,bits,bank));
        route.secondary=false;
        route.balanceLast=false;
        route.configureRecovery(middleTables,modelBytes,false);
        assert(route.tableRecovery);
        route.switchKiB=tableSwitch/1024;
        assert(!route.select(31,0,111000,125000,bits,bank));
        assert(route.select(31,0,111000,125000,bits,bank,false,true));
        assert(!route.select(31,0,111000,125000,bits,bank,false,false));
        assert(!route.select(31,1,111000,125000,bits,bank,false,true));
        assert(!route.select(30,0,111000,125000,bits,bank,false,true));
        assert(!route.select(31,0,replacementRoom,130000,bits,bank,false,true));
        route.secondary=true;
        assert(!route.select(31,0,125000,111000,bits,bank,false,true));
        assert(route.select(31,1,125000,111000,bits,bank,false,true));
        route.secondary=false;
        route.tableRecovery=false;
        route.switchKiB=0;
        route.bytes=tvFallbackBytes;
        route.configureRecovery(middleTables,150232,true);
        assert(route.preferTiedLoad(true) && !route.preferTiedLoad(false));
        route.configureRecovery(extendedTables,150232,true);
        assert(!route.preferTiedLoad(true));
        route.bytes=smallFallbackBytes;
        route.configureRecovery(middleTables,150232,true);
        assert(!route.preferTiedLoad(true) && route.preferTiedLoad(false));
        route.configureRecovery(reducedModels,150232,true);
        assert(!route.preferTiedLoad(true) && !route.preferTiedLoad(false));
        route.bytes=tvRoomyBytes;
        route.configureRecovery(middleTables,150232,true);
        assert(route.preferTiedLoad(true) && route.preferTiedLoad(false));
        route.configureRecovery(extendedTables,replacementRoom,true);
        assert(!route.tableRecovery);
        route.configureRecovery(extendedTables,replacementRoom,false);
        assert(!route.watchWide);
        route.configureRecovery(middleTables,replacementRoom-1,false);
        assert(!route.watchWide);
        route.configureRecovery(middleTables,replacementRoom-1,true);
        assert(!route.tableRecovery);
        route.configureRecovery(middleTables,replacementRoom,false);
        assert(!route.tableRecovery);
        assert(route.watchWide && !route.preferReturn(0,0));
        route.blockedWide(0,-1);
        assert(route.tableRecovery && !route.watchWide && route.preferReturn(0,1));
        assert(!route.preferReturn(0,-1) && !route.preferReturn(1,1));
        route.blockedWide(1,1);
        assert(route.preferReturn(0,1));
        route.configureRecovery(middleTables,replacementRoom,false);
        route.blockedWide(179,1);
        assert(route.preferReturn(179,-1));
        route.configureRecovery(middleTables,replacementRoom,false);
        route.blockedWide(10,0);
        assert(!route.watchWide && !route.tableRecovery && !route.preferReturn(10,0));
        route.configureRecovery(middleTables,replacementRoom,true);
        assert(!route.watchWide && !route.preferReturn(179,-1));
        route.entryWide(34,-1);
        assert(!route.southEntry);
        route.entryWide(10,1);
        assert(route.southEntry && route.wideRecord==10 && !route.preferReturn(10,-1));
        assert(route.tableRecovery);
        assert(route.select(31,0,111000,117000,bits,bank,false,false));
        assert(!route.select(31,1,111000,117000,bits,bank,false,true));
        assert(!route.select(30,0,111000,117000,bits,bank,false,true));
        route.configureRecovery(middleTables,109272,true);
        route.entryWide(10,1);
        assert(!route.southEntry);
        assert(!route.select(31,0,111000,117000,bits,bank,false,true));
        assert(!route.preferMatchingModels());
        route.switchKiB=tableSwitch/1024;
        assert(route.preferMatchingModels());
        assert(route.choose(31,0,tableSwitch-1,tableSwitch,false));
        assert(!route.choose(31,0,tableSwitch,tableSwitch,false));
        assert(!route.choose(31,1,tableSwitch-1,tableSwitch,false));
        route.switchKiB=128;
        for (auto bytes : {tvFallbackBytes,tvRoomyBytes}) {
            route.bytes=bytes;
            assert(route.choose(31,0,128*1024-1,128*1024,false));
            assert(!route.choose(31,0,128*1024,bytes,false));
            assert(!route.choose(31,0,128*1024-1,128*1024-1,false));
            assert(!route.choose(31,1,modelBytes-1,bytes,false));
        }
        route.switchKiB=0;
        route.bytes=tvFallbackBytes;
        assert(!route.choose(21,0,compactSwitch,tvFallbackBytes,false));
        assert(route.choose(21,0,compactSwitch-1,tvFallbackBytes,false));
        route.bytes=tvRoomyBytes;
        assert(route.choose(21,0,compactSwitch,tvRoomyBytes,false));
        route.bytes=tvFallbackBytes;
        route.recovering=true;
        route.lateTV=true;
        assert(route.select(31,0,recoveryOpening-1,replacementRoom,bits,bank));
        assert(!route.select(31,1,recoveryOpening-1,replacementRoom,bits,bank));
        assert(!route.select(31,0,recoveryOpening,replacementRoom,bits,bank));
        assert(!route.select(31,0,recoveryOpening-1,replacementRoom-1,bits,bank));
        assert(!route.select(30,0,recoveryOpening-1,replacementRoom,bits,bank));
        route.secondary=true;
        assert(!route.select(31,0,replacementRoom,recoveryOpening-1,bits,bank));
        assert(route.select(31,0,replacementRoom,recoveryOpening,bits,bank));
        assert(route.select(31,0,replacementRoom-1,recoveryOpening-1,bits,bank));
        assert(route.select(31,1,replacementRoom,recoveryOpening-1,bits,bank));
        assert(route.select(30,0,replacementRoom,recoveryOpening-1,bits,bank));
        route.recovering=false;
        assert(route.select(31,0,replacementRoom,recoveryOpening-1,bits,bank));
        route.replacement={0,0x2C7B};
        const auto swap=route.takeReplacement();
        assert(swap.matches(0,0x2C7B));
        assert(!swap.matches(1,0x2C7B) && !swap.matches(0,0x12C7B));
        assert(!route.takeReplacement().matches(0,0x2C7B));
        assert(!route.select(31,0,replacementRoom,modelBytes,bits,bank,true));
        assert(!route.select(31,0,replacementRoom,replacementRoom-1,bits,bank,true));
        assert(route.select(31,0,replacementRoom,replacementRoom,bits,bank,true));
        assert(route.select(31,0,replacementRoom-1,modelBytes,bits,bank,true));
        assert(route.select(30,0,replacementRoom,modelBytes,bits,bank,true));
        assert(route.select(31,1,replacementRoom,modelBytes,bits,bank,true));
        route.lateTV=false;
        assert(route.select(31,0,replacementRoom,modelBytes,bits,bank,true));
        route.secondary=false;
        route.bytes=tightFallbackBytes;
        route.previous[0]=1;
        assert(route.select(31,0,recoveryOpening,switchAt,bits,bank));
        route.recovering=true;
        assert(!route.select(31,0,recoveryOpening,switchAt,bits,bank));
        assert(route.select(31,0,recoveryOpening-1,switchAt,bits,bank));
        assert(route.select(30,0,recoveryOpening,switchAt,bits,bank));
        assert(!route.select(31,0,recoveryOpening,switchAt-1,bits,bank));
        banks[0]=extra;
        assert(route.select(31,0,recoveryOpening,switchAt,bits,bank));
        banks[0]=main;
        route.secondary=true;
        assert(route.select(31,1,recoveryOpening,switchAt,bits,bank));
        route.secondary=false;
        route.previous[0]=0;
        assert(route.select(31,0,recoveryOpening,switchAt,bits,bank));
        route.previous[0]=1;
        for (auto size : {smallFallbackBytes,fallbackBytes,compactBytes,secondaryBytes}) {
            route.bytes=size;
            assert(route.select(31,0,recoveryOpening,switchAt,bits,bank));
        }
        route.previous[0]=0;
        route.recovering=false;
        route.bytes=compactBytes;
        assert(!route.choose(21,0,compactSwitch,compactBytes,false));
        assert(route.choose(21,0,compactSwitch-1,compactBytes,false));
        assert(route.choose(21,0,compactSwitch,compactBytes,true));
        route.bytes=secondaryBytes;
        assert(!route.choose(21,0,switchAt,secondaryBytes,route.secondary));
        assert(route.choose(21,0,switchAt-1,secondaryBytes,route.secondary));
        assert(!route.choose(21,1,0,secondaryBytes,route.secondary));
        assert(!route.choose(31,0,modelBytes,modelBytes,route.secondary));
        assert(route.choose(31,0,modelBytes-1,modelBytes,route.secondary));
        route.secondary=true;
        assert(route.choose(31,1,switchAt,0,route.secondary));
        assert(route.choose(31,0,switchAt,modelBytes,route.secondary));
        assert(!route.choose(31,0,modelBytes,modelBytes-1,route.secondary));
        assert(!route.choose(0,0,switchAt,secondaryBytes,route.secondary));
        assert(!route.route(main,nativeSlots-1,0,bits,bank));
        assert(!route.route(main,nativeSlots,1,bits,bank));
        banks[nativeSlots-1]=300;
        assert(!route.route(main,nativeSlots,0,bits,bank));
        assert(banks[0]==main);
        banks[nativeSlots-1]=main;
        for (unsigned i=0;i<nativeSlots;++i) {
            bits[i/8]=1u<<(i%8);
            assert(route.route(main,nativeSlots,1,bits,bank));
            for (unsigned j=0;j<nativeSlots;++j) assert(banks[j]==(j==i ? main : extra));
            bits[i/8]=0;
            assert(!route.reuse(bits,bank,route.secondary));
            banks[i]=extra;
            route.secondary=false;
            assert(route.reuse(bits,bank,route.secondary));
            assert(route.route(main,nativeSlots,0,bits,bank));
            for (auto b:banks) assert(b==main);
            route.secondary=true;
        }
        for (bool secondary:{false,true}) {
            route.extra=extra;
            route.secondary=secondary;
            assert(route.route(main,nativeSlots,0,bits,bank));
            route.recovering=true;
            route.switchKiB=128;
            route.lateTV=true;
            route.tableRecovery=true;
            route.approachZ=-1;
            route.wideRecord=12;
            route.finalize(main,bank);
            assert(!route.watchWide && !route.preferReturn(12,1));
            assert(!route.tableRecovery);
            assert(!route.extra && !route.secondary && !route.recovering && !route.switchKiB && !route.lateTV);
            assert(banks[0]==main && banks[1]==extra);
            for (unsigned i=2;i<nativeSlots;++i) assert(!banks[i]);
            for (auto& b:banks) b=main;
        }
    }
    {
        constexpr uint32_t primary=100, extra=200, spare=300;
        constexpr uint32_t room=secondaryReserve+nextTVBytes+32;
        assert(spareCandidate(tablePoolBytes,tightFallbackBytes,narrowStart,16,true));
        assert(!spareCandidate(tablePoolBytes,tightFallbackBytes,narrowStart,15,true));
        assert(!spareCandidate(tablePoolBytes,tightFallbackBytes,narrowStart,16,false));
        assert(!spareCandidate(middleTables,tightFallbackBytes,narrowStart,16,true));
        assert(!spareCandidate(tablePoolBytes,tightFallbackBytes,narrowStart-1,16,true));
        assert(!spareCandidate(tablePoolBytes,tightFallbackBytes,fullTV,16,true));
        assert(!spareCandidate(tablePoolBytes,smallFallbackBytes,narrowStart,16,true));
        assert(spareFits(room,room,modelBytes));
        assert(!spareFits(room-1,room,modelBytes));
        assert(!spareFits(room,room-1,modelBytes));
        assert(!spareFits(room,room,modelBytes-1));
        uint32_t banks[nativeSlots]{};
        for (auto& b:banks) b=primary;
        auto bank=[&](unsigned i)->uint32_t& { return banks[i]; };
        uint8_t bits[7]={3};
        ModelRouting route{};
        route.extra=extra;
        route.chooseSpare(16,0,modelBytes,modelBytes,modelBytes,true,bits,bank);
        assert(route.current(primary)==primary);
        route.spare=spare;
#ifdef OUTDOOR_SPARE_TRIAL
        constexpr auto shortByOne=modelBytes-1;
        assert(!route.wantsSpare(20,0,shortByOne,shortByOne,false));
        assert(!route.plainApproach(modelBytes));
        {
            auto approach=route;
            approach.allowOverflow=true;
            assert(!approach.plainApproach(modelBytes));
            approach.sampleApproach(0,-1,shortByOne);
            assert(!approach.plainApproach(modelBytes));
            approach.sampleApproach(0,1,shortByOne);
            assert(approach.plainApproach(modelBytes));
            approach.sampleApproach(1,-1,shortByOne);
            assert(approach.plainApproach(modelBytes));
            approach.sampleApproach(0,0,shortByOne);
            assert(!approach.plainApproach(modelBytes));
            approach.sampleApproach(0,-1,modelBytes);
            assert(approach.plainApproach(modelBytes+4095));
            assert(!approach.plainApproach(modelBytes+4096));
            approach.secondary=true;
            assert(!approach.plainApproach(modelBytes));
            approach.secondary=false;
            approach.useSpare=true;
            assert(!approach.plainApproach(modelBytes));
        }
        assert(!route.plainReturn(32,shortByOne));
        route.allowOverflow=true;
        assert(!route.plainReturn(30,shortByOne));
        assert(route.plainReturn(31,100*1024-1));
        assert(route.plainReturn(32,100*1024-1));
        assert(!route.plainReturn(32,100*1024));
        {
            auto test=route;
            assert(!test.keepSecondary(31,0,98448,126128,-1,false));
            test.secondary=true;
            assert(test.keepSecondary(31,0,98448,126128,-1,false));
            assert(test.keepSecondary(31,0,100*1024-1,recoveryOpening,-1,false));
            assert(!test.keepSecondary(31,0,100*1024,recoveryOpening,-1,false));
            assert(!test.keepSecondary(31,0,98448,recoveryOpening-1,-1,false));
            assert(!test.keepSecondary(30,0,98448,126128,-1,false));
            assert(!test.keepSecondary(31,1,98448,126128,-1,false));
            assert(!test.keepSecondary(31,0,98448,126128,0,false));
            assert(!test.keepSecondary(31,0,98448,126128,1,false));
            assert(!test.keepSecondary(31,0,98448,126128,-1,true));
            test.allowOverflow=false;
            assert(!test.keepSecondary(31,0,98448,126128,-1,false));
        }
        assert(!route.wantsSpare(20,0,modelBytes,shortByOne,false));
        assert(!route.wantsSpare(20,0,shortByOne,modelBytes,false));
        assert(!route.wantsSpare(20,1,shortByOne,shortByOne,false));
        assert(route.wantsSpare(20,0,shortByOne,shortByOne,false));
        route.chooseSpare(20,0,shortByOne,shortByOne,shortByOne,false,bits,bank);
        assert(!route.useSpare);
        route.chooseSpare(20,0,shortByOne,shortByOne,modelBytes,false,bits,bank);
        assert(route.useSpare && route.current(primary)==spare);
        assert(route.wantsSpare(21,1,modelBytes,modelBytes,false));
        route.chooseSpare(21,0,modelBytes,modelBytes,modelBytes,false,bits,bank);
        assert(!route.useSpare);
        route.northReturn=true;
        assert(!route.eastFirst(0,0,false));
        assert(route.eastFirst(0,-1,false));
        assert(!route.eastFirst(1,-1,false) && !route.northReturn);
        route.northReturn=true;
        assert(!route.eastFirst(0,1,false) && !route.northReturn);
        route.northReturn=true;
        assert(!route.eastFirst(0,-1,true) && !route.northReturn);
#endif
        route.chooseSpare(16,0,modelBytes,modelBytes,modelBytes,true,bits,bank);
        assert(route.current(primary)==spare);
        route.chooseSpare(27,1,modelBytes,modelBytes,0,false,bits,bank);
        assert(route.current(primary)==spare);
        route.chooseSpare(27,0,modelBytes,modelBytes,modelBytes-1,true,bits,bank);
        assert(route.current(primary)==extra);
        route.chooseSpare(26,0,modelBytes,modelBytes,modelBytes,false,bits,bank);
        assert(route.current(primary)==primary);
        banks[1]=extra;
        route.chooseSpare(27,0,modelBytes,modelBytes,modelBytes,true,bits,bank);
        assert(route.route(primary,nativeSlots,2,bits,bank));
        assert(banks[0]==primary && banks[1]==extra);
        for (unsigned i=2;i<nativeSlots;++i) assert(banks[i]==spare);
        bits[0]=7;
        route.chooseSpare(27,0,modelBytes,modelBytes,0,false,bits,bank);
        assert(route.route(primary,nativeSlots,3,bits,bank));
        assert(banks[2]==spare && banks[3]==extra);

        // A freed primary beats the normal secondary preference only
        // for the final slot and when both heaps meet the model check.
        bits[0]=6;
        route.chooseSpare(30,0,modelBytes,modelBytes,0,false,bits,bank);
        assert(route.current(primary)==extra);
        route.chooseSpare(31,0,modelBytes-1,modelBytes,0,false,bits,bank);
        assert(route.current(primary)==extra);
        route.chooseSpare(31,0,modelBytes,modelBytes,0,false,bits,bank);
        assert(route.current(primary)==primary);
        bits[0]=5;
        route.chooseSpare(31,1,modelBytes,modelBytes,0,false,bits,bank);
        assert(route.current(primary)==primary);
        route.chooseSpare(31,0,180*1024,modelBytes,0,false,bits,bank);
        assert(route.current(primary)==extra);
        route.chooseSpare(31,0,modelBytes,modelBytes,modelBytes,true,bits,bank);
        assert(route.current(primary)==spare);
        for (auto& b:banks) b=primary;
        route.finalize(primary,bank);
        assert(!route.spare && !route.useSpare && !route.extra);
        assert(banks[0]==primary && banks[1]==extra && banks[2]==spare);
        for (unsigned i=3;i<nativeSlots;++i) assert(!banks[i]);
    }
    constexpr auto opening=minModels+structureReserve+4096;
    assert(!expandedModelBytes(24,opening));
    assert(!expandedModelBytes(33,opening));
    assert(!expandedModelBytes(32,opening-1));
    assert(expandedModelBytes(25,opening)==minModels);
    assert(expandedModelBytes(32,opening+8191)==minModels);
    assert(expandedModelBytes(32,opening+8192)==minModels+8192);
    assert(expandedModelBytes(32,1164764)==maxModels);
    constexpr auto halfStep=reducedWithPage+structureReserve+4096;
    assert(expandedModelBytes(32,halfStep-1,false,false,true)==reducedModels);
    assert(expandedModelBytes(32,halfStep,false,false,true)==reducedWithPage);
    assert(expandedModelBytes(32,halfStep+4095,false,false,true)==reducedWithPage);
    assert(expandedModelBytes(32,halfStep+4096,false,false,true)==maxModels);
    assert(expandedModelBytes(32,halfStep,false,false,false)==reducedModels);
    assert(expandedModelBytes(31,halfStep,false,false,true)==reducedModels);
    assert(extraBudget(32,reducedWithPage,small)==smallFallbackBytes);
    assert(!extraBudget(32,reducedWithPage,small-1));
    assert(extraBudget(32,reducedWithPage,reserve)==secondaryBytes);
    constexpr auto threshold=singlePoolLimit+structureReserve+4096;
    assert(expandedModelBytes(32,threshold-1,true)==maxModels);
    assert(expandedModelBytes(32,threshold,true)==singlePoolLimit);
    assert(expandedModelBytes(31,threshold,true)==maxModels);
    assert(expandedModelBytes(32,threshold,false)==maxModels);
    constexpr auto roomy=roomySinglePool+structureReserve+4096;
    assert(expandedModelBytes(32,roomy-1,true,true)==singlePoolLimit);
    assert(expandedModelBytes(32,roomy,true,true)==roomySinglePool);
    assert(expandedModelBytes(32,roomy,false,true)==maxModels);
    assert(expandedModelBytes(31,roomy,true,true)==maxModels);
    assert(expandedModelBytes(32,~0u,true,true)==roomySinglePool);
    assert(expandedModelBytes(32,~0u,true)==singlePoolLimit);
    assert(expandedModelBytes(32,~0u)==maxModels);
    for (unsigned bytes=opening;bytes<=opening+256*1024;bytes+=127) {
        const auto size=expandedModelBytes(32,bytes);
        assert(size>=minModels && size<=maxModels && !(size&8191));
        assert(size+structureReserve+4096<=bytes);
    }
    constexpr auto net=offlineReserve+metadataBudget;
    constexpr auto stage=arenaBytes+extraModelBytes+4096;
#ifdef OUTDOOR_HARDWARE32
    static_assert(previewSlots==32 && net==108*1024,"Hardware reserve");
    static_assert(nativeSlots==36 && nativeSlots*workBytes==105984,"Public seating reserve");
    assert(modelBudget(32,true)==548864 && modelBudget(32,false)==503808);
    assert(useOffline(32,0) && useOffline(32,1));
#endif
    assert(!canSplitDescriptors(net,stage,0));
    assert(!canSplitDescriptors(net,stage,previewSlots+1));
    for (unsigned n=1;n<=previewSlots;++n) {
        assert(!canSplitDescriptors(net-1,stage,n));
        const auto minimum=modelBudget(n,true)+4096+(useOffline(n,1) ? 0 : descriptorBytes(n));
        assert(!canSplitDescriptors(net,minimum-1,n));
        assert(canSplitDescriptors(net,minimum,n));
        assert(canSplitDescriptors(net,stage,n));
        assert(descriptorSlots(n)>=n && descriptorSlots(n)<=previewSlots);
        assert(descriptorBytes(n)>=0x280+24*(2*graphicsBlocks*n+1));
        const auto native=descriptorBytes(n);
        const auto splitCount=unsigned(useOffline(n,0))+unsigned(useOffline(n,1));
        assert(splitCount*native+256<=metadataBudget);
        assert(modelBudget(n,true)+(2-splitCount)*native<=arenaBytes+2*graphicsMetadata);
        assert(modelBudget(n,false)+2*native<=arenaBytes+2*graphicsMetadata);
    }
    assert(descriptorBytes(12)==10744 && descriptorBytes(16)==13624);
    assert(descriptorBytes(24)==17944);
    WorkPool work{};
    constexpr uint32_t address=0x070FB200;
    assert(!work.bind(address));
    work.stride=workBytes;
    assert(!work.bind(0) && !work.bind(address+4));
    work.bits[6]=1;
    assert(!work.bind(address));
    work.bits[6]=0;
    assert(work.bind(address) && work.count==nativeSlots && work.buffer==address);
    assert(!work.bind(address));
    work.bits[1]=255;
    work.detach(address+32);
    assert(work.bits[1]==255 && work.buffer==address);
    work.detach(address);
    assert(!work.count && !work.stride && !work.buffer && !work.bits[1]);
    ModelArena arena{};
    uint32_t heaps[nativeSlots]={};
    const uint32_t manager=0x30000000, parent=0x32000000, heap=0x32010000;
    assert(!arena.start(0) && arena.start(parent) && !arena.start(parent));
    assert(!arena.expects(manager+firstAllocator,0));
    for (unsigned i=0;i<nativeSlots;++i) {
        const auto alloc=manager+firstAllocator+bankStride*i;
        assert(!arena.ready(manager) && arena.expects(alloc,parent));
        if (i) assert(!arena.expects(alloc+4,parent));
        arena.attach(alloc,heap);
        heaps[i]=heap;
    }
    arena.descriptorParent=0x081CA0B8;
    auto at=[&](unsigned i)->uint32_t& { return heaps[i]; };
    assert(arena.ready(manager) && !arena.ready(manager+4));
    assert(!arena.start(parent) && !arena.expects(manager+firstAllocator,parent));
    constexpr auto larger=0x32100000u;
    assert(!arena.replaceEmpty(manager+4,larger,at));
    assert(!arena.replaceEmpty(manager,0,at));
    assert(!arena.replaceEmpty(manager,heap,at));
    // A mismatched last bank must leave the earlier banks untouched.
    heaps[nativeSlots-1]=heap+4;
    assert(!arena.replaceEmpty(manager,larger,at));
    for (unsigned i=0;i+1<nativeSlots;++i) assert(heaps[i]==heap);
    assert(arena.heap==heap && heaps[nativeSlots-1]==heap+4);
    heaps[nativeSlots-1]=heap;
    {
        auto changed=arena;
        assert(changed.replaceEmpty(manager,larger,at));
        assert(changed.heap==larger && changed.parent==parent && changed.ready(manager));
        for (auto ptr:heaps) assert(ptr==larger);
#ifdef OUTDOOR_HARDWARE32
        changed.structureParent=parent+0x100;
        changed.checkedCapacity=true;
#endif
        changed.detach(manager,at);
        assert(heaps[0]==larger);
        for (unsigned i=1;i<nativeSlots;++i) assert(!heaps[i]);
#ifdef OUTDOOR_HARDWARE32
        assert(!changed.structureParent && !changed.checkedCapacity);
#endif
        for (auto& ptr:heaps) ptr=heap;
    }
    arena.detach(manager+4,at);
    assert(arena.ready(manager) && heaps[1]==heap);
    heaps[2]=heap+4;
    arena.detach(manager,at);
    for (unsigned i=0;i<nativeSlots;++i)
        assert(heaps[i]==(i==0 ? heap : i==2 ? heap+4 : 0));
    assert(!arena.descriptorParent && !arena.ready(manager) && arena.start(parent));
    for (unsigned i=0;i<previewSlots;++i) {
        assert(!roomForModel(i,(i+1)*modelBytes-1));
        assert(roomForModel(i,(i+1)*modelBytes));
    }
    assert(!roomForModel(previewSlots,~0u));
    for (unsigned n=0;n<previewSlots;++n) {
        const unsigned required=(n+1)*graphicsRequest;
        assert(roomForGraphics(n,required,required));
        assert(!roomForGraphics(n,required-1,required));
        assert(!roomForGraphics(n,required,required-1));
    }
    assert(!roomForGraphics(previewSlots,~0u,~0u));
    constexpr auto minimum=denseGraphics+graphicsReserve+4096;
    for (unsigned channel:{0u,1u}) {
        constexpr auto balanced=balancedGraphics+graphicsReserve+4096;
        assert(trialGraphics(24,channel,minimum,false)==graphicsBytes[channel]);
        assert(trialGraphics(32,channel,balanced-1,false)==graphicsBytes[channel]);
        assert(trialGraphics(32,channel,balanced,false)==balancedGraphics);
        assert(trialGraphics(32,channel,minimum,false)==balancedGraphics);
        assert(trialGraphics(24,channel,minimum)==graphicsBytes[channel]);
        assert(trialGraphics(32,channel,minimum-1)==graphicsBytes[channel]);
        assert(trialGraphics(32,channel,minimum)==denseGraphics);
        assert(trialGraphics(33,channel,minimum)==graphicsBytes[channel]);
    }
    // Native banks alternate their parents. Each heap may only be
    // destroyed by the first bank, including after incomplete setup.
    for (unsigned size=1;size<=nativeSlots;++size) {
        GraphicsArena gfx[2]{};
        uint32_t banks[nativeSlots][2]{};
        for (unsigned i=0;i<size;++i) for (unsigned c=0;c<2;++c) {
            const auto area=graphicsArea(i,c);
            auto& g=gfx[area];
            assert(area==(i%2 ? 1-c : c));
            assert(!g.expects(i,0) && !g.expects(i+1,parent+area));
            if (i) assert(!g.expects(i,parent+1-area));
            assert(g.expects(i,parent+area));
            g.attach(parent+area,heap+area);
            banks[i][c]=g.heap;
        }
        if (size>1) banks[1][0]=heap+2;
        for (unsigned c=0;c<2;++c) {
            gfx[c].detach([&](unsigned n)->uint32_t& {
                return banks[n][graphicsArea(n,c)];
            });
            assert(!gfx[c].bound && !gfx[c].heap && !gfx[c].parent);
            assert(banks[0][c]==heap+c);
        }
        for (unsigned i=1;i<size;++i) {
            assert(banks[i][0]==(i==1 ? heap+2 : 0));
            assert(!banks[i][1]);
        }
    }
    ActorLookup index{};
    constexpr uint32_t base=0x30C362A0;
    assert(index.lookup(base)==previewSlots);
    index.base=base;
    for (unsigned i=0;i<previewSlots;++i) {
        auto actor=base+workBytes*i;
        index.bind(actor,previewSlots-1-i);
        assert(index.lookup(actor)==previewSlots-1-i);
        assert(index.lookup(actor+4)==previewSlots);
    }
    assert(index.lookup(base-1)==previewSlots);
    assert(index.lookup(base+previewSlots*workBytes)==previewSlots);
    const auto last=base+(nativeSlots-1)*workBytes;
    index.bind(last,previewSlots-1);
    assert(index.lookup(last)==previewSlots-1);
    assert(index.block(last+workBytes)==nativeSlots);
    for (unsigned i=0;i<nativeSlots;++i) {
        const auto actor=base+i*workBytes;
        assert(soundOwner(base,actor+0x2E0)==actor);
        assert(!soundOwner(base,actor+0x2DC));
        assert(!soundOwner(base,actor+0x2E4));
    }
    assert(!soundOwner(0,0x2E0));
    assert(!soundOwner(base,base-1));
    assert(!soundOwner(base,base+0x14));
    assert(!soundOwner(base,last+workBytes+0x2E0));
    assert(!soundOwner(base,0xffffffff));
    assert(!publicSeat(0x8EA738,0x2A6A));
    assert(townWorker(0x8F8120,0x206B,2));
    for (unsigned item:{0x2064u,0x2065u}) {
        assert(townWorker(0x8EA738,item,2));
        assert(!townWorker(0x8EA738,item,1));
        assert(!townWorker(0x8EA738,item|0x10000,2));
        assert(!townWorker(0x8F8120,item,2));
    }
    assert(!townWorker(0x8EA738,0x206B,2));
    assert(!townWorker(0x8EA738,0x2066,2));
    assert(!townWorker(0x8F8120,0x206B,6));
    assert(!townWorker(0x8F8120,0x1206B,2));
    assert(!townWorker(0,0x206B,2));
    index.bind(base,1);
    assert(index.lookup(base)==1);
    index=ActorLookup{};
    assert(index.lookup(base)==previewSlots);
    StageInfo info{2,0x88B3F0,0,0x88B400,0};
    Command src[]={{2,1,0x95A8F4},{0,15,villageList}}, out[4]{};
    assert(extend(info,src,out));
    assert(out[0].id==2 && out[0].data==src[0].data && out[0].count==1);
    unsigned n=0, managers=0;
    for(unsigned i=1;i<4;++i) {
        assert(out[i].id==0);
        for(unsigned j=0;j<out[i].count;++j) {
            auto addr=out[i].data+8*j;
            if(addr==campManager) { assert(n==1); ++managers; }
            else { assert(addr==villageList+8*n); ++n; }
        }
    }
    assert(n==15 && managers==1 && src[1].count==15);
    assert(!extend(info,nullptr,out));
    src[1].count=16;
    assert(!extend(info,src,out));
    src[1].count=15;
    info.modules=campModules;
    assert(!extend(info,src,out));
}
