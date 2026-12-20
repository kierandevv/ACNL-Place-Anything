#pragma once
#include <stdint.h>

namespace outdoor {
// EUR WA 1.5 stage::Info and stage::Command use 32-bit game addresses.
struct StageInfo {
    uint32_t count, commands, field, entrances, modules;
};
struct Command {
    uint16_t id, count;
    uint32_t data;
};
static_assert(sizeof(StageInfo)==20 && sizeof(Command)==8, "Stage ABI");
constexpr uint32_t villageInfo=0x88A508, villageList=0xAC2888;
constexpr uint32_t campManager=0xAC2AD0, campModules=0x88B534;
// Only explicit density builds widen the work pool.
#if defined(OUTDOOR_CAPACITY_TRIAL) || defined(OUTDOOR_HARDWARE32)
constexpr unsigned previewSlots=32;
#else
constexpr unsigned previewSlots=24;
#endif
// Public seats share the village work pool, but never occupy display
// indices. Keep the 32-bit trace masks and model/graphics budgets separate.
#ifdef OUTDOOR_HARDWARE32
constexpr unsigned nativeSlots=previewSlots+4;
#else
constexpr unsigned nativeSlots=previewSlots+1;
#endif
constexpr unsigned baselineSlots=3;
constexpr uint32_t workBytes=2944, modelBytes=96000;

// EUR BsFtrMgr::WorkPool. The native initializer computes the stride
// and resets the allocation bitmap when given zero blocks.
struct WorkPool {
    uint32_t stride,count,buffer;
    uint8_t bits[7],padding;
    bool bind(uint32_t address) {
        if (!address || (address&31) || stride!=workBytes || buffer || count) return false;
        for (auto byte:bits) if (byte) return false;
        buffer=address;
        count=nativeSlots;
        return true;
    }
    void detach(uint32_t address) {
        if (address && buffer==address) *this=WorkPool{};
    }
};
static_assert(sizeof(WorkPool)==20 && nativeSlots<=38,"EUR work pool ABI");

constexpr uint32_t structureSite=0x952C68, structureBytes=0x500000;
// Budget only a verified opening. Leave 384 KiB for later structure
// activity plus a page for alignment and allocator metadata.
constexpr uint32_t structureReserve=384*1024;
constexpr uint32_t minModels=640*1024, maxModels=744*1024;
// At 32 actors a single extra aligned page can keep the last request
// above the 96,000-byte admission threshold. Keep both reserves intact.
constexpr uint32_t singlePoolLimit=maxModels+4096;
constexpr uint32_t reducedModels=maxModels-8192;
constexpr uint32_t reducedWithPage=reducedModels+4096;
// Dense layouts with both a saved TV and supported items. Four more
// primary pages cover model replacements without cutting the stage reserve.
constexpr uint32_t tablePoolBytes=maxModels+16*1024;
// A tight stage with a TV may leave only 204 KiB in the second
// pool. Use the intermediate step when the full 792 KiB cannot fit.
constexpr uint32_t middleTables=tablePoolBytes+24*1024;
constexpr uint32_t extendedTables=tablePoolBytes+32*1024;
constexpr uint32_t tableSwitch=140*1024;
#ifdef OUTDOOR_SPARE_TRIAL
// One more page can keep a 92,888-byte hole above the 96,000-byte
// admission minimum after a replacement. Keep the full structure margin.
constexpr uint32_t narrowTables=tablePoolBytes+4096;
#endif
constexpr uint32_t tableBudget(uint32_t space) {
    return space>=extendedTables+structureReserve+4096 ? extendedTables :
           space>=middleTables+structureReserve+4096 ? middleTables :
#ifdef OUTDOOR_SPARE_TRIAL
           space>=narrowTables+structureReserve+4096 ? narrowTables :
#endif
           tablePoolBytes;
}
#ifdef OUTDOOR_SPARE_TRIAL
// The 764 KiB step uses the same secondary and TV reserves as 760.
constexpr uint32_t routingBudget(uint32_t actual) {
    return actual==narrowTables ? tablePoolBytes : actual;
}
#endif
constexpr bool largeTablePool(uint32_t primary) {
    return primary==middleTables || primary==extendedTables;
}
constexpr bool tablePoolFits(unsigned cap,uint32_t space) {
    return cap==32 && space>=tablePoolBytes+structureReserve+4096;
}
// A delayed table can need four more pages when both attachments are
// last. Reserve them only if the full structure margin is still available.
constexpr uint32_t roomySinglePool=singlePoolLimit+16*1024;
inline uint32_t expandedModelBytes(unsigned cap,uint32_t space,bool singlePool=false,bool fullCluster=false,bool pooled=false) {
    const auto keep=structureReserve+4096;
    if (cap<=24 || cap>32 || space<keep+minModels) return 0;
    if (singlePool && cap==32 && space>=keep+singlePoolLimit)
        return fullCluster && space>=keep+roomySinglePool ? roomySinglePool : singlePoolLimit;
    // Only the verified 32-slot bank router has a tested half-step here.
    if (pooled && cap==32 && space>=keep+reducedWithPage && space<keep+maxModels)
        return reducedWithPage;
    const auto bytes=(space-keep)&~8191u;
    return bytes>maxModels ? maxModels : bytes;
}
// The first model allocator owns a locked game heap. Later banks borrow
// it, retaining their own allocator object, graphics allocations and model data.
constexpr uint32_t arenaBytes=0x82000, extraModelBytes=0x8000;
constexpr uint32_t bankStride=20, firstAllocator=0x24;
// Optional second model heap for dense towns. The game
// records ownership per bank, independently of the actor slot number.
constexpr uint32_t secondaryBytes=396*1024, compactBytes=376*1024;
constexpr uint32_t fallbackBytes=256*1024, smallFallbackBytes=240*1024;
// Two extra pages can keep a replacement above modelBytes when
// the building heap caps the primary at 736 or 740 KiB.
constexpr uint32_t balancedBytes=smallFallbackBytes+8192;
constexpr bool smallPool(uint32_t bytes) {
    return bytes==smallFallbackBytes || bytes==balancedBytes;
}
constexpr uint32_t tightFallbackBytes=216*1024, tvFallbackBytes=204*1024;
constexpr uint32_t nextTVBytes=20*1024, tvRoomyBytes=208*1024;
constexpr uint32_t secondaryReserve=128*1024, poolAllowance=8*1024;
constexpr uint32_t switchAt=144*1024, compactSwitch=136*1024;
constexpr uint32_t recoveryOpening=112*1024;

// Keep an extra 20 KiB in a tight stage when the primary reached its
// maximum. A smaller primary may already be short of model memory.
inline uint32_t extraBudget(unsigned limit,uint32_t primary,uint32_t stage) {
    if (limit<=24 || limit>32) return 0;
    constexpr auto keep=secondaryReserve+poolAllowance;
    // One allocation step below 744 KiB, retain the full secondary
    // when it fits. Otherwise use the largest tested small pool that fits.
    if (limit==32 && (primary==reducedModels || primary==reducedWithPage) && stage<secondaryBytes+keep) {
        if (stage>=balancedBytes+keep) return balancedBytes;
        return stage>=smallFallbackBytes+keep ? smallFallbackBytes : 0;
    }
    if ((primary==maxModels || (limit==32 && (primary==singlePoolLimit || primary==tablePoolBytes || largeTablePool(primary)))) &&
        stage<secondaryBytes+keep+(secondaryBytes-compactBytes)) {
        if (stage>=compactBytes+keep) return compactBytes;
        // Only use the smaller fallback on the tested 32-slot configuration.
        if (limit==32) {
            if (stage>=fallbackBytes+keep) return fallbackBytes;
            if (stage>=smallFallbackBytes+keep) return smallFallbackBytes;
            if (stage>=tightFallbackBytes+keep) return tightFallbackBytes;
        }
        return 0;
    }
    return stage>=secondaryBytes+keep ? secondaryBytes : 0;
}
// A TV can arrive after both heaps are live. Reserve its programme
// space when the primary has the extra page and the stage is tight.
constexpr bool lateTVBudget(uint32_t primary,uint32_t bytes,uint32_t stage) {
    return primary==singlePoolLimit && bytes==tightFallbackBytes &&
           stage<bytes+secondaryReserve+poolAllowance+nextTVBytes;
}
// Leave room for a native block header on each of the model and
// programme allocations. Use the same cutoff before and after admission.
constexpr uint32_t tvRoomyOpening=tvRoomyBytes+secondaryReserve+nextTVBytes+32;
// An obstructed floor piece changes the order of model loads. Start
// 204 KiB fallback early. Extend this to 208 KiB on the northbound
// approach where the horizon can expose an extra row.
constexpr bool earlyTableBank(uint32_t primary,uint32_t bytes,unsigned occupied,
                              unsigned waiting,uint32_t models,uint32_t stage,bool north=false) {
    return primary==middleTables && bytes==tightFallbackBytes && waiting &&
           occupied>=27 && models<148*1024 &&
           (stage<tvRoomyOpening ||
            (north && stage<tightFallbackBytes+secondaryReserve+nextTVBytes+poolAllowance));
}
// A missing table and its child change two slots in the initial load.
// Keep the original TV reserve boundaries and open before the next large model.
constexpr bool earlyWideBank(uint32_t primary,uint32_t bytes,unsigned occupied,
                             uint32_t models,uint32_t stage) {
    return primary==middleTables && occupied>=26 && models<176*1024 &&
           ((bytes==smallFallbackBytes && stage>=smallFallbackBytes+secondaryReserve+poolAllowance &&
             stage<fallbackBytes+secondaryReserve+poolAllowance) ||
            (bytes==tightFallbackBytes && stage>=tvRoomyOpening &&
             stage<tightFallbackBytes+secondaryReserve+nextTVBytes+poolAllowance));
}
constexpr uint32_t replacementRoom=modelBytes+28*1024;
constexpr bool earlySwitch(unsigned occupied,uint32_t models) {
    return models<128*1024 && (occupied==31 || models<replacementRoom);
}
// NextTV can move into the largest opening on a programme change.
// A saved or carried TV can be switched on later. Check only at pool creation.
template<class HasTV>
inline uint32_t reserveTV(uint32_t bytes,uint32_t stage,HasTV hasTV) {
    constexpr auto target=secondaryReserve+nextTVBytes;
    if (bytes!=tightFallbackBytes || stage>=bytes+target+poolAllowance || !hasTV())
        return bytes;
    // The measured stage opening already accounts for page alignment.
    // Allow a native block header each for the model and programme heaps.
    return stage>=tvRoomyOpening ? tvRoomyBytes : tvFallbackBytes;
}
// The saved TV narrows a 216 KiB offer to 204 or 208 KiB. Move
// the next model off the primary before it consumes the last large gap.
constexpr bool earlyNarrowBank(uint32_t primary,uint32_t bytes,unsigned occupied,
                               uint32_t models,uint32_t stage) {
    return primary==tablePoolBytes && bytes==tightFallbackBytes &&
           occupied>=27 && models<176*1024 &&
           stage>=tightFallbackBytes+secondaryReserve+poolAllowance &&
           stage<tightFallbackBytes+secondaryReserve+nextTVBytes+poolAllowance;
}
constexpr bool tableRouting(uint32_t primary,uint32_t bytes) {
    return (primary==tablePoolBytes && (bytes==smallFallbackBytes ||
             bytes==tvRoomyBytes || bytes==tvFallbackBytes)) ||
           (largeTablePool(primary) && (bytes==smallFallbackBytes ||
             bytes==tightFallbackBytes || bytes==tvRoomyBytes || bytes==tvFallbackBytes));
}
constexpr uint32_t switchThreshold(uint32_t bytes) {
    // With a small pool a secondary gap can fit a replacement
    // plus the next admission even when it falls just below 128 KiB.
    return smallPool(bytes) ? replacementRoom :
           (bytes==compactBytes || bytes==tvFallbackBytes ? compactSwitch : switchAt);
}
// In a crowded view, switching before the next replacement can keep
// both heaps above the admission minimum. Check density only in that band.
template<class Crowded>
inline bool needsExtra(uint32_t bytes,uint32_t models,Crowded crowded,bool lastPage=false,uint32_t primary=0) {
    if (bytes!=fallbackBytes && !smallPool(bytes) && bytes!=tightFallbackBytes)
        return models<switchThreshold(bytes);
    const auto trigger=tableRouting(primary,bytes) ? tableSwitch :
                       (lastPage ? 132u*1024 : 128u*1024);
    return models<modelBytes || (models<trigger && crowded());
}

// BankTable<FtrModelBank,50>::IsAllocated reads the bitmap at +0x3f4.
// Validate the table entry and the whole leaf function once before use.
// Only the original European profile can propose the later code address.
constexpr uint32_t modelTable=0x8f90a8, bitmapMethod=0x82d144;
template<class Match>
uint32_t verifiedBitmap(unsigned late,Match match) {
    if (late && late!=40) return 0;
    uint32_t method=bitmapMethod;
    if (!match(modelTable+8,method)) {
        if (!late || !match(modelTable+8,method+late)) return 0;
        method+=late;
    }
    constexpr uint32_t words[]={0xe3510032,0xe2800ffd,0x23a00000,0x2a000003,
        0xe7d001a1,0xe2011007,0xe1a00130,0xe2000001,0xe12fff1e};
    for (auto word:words) {
        if (!match(method,word)) return 0;
        method+=4;
    }
    return method-sizeof(words);
}

// Trial for the narrow TV pool. The stage may have a second free
// extent large enough for one complete bank. Never split a request.
constexpr uint32_t spareBytes=100*1024;
constexpr bool spareCandidate(uint32_t primary,uint32_t bytes,uint32_t stage,
                              unsigned occupied,bool customizedFloor) {
    return customizedFloor && occupied>=16 && primary==tablePoolBytes &&
           bytes==tightFallbackBytes &&
           stage>=tightFallbackBytes+secondaryReserve+poolAllowance &&
           stage<tightFallbackBytes+secondaryReserve+poolAllowance+nextTVBytes;
}
constexpr bool spareFits(uint32_t before,uint32_t after,uint32_t usable) {
    return before>=secondaryReserve+nextTVBytes+32 && after>=before && usable>=modelBytes;
}

// A pressure eviction can guide only the next restore poll. A cancelled
// request or a new candidate must not inherit the old heap preference.
struct ModelReplacement {
    unsigned record;
    uint32_t item;
    bool matches(unsigned index,uint32_t word) const {
        return item && record==index && item==word;
    }
};

struct ModelRouting {
    ModelReplacement replacement{};
    ModelReplacement takeReplacement() {
        const auto queued=replacement;
        replacement={};
        return queued;
    }
    uint32_t extra=0;
    uint32_t spare=0;
    bool useSpare=false, spareDeclined=false;
    bool secondary=false;
    bool recovering=false;
    uint8_t switchKiB=0;
    bool lateTV=false;
#ifdef OUTDOOR_SPARE_TRIAL
    bool northReturn=false;
    bool allowOverflow=false;
    bool southRoom=false;

