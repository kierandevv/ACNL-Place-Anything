#pragma once
#include "interaction.hpp"
#include <stdint.h>

namespace outdoor {
// Audio wave archives require linear device memory. The extra stage
// allocation includes both TV buffers, alignment, the house bank and
// the shared model arena, graphics descriptors and reserve. The CPU
// work buffer lives in the plugin and does not use this allocation.
// The hardware density build returns one ARM immediate unit to the
// normal-memory parent so both descriptor heaps fit outside the stage.
#ifdef OUTDOOR_HARDWARE32
constexpr uint32_t descriptorTransfer=0x4000;
#else
constexpr uint32_t descriptorTransfer=0;
#endif
constexpr uint32_t soundBytes=0x150000, deviceTransfer=0x1C4000-descriptorTransfer;
static_assert(soundBytes+2*0xC800+0x3000+0x58000==deviceTransfer+descriptorTransfer,"Stage budget mismatch");
inline bool villageSound(uint32_t mask,uint32_t stage,bool offline,uint32_t available) {
    return offline && stage==0 && mask==0x200016 && available>=deviceTransfer;
}

// Individual sequence files 626, 629 and 627, shared by furniture cues.
constexpr uint32_t effects[]={0x01000886,0x01000966,0x01000945};
inline bool sharedEffect(uint32_t id) {
    for (auto sound:effects) if (sound==id) return true;
    return false;
}
// The shared sequences contain CPU commands only. Keep samples
// and banks on the device heap. All offsets refer to the EUR archive.
namespace effectsData {
struct Sequence { uint32_t id,file,offset,size,hash; };
constexpr Sequence sequences[]={
    {effects[0],626,0,0x6420,0x2B963D7F},
    {effects[1],629,0x6420,0x3780,0x99DECE96},
    {effects[2],627,0x9BA0,0x14C0,0x85B2456D}
};
constexpr Sequence selectorCommands={0x010004F7,597,0xB060,0x840,0x3BF4D124};
constexpr unsigned sequenceBytes=selectorCommands.offset+selectorCommands.size;
inline uint32_t hash(const uint8_t* data,unsigned size) {
    uint32_t h=2166136261u;
    for (unsigned i=0;i<size;++i) h=(h^data[i])*16777619u;
    return h;
}

// Keep the first sequence in place so the native group reader takes
// the embedded path. Move files 673..782 to CPU memory. The 289 file
// IDs, remaining contents and group dependency list stay in order.
constexpr unsigned extensionFile=2199,extensionBytes=0xFF060;
constexpr unsigned prefix=0x20C0,trackBytes=0x297C0,trackCount=110;
constexpr unsigned packedBytes=extensionBytes-trackBytes;
static_assert(prefix<=sequences[0].size,"Group header scratch exceeds first command buffer");
inline bool extensionValid(const uint8_t* info,const uint8_t* tracks) {
    return hash(info,prefix)==0x2201DCA7 && hash(tracks,trackBytes)==0x98EEF2BF;
}
inline uint32_t* entry(uint32_t* group,unsigned index) {
    return group+0x954/4+index*4;
}
inline void compact(uint32_t* group) {
    group[3]=packedBytes;
    group[10]-=trackBytes; // FILE length
    group[12]-=trackBytes; // INFX offset
    group[0x1B84/4]-=trackBytes;
    for (unsigned i=1;i<289;++i) {
        auto row=entry(group,i);
        if (i<=trackCount) row[2]=~0u;
        else row[2]-=trackBytes;
    }
}


// Compact group 5 without changing bank indices or transcoding audio.
// Keep music box and selector waves 0..18 and furniture waves 40..61 in their original slots.
constexpr uint32_t groupFile=2198,waveFile=2245;
constexpr unsigned waveBytes=0x36380,bytes=waveBytes+0x1660;
// Standalone CSEQ files inside group 5. Verify the entire run before
// registering any addresses. Native playback parses the data directly.
constexpr unsigned boxOffset=0xB3520,boxBytes=0x27E60,boxFile=504,boxCount=91;
inline bool boxDataValid(const uint32_t* data) {
    if (hash(reinterpret_cast<const uint8_t*>(data),boxBytes)!=0xA27CE4D2) return false;
    unsigned offset=0;
    for (unsigned i=0;i<boxCount;++i) {
        if (boxBytes-offset<32 || data[offset/4]!=0x51455343) return false;
        const unsigned size=data[offset/4+3];
        if (!size || (size&31) || size>boxBytes-offset) return false;
        offset+=size;
    }
    return offset==boxBytes;
}
struct Slice { unsigned offset,size; };
constexpr Slice slices[]={
    {0x16E0,0x440},{0x363E0,0x2BDC0},{0x1B20,0xA180},
    {0xB25A0,0x5E0},{0xB1C60,0x3C0},{0xDB380,0x140},{0xB2B80,0x9A0},{0x1500,0x1E0}
};
struct Bank { unsigned file,offset; };
// Optional group 5 banks share one sound worker. Offsets are relative to
// the original group. The large slide bank is separate from its waves.
struct Instrument {
    unsigned item,cue,file,first,count,waves,waveSize,bank,bankSize,checksum;
};
constexpr Instrument instruments[]={
    {0x2ED6,0x1000969,1766,64,2,0x66CA0,0x4100,0xB08C0,0x160,0x0D25FC5C},
    {0x2F91,0x100096A,1767,66,1,0x6ADA0,0x4280,0xB0A20,0x920,0x5B1C56B1},
    {0x2FA0,0x100096B,1768,67,1,0x6F020,0x34A0,0xB1340,0xA0,0x4A4D2FC8},
    {0x2F86,0x100096C,1769,68,1,0x724C0,0x46A0,0xB13E0,0xA0,0xD8614B2F},
    {0x2FA1,0x100096D,1770,69,1,0x76B60,0x3B20,0xB1480,0xA0,0x2E430F5E},
    {0x2FA6,0x100096F,1772,70,5,0x7A680,0x11BE0,0xB1520,0x200,0x77607BE6},
    {0x2EE6,0x1000970,1773,75,3,0x8C260,0x15020,0xB1720,0x160,0xB3BA5089},
    {0,0x1000964,1765,62,2,0x621A0,0x4B00,0xDB560,0x140,0x426F473C}
};
constexpr unsigned instrumentCount=sizeof(instruments)/sizeof(Instrument);
constexpr unsigned bigSlideBank=instrumentCount-1;
// The other large models request the regular scrape or the floating cue.
constexpr bool bigSlide(uint16_t item) {
    return item==0x302F || item==0x3032 || item==0x3033 ||
           (item>=0x3035 && item<=0x303B) || item==0x303D ||
           item==0x303E || item==0x3040;
}
static_assert(instruments[bigSlideBank].file==1765 && instrumentCount<=32,"Sound queue layout");
constexpr unsigned instrumentSize(unsigned i) {
    return instruments[i].waveSize+instruments[i].bankSize;
}
inline bool instrumentDataValid(unsigned i,const uint8_t* data) {
    return hash(data,instrumentSize(i))==instruments[i].checksum;
}
inline void bindInstrument(uint32_t* archive,unsigned i,uint32_t start) {
    auto& spec=instruments[i];
    auto first=archive+0x4C/4+spec.first*3;
    const unsigned delta=start-0x428-first[1];
    for (unsigned j=0;j<spec.count;++j) first[j*3+1]+=delta;
    archive[0x48/4]=78;
}
constexpr Bank banks[]={
    {1612,0},{1615,0xA0},{1611,0x1A0},{1536,0x240},{1628,0x2E0},
    {1629,0x440},{1616,0x540},{1529,0x5E0},{1617,0x9A0},{1618,0xA40},{1456,0xAE0},{1458,0x1480}
};
static_assert(slices[0].size+slices[1].size+slices[2].size==waveBytes &&
              waveBytes+slices[3].size+slices[4].size+slices[5].size+slices[6].size+slices[7].size==bytes,"Sound archive layout mismatch");
inline bool pack(uint32_t* header) {
    if (hash(reinterpret_cast<const uint8_t*>(header),bytes)!=0x55E3FEC5) return false;
    header[3]=waveBytes;
    header[10]=header[0x424/4]=waveBytes-0x420;
    header[0x48/4]=62;
    for (unsigned i=0;i<62;++i) {
        auto row=header+0x4C/4+i*3;
        if (i<19) row[1]+=0x2BDC0;
        else if (i<40) { row[1]=~0u; row[2]=0; }
        else row[1]-=0x348C0;
    }
    return true;
}
}
// EUR WA 1.5 static.crs relocates the TV constructor's literal to the
// ModuleFtr read-only segment at +0x7CCC with an eight-byte addend.
constexpr uint32_t tvImport = 0x7F2008;
constexpr uint32_t unresolved = 0x7B1C68;
constexpr uint32_t fileBytes = 0x48000;
inline bool linkedTable(uint32_t ptr) {
    // The emulator maps CROs above the static executable. Reject the
    // unresolved stub, its addend and unaligned or non-CRO addresses.
    return ptr>=0xB00000 && ptr<0x10000000 && (ptr&0xFFF)==0xCD4;
}
inline bool linkedMethod(uint32_t ptr,uint32_t stub=unresolved) {
    return ptr>=0x100000 && ptr<0x10000000 && (ptr&~1u)!=stub &&
           (ptr&~1u)!=stub+8;
}
// The bell and the paper tiger share a native trigger. Both return
// to idle automatically. Never replay a trigger from a saved power bit.
inline bool momentary(unsigned kind) { return kind==62 || family(kind)==Family::Trigger; }

// Classes 61 and 62 share a table. Only the former
// has the persistent A-button switch tested here.
constexpr uint32_t effectTable=0x27DDC;
inline bool effectActor(uint32_t tv,uint32_t vt,unsigned kind) {
    return family(kind)==Family::Effect && linkedTable(tv) && vt==tv-0x2ACD4+effectTable;
}
inline bool effectSwitch(uint32_t tv,uint32_t vt,uint32_t method,unsigned kind) {
    return effectActor(tv,vt,kind) && method==tv-0x2ACD4+0xA3A0;
}

// The toilet completes its own flush. Never restore or save it as a lamp.
inline bool flushMethod(uint32_t tv,uint32_t vt,uint32_t method) {
    return linkedTable(tv) && vt==tv-0x2ACD4+effectTable && method==tv-0x2ACD4+0xA3A0;
}

// Only the four resting phases accept a tap. Resume from pause without
// rewinding, and leave the lid animation and wind-down to the native actor.
inline int musicBoxNext(unsigned phase) {
    if (phase==1) return 2;
    if (phase==5) return 6;
    if (phase==3 || phase==7) return 4;
    return -1;
}
inline bool musicBoxMethod(uint32_t tv,uint32_t vt,uint32_t method) {
    const uint32_t base=tv-0x2ACD4;
    return linkedTable(tv) && vt==base+0x2A268 && method==base+0x17834;
}

inline bool monitorActor(uint32_t tv,uint32_t vt) {
    return linkedTable(tv) && vt==tv-0x2ACD4+0x268D0;
}

// Two-state TV, Switch and the class observed on the green lamp.
// Offsets are relative to the relocated EUR ModuleFtr mapping.
inline unsigned powerStates(uint32_t tv,uint32_t vtable,uint32_t method,bool trigger=false) {
    if (!linkedTable(tv)) return 0;
    const uint32_t base=tv-0x2ACD4;
    if (trigger) {
        // These native two-state animations own their return to idle.
        // Match complete table/method pairs, never a method in isolation.
        if ((vtable==base+0x2709C && method==base+0x6D18) ||
            (vtable==base+0x2568C && method==base+0x4448) ||
            (vtable==base+0x29800 && method==base+0x168A4)) return 2;
        return 0;
    }
    if ((vtable==tv && method==base+0x1C954) ||
        (vtable==base+0x27620 && method==base+0x9B94) || // Theremin
        (monitorActor(tv,vtable) && method==base+0x6198) ||
        (vtable==base+0x2B764 && method==base+0x1E434) ||
        (vtable==base+0x25BB4 && method==base+0x46FC)) return 2;
    if (vtable==base+0x26E08 && method==base+0x684C) return 3;
    return 0;
}
// Only the verified three-state motor starts at rest and coasts
// through state 2. The shutdown already receives its first update.
inline bool motorStart(unsigned kind,unsigned states,unsigned before,int next) {
    return kind==7 && states==3 && before==0 && next==1;
}
// An untouched placement has no saved switch bit. Match Display for the
// three initially idle floor motors, including layouts from older builds.
inline bool motorPower(uint16_t item,unsigned saved) {
    if (saved) return saved==2;
    return item!=0x2C2A && item!=0x2C3F && item!=0x309C;
}
// Books, boxes and the VCR use resting poses 1 and 3. The metronome
// has an extra coast-down state and rests at 2 or 4. Persist the
// destination pose, never a transient animation index.
inline unsigned poseOffset(uint32_t tv,uint32_t vt,uint32_t method,unsigned kind) {
    if (!linkedTable(tv)) return 0;
    const uint32_t base=tv-0x2ACD4;
    if (kind==42 && vt==base+0x25E48 && method==base+0x49FC) return 0x8DC;
    if (kind==48 && vt==base+0x2830C && method==base+0xCEFC) return 0x836;
    if (kind==10 && vt==base+0x2883C && method==base+0xDBE8) return 0x834;
    if (kind==8 && vt==base+0x2B4B0 && method==base+0x1E0AC) return 0x83C;
    if (kind==9 && vt==base+0x2B210 && method==base+0x1DB54) return 0x834;
    return 0;
}
// EUR WA clock actors use the base no-switch method. Their hands,
// digits and cues run on the native manager update without a tap.
inline bool passiveClock(unsigned kind,uint32_t method) {
    return family(kind)==Family::Clock && method==0x572D44;
}
// The compass shares a method with lamps but has its own actor table.
// Centered indoor taps leave it idle without a switch request.
inline bool passiveCompass(uint32_t tv,uint32_t vt,uint32_t method,unsigned kind) {
    return family(kind)==Family::Compass && linkedTable(tv) &&
           vt==tv-0x2ACD4+0x2663C && method==tv-0x2ACD4+0x1E434;
}
inline bool compassTurn(uint32_t tv,uint32_t vt,uint32_t reset,uint32_t advance) {
    const auto base=tv-0x2ACD4;
    return linkedTable(tv) && vt==base+0x2663C &&
           reset==base+0x6010 && advance==base+0x5F98;
}
inline unsigned savedPose(unsigned state,unsigned count=4) {
    if (count==5) return state==2 ? 1 : state==4 ? 2 : 0;
    return state==1 ? 1 : state==3 ? 2 : 0;
}
inline int poseRequest(unsigned current,unsigned saved,unsigned count=4) {
    const unsigned pose=savedPose(current,count);
    if (!pose || saved>2 || saved==pose) return -1;
    if (!saved) return pose==1 ? int(count-2) : 0;
    return saved==1 ? int(count-3) : int(count-1);
}
// The washer loop stops in the opening transition. Jumping directly
// to the resting pose leaves the old sound handle playing.
inline int poseTarget(unsigned kind,unsigned state,unsigned saved,unsigned count) {
    const int next=poseRequest(state,saved,count);
    if (next<0 || !saved || kind!=10) return next;
    return poseRequest(state,0,count);
}
// Wait only for known transitional states, with a finite startup budget.
inline bool transitionPending(unsigned state,unsigned count,bool pose) {
    return state<count && (pose ? !savedPose(state,count) : count==3 && state==2);
}
inline int nextPower(unsigned states,unsigned current,bool trigger=false) {
    // A trigger resets itself when its animation finishes.
    if (trigger) return states==2 && current==0 ? 1 : -1;
    // Switch2 enters coast-down (2) and returns to 0 on its own.
    if (current>1 || (states!=2 && states!=3)) return -1;
    return current ? (states==3 ? 2 : 0) : 1;
}
// The EUR image creates two adjacent child heaps in one fixed reservation.
// Thumb MOVS r4, #units followed by LSLS r4, r4, #15.
constexpr uint32_t dllSite=0x100048, netSite=0x1000BC;
constexpr uint32_t originalInstruction=0x2437B530, originalNet=0x215800;
constexpr uint32_t transfer=0x10000;
constexpr uint32_t expandedInstruction=0x2439B530, adjustedNet=originalNet-transfer-deviceTransfer;
constexpr uint32_t dllBytes(uint32_t instruction) {
    return ((instruction>>16)&255u)<<15;
}
static_assert(dllBytes(expandedInstruction)+adjustedNet+deviceTransfer==0x3CD800, "Root budget changed");
static_assert(dllBytes(expandedInstruction)-dllBytes(originalInstruction)==transfer,
              "Heap sizes do not balance");

// EUR WA only. Both device-memory literals, both system branches and
// the app heap subtraction must agree before the game creates its heaps.
struct MemoryWord { uint32_t site,before,after; };
constexpr uint32_t device=0x31B8000;
constexpr uint32_t subtractDevice=0xE2400900 | ((device+deviceTransfer-0x3000000)>>14);
static_assert(((subtractDevice&255)<<14)+0x3000000==device+deviceTransfer,"ARM immediate");
constexpr MemoryWord budget[]={
    {netSite,originalNet,adjustedNet},
    {0x11D6B4,0x3CD800,0x3CD800-deviceTransfer},
    {0x11CD78,0xE240096E,subtractDevice},
    {0x11CDA0,0xE240096E,subtractDevice},
    {0x11CDF0,device,device+deviceTransfer},
    {0x11CB40,device,device+deviceTransfer},
    {0x100318,0xEB8000,0xEB8000+deviceTransfer},
    {dllSite,originalInstruction,expandedInstruction}
};
template<class Match>
bool budgetReady(Match match) {
    for (const auto& word:budget) if (!match(word.site,word.after)) return false;
    return true;
}
template<class Match,class Write>
bool reserveModules(Match match, Write write) {
    if (!match(0x100050,0xA10A03E4) || !match(0x952CB4,0) ||
        !match(0x952CA8,0) || !match(0x952C48,0) || !match(0x953390,0)) return false;
    for (const auto& word:budget) if (!match(word.site,word.before)) return false;
    unsigned done=0;
    for (const auto& word:budget) {
        write(word.site,word.after);
        if (!match(word.site,word.after)) {
            // A partial write may also have changed the failing word.
            if (!match(word.site,word.before)) write(word.site,word.before);
            while (done) {
                const auto& old=budget[--done];
                write(old.site,old.before);
            }
            return false;
        }
        ++done;
    }
    return true;
}
}