    // A full-slot retirement and its next poll should break ties alike.
    static constexpr uint32_t tightOpening=100*1024;
    bool plainReturn(unsigned occupied,uint32_t lastOpening) const {
        return allowOverflow && occupied>=31 && lastOpening<tightOpening;
    }

    // A tight primary sample from a different direction can reorder the
    // first replacement after a turn. Only reuse it with a fallback bank.
    void sampleApproach(unsigned pending,int dz,uint32_t available) {
        if (!pending) southRoom=dz>0 || available>=modelBytes;
    }
    // Leave a page for alignment when ranking distant candidates.
    bool plainApproach(uint32_t lastOpening) const {
        return allowOverflow && southRoom && !secondary && !useSpare &&
               lastOpening<modelBytes+4096;
    }

    // Keep consecutive northbound requests in the secondary pool when
    // a small allocation could split the last usable primary opening.
    bool keepSecondary(unsigned occupied,unsigned pending,uint32_t primary,
                       uint32_t available,int dz,bool customizedFloor) const {
        return allowOverflow && secondary && !pending && occupied==31 &&
               primary<tightOpening && available>=recoveryOpening &&
               dz<0 && !customizedFloor;
    }

    // The 764 KiB trial can spend the spare on a plain piece when
    // neither regular pool can take a model. Pin pending admissions.
    bool wantsSpare(unsigned occupied,unsigned pending,uint32_t mainBytes,
                    uint32_t extraBytes,bool customizedFloor) const {
        if (pending) return useSpare;
        return (customizedFloor && occupied>=16) ||
               (allowOverflow && mainBytes<modelBytes && extraBytes<modelBytes);
    }

    bool eastFirst(int dx,int dz,bool blocked) {
        if (blocked || dx || dz>0) northReturn=false;
        return spare && northReturn && dz<0;
    }
#endif
    // Retain the original size after allocation reduces the stage opening.
    uint32_t bytes=secondaryBytes;
    bool preferMatchingModels() const {
        return smallPool(bytes) || switchKiB==tableSwitch/1024;
    }
    uint8_t previous[(nativeSlots+7)/8]{};
    bool balanceLast=false;
    bool tableRecovery=false;
    bool watchWide=false, southEntry=false;
    int8_t approachZ=0;
    uint8_t wideRecord=0;

    // A newly blocked support changes the load order even if both banks
    // already exist. Remember only the first approach for this pool pair.
    void blockedWide(uint8_t record,int dz) {
        if (!watchWide) return;
        watchWide=false;
        if (!dz) return;
        tableRecovery=true;
        wideRecord=record;
        approachZ=dz;
    }
    void entryWide(uint8_t record,int dz) {
        if (tableRecovery && bytes==tvRoomyBytes && dz>0) {
            southEntry=true;
            wideRecord=record;
        }
    }
    bool preferTiedLoad(bool singleTile) const {
        return tableRecovery && (bytes==tvRoomyBytes ||
            bytes==(singleTile ? tvFallbackBytes : smallFallbackBytes));
    }
    bool preferReturn(uint8_t record,int dz) const {
        return approachZ && record==wideRecord && dz==-approachZ;
    }

    // Capture the initial free block before any replacement. A queued
    // obstacle changes the packing of the 208 KiB TV pool for its lifetime.
    void configureRecovery(uint32_t primary,uint32_t opening,bool waiting) {
        approachZ=0;
        southEntry=false;
        watchWide=primary==middleTables && bytes==tvRoomyBytes && !waiting &&
                  opening>=replacementRoom;
        tableRecovery=primary==middleTables &&
            (bytes==smallFallbackBytes || bytes==tvFallbackBytes ||
             (bytes==tvRoomyBytes && waiting && opening>=replacementRoom));
    }

    // Compare the last admission snapshot with the current bitmap.
    // A freed bank still has its old heap pointer until route() runs.
    template<class HeapAt>
    bool reuse(const uint8_t* bits,HeapAt heapAt,bool fallback) const {
        for (unsigned i=0;i<nativeSlots;++i)
            if ((previous[i/8] & ~bits[i/8]) & (1u<<(i%8)))
                return heapAt(i)==extra;
        return fallback;
    }

    uint32_t current(uint32_t main) const { return useSpare ? spare : secondary ? extra : main; }
    bool owns(uint32_t main,uint32_t ptr) const {
        return ptr && (ptr==main || ptr==extra || ptr==spare);
    }

    template<class HeapAt>
    void chooseSpare(unsigned occupied,unsigned pending,uint32_t mainBytes,
                     uint32_t extraBytes,uint32_t freeSpare,bool customizedFloor,
                     const uint8_t* bits,HeapAt heapAt) {
        if (!spare || pending) return;
#ifdef OUTDOOR_SPARE_TRIAL
        useSpare=freeSpare>=modelBytes && wantsSpare(occupied,0,mainBytes,extraBytes,customizedFloor);
#else
        useSpare=customizedFloor && occupied>=16 && freeSpare>=modelBytes;
#endif
        if (occupied>=27 && mainBytes<180*1024 && extraBytes>=modelBytes)
            secondary=true;
        else if (occupied<27 && mainBytes>=modelBytes)
            secondary=false;
        // Refill the just-released bank on a full row. Moving this
        // request to a different heap can fragment both on the return.
        if (occupied==31 && mainBytes>=modelBytes && extraBytes>=modelBytes)
            secondary=reuse(bits,heapAt,secondary);
    }

    bool choose(unsigned occupied,unsigned pending,uint32_t mainBytes,uint32_t extraBytes,bool preferExtra) const {
        if (pending) return secondary;
        if (!occupied && mainBytes>=modelBytes) return false;
        if (mainBytes<modelBytes && extraBytes>=modelBytes) return true;
        if (extraBytes<modelBytes && mainBytes>=modelBytes) return false;
        const auto threshold=switchKiB ? switchKiB*1024u : switchThreshold(bytes);
        return preferExtra || (mainBytes<threshold && extraBytes>=threshold);
    }

    // After a stage shortage, reuse a released primary bank for the
    // final slot if its heap has headroom. No vacancy keeps the usual
    // choice. Never switch heaps while an actor is pending.
    template<class HeapAt>
    bool select(unsigned occupied,unsigned pending,uint32_t mainBytes,uint32_t extraBytes,
                const uint8_t* bits,HeapAt heapAt,bool differentItem=false,bool waiting=false) const {
        if (pending) return secondary;
        // At the last replacement both heaps may fit one admission but
        // lack space for a typical replacement plus another admission.
        // Take the larger opening to limit fragmentation in this band.
        if (occupied==31 && mainBytes>=modelBytes && extraBytes>=modelBytes) {
            const bool mainTight=mainBytes<replacementRoom;
            const bool extraTight=extraBytes<replacementRoom;
            if ((balanceLast && mainTight && extraTight) ||
                (tableRecovery && (waiting || bytes==tvRoomyBytes) && (mainTight || extraTight)))
                return extraBytes>mainBytes;
        }
        if (differentItem && lateTV && !recovering && occupied==31 &&
            mainBytes>=replacementRoom && extraBytes>=modelBytes &&
            extraBytes<replacementRoom) return false;
        // Leave room for a 28 KiB model on the final replacement after
        // a stage shortage. Do not bypass the native admission check.
        if (recovering && lateTV && occupied==31) {
            if (mainBytes>=modelBytes && mainBytes<recoveryOpening &&
                extraBytes>=replacementRoom) return true;
            if (extraBytes>=modelBytes && extraBytes<recoveryOpening &&
                mainBytes>=replacementRoom) return false;
        }
        if (recovering && (bytes==tightFallbackBytes || bytes==tvFallbackBytes || bytes==tvRoomyBytes) &&
            occupied==31 &&
            mainBytes>=recoveryOpening && extraBytes>=switchAt && mainBytes<switchAt)
            return reuse(bits,heapAt,true);
        return choose(occupied,0,mainBytes,extraBytes,reuse(bits,heapAt,secondary));
    }

    // Validate all pointers and the complete bitmap count before writing.
    // Free banks can be reused in a different order after each pickup.
    template<class HeapAt>
    bool valid(uint32_t main,unsigned size,unsigned used,const uint8_t* bits,HeapAt heapAt) const {
        if (!main || extra==main || size!=nativeSlots || !bits) return false;
        auto allocated=[bits](unsigned i){ return bits[i/8]&(1u<<(i%8)); };
        unsigned count=0;
        for (unsigned i=0;i<size;++i) {
            if (!owns(main,heapAt(i))) return false;
            count+=bool(allocated(i));
        }
        return count==used && count<size;
    }

    template<class HeapAt>
    bool route(uint32_t main,unsigned size,unsigned used,const uint8_t* bits,HeapAt heapAt) {
        if (!extra || !valid(main,size,used,bits,heapAt)) return false;
        auto allocated=[bits](unsigned i){ return bits[i/8]&(1u<<(i%8)); };
        for (unsigned i=0;i<sizeof(previous);++i) previous[i]=bits[i];
        for (unsigned i=0;i<size;++i) {
            auto& bank=heapAt(i);
            if (!allocated(i) && bank!=current(main)) bank=current(main);
        }
        return true;
    }

    // The normal arena detach leaves bank zero as the primary owner.
    // Restore one owner for each heap even when all banks became free
    // and the last route no longer references one of the heaps.
    template<class HeapAt>
    void finalize(uint32_t main,HeapAt heapAt) {
        if (!extra) return;
        unsigned owners=0;
        for (unsigned i=0;i<nativeSlots;++i) {
            auto& bank=heapAt(i);
            if (owns(main,bank)) {
                bank=owners==0 ? main : owners==1 ? extra : owners==2 ? spare : 0;
                ++owners;
            }
        }
        *this=ModelRouting{};
    }
};

struct ModelArena {
    uint32_t owner=0, heap=0, parent=0;
    // Selected once before the first bank. The native graphics heaps own
    // their metadata children and destroy them with the scene.
    uint32_t descriptorParent=0;
    unsigned bound=0;
    bool building=false;
#ifdef OUTDOOR_HARDWARE32
    bool checkedCapacity=false;
    uint32_t structureParent=0;
#endif

    bool start(uint32_t stageHeap) {
        if (building || owner || !stageHeap) return false;
        parent=stageHeap;
        building=true;
        return true;
    }
    bool expects(uint32_t alloc,uint32_t source) const {
        return building && parent==source && alloc>firstAllocator &&
               (!bound || (heap && alloc==owner+firstAllocator+bankStride*bound));
    }
    void attach(uint32_t alloc,uint32_t ptr) {
        if (!bound) { owner=alloc-firstAllocator; heap=ptr; }
        if (++bound==nativeSlots) building=false;
    }
    bool ready(uint32_t manager) const {
        return !building && heap && owner==manager && bound==nativeSlots;
    }
    // Check every alias before changing any. The caller must verify
    // both native heaps and that the old pool has no live allocations.
    template<class HeapAt>
    bool replaceEmpty(uint32_t manager,uint32_t next,HeapAt heapAt) {
        if (!manager || !ready(manager) || !next || next==heap) return false;
        for (unsigned i=0;i<bound;++i)
            if (heapAt(i)!=heap) return false;
        for (unsigned i=0;i<bound;++i) heapAt(i)=next;
        heap=next;
        return true;
    }
    // The native finalizer visits every bank. Leave the first heap pointer
    // for it to destroy once. Never clear a different manager's resources.
    template<class HeapAt>
    void detach(uint32_t manager,HeapAt heapAt) {
        if (!owner || owner!=manager) return;
        for (unsigned i=1;i<bound;++i) {
            auto& ptr=heapAt(i);
            if (ptr==heap) ptr=0;
        }
        *this=ModelArena{};
    }
};
// Each graphics channel uses a separate native VramExpHeap. All banks
// retain independent allocations. Reserve the original descriptor quota
// plus space for holes and the free tail, even at maximum occupancy.
constexpr uint32_t graphicsSlot[2]={20500,5500};
constexpr uint32_t graphicsBytes[2]={168*1024,168*1024};
// Check each parent separately. Only the dedicated emulator trial uses
// the 256 KiB tier. Hardware32 can take a smaller fragmentation allowance.
constexpr uint32_t denseGraphics=256*1024, balancedGraphics=192*1024, graphicsReserve=384*1024;
constexpr uint32_t trialGraphics(unsigned limit,unsigned area,uint32_t block,bool emulatorTrial=true) {
    return limit>24 && limit<=32 &&
           block>=(emulatorTrial ? denseGraphics : balancedGraphics)+graphicsReserve+4096
        ? (emulatorTrial ? denseGraphics : balancedGraphics) : graphicsBytes[area];
}
// A 1,000-byte native descriptor heap budgets 15 blocks. Under arbitrary
// pickup order, each live block can have a gap before it plus one tail.
constexpr uint32_t graphicsBlocks=(1000-0x280)/24;
// Retain the regular reservation through cap 24. Only the separate
// capacity trial can enable the larger descriptor tier.
constexpr unsigned descriptorSlots(unsigned cap) {
    return cap>24 ? 32 : cap<12 ? 14 : cap>=22 ? 24 : cap+2;
}
constexpr uint32_t descriptorBytes(unsigned cap) {
    return 0x280+24*(2*graphicsBlocks*descriptorSlots(cap)+1);
}
constexpr uint32_t graphicsMetadata=descriptorBytes(24);
// Keep the original combined stage ceiling even without a spare parent.
#ifdef OUTDOOR_HARDWARE32
constexpr bool useOffline(unsigned,unsigned) { return true; }
constexpr uint32_t modelBudget(unsigned cap,bool split) {
    return split ? 536*1024 : cap>24 ? 492*1024 : 504*1024;
}
constexpr uint32_t metadataBudget=48*1024;
static_assert(2*descriptorBytes(32)+256<=metadataBudget,"Both physical areas");
static_assert(modelBudget(32,true)+16384<=arenaBytes+2*graphicsMetadata &&
              modelBudget(32,false)+2*descriptorBytes(32)+16384<=arenaBytes+2*graphicsMetadata,
              "Hardware stage budget");
#else
// Above 24, only one of the two descriptor heaps fits the offline budget.
constexpr bool useOffline(unsigned cap,unsigned area) {
    return cap<=24 || area==0;
}
constexpr uint32_t modelBudget(unsigned cap,bool split) {
    return cap<=24 ? arenaBytes+(split ? extraModelBytes : 0) :
           split ? arenaBytes+8192 : arenaBytes-12288;
}
constexpr uint32_t metadataBudget=36*1024;
static_assert(2*graphicsMetadata+2*128<=metadataBudget,"Allow native heap headers");
static_assert(extraModelBytes<=2*graphicsMetadata,"Keep original stage envelope");
static_assert(descriptorBytes(32)+128<=metadataBudget,"Trial descriptor budget");
static_assert(modelBudget(32,true)+descriptorBytes(32)<=arenaBytes+2*graphicsMetadata &&
              modelBudget(32,false)+2*descriptorBytes(32)<=arenaBytes+2*graphicsMetadata,
              "Trial stage budget");
#endif
// EUR sead::ExpHeap. Select smallest fit only on a newly created,
// empty model pool. Unexpected layouts retain the game's default.
constexpr uint32_t expHeapType=0x905A88;
constexpr uint32_t modeOffset=0x74, usedCountOffset=0x90;
inline bool selectSmallestFit(unsigned cap,uint32_t heapSize,uint32_t expected,
                              uint32_t type,uint32_t usedCount,uint8_t& mode) {
    if (cap<=24 || cap>32 || type!=expHeapType || heapSize!=expected ||
        !expected || usedCount || mode!=0) return false;
    mode=1;
    return true;
}
constexpr uint32_t offlineReserve=60*1024;
inline bool canSplitDescriptors(uint32_t available,uint32_t stageAvailable,unsigned cap) {
    // Count the second descriptor heap when it remains on the stage.
    const auto stageBytes=modelBudget(cap,true)+(useOffline(cap,1) ? 0 : descriptorBytes(cap));
    return cap && cap<=previewSlots && available>=offlineReserve+metadataBudget &&
           stageAvailable>=stageBytes+4096;
}
constexpr uint32_t graphicsAlignment=128;
constexpr uint32_t graphicsRequest=graphicsSlot[0]+graphicsBlocks*graphicsAlignment;
static_assert(2*graphicsMetadata<previewSlots*2*1000,"Graphics descriptor budget");
// Odd banks reverse the two parents. Keep both native memory areas in
// their original roles. Either may receive the larger request next.
constexpr unsigned graphicsArea(unsigned bank,unsigned channel) {
    return (bank&1)^channel;
}
struct GraphicsArena {
#ifdef OUTDOOR_HARDWARE32
    uint32_t bytes=0;
#endif
    uint32_t heap=0,parent=0;
    unsigned bound=0;
    bool expects(unsigned bank,uint32_t source) const {
        return source && bank==bound && bank<nativeSlots &&
               (!bound || (source==parent && heap));
    }
    void attach(uint32_t source,uint32_t ptr) {
        parent=source;
        heap=ptr;
        ++bound;
    }
    template<class HeapAt>
    void detach(HeapAt heapAt) {
        for (unsigned i=1;i<bound;++i) {
            auto& ptr=heapAt(i);
            if (ptr==heap) ptr=0;
        }
        *this=GraphicsArena{};
    }
};
inline bool roomForGraphics(unsigned pending,uint32_t a,uint32_t b) {
    return pending<previewSlots && a>=(pending+1)*graphicsRequest &&
           b>=(pending+1)*graphicsRequest;
}

// Before asking the game for another model, allow the full original
// allocation for both the new actor and any not yet drawing.
inline bool roomForModel(unsigned pending,uint32_t largest) {
    return pending<previewSlots && largest>=(pending+1)*modelBytes;
}

inline bool publicSeat(uint32_t vtable,uint32_t item) {
    return (vtable==0x8F8120 && item==0x206B) || // public hammock
           (vtable==0x8EA738 && (item==0x2064 || item==0x2065)); // public benches
}

inline bool townWorker(uint32_t vtable,uint32_t item,uint8_t state) {
    return state==2 && publicSeat(vtable,item);
}

// The furniture sound calls pass the actor's world position at +0x2E0.
// Other sources can pass stack vectors or shared objects.
inline uint32_t soundOwner(uint32_t buffer,uint32_t world) {
    constexpr uint32_t position=0x2E0;
    if (!buffer || world<buffer || world-buffer<position) return 0;
    const uint32_t offset=world-buffer-position;
    return offset<nativeSlots*workBytes && offset%workBytes==0 ? buffer+offset : 0;
}

// BsFtrMgr::WorkPool hands out fixed blocks. The trace index can differ
// from the block index after a pickup or a room transition.
struct ActorLookup {
    uint32_t base=0;
    uint8_t slots[nativeSlots]={}; // 1-based, zero means unmapped
    unsigned block(uint32_t actor) const {
        const uint32_t offset=actor-base;
        if (!base || actor<base || offset>=nativeSlots*workBytes ||
            offset%workBytes) return nativeSlots;
        return offset/workBytes;
    }
    void bind(uint32_t actor,unsigned slot) {
        const auto n=block(actor);
        if (n<nativeSlots && slot<previewSlots) slots[n]=uint8_t(slot+1);
    }
    unsigned lookup(uint32_t actor) const {
        const auto n=block(actor);
        return n<nativeSlots && slots[n] ? slots[n]-1 : previewSlots;
    }
};
inline bool roomOnStage(unsigned occupied,uint32_t largest) {
    return occupied<baselineSlots || largest>=96*1024;
}

// RunCommands walks the array synchronously. Keep the native entries and
// split the process list after the outdoor view manager, as in the campground.
inline bool extend(const StageInfo& info,const Command* src,Command (&out)[4]) {
    if (info.count!=2 || info.commands!=0x88B3F0 || info.field ||
        info.entrances!=0x88B400 || info.modules || !src ||
        src[0].id!=2 || src[0].count!=1 || src[0].data!=0x95A8F4 ||
        src[1].id!=0 || src[1].count!=15 || src[1].data!=villageList) return false;
    out[0]=src[0];
    out[1]={0,1,villageList};
    out[2]={0,1,campManager};
    out[3]={0,14,villageList+8};
    return true;
}
}
