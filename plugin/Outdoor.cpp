#include "core/game_api/Game.hpp"
#include "core/game_api/Dropper.hpp"
#include "core/HUD.hpp"
#include "core/infrastructure/Address.hpp"
#include "preview.hpp"
#include "loan.hpp"
#include "layout.hpp"
#include "pocket.hpp"
#include "stage.hpp"
#include "navigation.hpp"
#include "profile.hpp"
#include "render.hpp"
#include "module.hpp"
#include "music.hpp"
#include "playlist.hpp"
#include "record_text.hpp"
#include "core/game_api/Item.hpp"
#include "motion.hpp"
#include <atomic>
#include <csvc.h>

namespace CTRPluginFramework {
namespace {
u32 walkRevision=1;
float listener[3]{};
bool listenerReady=false;
u32 switchActor=0;
// One queued tap per update. A fluorescent shade can advance between
// release and dispatch. Keep only its scalar state, never the material.
struct ShadeContact {
    float current, submitted;
    u32 phase;
    bool active;
} shadeContact{};
unsigned boxOwner=~0u;
bool boxPaused=false;
u32 reachPlayer=0;
u16 reachYaw=0;
struct ServiceTurn {
    u32 player=0;
    u16 yaw=0,axis=0;
    float lateral=0,target=0,depth=0;
    u8 age=0,steps=0;
    bool narrow=false,door=false,linear=false;
} serviceTurn;
bool reachFinal=false;
outdoor::ReactionEnd reactionEnd;
unsigned switchSlot=0;
// A single local grip can move one floor piece. A pickup may outlive
// its slot during the shrink, so retain its bounds separately.
struct WalkMotion {
    u32 actor;
    unsigned index;
    acnl_outdoor::Placement area;
    u32 compasses=0;
} walkMotion{};
acnl_outdoor::Placement landing{};
Hook npcWalkHook;
Hook choiceHook, labelHook, actionHook;
constexpr u32 factory=0x68FFC4, manager=0x94F320, pool=0x98AF24, table=0x9C7A14;
struct Arg { u32 item; u8 x,z,rotation,layer,type,padding[3]; };
static_assert(sizeof(Arg)==12);
Arg requests[outdoor::previewSlots]{};
outdoor::Previews previews{};
outdoor::Loan loans[outdoor::previewSlots]{};
u32 choiceOwner=0, selected=0;


enum Event : u32 { None, Supported, Unsupported, Failed, Listed, Blocked, Busy,
                   NoManager, Full, Invalid, Sent, Refused, Large, Wall, Unreadable, WrongSize, NoBuffer, Unready, NotLinked, Removed, WaitForActor, StorageFull, PocketsFull, Changed, Stored, Switched, NoSwitch, Declined, Seat, SeatBusy, Grab, Turn, Push, Pull, MoveBlocked, Bed, Restored, Saved, SaveFailed, LayoutBad, Waiting, StorageOpened, Detached, MusicOn, MusicOff, NoRecords, MusicBusy, Note, ChooseSong, Registered, LayoutFull, LowMemory, ClearTable, ModelFull, GraphicsFull, Recovered, StageFailed, NeedSimplePanel, NeedGlassPartition, FacePanel, PanelOccupied, PersonInWay };
const char* messages[] = {
    "", "Pocket Display enabled", "Unsupported game profile", "Hook conflict",
    "Display available", "Clear the tile ahead", "Offline town only",
    "Furniture pool unavailable", "Too many nearby pieces", "Selection changed",
    "Displayed. Y to pick up.", "Game declined actor",
    "Large furniture pending", "Wall furniture pending",
    "Pool read failed", "Unexpected pool size", "Pool allocation failed", "Town setup incomplete", "Furniture module not linked",
    "Returned to pockets", "Furniture still loading",
    "No empty dresser slot", "Pockets full", "Check dresser", "Furniture left in dresser",
    "Switch activated", "Interaction pending", "Switch declined",
    "Sit requested", "Seat unavailable", "Ready to move or turn", "Turning", "Pushing", "Pulling", "Cannot move here",
    "Walk into the long side to lie down", "Outdoor furniture restored",
    "Outdoor layout saved", "Layout save failed. Check dresser",
    "Check outdoor files and dresser", "Restoring outdoor furniture",
    "Storage", "Dresser item moved. Display removed.",
    "Loading music", "Music stopped", "Bring an unregistered song", "Music unavailable", "Instrument note", "Choose a song to register", "Song registered", "Outdoor layout full", "Not enough stage memory", "Pick up the items on top first", "Not enough model memory", "Not enough graphics memory",
    "Recovered outdoor layout", "Layout backup unavailable",
    "Use a simple panel", "Use a glass partition",
    "Face the front of the panel", "Remove the mounted item first",
    "Someone is in the way"
};
static_assert(sizeof(messages)/sizeof(*messages)==PersonInWay+1);
std::atomic<u32> actionTable{0}, actionMethod{0}, actionState{0};
std::atomic<u32> facing{0}, origin{0}, destination{0};
std::atomic<bool> storedNotified{false};
std::atomic<u32> event{None}, itemId{0}, blocks{0}, blockBytes{0}, used{0};
bool matches(u32 address,u32 value) {
    u32 observed;
    return Process::Read32(address,observed) && observed==value;
}
outdoor::Edition edition;
unsigned actorLimit=outdoor::previewSlots;
outdoor::ProfileFailures failures;
bool memoryReady=false;
inline u32 gameSite(u32 address) { return edition.site(address); }
bool requiredWord(u32 address,u32 word) {
    const auto site=gameSite(address), expected=edition.expected(address,word);
    u32 seen=0;
    if (Process::Read32(site,seen) && seen==expected) return true;
    failures.record(site,expected,seen);
    return false;
}
// Continue scanning on mismatch until the diagnostic buffer fills.
// Only failures.passed() decides whether this scan can install anything.
bool guard(u32 address,u32 word) {
    return requiredWord(address,word) || failures.count<failures.capacity;
}
using outdoor::StageInfo;
using outdoor::Command;
using outdoor::previewSlots;
using outdoor::nativeSlots;
using outdoor::layoutSlots;
Hook loadHook, moduleHook, buildHook, capacityHook, fieldHook;
Hook bankHook, finalizerHook, workHook, graphicsAHook, graphicsBHook;
outdoor::ModelArena arena;
outdoor::GraphicsArena graphics[2];
std::atomic<u32> graphicsRoom[2]{};
unsigned graphicsBank=nativeSlots;
std::atomic<u32> stageRoom{0},modelRoom{0};
std::atomic<u32> progress{0}, managerPtr{0}, poolPtr{0};
std::atomic<u32> tvTable{0}, tvMethod{0}, netSpace{0}, dllSpace{0}, route{0};
enum Step : u32 { ModuleRequested=1, ManagerRequested=2, Sized=4, ScanSkipped=8,
                  LayoutMismatch=16, ModeSkipped=32, MissingModule=64 };

struct PickupCue {
    u32 player=0,actor=0;
    unsigned index=0,frames=0;
    outdoor::Motion expected=outdoor::Motion::pickup;
} pickupCue;
struct PickupTurn {
    u32 player=0;
    u16 target=0;
    outdoor::Motion clip=outdoor::Motion::pickup;
} pickupTurn;
outdoor::PocketSound pocketSound{};
Hook pushSoundHook, pullSoundHook;
// A table drives its child's updates until state 6 finishes.
struct Shrink {
    u32 actor=0,parent=0;
    unsigned slot=38,age=0;
    acnl_outdoor::Placement area{};
} shrinking;

// Attached models use a local translation and yaw even while the actor
// itself runs the standard turn state.
struct TopMotion {
    u32 actor;
    unsigned index;
    u16 yaw,relative;
    int delta,dx,dz;
    float x,z;
    u16 frames;
    bool pull;
} topMotion{};
void finishPickup();
Hook inputHook, resetHook, shortResetHook, commitHook, prepareHook, prepareNetHook, startSaveHook;
outdoor::Layout layout{};
bool entryFade=false;
bool dirty=false, loading=false, layoutError=false, restoreAnnounced=false, storedAnnounced=false;
// Keep the idle scan cheap. After a successful transition, spread the
// rest of the cluster over separate updates without waiting a full poll.
constexpr unsigned idlePoll=12, streamPoll=3;
unsigned untilPoll=idlePoll;
outdoor::Stream stream{};
// Save and restore run serially on the game thread. Keep large I/O
// temporaries out of native callbacks' limited stack space.
outdoor::Layout scratchLayout{};
outdoor::PendingLayout journal{};
outdoor::SaveStamp loadedStamp{};
unsigned recordIndex[previewSlots]{};
outdoor::ReachOrder<layoutSlots> reachOrder{};
bool resetReachOrder=true;
// Counts ready samples, not loading frames. Zero means nothing pending.
constexpr u8 powerBudget=120;
u8 pendingPower[previewSlots]{};
outdoor::Visual visuals[previewSlots]{};
struct Grip {
    u32 wallActor=0;
    bool wallUse=false;
    u32 player=0, actor=0;
    unsigned index=0;
    u32 pendingMenu=0;
    unsigned menuWait=0,turnRemaining=0;
    outdoor::Hold hold{};
    outdoor::Retreat retreat{};
    outdoor::Drag drag{};
    outdoor::GripWait startup{};
    bool waiting=false;
    bool simpleSwitch=false,releaseMenu=false,continueReach=false,bin=false;
    u16 axis=0;
    bool braced=false;
    u8 holdBlend=0;
    bool alignReach=false,finishReach=false,reachOnly=false,linearReach=false;
    float nextX=0,nextZ=0;
    bool shifted=false;
    bool drawer=false;
    bool upper=false;
    u32 instrument=0;
} grip;
u32 returningInstrument=0;
unsigned noteTail=0;
Hook pickupYawHook, attachmentHook, matrixHook, throwHook, pickupHook, unloadHook, pressHook, toolHook, chairLoopHook, benchLoopHook;
Hook bedLeftHook, bedRightHook, bedInHook, bedOutHook, digHook;
Hook drawPlayerHook, drawExchangeHook;
u32 furniturePlayer=0;
u16 furnitureClip=0;
Hook frontClearHook, leftClearHook, rightClearHook, chairExitHook, cornerExitHook, seatGridHook, seatItemHook, seatOffsetHook, seatEffectHook, chairInitHook;
outdoor::SeatContact contactSeat;
u32 sittingActor=0;
Hook indoorParamsHook;
// Only this stage resource test selects Item/Param/ItemIndoor.bin.
// The game owns its asynchronous load and unload.
bool needIndoorParams(u32 kind,u32 stage) {
    return (stage==0 && kind==8 && Game::GetGameMode()==Game::OFFLINE) ||
        reinterpret_cast<bool(*)(u32,u32)>(0x2F73C4)(kind,stage);
}
using outdoor::Transform;
// Set once before the game hooks are enabled.
bool renderDiagnostics=false;
struct PreviewTrace {
    std::atomic<u32> actor{0}, matrices{0}, flight{0}, intervalUs{0}, stageFree{0};
    u64 start=0;
    std::atomic<int> x{0}, y{0}, z{0}, cx{0}, cy{0}, cz{0};
} traces[previewSlots];
// The factory may start the throw before returning its actor pointer.
unsigned creating=previewSlots;

// Game-thread index only. The atomics below remain authoritative when
// a slot is retired or reused. Keep a fallback for unexpected allocators.
outdoor::ActorLookup actorLookup{};
outdoor::ActiveSet liveActors{};
bool linearLookup=false;
// These three actor-owned AudioObj classes embed SoundObjFurniture at +8.
// Its listener is already projected into room space. Exclude the extra
// village camera fade, including the first sound after a long idle.
// The shared stereo source has its own lifetime in Services.inc.
void configureActorAudio(u32 actor) {
    const auto audio=*reinterpret_cast<const u32*>(actor+0x300);
    if (!audio) return;
    const auto start=(*reinterpret_cast<const u32* const*>(audio))[2];
    if (start!=0x2C53F4 && start!=0x324354 && start!=0x32D178) return;
    auto& faded=*reinterpret_cast<u8*>(audio+8+0x39);
    if (faded==1) faded=0;
}
void publishActor(unsigned i,u32 actor) {
    // Display creates its audio before returning. Stationary actors
    // attach theirs after the first matrix on the next update.
    if (requests[i].type) configureActorAudio(actor);
    const auto buffer=poolPtr.load();
    if (!actorLookup.base) actorLookup.base=buffer;
    if (actorLookup.base!=buffer || actorLookup.block(actor)==nativeSlots) linearLookup=true;
    else actorLookup.bind(actor,i);
    ++walkRevision;
    liveActors.add(i,recordIndex[i],visuals[i]!=outdoor::Visual::None);
    traces[i].actor.store(actor);
}
PreviewTrace* findPreview(u32 actor) {
    if (!actor) return nullptr;
    if (!linearLookup) {
        const unsigned i=actorLookup.lookup(actor);
        if (i>=previewSlots || traces[i].actor.load()!=actor ||
            (progress.load()&15)!=15 || *reinterpret_cast<const u32*>(actor+0x5E4)!=requests[i].item)
            return nullptr;
        return &traces[i];
    }
    if ((progress.load()&15)!=15) return nullptr;
    for (unsigned i=0;i<previewSlots;++i)
        if (actor==traces[i].actor.load() &&
            *reinterpret_cast<const u32*>(actor+0x5E4)==requests[i].item) return &traces[i];
    return nullptr;
}

// BsFtrMgr owns three 48-byte flying items. Touch only the empty entry
// populated by this exact throw, on the game thread.
void throwItem(const u32* item,const float* target) {
    auto original=reinterpret_cast<void(*)(const u32*,const float*)>(0x690CF8);
    auto trace=findPreview(reinterpret_cast<u32>(item)-0x5E4);
    if (!trace && creating<previewSlots && (progress.load()&15)==15 &&
        *item==requests[creating].item && target &&
        reinterpret_cast<u32>(target)==reinterpret_cast<u32>(item)+0x1B0)
        trace=&traces[creating];
    if (!trace) return original(item,target);
    const u32 mgr=*reinterpret_cast<const u32*>(manager);
    if (!mgr || mgr!=managerPtr.load()) return original(item,target);
    u32 entry=mgr+0x410;
    const u32 end=entry+3*0x30;
    while (entry<end && (*reinterpret_cast<const u16*>(entry+0x28)&0x7fff)!=0x7ffe)
        entry+=0x30;
    original(item,target);
    trace->flight=1;
    if (entry==end || *reinterpret_cast<const u32*>(entry+0x28)!=*item) return;
    const auto coords=PlayerClass::GetInstance()->GetCoordinates();
    if (coords && outdoor::liftFlight(coords[1],*reinterpret_cast<const u8*>(entry+0x2C),
                                     *reinterpret_cast<float*>(entry+4),
                                     *reinterpret_cast<float*>(entry+0x1C))) trace->flight=2;
}

// The chair and lab bench idle callbacks request three animation channels. Some
// outdoor models advertise a clip without binding its controller.
void furnitureLoop(u32 actor) {
    unsigned mask=31;
    if (findPreview(actor)) {
        if (!*reinterpret_cast<const u32*>(actor+0x2C8+0x14)) mask&=~1u;
        // The material controller stores its model at +0x18 and clears +0x14.
        if (!*reinterpret_cast<const u32*>(actor+0x57C+0x18)) mask&=~14u;
        if (!*reinterpret_cast<const u32*>(actor+0x59C+0x14)) mask&=~16u;
    }
    using Loop=void (__attribute__((pcs("aapcs-vfp"))) *)(u32,u32,u32,u32,unsigned,float);
    if (mask) reinterpret_cast<Loop>(0x572550)(actor,0,1,0,mask,1.f);
}

// Intercept only the main furniture model, after the game builds its 3x4
// matrix. Never write actor position, collision, shadow or map data.
u32 largestBlock(u32 heap);
outdoor::CurveCache curveCache{};
void villageFrame(Transform& frame,const float* pivot) {
    auto build=[&](Transform& out) {
        reinterpret_cast<void(*)(Transform*,const float*,u32)>(0x52D988)(&out,pivot,0);
    };
    // Mirror the camera branch at 0x52D930 only for stage zero. During
    // scene changes let the game handle the stage or missing camera.
    if (reinterpret_cast<u32(*)()>(0x2F73AC)()!=0) return build(frame);
    const auto mgr=*reinterpret_cast<const u32*>(0x94EDE8);
    const auto camera=mgr ? *reinterpret_cast<const u32*>(mgr+0x1A4) : 0;
    if (!camera) return build(frame);
    const auto params=reinterpret_cast<const float*(*)()>(0x60C0D4)();
    const outdoor::CurveView view{*reinterpret_cast<const float*>(camera+0x2C),
        params[0],params[1],params[2],params[6],params[7],params[8]};
    curveCache.resolve(frame,pivot,view,build);
}

void modelMatrix(u32 node,const Transform* source) {
    auto original=reinterpret_cast<void(*)(u32,const Transform*)>(0x4EDB98);
    u32 actor=node-0x1B4;
    auto tracked=findPreview(actor);
    if (!tracked && (actor!=shrinking.actor || *reinterpret_cast<const u8*>(actor+0x5F8)!=6)) return original(node,source);

    // EUR MakeWorldCurveMatrix with zero yaw. The input already includes
    // furniture rotation and animation. Keep all physics in map space.
    const float pivot[]={source->m[3],source->m[7],source->m[11]};
    Transform frame;
    villageFrame(frame,pivot);
    const Transform model=outdoor::curveModel(*source,frame);
    if (!tracked) return original(node,&model);
    auto& trace=*tracked;
    // The pivot check for a grab at the far end needs the latest XZ,
    // even after the startup diagnostics have finished.
    trace.x.store(outdoor::fixed(pivot[0]),std::memory_order_relaxed);
    trace.z.store(outdoor::fixed(pivot[2]),std::memory_order_relaxed);
    // Readiness only needs the first 30 updates. Keep timing probes and
    // the heap walk out of the normal model callback.
    const unsigned count=trace.matrices.load(std::memory_order_relaxed);
    if (count==1 && !requests[tracked-traces].type) configureActorAudio(actor);
    if (!renderDiagnostics) {
        if (count<30) ++trace.matrices;
    } else if (count<180) {
        trace.y=outdoor::fixed(pivot[1]);
        trace.cx=outdoor::fixed(model.m[3]);
        trace.cy=outdoor::fixed(model.m[7]);
        trace.cz=outdoor::fixed(model.m[11]);
        unsigned frame=++trace.matrices;
        if (frame==1) trace.start=svcGetSystemTick();
        if (frame==60) {
            trace.intervalUs=u32((svcGetSystemTick()-trace.start)*1000000ULL/(59ULL*268123480));
            u32 heap=0;
            if (Process::Read32(0x952C48,heap)) trace.stageFree=largestBlock(heap);
        }
    }
    original(node,&model);
}
void reportRender(PreviewTrace& trace,unsigned index) {
    static u32 ticks[previewSlots]={}, previous[previewSlots]={};
    auto& frames=ticks[index];
    const u32 actor=trace.actor.load();
    if (actor!=previous[index]) { previous[index]=actor; frames=0; }
    if (!actor || frames>=150) return;
    ++frames;
    if (frames!=15 && frames!=60 && frames!=150) return;
    auto text=Utils::Format("Curve %u actor %08X matrices %u flight %u | map %d %d %d | scene %d %d %d\n",
        frames,actor,trace.matrices.load(),trace.flight.load(),trace.x.load(),trace.y.load(),trace.z.load(),
        trace.cx.load(),trace.cy.load(),trace.cz.load());
    if (frames==150)
        text+=Utils::Format("Stage block %X | model update interval %u us\n",
                            trace.stageFree.load(),trace.intervalUs.load());
    File file("E:/Vapecord/PlaceAnything.log",File::RWC|File::APPEND|File::SYNC);
    file.Write(text.data(),text.size());
}

// The caller at 6A4944 reads only Info::modules. Keep every other stage
// lookup untouched, including the village field and transition data.
const StageInfo* moduleInfo(u32 stage) {
    auto info=reinterpret_cast<const StageInfo*(*)(u32)>(0x5B47F0)(stage);
    static StageInfo village;
    for (auto& trace:traces) trace.actor.store(0);
    for (auto& visual:visuals) visual=outdoor::Visual::None;
    actorLookup=outdoor::ActorLookup{};
    ++walkRevision;
    curveCache.valid=0;
    boxOwner=~0u;
    liveActors=outdoor::ActiveSet{};
    linearLookup=false;
    previews=outdoor::Previews{};
    contactSeat={};
    sittingActor=0;
    topMotion={};
    shrinking={};
    listenerReady=false;
    switchActor=0;
    shadeContact.active=false;
    walkMotion={};
    landing={};
    pocketSound={};
    pickupTurn={};
    pickupCue=PickupCue{};
    entryFade=false;
    loading=stage==0;
    resetReachOrder=true;
    restoreAnnounced=storedAnnounced=false;
    storedNotified=false;
    stream=outdoor::Stream{};
    untilPoll=1;
    for (auto& pending:pendingPower) pending=0;
    grip=Grip{};
    furniturePlayer=0;
    reachPlayer=0;
    serviceTurn={};
    reactionEnd={};
    used=0;
    for (auto& loan:loans) loan=outdoor::Loan{};
    progress.store(0);
    netSpace=dllSpace=route=tvTable=tvMethod=0;
    if (reinterpret_cast<u32>(info)!=outdoor::villageInfo || info->modules)
        return info;
    village=*info;
    village.modules=outdoor::campModules;
    progress.store(ModuleRequested);
    return &village;
}

// Keep the native loader and its original page-aligned DLL heap.
u32 largestBlock(u32 heap) {
    u32 vtable,method;
    if (!heap || !Process::Read32(heap,vtable) ||
        !Process::Read32(vtable+0x40,method) || method<0x100000 || method>=0x83A000)
        return 0;
    return reinterpret_cast<u32(*)(u32,int)>(method)(heap,4096);
}
// Keep the original stage decision. The game owns the resulting heap
// and destroys it with the stage. Never redirect the indoor buffers.
Hook soundHook, groupHook, effectHook, clearSoundHook;
// The worker may run concurrently with the scene. Scope the override to
// exactly one stage-owned bank. A zero pointer leaves the loader untouched.
std::atomic<u32> effectHeap{0};
namespace effectsData=outdoor::effectsData;
std::atomic<bool> selectorReady{false};
alignas(32) uint8_t commands[effectsData::sequenceBytes]{};

// A tiny token on the same heap gives each CPU buffer the same lifetime
// as a native sequence. Let the audio driver invalidate its own table.
void disposeCommands(u32,u32,const effectsData::Sequence* seq) {
    if (seq==&effectsData::selectorCommands) selectorReady=false;
    reinterpret_cast<void(*)(void*,u32,u32)>(0x4D3F30)(commands+seq->offset,seq->size,0);
}
bool loadCommands(u32 loader,u32 heap,u32 chunk,const effectsData::Sequence& seq) {
    const auto methods=*reinterpret_cast<const u32* const*>(loader);
    const auto get=reinterpret_cast<u32(*)(u32,u32)>(methods[4]);
    const auto set=reinterpret_cast<u32(*)(u32,u32,u32)>(methods[2]);
    if (get(loader,seq.file)) return false;
    const auto read=reinterpret_cast<int(*)(u32,u32,void*,int,u32,u32)>(0x1413E8);
    auto buffer=commands+seq.offset;
    if (read(loader,seq.file,buffer,seq.size,0,chunk)!=int(seq.size) ||
        effectsData::hash(buffer,seq.size)!=seq.hash) return false;
    using Alloc=u32(*)(u32,u32,decltype(&disposeCommands),const effectsData::Sequence*);
    if (!reinterpret_cast<Alloc>(0x4D3FD8)(heap,32,disposeCommands,&seq)) return false;
    set(loader,seq.file,reinterpret_cast<u32>(buffer));
    return true;
}

// The music box parser assumes the sequence is present. Publish the
// loader only after all commands, the wave archive and the bank are live.
static_assert(outdoor::songCount==effectsData::boxCount,"Music box song count");
std::atomic<u32> boxLoader{0};
std::atomic<u32> instrumentArchive{0};
std::atomic<u32> instrumentBlocks[effectsData::instrumentCount]{};
std::atomic<u32> instrumentHeap{0};
u32 instrumentParents[effectsData::instrumentCount]{};
std::atomic<u32> instrumentJob{0},instrumentReadyMask{0};
unsigned instrumentQueue=0;
void requestSlideBank(u16 item) {
    constexpr unsigned bit=1u<<effectsData::bigSlideBank;
    if (effectsData::bigSlide(item) && !(instrumentReadyMask.load()&bit))
        instrumentQueue|=bit;
}
alignas(32) uint8_t tracks[effectsData::trackBytes+effectsData::boxBytes]{};
void loadBoxes(u32 loader,u32 heap,u32 chunk) {
    using namespace outdoor::effectsData;
    const auto methods=*reinterpret_cast<const u32* const*>(loader);
    const auto get=reinterpret_cast<u32(*)(u32,u32)>(methods[4]);
    const auto set=reinterpret_cast<u32(*)(u32,u32,u32)>(methods[2]);
    // The group 6 disposal token owns the full CPU buffer.
    if (get(loader,673)!=reinterpret_cast<u32>(tracks) ||
        !get(loader,waveFile) || !get(loader,1456)) return;
    for (unsigned i=0;i<boxCount;++i) if (get(loader,boxFile+i)) return;
    const auto read=reinterpret_cast<int(*)(u32,u32,void*,int,u32,u32)>(0x1413E8);
    auto song=tracks+trackBytes;
    if (read(loader,groupFile,song,boxBytes,boxOffset,chunk)!=int(boxBytes) ||
        !boxDataValid(reinterpret_cast<const u32*>(song)) || effectHeap.load()!=heap) return;
    for (unsigned i=0;i<boxCount;++i) {
        const auto address=reinterpret_cast<u32>(song);
        set(loader,boxFile+i,address);
        if (get(loader,boxFile+i)!=address) return;
        song+=reinterpret_cast<const u32*>(song)[3];
    }
    boxLoader=loader;
}

void loadSamples(u32 loader,u32 heap,u32 chunk) {
    const auto methods=*reinterpret_cast<const u32* const*>(loader);
    const auto allocator=*reinterpret_cast<const u32* const*>(heap);
    const auto get=reinterpret_cast<u32(*)(u32,u32)>(methods[4]);
    const auto set=reinterpret_cast<u32(*)(u32,u32,u32)>(methods[2]);
    if (get(loader,effectsData::waveFile)) return;
    for (auto bank:effectsData::banks) if (get(loader,bank.file)) return;
    const auto block=reinterpret_cast<u32(*)(u32,u32)>(allocator[2])(heap,effectsData::bytes);
    if (!block || (block&31)) return;
    const auto read=reinterpret_cast<int(*)(u32,u32,u32,int,u32,u32)>(0x1413E8);
    u32 dest=block;
    for (const auto& slice:effectsData::slices) {
        if (read(loader,effectsData::groupFile,dest,slice.size,slice.offset,chunk)!=int(slice.size)) return;
        dest+=slice.size;
    }
    if (!effectsData::pack(reinterpret_cast<uint32_t*>(block)) || effectHeap.load()!=heap) return;
    reinterpret_cast<void(*)(u32,u32)>(0x140A0C)(block,effectsData::bytes);
    set(loader,effectsData::waveFile,block);
    for (auto bank:effectsData::banks)
        set(loader,bank.file,block+effectsData::waveBytes+bank.offset);
    if (loadCommands(loader,heap,chunk,effectsData::selectorCommands) &&
        effectHeap.load()==heap && get(loader,effectsData::selectorCommands.file))
        selectorReady=true;
    loadBoxes(loader,heap,chunk);
    if (boxLoader.load()==loader) {
        instrumentHeap=heap;
        instrumentArchive=block;
    }
}
void disposeTracks(u32,u32,void*) {
    instrumentArchive=0;
    instrumentReadyMask=0;
    instrumentJob=0;
    // The stage parent outlives this room. Let the driver drop references
    // before clearStageAudio returns the device blocks to their owners.
    using namespace outdoor::effectsData;
    for (unsigned i=0;i<instrumentCount;++i) {
        const auto block=instrumentBlocks[i].load();
        if (block) reinterpret_cast<void(*)(u32,u32,u32)>(0x4D3F30)(
            block,instrumentSize(i),0);
    }
    reinterpret_cast<void(*)(void*,u32,u32)>(0x4D3F30)(tracks,sizeof(tracks),0);
}
void clearStageAudio(u32 heap) {
    // SoundHeap::Clear waits for queued disposal commands after releasing
    // its lock. Do not recycle a sample while the sound thread can read it.
    reinterpret_cast<void(*)(u32)>(0x4D4020)(heap);
    if (heap!=instrumentHeap.load()) return;
    instrumentHeap=0;
    for (unsigned i=effectsData::instrumentCount;i--;) {
        const auto block=instrumentBlocks[i].exchange(0);
        const auto parent=instrumentParents[i];
        instrumentParents[i]=0;
        if (block && parent && (matches(0x952C48,parent) || matches(outdoor::structureSite,parent)) &&
            matches(parent,outdoor::expHeapType) && matches(outdoor::expHeapType+0x1C,0x55DB34))
            reinterpret_cast<void(*)(u32,u32)>(0x55DB34)(parent,block);
    }
}

// Called only from the village group request on the sound worker.
// Read and validate the directory before reserving device memory.
// The first shared command buffer is unused until this job completes.
void prepareExtension(u32 loader,u32 heap,u32 chunk) {
    using namespace outdoor::effectsData;
    const auto methods=*reinterpret_cast<const u32* const*>(loader);
    const auto allocator=*reinterpret_cast<const u32* const*>(heap);
    const auto get=reinterpret_cast<u32(*)(u32,u32)>(methods[4]);
    const auto set=reinterpret_cast<u32(*)(u32,u32,u32)>(methods[2]);
    if (get(loader,extensionFile) || get(loader,sequences[0].file)) return;
    for (unsigned i=1;i<=trackCount;++i)
        if (get(loader,672+i)) return;
    const auto read=reinterpret_cast<int(*)(u32,u32,void*,int,u32,u32)>(0x1413E8);
    if (read(loader,extensionFile,commands,prefix,0,chunk)!=int(prefix) ||
        read(loader,extensionFile,tracks,trackBytes,prefix,chunk)!=int(trackBytes) ||
        !extensionValid(commands,tracks)) return;

    using Alloc=u32(*)(u32,u32,decltype(&disposeTracks),void*);
    if (!reinterpret_cast<Alloc>(0x4D3FD8)(heap,32,disposeTracks,nullptr)) return;
    const auto block=reinterpret_cast<u32(*)(u32,u32)>(allocator[2])(heap,packedBytes);
    if (!block || (block&31)) return;
    const int rest=packedBytes-prefix;
    if (read(loader,extensionFile,reinterpret_cast<void*>(block+prefix),rest,
             prefix+trackBytes,chunk)!=rest || effectHeap.load()!=heap) return;
    auto group=reinterpret_cast<uint32_t*>(block);
    __builtin_memcpy(group,commands,prefix);
    // The validated prefix in commands still contains the original offsets.
    compact(group);
    reinterpret_cast<void(*)(u32,u32)>(0x140A0C)(block,packedBytes);
    // Native group processing skips external references after entry 0.
    // Publish the CPU commands first, then let the original loader
    // register the remaining sequences, banks and waves normally.
    for (unsigned i=1;i<=trackCount;++i) {
        const auto row=entry(reinterpret_cast<uint32_t*>(commands),i);
        set(loader,row[0],reinterpret_cast<u32>(tracks)+(row[2]-0x538));
    }
    set(loader,extensionFile,block);
}


bool loadInstrument(u32 loader,unsigned i,u32 chunk) {
    using namespace outdoor::effectsData;
    const u32 block=instrumentBlocks[i].load(),archive=instrumentArchive.load();
    if (!block || !archive || boxLoader.load()!=loader) return false;
    const auto& spec=instruments[i];
    const auto waves=spec.waveSize,bank=spec.bankSize;
    const auto methods=*reinterpret_cast<const u32* const*>(loader);
    const auto get=reinterpret_cast<u32(*)(u32,u32)>(methods[4]);
    const auto set=reinterpret_cast<u32(*)(u32,u32,u32)>(methods[2]);
    const auto read=reinterpret_cast<int(*)(u32,u32,u32,int,u32,u32)>(0x1413E8);
    if (get(loader,waveFile)!=archive || get(loader,spec.file) ||
        read(loader,groupFile,block,waves,spec.waves,chunk)!=int(waves) ||
        read(loader,groupFile,block+waves,bank,spec.bank,chunk)!=int(bank) ||
        !instrumentDataValid(i,reinterpret_cast<const uint8_t*>(block)) ||
        archive!=instrumentArchive.load() || boxLoader.load()!=loader) return false;
    reinterpret_cast<void(*)(u32,u32)>(0x140A0C)(block,instrumentSize(i));
    bindInstrument(reinterpret_cast<uint32_t*>(archive),i,block-archive);
    set(loader,spec.file,block+waves);
    if (get(loader,spec.file)!=block+waves) return false;
    instrumentReadyMask.fetch_or(1u<<i);
    return true;
}
bool loadSequence(u32 data,u32 id,u32 flags,u32 chunk,u32 heap) {
    const unsigned job=instrumentJob.load();
    // musicExit clears the shared effect queue before the native worker
    // drains. Keep ownership until heap 4 is cleared. A late request must
    // cancel here instead of falling through to the full native loader.
    if (job && job<=effectsData::instrumentCount && id==effectsData::instruments[job-1].cue &&
        heap && heap==instrumentHeap.load()) {
        const bool loaded=flags==~0u && chunk==0x20000 && loadInstrument(data+12,job-1,chunk);
        instrumentJob=0;
        return loaded;
    }
    if (heap && heap==effectHeap.load() && flags==~0u && chunk==0x20000 &&
        (id==0x06000006 || outdoor::sharedEffect(id))) {
        if (id!=0x06000006) flags=1;
        const u32 loader=data+12;
        const auto methods=*reinterpret_cast<const u32* const*>(loader);
        if (methods[4]==gameSite(0x773574) && methods[2]==gameSite(0x773314) &&
            (*reinterpret_cast<const u32* const*>(heap))[2]==0x4D3F74) {
            if (id==0x06000006) prepareExtension(loader,heap,chunk);
            else for (const auto& seq:effectsData::sequences) {
                if (seq.id!=id || !loadCommands(loader,heap,chunk,seq)) continue;
                if (id==outdoor::effects[2]) loadSamples(loader,heap,chunk);
                return true;
            }
        }
    }
    return reinterpret_cast<bool(*)(u32,u32,u32,u32,u32)>(0x12CB98)(data,id,flags,chunk,heap);
}
u32 soundStage=0;
unsigned soundQueue=0;
bool soundSetup(u32 mask,u32 stage) {
    const bool original=reinterpret_cast<bool(*)(u32,u32)>(0x2F73C4)(mask,stage);
    selectorReady=false;
    boxLoader=0;
    instrumentArchive=0;
    instrumentQueue=0;
    instrumentJob=0;
    instrumentReadyMask=0;
    effectHeap=0;
    soundStage=0;
    soundQueue=0;
    if (original || !matches(0x952CA4,0) || !matches(outdoor::netSite,outdoor::adjustedNet)) return original;
    u32 heap=0;
    if (Process::Read32(0x952C48,heap) && heap>=0x14000000 &&
        outdoor::villageSound(mask,stage,Game::GetGameMode()==Game::OFFLINE,largestBlock(heap)))
        soundStage=reinterpret_cast<u32(*)(u32,u32)>(0x10C4B5)(heap,outdoor::soundBytes);
    return original;
}
// Extra stage groups are managed by heap 4. The town normally skips
// this check. Load the house extension only for our own village heap.
bool stageAudioGroup(u32 mask,u32 stage) {
    const bool regular=reinterpret_cast<bool(*)(u32,u32)>(0x2F73C4)(mask,stage);
    if (!regular && mask==0x200016 && !stage && soundStage &&
        matches(0x952CA4,soundStage) && Game::GetGameMode()==Game::OFFLINE) {
        const u32 loader=*reinterpret_cast<const u32*>(0x94CD20);
        if (loader) effectHeap=*reinterpret_cast<const u32*>(loader+0x24);
        if (loader && reinterpret_cast<int(*)(u32,u32,u32)>(0x2BCF14)(loader,0x06000006,4)>=0)
            soundQueue=1;
        else effectHeap=0;
    }
    return regular;
}
u32 loadModule(u32 job,u32 path,u32 heap,u32 align) {
    u32 name, netHeap;
    if ((progress.load()&ModuleRequested) && align==4096 &&
        Process::Read32(job+0xF0,name) && name && matches(name,0x727446)) {
        dllSpace=largestBlock(heap);
        if (Process::Read32(0x952CA8,netHeap)) netSpace=largestBlock(netHeap);
        route=matches(outdoor::dllSite,outdoor::expandedInstruction) &&
              matches(outdoor::netSite,outdoor::adjustedNet) ? 3 : 1;
    }
    return reinterpret_cast<u32(*)(u32,u32,u32,u32)>(0x56A4A4)(job,path,heap,align);
}
bool furnitureLinked() {
    u32 ptr=0,method=0;
    bool valid=Process::Read32(gameSite(outdoor::tvImport),ptr) && outdoor::linkedTable(ptr) &&
        Process::Read32(ptr+8,method) && outdoor::linkedMethod(method,gameSite(outdoor::unresolved));
    tvTable=ptr;
    tvMethod=method;
    return valid;
}

u32 buildStage(const StageInfo* info,u32 functions,u32 ran) {
    auto run=reinterpret_cast<u32(*)(const StageInfo*,u32,u32)>(0x5B3A24);
    if (reinterpret_cast<u32>(info)!=outdoor::villageInfo || Game::GetRoom()!=0)
        return run(info,functions,ran);
    if (!(progress.load()&ModuleRequested)) {
        progress.fetch_or(MissingModule);
        return run(info,functions,ran);
    }
    if (Game::GetGameMode()!=Game::OFFLINE) {
        progress.fetch_or(ModeSkipped);
        return run(info,functions,ran);
    }
    if (!furnitureLinked()) {
        progress.fetch_or(MissingModule);
        return run(info,functions,ran);
    }
    Command commands[4]{};
    if (functions!=0x957884 || !matches(outdoor::campManager,238) ||
        !matches(outdoor::campManager+4,0) || !matches(outdoor::villageList,87) ||
        !matches(outdoor::villageList+8,108) ||
        !outdoor::extend(*info,reinterpret_cast<const Command*>(info->commands),commands)) {
        progress.fetch_or(LayoutMismatch);
        return run(info,functions,ran);
    }
    StageInfo town=*info;
    town.count=4;
    town.commands=reinterpret_cast<u32>(commands);
    progress.fetch_or(ManagerRequested);
    return run(&town,functions,ran);
}

// Only CPU descriptors can use this spare normal-memory pool. Recheck
// its native type, startup split and actual capacity for every town.
u32 descriptorParent(u32 stage) {
    u32 net=0;
    if (Game::GetGameMode()!=Game::OFFLINE || !matches(outdoor::netSite,outdoor::adjustedNet) ||
        !Process::Read32(0x952CA8,net) || net<0x08000000 || net>=0x10000000 ||
        (net&3) || !matches(net,outdoor::expHeapType) || !matches(net+32,outdoor::adjustedNet) ||
        !outdoor::canSplitDescriptors(largestBlock(net),largestBlock(stage),actorLimit))
        return stage;
    return net;
}

#ifdef OUTDOOR_HARDWARE32
std::atomic<u32> modelPoolBytes{0};
#endif
// Only the BsFtrMgr model creation loop calls this site. The ordinary
// house path still creates one private heap per bank. In town, alias
// only the allocator heap field, never a model, animation or VRAM slot.
bool makeBank(u32 alloc,u32 size,u32 parent,u32 name,u32 direction,u32 locked) {
    auto create=reinterpret_cast<bool(*)(u32,u32,u32,u32,u32,u32)>(0x31765C);
    if (!arena.building) return create(alloc,size,parent,name,direction,locked);
    if (size!=outdoor::modelBytes || !arena.expects(alloc,parent) ||
        direction!=1 || locked || !matches(alloc+4,0)) return false;
    auto& heap=*reinterpret_cast<u32*>(alloc+4);
    if (!arena.bound) {
        arena.descriptorParent=descriptorParent(parent);
        const u32 bytes=outdoor::modelBudget(actorLimit,arena.descriptorParent!=parent);
        if (!create(alloc,bytes,parent,name,direction,1) || !heap) return false;
#ifdef OUTDOOR_HARDWARE32
        // The first bank still owns this locked heap exclusively here.
        modelPoolBytes=bytes;
        if (actorLimit>24 && matches(heap,outdoor::expHeapType)) {
            outdoor::selectSmallestFit(actorLimit,*reinterpret_cast<const u32*>(heap+32),bytes,
                *reinterpret_cast<const u32*>(heap),*reinterpret_cast<const u32*>(heap+outdoor::usedCountOffset),
                *reinterpret_cast<u8*>(heap+outdoor::modeOffset));
        }
#endif
    } else heap=arena.heap;
    graphicsBank=arena.bound;
    arena.attach(alloc,heap);
    return true;
}
// These two calls immediately follow makeBank in the same native loop.
// The last model attach ends arena.building before either graphics call.
#ifdef OUTDOOR_HARDWARE32
u32 poolMethod=0;
#endif
template<unsigned channel>
u32 makeGraphics(u32 size,u32 name,u32 parent,u32 metadata,u32 stage) {
    const auto create=reinterpret_cast<u32(*)(u32,u32,u32,u32,u32)>(0x566698);
    if (graphicsBank==nativeSlots) return create(size,name,parent,metadata,stage);
    const unsigned bank=graphicsBank;
    if (channel==1) graphicsBank=nativeSlots;
    const unsigned area=outdoor::graphicsArea(bank,channel);
    auto& g=graphics[area];
    if (size!=outdoor::graphicsSlot[channel] || metadata!=1000 || stage!=arena.parent ||
        !g.expects(bank,parent)) return 0;
    const u32 meta=outdoor::useOffline(actorLimit,area) ? arena.descriptorParent : stage;
    if (!bank && meta!=stage && !matches(0x952CA8,meta))
        return 0;
    auto bytes=outdoor::graphicsBytes[area];
#ifdef OUTDOOR_HARDWARE32
    if (!bank) {
        if (poolMethod && actorLimit>24 && matches(parent,0x906014)) {
#ifdef OUTDOOR_POOL_TRIAL
            constexpr bool emulatorTrial=true;
#else
            constexpr bool emulatorTrial=false;
#endif
            const auto largest=reinterpret_cast<u32(*)(u32,int)>(gameSite(0x74FB2C));
            bytes=outdoor::trialGraphics(actorLimit,area,largest(parent,outdoor::graphicsAlignment),emulatorTrial);
        }
        g.bytes=bytes;
    }
#endif
    const u32 heap=bank ? g.heap : create(bytes,name,parent,
                                         outdoor::descriptorBytes(actorLimit),meta);
    if (heap) g.attach(parent,heap);
    return heap;
}
bool graphicsSpace(unsigned channel,u32& bytes) {
    const auto& g=graphics[channel];
#ifdef OUTDOOR_HARDWARE32
    const auto bytesExpected=g.bytes;
#else
    const auto bytesExpected=outdoor::graphicsBytes[channel];
#endif
    if (g.bound!=nativeSlots || !matches(g.heap,0x906014) ||
        !matches(g.heap+40,g.parent) || !matches(g.heap+44,bytesExpected))
        return false;
    bytes=reinterpret_cast<u32(*)(u32,int)>(gameSite(0x74FB2C))(g.heap,outdoor::graphicsAlignment);
    return true;
}
// Only the CPU work blocks can live in plugin memory. The model and
// graphics allocators still need game-owned memory.
alignas(32) u8 workBuffer[outdoor::workBytes*nativeSlots];
bool initWork(u32 p,unsigned count) {
    const auto original=reinterpret_cast<bool(*)(u32,unsigned)>(0x693BAC);
    if (p!=pool || !arena.building || count!=nativeSlots) return original(p,count);
    auto& work=*reinterpret_cast<outdoor::WorkPool*>(p);
    if (work.count || work.buffer || !original(p,0)) return false;
    return work.bind(reinterpret_cast<u32>(workBuffer));
}
#ifdef OUTDOOR_HARDWARE32
outdoor::ModelRouting routing{};
#endif
bool finishBanks(u32 mgr) {
    // The native finalizer skips the stage free when the buffer is null.
    if (mgr && (arena.owner==mgr || (arena.building && !arena.owner)))
        reinterpret_cast<outdoor::WorkPool*>(pool)->detach(reinterpret_cast<u32>(workBuffer));
    if (mgr && arena.owner==mgr) {
        graphicsBank=nativeSlots;
        for (unsigned c=0;c<2;++c)
            graphics[c].detach([mgr,c](unsigned n)->u32& {
                return *reinterpret_cast<u32*>(mgr+0x2C+4*outdoor::graphicsArea(n,c)+n*outdoor::bankStride);
            });
    }
    auto bank=[mgr](unsigned n)->u32& {
        return *reinterpret_cast<u32*>(mgr+outdoor::firstAllocator+4+n*outdoor::bankStride);
    };
#ifdef OUTDOOR_HARDWARE32
    if (routing.extra && mgr && mgr==arena.owner) {
        routing.finalize(arena.heap,bank);
        arena={};
    }
#endif
    arena.detach(mgr,bank);
    return HookContext::GetCurrent().OriginalFunction<bool,u32>(mgr);
}

u32 capacity(u32 stage) {
    if (stage==0 && (progress.load()&ManagerRequested)) {
        if (!arena.start(*reinterpret_cast<const u32*>(0x952C48))) return 0;
        progress.fetch_or(Sized);
        return nativeSlots;
    }
    return reinterpret_cast<u32(*)(u32)>(0x5B6528)(stage);
}
u32 fieldForFurniture() {
    if (Game::GetRoom()==0 && (progress.load()&ManagerRequested)) {
        progress.fetch_or(ScanSkipped);
        return 0;
    }
    return reinterpret_cast<u32(*)()>(0x6A5944)();
}

#ifdef OUTDOOR_BENCHMARK
bool inTown();
#include "benchmark.inc"
#endif
void report() {
#ifdef OUTDOOR_BENCHMARK
    benchmark::flush();
#endif
    if (renderDiagnostics)
        for (unsigned i=0;i<previewSlots;++i) reportRender(traces[i],i);
    if (!event.load(std::memory_order_relaxed)) return;
    u32 code=event.exchange(None);
    if (!code) return;
    auto text=Utils::Format("%s | item %04X | slots %u/%u | block %u | setup %02X | manager %08X | buffer %08X | route %u | DLL %X net %X | TV %08X fn %08X | yaw %04X from %08X to %08X\n",
        messages[code], itemId.load(), used.load(), blocks.load(), blockBytes.load(),
        progress.load(),managerPtr.load(),poolPtr.load(),
        route.load(),dllSpace.load(),netSpace.load(),tvTable.load(),tvMethod.load(),facing.load(),origin.load(),destination.load());
#ifdef OUTDOOR_HARDWARE
    if (code==Stored || code==Sent || code==Restored || code==Removed || code==Full)
        text+=Utils::Format("Last admission | model %u stage %u graphics %u/%u (zero if unsampled)\n",
                            modelRoom.load(),stageRoom.load(),graphicsRoom[0].load(),graphicsRoom[1].load());
#endif
#ifdef OUTDOOR_HARDWARE32
    if (code==Stored || code==Sent || code==Restored || code==ModelFull || code==Full)
        text+=Utils::Format("Model pool bytes %u\n",modelPoolBytes.load());
#endif
    if (code==GraphicsFull)
        text+=Utils::Format("Aligned graphics bytes | A %u | B %u\n",
                            graphicsRoom[0].load(),graphicsRoom[1].load());
    if (code==LowMemory || code==ModelFull)
        text+=Utils::Format("Aligned free bytes | models %u | stage %u (0 if not sampled)\n",
                            modelRoom.load(),stageRoom.load());
    if (code==Switched || code==NoSwitch || code==Declined)
        text+=Utils::Format("Switch table %08X method %08X state %04X\n",
                            actionTable.load(),actionMethod.load(),actionState.load());
    File file("E:/Vapecord/PlaceAnything.log",File::RWC|File::APPEND|File::SYNC);
    file.Write(text.data(),text.size());
    // Successful switches and audio changes are trace-only. Queued HUD notices can
    // outlive the selector and cover the next villager conversation.
    // One obstruction can block a whole row. Keep every diagnostic
    // above, but avoid stacking identical notices over the game.
    if (code==Stored && storedNotified.exchange(true)) return;
    if (code!=Switched && code!=MusicOn && code!=MusicOff && code!=Note) HUD::Notify(messages[code]);
}

bool profile() {
    const bool complete=(Process::GetTitleID()==outdoor::eurWelcome || Process::GetTitleID()==outdoor::eurOriginal) &&
        guard(0x6B847C,0xE1A04000) &&
        guard(0x6B8480,0xE1A06001) &&
        guard(0x6B8484,0xEBF13693) &&
        guard(0x6B2000,0xE3500000) &&
        guard(0x6B2008,0x0A000005) &&
        guard(0x6C82C0,0xE92D4010) &&
        guard(0x724098,0xE92D4010) &&
        guard(0x7240A0,0xEBEF5E88) &&
        guard(0x7516A0,0xE92D4010) &&
        guard(0x751A2C,0xE52DE004) &&
        guard(0x768D5C,0xE92D4010) &&
        guard(0x74FAE8,0xE92D4070) &&
        guard(0x74FB2C,0xE92D4070) &&
        guard(0x906028,0x74FAE8) &&
        guard(0x7B1C78,0xE1A04000) &&
        guard(0x6E9E00,0xE59424EC) &&
        guard(0x6E9E18,0xE584200C) &&
        guard(0x6E9E40,0xEBFC91B1) &&
        guard(0x6E9E4C,0xEB01CE9C) &&
        guard(0x6E9E50,0xE3500000) &&
        guard(0x75D8C4,0xE92D4030) &&
        guard(0x60E50C,0xE92D4010) &&
        guard(0x571554,0xEB055346) &&
        guard(0x571550,0xE2840E2E) &&
        guard(0x58CEE4,0xE1A01000) &&
        guard(0x58CEFC,0xEB049E25) &&
        guard(0x57171C,0xEB0552D4) &&
        guard(0x571718,0xE2840E2E) &&
        guard(0x6C6274,0xE92D4070) &&
        guard(0x571E38,0xE5912030) &&
        guard(0x571E4C,0x010007DA) &&
        guard(0x68D724,0xE92D4070) &&
        guard(0x68D748,0xEBEF0BA3) &&
        guard(0x95D384,0x010007D8) &&
        guard(0x53FC74,0xE2841D57) && guard(0x53FC94,0xE2811F75) &&
        guard(0x53FCA4,0xE59F00BC) && guard(0x53FD68,0x15D0) &&
        guard(0x53FCAC,0xEBF84AF2) && guard(0x611E84,0xEB034ACF) &&
        guard(0x1908D8,0xEB0F65BD) &&
        guard(0x6309D8,0xE3500024) && guard(0x6309E4,0xE3A0001F) &&
        guard(0x630A00,0xEBFD06D2) && guard(0x630A2C,0x3F800000) &&
        guard(0x18D000,0xEB0F9552) && guard(0x18D020,0x3F800000) &&
        guard(0x4E4BC4,0xEB09B398) && guard(0x751A38,0x13500012) &&
        guard(0x4E4C24,0xEBFFF321) && guard(0x4E18B0,0xE92D41F0) &&
        guard(0x6575DC,0xEB0437D8) && guard(0x65764C,0xEB043746) &&
        guard(0x765544,0xE92D4007) && guard(0x76536C,0xE92D4007) &&
        guard(0x4E4B4C,0xEBFFF357) &&
        guard(0x535110,0xE92D4070) && guard(0x535118,0xEB01FA35) &&
        guard(0x751AC0,0xE2855E61) && guard(0x751B08,0xE1D800BE) &&
        guard(0x75123C,0xE92D4010) && guard(0x751260,0xEBFFDC4F) && guard(0x751264,0xE3500001) &&
        guard(0x610F98,0xEBF39909) && guard(0x610FD4,0xE1962004) &&
        guard(0x6113B4,0x8875C0) && guard(0x611000,0xEBFD651D) &&
        guard(0x2FB340,0xE59F0004) && guard(0x2FB34C,0x95BF8C) &&
        guard(0x765CE0,0x950154) && guard(0x31704C,0xE2801B3A) &&
        guard(0x317054,0xE2811FD5) && guard(0x317058,0xE2800FD6) &&
        guard(0x69512C,0xE5913014) && guard(0x695144,0xE591101C) &&
        guard(0x6DA73C,0xEBF088CC) && guard(0x2FCA74,0xE92D4030) &&
        guard(0x2FCAB8,0xEB0F22DE) && guard(0x2FCABC,0xE3500002) &&
        guard(0x682D60,0xEBF97595) && guard(0x4E03BC,0xE92D4FFF) &&
        guard(0x682E10,0xE5C508C8) && guard(0x768CE4,0xE92D4070) &&
        guard(0x5731B8,0xEBFDE396) && guard(0x4EC038,0xE5841018) &&
        guard(0x4EC420,0xE5841014) && guard(0x4EDD74,0xE5841014) &&
        guard(0x18D108,0xEB171164) && guard(0x7516B4,0xEBEE9742) &&
        guard(0x18D118,0xEB170F18) && guard(0x18D150,0xEB0F97CC) &&
        guard(0x573088,0xE92D47F0) && guard(0x18D16C,0x3F800000) &&
        guard(0x67C71C,0xEBF1EB28) && guard(0x67C6A8,0xEBF9AAD1) &&
        guard(0x4E71F4,0xE5D01171) && guard(0x4E7238,0xEB0007AE) &&
        guard(0x4E727C,0x009C7AD4) && guard(0x4E7260,0xEBF29798) &&
        guard(0x4E7270,0xEA022F7D) && guard(0x750D88,0xE3500011) &&
        guard(0x4E90F8,0xE92D4070) && guard(0x4E90FC,0xEB0970DF) &&
        guard(0x4E4D60,0xEB0A0FFD) && guard(0x768D80,0xEBF730E2) &&
        guard(0x768D84,0xE5D00004) && guard(0x4E4EB4,0xEBFFF27D) &&
        guard(0x572550,0xE92D47F0) && guard(0x5725D4,0xEBFDF2A6) &&
        guard(0x57014C,0xEB04E49B) && guard(0x6A93C0,0xE52D4004) &&
        guard(0x5701E8,0xEB04E4E8) && guard(0x6A9590,0xE92D4010) &&
        guard(0x57021C,0xEBFE082F) && guard(0x4F22E0,0xE92D4070) &&
        guard(0x2AE1E0,0xEB09CBC9) &&
        guard(0x2AE0B8,0xEBFB8AB2) &&
        guard(0x6E49C8,0xE92D41F0) &&
        guard(0x6E5070,0xE92D47F0) &&
        guard(0x6E517C,0xE5C01000) &&
        guard(0x6E5188,0xEBFFFEEC) &&
        guard(0x611E78,0xE59F0138) &&
        guard(0x6823F8,0xEB002C8B) && guard(0x68D62C,0xE92D43F0) &&
        guard(0x1AC034,0xE2800F6D) && guard(0x1AC044,0xEB0D02FD) &&
        guard(0x1AC03C,0xE2800078) && guard(0x1AC048,0xE5900220) &&
        guard(0x1AC050,0xE591100C) && guard(0x1AC058,0xE5900004) &&
        guard(0x4ECC40,0xE92D4070) && guard(0x4ECC48,0xE5904004) &&
        guard(0x1AC060,0xED800A03) && guard(0x1AC068,0xED800A0B) &&
        guard(0x677D88,0xE92D47F0) &&
        guard(0x677DC0,0xE1E090BE) &&
        guard(0x677E04,0xE3A010C4) &&
        guard(0x677E0C,0xEAFF536D) &&
        guard(0x2AE1F8,0xE59F5200) &&
        guard(0x2AE1F4,0xE5D40244) &&
        guard(0x2AE0CC,0xEB08FE58) &&
        guard(0x1908E8,0xE59F0148) &&
        guard(0x1908FC,0xEB0E629C) &&
        guard(0x190B88,0xE3A02000) &&
        guard(0x569FD4,0xE92D4010) &&
        guard(0x52110C,0xE1A00000) &&
        guard(0x53589C,0xE92D4010) &&
        guard(0x69392C,0xE2864B02) && guard(0x6939E4,0xE5D40060) &&
        guard(0x6939F8,0xEBF2767C) &&
        guard(0x693924,0xEBFFFDA1) &&
        guard(0x693994,0xE59F1158) && guard(0x693AF4,0x00AE5864) &&
        guard(0x69124C,0xEB000757) &&
        guard(0x7635C0,0xE1D032BE) && guard(0x7635E8,0xEAFBACED) &&
        guard(0x7635EC,0x41400000) && guard(0x316FAC,0xE92D41F0) &&
        guard(0x69168C,0xE92D41F0) && guard(0x691D34,0xEBFFFE54) &&
        guard(0x692FB0,0xE92D4010) &&
        guard(0x5C43E0,0xE92D47F0) &&
        guard(0x5C4B94,0xE92D47F0) && guard(0x5C4BE4,0xEBFD9B41) &&
        guard(0x52B8F0,0xE3A00006) && guard(0x5C4D94,0x00AADAD4) &&
        guard(0x5C4D98,0x00AAEF14) && guard(0x5C4638,0xEB023F5F) &&
        guard(0x6543BC,0xE5D0C1A9) && guard(0x6543CC,0xEAFFE1FD) &&
        guard(0x64CBC8,0xE92D5FF0) && guard(0x668FC8,0xE3110001) &&
        guard(0x668FD0,0x15C01000) && guard(0x669004,0x00AADAD4) &&
        guard(0x5C616C,0xE92D4070) &&
        guard(0x71D6EC,0xE92D41F0) &&
        guard(0x2C02C4,0xE92D47F0) &&
        guard(0x2FD030,0xE92D4010) &&
        guard(0x5C6F20,0xE59F0024) &&
        guard(0x6B8478,0xE92D4070) &&
        guard(0x20E9C8,0xE59F0018) &&
        guard(0x20E9E0,0xE3A0102A) &&
        guard(0x20E8DC,0xE92D41F0) &&
        guard(0x20E8FC,0x1A000027) &&
        guard(0x20E95C,0xEB02C58C) &&
        guard(0x20E9B4,0x0094FD44) &&
        guard(0x20E9B8,0x0094FD3B) &&
        guard(0x5719D4,0xE2801C07) &&
        guard(0x571A08,0xE5911040) && guard(0x5740B8,0xE92D47F0) &&
        guard(0x574134,0xEBFDE7A6) && guard(0x57414C,0xEBFDE7C9) &&
        guard(0x57201C,0xE2801C07) &&
        guard(0x2B2AE8,0xE2807A0B) &&
        guard(0x2B2AF0,0xE2877EDA) &&
        guard(0x2B2AFC,0xEB1274B2) &&
        guard(0x2B2B00,0xE2845B2F) &&
        guard(0x2B2B0C,0xE2855F9A) &&
        guard(0x2B2B5C,0xEB0AD944) &&
        guard(0x2B2B60,0xE28500D4) &&
        guard(0x2B2B68,0xEB0AD941) &&
        guard(0x569074,0xE5D01014) &&
        guard(0x74FDCC,0xE5D01014) &&
        guard(0x571564,0xE5940300) &&
        guard(0x2C5420,0xE2840008) &&
        guard(0x2D1AC0,0xE3500034) &&
        guard(0x2D1AC4,0xE284C010) &&
        guard(0x2D1AC8,0x308CC200) &&
        guard(0x2D1ACC,0xE5DCC00C) &&
        guard(0x2D1AE4,0xE59CC004) &&
        guard(0x2D2A48,0xEB153702) &&
        guard(0x2D2A80,0x0094CFEC) &&
        guard(0x2D2A84,0x0094D080) &&
        guard(0x2D1A30,0xE2841E35) &&
        guard(0x820658,0xE92D43F0) &&
        guard(0x820678,0xE5941044) &&
        guard(0x820688,0x159110B0) &&
        guard(0x8206A0,0xE5900004) &&
        guard(0x6B40F0,0xE5954010) &&
        guard(0x6B4100,0xE2441F42) &&
        guard(0x6B4104,0xE5944000) &&
        guard(0x6B4090,0xE5951030) &&
        guard(0x2D257C,0xE5D4108D) && guard(0x2D2588,0x05C45078) &&
        guard(0x324380,0xE2840008) &&
        guard(0x32D1A4,0xE2840008) &&
        guard(0x20B3F4,0xE5C01039) &&
        guard(0x2C5410,0xEBFC8296) &&
        guard(0x2C54FC,0xEBFC825B) &&
        guard(0x324370,0xEBFB06BE) &&
        guard(0x324458,0xEBFB0684) &&
        guard(0x3439D8,0xEB0B05AB) && guard(0x60508C,0xE92D4070) &&
        guard(0x6050A8,0xEBEF8370) && guard(0x6050AC,0xE5940000) &&
        guard(0x6050BC,0xEBEF59CB) && guard(0x1DB7F0,0xE92D41F0) &&
        guard(0x1DB980,0xE2840004) && guard(0x1DB984,0xEB03DA2D) &&
        guard(0x32CF94,0xEBFAE3B5) &&
        guard(0x32D088,0xEBFAE378) &&
        guard(0x32D194,0xEBFAE335) &&
        guard(0x32D2B4,0xEBFAE2ED) &&
        guard(0x6D1EAC,0x0094FD68) && guard(0x6D1CA8,0xE246804C) &&
        guard(0x6D1D9C,0xE5D80009) && guard(0x6D1DD0,0xE5C89009) &&
        guard(0x6D1DA8,0xE3500001) && guard(0x6D1DB0,0xEA000011) &&
        guard(0x6D1E84,0xE58401E4) && guard(0x6D1E8C,0xE5C89009) &&
        guard(0x6D201C,0xE3A01000) &&
        guard(0x6D2020,0xE3A0003D) &&
        guard(0x6D18A0,0xE59F0024) &&
        guard(0x58CD78,0xE59F0018) &&
        guard(0x58CD50,0xE59F0018) &&
        guard(0x58CDA0,0xE59F1008) &&
        guard(0x3314C0,0xEBFB67D0) && guard(0x20B428,0xE5802008) &&
        guard(0x20B438,0xAD800A03) && guard(0x331544,0xE5960040) &&
        guard(0x331548,0xE2800001) && guard(0x33154C,0xE5860040) &&
        guard(0x331414,0xE2800008) &&
        guard(0x331430,0xE5802794) &&
        guard(0x20B2AC,0xE5C01037) &&
        guard(0x20B55C,0xE5C02037) &&
        guard(0x3217F4,0xE92D4070) &&
        guard(0x321808,0xE5901794) &&
        guard(0x32182C,0xE12FFF32) &&
        guard(0x32188C,0x1D800A33) &&
        guard(0x3218B4,0x1B068BC9) &&
        guard(0x3218C0,0xEB100EA0) &&
        guard(0x321E08,0xE3A0100F) &&
        guard(0x321E0C,0xE5C42019) &&
        guard(0x321E10,0xE5841020) &&
        guard(0x32D0DC,0xE2800008) &&
        guard(0x32D0E0,0xEAFE9799) &&
        guard(0x2D2F68,0xE1C017BA) &&
        guard(0x2D2F6C,0xE580307C) &&
        guard(0x582ED0,0xE2800B01) &&
        guard(0x582ED4,0xE2800FD5) &&
        guard(0x582EDC,0x0094D080) &&
        guard(0x1D646C,0xE28000F4) &&
        guard(0x1D6474,0xE5940108) &&
        guard(0x1D649C,0xEBFF699F) &&
        guard(0x1D64B4,0xE5D40014) &&
        guard(0x1B0B20,0xE3510000) &&
        guard(0x1B0B30,0xED800A02) &&
        guard(0x1B0B40,0xE5801010) &&
        guard(0x3313A8,0xE2800008) &&
        guard(0x32C00C,0xE2800008) &&
        guard(0x32C014,0xE5901098) &&
        guard(0x32C0A0,0xE2800008) &&
        guard(0x32C0C4,0xEAFEF79A) &&
        guard(0x6B1FFC,0xEBF114F0) &&
        guard(0x6B202C,0x0094CD20) &&
        guard(0x6B2048,0x06000006) &&
        guard(0x2BCF14,0xE92D47F0) &&
        guard(0x71CF7C,0xE3510006) &&
        guard(0x71CF6C,0xE5900010) &&
        guard(0x71CF78,0xEAE85E8D) &&
        guard(0x2FF020,0xEBF8B6DC) &&
        guard(0x2BD0F8,0xEB085BC8) && guard(0x4D4020,0xE92D4070) &&
        guard(0x773574,0xE92D4070) &&
        guard(0x773314,0xE590320C) &&
        guard(0x4D3F74,0xE92D47F0) &&
        guard(0x1413E8,0xE92D47F0) &&
        guard(0x1413F8,0xE1A04001) &&
        guard(0x140A0C,0xE1A00000) &&
        guard(0x140A18,0xE1A02000) &&
        guard(0x4D3F30,0xE92D4070) &&
        guard(0x4D3F44,0xE3A01006) &&
        guard(0x4D3FD8,0xE92D41F0) &&
        guard(0x4D4008,0xEBFFFEDD) &&
        guard(0x5657F0,0xEEB01AC0) &&
        guard(0x5657F4,0xED9F2A69) &&
        guard(0x569D54,0xE92D4070) &&
        guard(0x569D68,0xEBFC4E21) &&
        guard(0x569D74,0xEBFC4E2C) &&
        guard(0x47D5F4,0xE20010FF) &&
        guard(0x47D62C,0xE20010FF) &&
        guard(0x569EA8,0xED902A00) &&
        guard(0x5C1BE0,0xE52DE004) &&
        guard(0x5C1BF0,0xEB000BE7) &&
        guard(0x5C1C28,0xE3A01E26) &&
        guard(0x5C1C2C,0xEB0317AF) &&
        guard(0x12CB98,0xE92D43F8) &&
        guard(0x12CBA8,0xE59D4020) &&
        guard(0x11C7EC,0xE59F134C) &&
        guard(0x11CD58,0xE59F1090) &&
        guard(0x11CD68,0xEB000191) &&
        guard(0x11CD90,0xEB000187) &&
        guard(0x6D2DA0,0xE92D4037) &&
        guard(0x6D2DB0,0xEBFFFB69) &&
        guard(0x6D2DD4,0xE5C13019) &&
        guard(0x6D2DE4,0x0094FD1C) &&
        guard(0x611968,0xEBF39695) &&
        guard(0x5CCE70,0xEBF4B800) && guard(0x2FAE8C,0xE2800080) &&
        guard(0x60865C,0xE2840028) && guard(0x608660,0xEBF3F082) &&
        guard(0x609C60,0xE8830006) && guard(0x609C64,0xEBF3EB01) &&
        guard(0x609088,0xE92D4010) && guard(0x60908C,0xEB084C3B) &&
        guard(0x609090,0xE8BD8010) && guard(0x81C180,0xE280101C) &&
        guard(0x7456DC,0xE92D47F0) && guard(0x7456E0,0xE1A05002) &&
        guard(0x571E50,0xE92D4070) && guard(0x571E60,0xEEB08A40) &&
        guard(0x571E7C,0xEBFDF07D) && guard(0x571EC4,0xE5C4030E) &&
        guard(0x570320,0xE92D41F0) && guard(0x570370,0xEB075682) &&
        guard(0x4E7508,0xE92D40F0) && guard(0x4E7530,0xE59CC098) &&
        guard(0x4E7574,0x0A00001B) &&
        guard(0x4E7A14,0xE92D40F0) && guard(0x4E7A50,0x0A000029) &&
        guard(0x10C4B4,0x4605B530) &&
        guard(0x10C4EC,0x00140000) &&
        guard(0x10C504,0x00952C44) &&
        guard(0x343084,0xEBFF5174) &&
        guard(0x3430BC,0xEBFF5166) &&
        guard(0x31765C,0xE92D41F0) &&
        guard(0x611854,0xE59F02E0) &&
        guard(0x342EF8,0xEB09003B) &&
        guard(0x1A010C,0xEB056E6D) &&
        guard(0x1A0114,0xE2866EBD) &&
        guard(0x1A01D4,0xEB033688) &&
        guard(0x26DBFC,0xE92D4070) &&
        guard(0x6CC8D0,0xE35400B4) &&
        guard(0x691228,0xEBF96CDA) &&
        guard(0x68CF20,0xE92D4FF0) &&
        guard(0x68C4FC,0xEBED1A26) && guard(0x68C524,0xEBED1A1C) &&
        guard(0x1D2D9C,0xE92D47F0) && guard(0x1D3104,0xE3580000) &&
        guard(0x1CFFA0,0xE92D47F0) && guard(0x1CEBB4,0xEB0004F9) &&
        guard(0x1D009C,0xE3A01002) && guard(0x1D00A4,0xEBFF6CCB) &&
        guard(0x1D0160,0xE5C481BC) && guard(0x1AB3D8,0xE92D41F0) &&
        guard(0x68C49C,0xE5D00174) && guard(0x68C4A8,0xE1A01FA0) &&
        guard(0x68D474,0xE5C6191C) &&
        guard(0x68D48C,0xE5C6891F) &&
        guard(0x56FD88,0xE1D01CB8) && guard(0x56FDB0,0xE59010FC) && guard(0x56FE54,0xE5902100) &&
        guard(0x576F40,0xE3520000) && guard(0x576F4C,0xE5C017A2) &&
        guard(0x576F50,0xE5C017A3) && guard(0x576F54,0xE12FFF1E) &&
        guard(0x570420,0xE92D4070) &&
        guard(0x571A18,0xE92D4070) && guard(0x571A30,0xEBFFE46E) &&
        guard(0x5738CC,0xE59035F0) && guard(0x5742BC,0xE92D41F0) &&
        guard(0x574570,0xE92D41F0) && guard(0x5747E8,0xED840A00) &&
        guard(0x57046C,0x15C545F8) &&
        guard(0x83E61C,0x00571044) &&
        guard(0x83E684,0x0056FD70) &&
        guard(0x5710AC,0x00000608) &&
        guard(0x56FF44,0xE1C522BE) &&
        guard(0x6C82C8,0xEBFC1661) &&
        guard(0x6C57C0,0xE92D4030) &&
        guard(0x83E624,0x005715FC) &&
        guard(0x83E68C,0x00570EF8) &&
        guard(0x57251C,0xE58415FC) &&
        guard(0x570FB4,0xE5882014) &&
        guard(0x570FC4,0xE588101C) &&
        guard(0x67BA58,0xEB00378B) &&
        guard(0x678424,0xE3A00C02) && guard(0x678438,0xEBFF6FAD) &&
        guard(0x6542F4,0xE92D4038) &&
        guard(0x67BA40,0xE5D41370) && guard(0x67BB9C,0xEBFFB98D) &&
        guard(0x66A1D8,0xE92D40F8) &&
        guard(0x5C4E40,0xE92D40F8) &&
        guard(0x6E5218,0xEBF04869) && guard(0x6E5238,0x886B44) && guard(0x886B44,0x40800000) &&
        guard(0x5C4EA0,0xEB02E6A8) &&
        guard(0x67E998,0xE3A01079) &&
        guard(0x768CE4,0xE92D4070) &&
        guard(0x768D2C,0xD3A00010) &&
        guard(0x66A720,0x94DF14) &&
        guard(0x67BA50,0xE1A01007) &&
        guard(0x68988C,0xE92D4FF0) &&
        guard(0x4E7A74,0xE590C098) &&
        guard(0x677D5C,0xEBFFA1FE) &&
        guard(0x677C2C,0xE3A01018) && guard(0x677C34,0xEB001BE7) && guard(0x67EBD8,0xE92D40F8) &&
        guard(0x677D54,0xE58D4004) &&
        guard(0x69160C,0xEBFA3964) &&
        guard(0x51FBA4,0xE92D4010) &&
        guard(0x51FBF0,0xE5C0100F) &&
        guard(0x691280,0xEBFCC717) &&
        guard(0x691294,0xE1D012BE) &&
        guard(0x691298,0xE2802014) &&
        guard(0x6920BC,0xEBF213BA) &&
        guard(0x571D44,0xE2840B01) &&
        guard(0x571D48,0xE2800F79) &&
        guard(0x571C50,0xE2811FE5) &&
        guard(0x571D50,0xEB047BE8) &&
        guard(0x690D10,0xE2830E41) &&
        guard(0x690D14,0xEA000A2C) &&
        guard(0x69362C,0xE5C4002C) &&
        guard(0x693658,0xED842A01) &&
        guard(0x6936D8,0xEDC40A07) &&
        guard(0x865570,0x14) &&
        guard(0x85F168,0x41800000) &&
        guard(0x577030,0xE2800F87) && guard(0x577040,0xE5807010) &&
        guard(0x575A14,0xE596062C) && guard(0x575A64,0xE7951101) &&
        guard(0x5704B4,0xEB078162) && guard(0x750A44,0xE92D4FF0) &&
        guard(0x570578,0xEBFDF586) && guard(0x570574,0xE2840F6D) &&
        guard(0x888F08,0x00000026) &&
        guard(0x52D984,0x0094EDE8) &&
        guard(0x52D944,0xE59511A4) &&
        guard(0x52D94C,0xE2813024) &&
        guard(0x60C0D4,0xE59F005C) &&
        guard(0x75D188,0xED930A02) &&
        guard(0x75D18C,0xEDD02A06) &&
        guard(0x75D1B4,0xE280101C) &&
        guard(0x75D204,0xE5921000) &&
        guard(0x75D20C,0xE5841000) &&
        guard(0x8ADFF4,0x43360B61) &&
        guard(0x52D988,0xE92D4030) && guard(0x52D99C,0xEBFFFFCF) &&
        guard(0x52D954,0xEB08BE06) && guard(0x573E7C,0xEB054742) &&
        guard(0x6A4C84,0xEBFB1606) && guard(0x6A4C68,0xE5972004) &&
        guard(0x56A2F8,0xE58420CC) && guard(0x7F1FC4,0xE59FC03C) &&
        guard(0x956404,0x7F1FA0) && guard(0x5206A0,0xE12FFF33) &&
        guard(0x6A4944,0xEBFC3FA9) && guard(0x6A4948,0xE5908010) &&
        guard(0x690278,0xEB000E4B) &&
        guard(0x693BAC,0xE92D4070) &&
        guard(0x693C24,0xE281001F) &&
        guard(0x693C30,0xE0010590) &&
        guard(0x693C38,0x0A00000E) &&
        guard(0x690FB8,0xE5941008) &&
        guard(0x690FC0,0x0A000009) &&
        guard(0x690FD4,0xE12FFF32) &&
        guard(0x691038,0x0098AF24) &&
        guard(0x69043C,0xEBFB5895) &&
        guard(0x6905DC,0xEBFB582D) &&
        guard(0x690444,0xE584000C) &&
        guard(0x6905E0,0xE5840010) &&
        guard(0x6905AC,0x5014) &&
        guard(0x690A88,0x157C) &&
        guard(0x5666F8,0xE1A02004) &&
        guard(0x566700,0xEBF641B2) &&
        guard(0x56672C,0xE3A01058) &&
        guard(0x566748,0xE3A02004) &&
        guard(0x56674C,0xE1A01006) &&
        guard(0x566698,0xE92D41F0) &&
        guard(0x120D80,0x906014) &&
        guard(0x90602C,0x74FB2C) &&
        guard(0x690F40,0xE594000C) &&
        guard(0x690F48,0x0A000003) &&
        guard(0x690F5C,0xE5940010) &&
        guard(0x690F64,0x0A000003) &&
        guard(0x690310,0xE2078001) &&
        guard(0x6904D0,0xE1C12008) &&
        guard(0x66389C,0xEBFFA4C9) && guard(0x64CBC8,0xE92D5FF0) &&
        guard(0x663884,0xE1A02000) && guard(0x663888,0xE5E0500E) &&
        guard(0x663890,0xE5C06001) && guard(0x663894,0xE3A0104A) &&
        guard(0x690E5C,0xEBF1AF83) && guard(0x6911B0,0xEBF1AEAE) &&
        guard(0x690E68,0x0A000005) && guard(0x6911BC,0x0A000005) &&
        guard(0x690E80,0xEAFB82D3) && guard(0x6911D4,0xEAFB8390) &&
        guard(0x690EA0,0x0000206C) && guard(0x6911F4,0x0000206C) &&
        guard(0x2FCC70,0xE1D000B0) && guard(0x751054,0xE2800B01) &&
        guard(0x751058,0xE2800F79) &&
        guard(0x690324,0xEBF21CCC) && guard(0x690EA4,0xE92D47F0) &&
        guard(0x690318,0xE2840004) && guard(0x6905EC,0xE2824014) &&
        guard(0x690EF0,0xE5970018) && guard(0x690F30,0xE5940008) &&
        guard(0x690F3C,0x1BF198E7) && guard(0x69030C,0xE59F1274) &&
        guard(0x5B4778,0xEBFFFCA9) && guard(0x690268,0xEBFC98AE) &&
        guard(0x68FA38,0xEB0057C1) && guard(0x95735C,outdoor::villageInfo) &&
        guard(0x88B534,0x95B690) && guard(0x88B538,1) &&
        guard(0x95B690,0x928590) && guard(0x928590,0x727446) &&
        guard(0x88B524,0x90000) && guard(0x88B528,0xAC2AC0) &&
        guard(0x19C07C,0xEB034A03) && guard(0x19C490,0xEB112001) &&
        guard(0x19ADE0,0xE92D4070) && guard(0x19EE88,0xE350002A) &&
        guard(0x19AE0C,0xEB1624A1) && guard(0x84A3DC,0x19CC34) &&
        guard(0x8166C4,0xE92D47F0) && guard(0x19C09C,0xE3A02016) &&
        guard(0x19C0C4,0xE3A02031) && guard(0x19C0AC,0xE3A0002A) &&
        guard(factory,0xE92D40F8) && guard(0x690070,0xEBFBAD25) &&
        guard(0x690078,manager-4) && guard(0x690564,pool) && guard(0x690588,0x17700) &&
        guard(0x4E9720,table) && guard(0x88919C,38);
    return failures.passed(complete);
}
bool offlineTown() {
    if (Game::GetRoom()!=0 || Game::IsGameSaving() ||
        Game::GetGameMode()!=Game::OFFLINE) return false;
    // Same checks as VapeCord Game::GetOnlinePlayerCount. Its helper
    // walks the regional address table for the global on every call.
    // Cache only the two addresses. Read the live game and count each time.
    static Address count(0x75EFF8),game(0x954648);
    return count.Call<u8>(*reinterpret_cast<const u32*>(game.addr))==0;
}
bool inTown() {
    return !Game::IsRoomLoading() && offlineTown();
}
const u8* parameters(const u32* item) {
    return reinterpret_cast<const u8*(*)(const u32*)>(0x53589C)(item);
}

outdoor::WallMount mountFor(const u32* item) {
    const auto param=parameters(item);
    return param ? outdoor::wallMount(param[25]>>4,param[23]&15) : outdoor::WallMount{};
}
// Restoring an existing mount is always allowed. New mounts require
// the dedicated trial or an explicit opt-in at startup.
#ifdef OUTDOOR_WALL_TRIAL
constexpr bool placeMounts=true;
#else
bool placeMounts=false;
#endif
Event eligible(const u32* item,u8* shape=nullptr,bool allowMount=placeMounts) {
    if (!item || !outdoor::placeableId(*item&0xffff)) return Invalid;
    if (!reinterpret_cast<u32(*)(const u32*)>(0x30B798)(item)) return Invalid;
    const bool wall=reinterpret_cast<u32(*)(const u32*)>(0x303C5C)(item);
    if (wall && !allowMount) return Wall;
    const auto param=parameters(item);
    if (!param) return Invalid;
    if (wall && !outdoor::wallMount(param[25]>>4,param[23]&15).panel) return Wall;
    if (shape) *shape=param[0x17]&15;
    const auto count=outdoor::footprintCells(param[0x17]);
    return count ? Listed : Large;
}
// Replace only the pocket menu's two-choice predicate. The game constructs
// both translated rows and its own Cancel entry, with no extra array writes.
u32 offer(u32 window,const u32* item) {
    choiceOwner=0;
    facing=origin=destination=0;
    const u32 normal=reinterpret_cast<u32(*)(u32,const u32*)>(0x26E890)(window,item);
    if (normal || !inTown()) return normal;
    Event check=eligible(item);
    if (check==Invalid) return normal;
    itemId.store(*item&0xffff);
    event.store(check);
    if (check!=Listed) return normal;
    selected=*item;
    choiceOwner=window-0x1EC0;
    return 1;
}
void setChoice(u32 menu,int index,const outdoor::Choice* source) {
    using Set=void(*)(u32,int,const outdoor::Choice*);
    auto original=reinterpret_cast<Set>(0x5E449C);
    if (!choiceOwner || menu!=choiceOwner+0xE0) return original(menu,index,source);
    outdoor::Choice row=*source;
    outdoor::remap(row);
    original(menu,index,&row);
}
// BsStrcMgr::FindStrcAt checks the field attribute before looking up the
// structure. This covers wall cells beyond the project's anchor.
bool fieldWall(int x,int z) {
    return reinterpret_cast<bool(*)(int,int,int)>(0x2FCA74)(x,z,0);
}
// A locked spot can cover an empty tile without changing the field wall.
// Use the same restriction for admission, live scans and local retries.
bool fieldRestricted(int x,int z) {
    // Azahar can still report a lock while VapeCord's option is active.
    // Ignore only that lookup. Walls and ground items remain authoritative.
    return fieldWall(x,z) || (!bypassing && Game::GetLockedSpotIndex(x,z,0)!=0xFFFFFFFF);
}
bool clearGround(void* map,uint16_t x,uint16_t z) {
    if (!map || x<16 || x>=96 || z<16 || z>=80) return false;
    if (fieldRestricted(x,z)) return false;
    auto item=Game::GetItemAtWorldCoords(x,z,reinterpret_cast<u32>(map));
    return item && item->ID==0x7FFE;
}
u32 townSave() {
    return reinterpret_cast<u32(*)()>(0x2FB340)();
}
bool reservedByTown(u32 garden,unsigned x,unsigned z) {
    // SvTownData::nextPwpToBuild is separate from the structure list.
    const auto entries=reinterpret_cast<const outdoor::Structure*>(garden+0x4BE88);
    const auto project=*reinterpret_cast<const u8*>(garden+0x6E2A6)
        ? reinterpret_cast<const outdoor::Structure*>(garden+0x6E2B0) : nullptr;
    return outdoor::townReserved(entries,outdoor::townStructures,x,z,project);
}
bool clearCell(void* map,uint16_t x,uint16_t z) {
    if (!clearGround(map,x,z)) return false;
    const auto garden=townSave();
    return garden && !reservedByTown(garden,x,z);
}
// Read only the two loose snowballs. Built snowmen already occupy map
// cells. Never retain a seasonal actor or change the game's snowball state.
bool snowballTable=false;
bool snowballBlocks(const acnl_outdoor::Placement& area) {
    if (!snowballTable || !*reinterpret_cast<const u32*>(0x9506A0)) return false;
    const auto balls=reinterpret_cast<const u32*>(0x997C30);
    for (unsigned i=0;i<2;++i) {
        const u32 actor=balls[i];
        if (actor<0x14000000 || actor>=0x40000000 || (actor&3)) continue;
        u32 table=0;
        // AcSnowBall's update and vtable relocate together in ModuleWinter.
        if (!Process::Read32(actor,table) || table<0x100000 || table>=0x2000000 ||
            (table&3) || !matches(table+0x24,table-0x80C0)) continue;
        const auto pos=reinterpret_cast<const float*>(actor+0x14);
        if (outdoor::coversSnowball(area,{pos[0],pos[2]})) return true;
    }
    return false;
}
bool actorsClear(const acnl_outdoor::Placement& area,bool* person=nullptr) {
    if (snowballBlocks(area)) return false;
    // Read the BsNpcMgr vector directly once per footprint.
    const auto mgr=*reinterpret_cast<const u32*>(0x950154);
    if (!mgr) return false;
    const auto vector=reinterpret_cast<const u32*>(mgr+0xEB54);
    const u32 first=vector[0],last=vector[1];
    if (first==last) return true;
    if (!first || (first&3) || (last&3) || last<first || (last-first)/4>vector[2]) return false;
    const auto actors=reinterpret_cast<const u32*>(first);
    const bool clear=outdoor::clearOfVillagers(area,(last-first)/4,[&](unsigned n,outdoor::nav::Point& point) {
        const u32 npc=actors[n];
        if (!npc) return false;
        const auto pos=reinterpret_cast<const float*>(npc+0x14);
        point={pos[0],pos[2]};
        return true;
    });
    if (!clear && person) *person=true;
    return clear;
}
bool facingCell(u32 player,outdoor::Target& target) {
    if (!player) return false;
    int x,z;
    reinterpret_cast<void(*)(int*,int*,u32)>(0x316FAC)(&x,&z,player+0x14);
    if (x<16 || z<16 || x>=96 || z>=80) return false;
    const u16 yaw=*reinterpret_cast<const u16*>(player+0x2E);
    target=outdoor::front(x,z,yaw);
    facing=yaw;
    origin=(u32(x)<<16)|u32(z);
    destination=(u32(target.x)<<16)|u32(target.z);
    return target.x>=16 && target.z>=16 && target.x<96 && target.z<80;
}

bool registered(u32 actor) {
    const auto entries=reinterpret_cast<const u32*>(table);
    for (unsigned i=0;i<38;++i)
        if (entries[i]==actor) return true;
    return false;
}

outdoor::Storage storage() {
    const u32 current=reinterpret_cast<u32(*)()>(0x2FBAC8)();
    if (!current) return {nullptr,nullptr};
    return {reinterpret_cast<outdoor::Inventory*>(current+0x6BD0),
            reinterpret_cast<uint32_t*>(current+0x92F0)};
}

u32 resident(outdoor::Storage s) {
    if (!s.bag) return 0;
    return outdoor::residentKey(reinterpret_cast<const uint8_t*>(
        reinterpret_cast<u32>(s.bag)-0x6BD0+0x55A6));
}
std::string layoutPath(u32 key,unsigned slot) {
    return Utils::Format("E:/Vapecord/Outdoor-%08X-%u.bin",key,slot);
}
bool readLayout(const std::string& path,u32 key,outdoor::Layout& dest) {
    File f;
    auto& data=journal.data;
    if (File::Open(f,path,File::READ)!=File::SUCCESS) return false;
    const auto length=f.GetSize();
    if (length!=outdoor::priorSize && length!=outdoor::oldSize && length!=sizeof(data)) return false;
    return f.Read(&data,length)==File::SUCCESS && data.decodeInto(key,dest,length);
}
std::string pendingPath(u32 key) {
    return Utils::Format("E:/Vapecord/Outdoor-%08X.pending",key);
}
outdoor::SaveStamp playerStamp(outdoor::Storage s) {
    if (!s.bag) return {};
    const auto base=reinterpret_cast<u32>(s.bag)-0x6BD0;
    return {*reinterpret_cast<const u32*>(base),*reinterpret_cast<const u32*>(base+0x6B88)};
}
// SvApplyGameStart changes player flags and can resave the town before
// the first outdoor input. Capture only the original keys and checksums.
struct StartStamp {
    u32 key;
    outdoor::SaveStamp stamp;
} startStamps[4]{};
// Save and Quit tears down a clean layout before the commit callback.
// Remember only its identity. A subsequent session must choose its own.
u32 unloadedKey=0,unloadedGeneration=0;
bool startingGame=false;
u32 startGarden() {
    unloadedKey=0;
    startingGame=true;
    const auto garden=reinterpret_cast<u32(*)()>(0x2FAE78)();
    for (unsigned i=0;i<4;++i) {
        const auto base=garden+0x20+i*0xA480;
        startStamps[i]={outdoor::residentKey(reinterpret_cast<const u8*>(base+0x55A6)),
                       {*reinterpret_cast<const u32*>(base),*reinterpret_cast<const u32*>(base+0x6B88)}};
    }
    return garden;
}
bool putFile(const std::string& path,const void* data,u32 size) {
    File f;
    return File::Open(f,path,File::RWC|File::TRUNCATE|File::SYNC)==File::SUCCESS &&
           f.Write(data,size)==File::SUCCESS && f.Close()==File::SUCCESS;
}
bool readPending(const std::string& path,u32 key,outdoor::SaveStamp target) {
    File f;
    return File::Open(f,path,File::READ)==File::SUCCESS && f.GetSize()==sizeof(journal) &&
           f.Read(&journal,sizeof(journal))==File::SUCCESS && journal.decode(key,target,scratchLayout);
}
bool samePayload(unsigned generation) {
    if (scratchLayout.generation!=generation) return false;
    scratchLayout.generation=layout.generation;
    return outdoor::sameLayout(layout,scratchLayout);
}
bool publishLayout(unsigned generation) {
    const auto path=layoutPath(layout.key,generation&1);
    journal.data.encode(layout,generation);
    return putFile(path,&journal.data,sizeof(journal.data)) &&
           readLayout(path,layout.key,scratchLayout) && samePayload(generation);
}
bool retryCommitted=false;
u32 committedDigest=0;

bool storeJournal(outdoor::SaveStamp target) {
    const auto path=pendingPath(layout.key);
    return putFile(path,&journal,sizeof(journal)) && readPending(path,layout.key,target) &&
           samePayload(layout.generation+1);
}

// A different resident is about to reuse the only in-memory layout.
// Retry the old resident's journal only for the exact failed commit.
// Their own next load still checks the dresser and regular generations.
void retryBeforeSwitch() {
    if (!retryCommitted || !dirty || !loadedStamp.usable()) return;
    for (const auto& entry:startStamps) {
        if (entry.key!=layout.key || !(entry.stamp==loadedStamp)) continue;
        if (readPending(pendingPath(layout.key),layout.key,loadedStamp) &&
            scratchLayout.generation>layout.generation) return;
        journal.encode(layout,loadedStamp);
        if (journal.checksum==committedDigest && !storeJournal(loadedStamp))
            event=SaveFailed;
        return;
    }
}
void refreshRecovery(outdoor::Storage inventory,outdoor::SaveStamp prior={});
void openLayout(u32 key) {
    unloadedKey=0;
    // Room transitions keep unsaved edits. A title-screen Continue runs
    // startGarden again, even when the same resident was selected.
    const bool cached=layout.key==key;
    if (cached && !startingGame) return;
    if (startingGame && !cached) retryBeforeSwitch();
    retryCommitted=false;
    startingGame=false;
    const auto inventory=storage();
    const auto current=playerStamp(inventory);
    auto original=current;
    for (auto& entry:startStamps) {
        if (entry.key==key) original=entry.stamp;
        entry={};
    }
    // If both writes failed, keep the in-memory retry for that exact
    // committed save. Otherwise use the normal slot and journal checks.
    if (cached && dirty && original.usable() && original==loadedStamp &&
        (!readPending(pendingPath(key),key,original) ||
         scratchLayout.generation<=layout.generation)) {
        loadedStamp=current;
        return;
    }
    layout={key,0,{}};
    dirty=layoutError=false;
    loadedStamp=current;
    for (unsigned slot=0;slot<2;++slot) {
        const auto path=layoutPath(key,slot);
        if (File::Exists(path)==0) continue;
        auto& candidate=scratchLayout;
        if (!readLayout(path,key,candidate) || !outdoor::considerLayout(layout,slot,candidate))
            layoutError=true;
    }
    // Never roll back a valid newer generation or reconstruct an item.
    const bool matched=layout.generation!=0xFFFFFFFF && readPending(pendingPath(key),key,original);
    if (matched && scratchLayout.generation>layout.generation) {
        for (const auto& p:scratchLayout.pieces) {
            if (p.item && !outdoor::backed(p,inventory)) {
                event=LayoutBad;
                layoutError=!layout.generation;
                return;
            }
        }
        layout=scratchLayout;
        layoutError=false;
        // Repair the missing slot without advancing or touching the other
        // generation. Keep the pending copy if the medium is still failing.
        if (!publishLayout(layout.generation)) {
            dirty=true;
            event=SaveFailed;
        } else {
            event=Recovered;
            if (!(original==current)) refreshRecovery(inventory,original);
        }
        return;
    }
    // The native startup save can change the player stamp after Quit.
    // Only carry forward a journal authenticated against the pre-boot save.
    if (matched && !(original==current) && scratchLayout.generation==layout.generation)
        refreshRecovery(inventory,original);
    if (layoutError) {
        event=LayoutBad;
        layoutError=!layout.generation;
    }
}
bool canWrite() {
    return !layoutError && layout.generation!=0xFFFFFFFF && layout.valid();
}
bool stageLayout(outdoor::SaveStamp target) {
    if (!canWrite() || !target.usable() || target==loadedStamp) return false;
    journal.encode(layout,target);
    return storeJournal(target);
}
// Direct Start calls inside the two native commit steps. Failure to stage
// must never veto the game's own save or change the result of Start.
bool prepareCommit(u32 request) {
    if (dirty && layout.key && Game::GetGameMode()==Game::OFFLINE) {
        const auto inventory=storage();
        if (resident(inventory)==layout.key && !stageLayout(playerStamp(inventory)))
            event=StageFailed;
    }
    return reinterpret_cast<bool(*)(u32)>(0x304870)(request);
}
bool writeLayout() {
    if (!canWrite() || !publishLayout(layout.generation+1)) return false;
    ++layout.generation;
    dirty=false;
    return true;
}
// A native save can change the player's checksums without moving any
// furniture. Renew only the verified copy of this exact generation.
void refreshRecovery(outdoor::Storage inventory,outdoor::SaveStamp prior) {
    if (!layout.generation || layoutError || !loadedStamp.usable() ||
        Game::GetGameMode()!=Game::OFFLINE) return;
    for (const auto& p:layout.pieces)
        if (p.item && !outdoor::backed(p,inventory)) return;
    const auto path=pendingPath(layout.key);
    File file;
    if (File::Open(file,path,File::RW|File::SYNC)!=File::SUCCESS ||
        file.GetSize()!=sizeof(journal) ||
        file.Read(&journal,sizeof(journal))!=File::SUCCESS ||
        (prior.usable() && !(journal.stamp==prior)) ||
        !journal.refresh(layout,loadedStamp,scratchLayout)) return;
    constexpr auto offset=sizeof(journal.data);
    const auto bytes=reinterpret_cast<const u8*>(&journal);
    if (file.Seek(offset,File::SET)!=File::SUCCESS || file.Tell()!=offset ||
        file.Write(bytes+offset,sizeof(journal)-offset)!=File::SUCCESS ||
        file.Close()!=File::SUCCESS || !readPending(path,layout.key,loadedStamp) ||
        !outdoor::sameLayout(layout,scratchLayout)) event=StageFailed;
}
// MinimumWait follows successful commit in both offline save sequences.
void committed(u32 step) {
    if (layout.key) {
        const auto inventory=storage();
        if (resident(inventory)==layout.key) {
            loadedStamp=playerStamp(inventory);
            retryCommitted=false;
            if (dirty) {
                event=writeLayout() ? Saved : SaveFailed;
                if (dirty && canWrite()) {
                    journal.encode(layout,loadedStamp);
                    committedDigest=journal.checksum;
                    retryCommitted=true;
                }
            } else refreshRecovery(inventory);
        } else if (dirty) event=SaveFailed;
    }
    if (!layout.key && unloadedKey && !dirty && !startingGame) {
        const auto inventory=storage();
        if (resident(inventory)==unloadedKey &&
            readLayout(layoutPath(unloadedKey,unloadedGeneration&1),unloadedKey,layout) &&
            layout.generation==unloadedGeneration) {
            loadedStamp=playerStamp(inventory);
            refreshRecovery(inventory);
        }
        layout={};
    }
    // Save and Continue can return indoors without reopening the town.
    // Keep the identity until openLayout or startGarden starts a new session.
    reinterpret_cast<void(*)(u32)>(gameSite(0x81C180))(step);
}

// The dresser is the only owner across stage teardown. The layout contains
// no actor or player pointers. Do not put displayed items back on unload.
void unload(u32 anim) {
    entryFade=false;
    loading=false;
    if (!dirty && layout.key) {
        unloadedKey=layoutError || !layout.generation ? 0 : layout.key;
        unloadedGeneration=layout.generation;
        layout={};
    }
    reinterpret_cast<void(*)(u32)>(0x4EC598)(anim);
}

int reachSlot(u32 player,int original,u16& axis);
int facingPreview(u32 player,u16* axis=nullptr) {
    outdoor::Target target{};
    if ((progress.load()&15)!=15 || !inTown() ||
        player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
        !facingCell(player,target)) return -1;
    const int slot=previews.cells.slotAt(target.x,target.z);
    return axis ? reachSlot(player,slot,*axis) : slot;
}

using outdoor::ActorUse;
u32 readyActor(unsigned i,ActorUse use=ActorUse::Interaction) {
    auto& trace=traces[i];
    const u32 actor=trace.actor.load();
    if (!actor || !registered(actor) || findPreview(actor)!=&trace ||
        trace.matrices.load()<outdoor::requiredMatrices(use,requests[i].type!=0) ||
        *reinterpret_cast<const u8*>(actor+0xE)!=1 ||
        *reinterpret_cast<const u8*>(actor+0xF) ||
        *reinterpret_cast<const u8*>(actor+0x5F8)!=2) return 0;
    return actor;
}

// The animation completion request normally requires an indoor room.
// Forward only a tracked trigger's reset to its own state handler.
u32 resetMethod(u32 actor,u32 next,u32 a,u32 b) {
    if (next==0 && a==~0u && b==~0u && findPreview(actor) &&
        inTown() &&
        *reinterpret_cast<const u8*>(actor+0x834)==1 && furnitureLinked()) {
        const u32 vt=*reinterpret_cast<const u32*>(actor);
        u32 method=0;
        if (Process::Read32(vt+0x98,method) &&
            outdoor::powerStates(tvTable.load(),vt,method,true)==2 &&
            matches(method,0xE92D4070) && matches(method+0x10,0xE3540002) &&
            matches(method+0x50,0x15C54834))
            return method;
    }
    return 0;
}
// Only called on a failed room tile lookup for a tracked launcher.
// The game has already selected the projectile bone for this animation.
bool launcherImpact(u32 actor) {
    const int bone=*reinterpret_cast<const int*>(actor+0x838);
    if (bone<0 || !*reinterpret_cast<const u32*>(actor+0x1B8)) return false;
    Transform joint{},frame;
    reinterpret_cast<void(*)(u32,Transform*,int)>(gameSite(0x7456DC))(actor+0x1B4,&joint,bone);
    const auto pivot=reinterpret_cast<const float*>(actor+0x14);
    villageFrame(frame,pivot);
    int x,z;
    if (!outdoor::projectileTile(joint,frame,pivot[2],x,z)) return false;
    if (x<16 || x>=96 || z<16 || z>=80) return true;
    return fieldWall(x,z);
}
// Some two-state toys use the five-argument variant. Preserve its
// original calling convention for all other furniture and rooms.
bool shortResetAnimation(u32 actor,u32 next,u32 a,u32 b,u32 c) {
    if (auto method=resetMethod(actor,next,a,b)) {
        // The house uses two call sites for launchers. The room-only
        // tile test fails in town. Ignore just that request. Calling
        // 0x570320 again advances the projectile twice per game tick.
        const u32 base=tvTable.load()-0x2ACD4;
        if (method==base+0x4448 && u32(__builtin_return_address(0))==base+0x436C &&
            matches(base+0x4368,0xEBFFEFEC) && matches(base+0x439C,0xEBFFEFDF) &&
            !launcherImpact(actor))
            return false;
        return reinterpret_cast<bool(*)(u32,u32,u32,u32)>(method)(actor,next,a,b);
    }
    return HookContext::GetCurrent().OriginalFunction<bool,u32,u32,u32,u32,u32>(
        actor,next,a,b,c);
}
bool serviceAnimation(u32 actor,u32 next);
bool resetAnimation(u32 actor,u32 next,u32 a,u32 b,u32 c,u32 d,u32 e) {
    if (next<=2 && a==~0u && b==~0u && !c && !d && e==1 && serviceAnimation(actor,next))
        return true;
    if (auto method=resetMethod(actor,next,a,b))
        return reinterpret_cast<bool(*)(u32,u32,u32,u32)>(method)(actor,next,a,b);
    return HookContext::GetCurrent().OriginalFunction<bool,u32,u32,u32,u32,u32,u32,u32>(
        actor,next,a,b,c,d,e);
}

// Only called after SoundFurnitureMgr grants a loop. A mole cricket
// can take one of the same three player slots as two identical fans.
// Let a redundant hold lapse naturally. Never change the player limit,
// manager entries, priorities or sound handles.
bool redundantLoop(u32 obj,u32 id) {
    if (!listenerReady) return false;
    const u32 mgr=*reinterpret_cast<const u32*>(0x94CFEC);
    if (!mgr) return false;
    const auto groups=reinterpret_cast<const u32*>(mgr+0x350);
    unsigned copies=0,total=0;
    for (unsigned i=0;i<6;i+=2) {
        total+=groups[i+1];
        if (groups[i]==id) copies=groups[i+1];
    }
    if (copies!=2 || total!=3) return false;
    const u32 sound=*reinterpret_cast<const u32*>(0x94D080);
    if (!sound) return false;
    const u32 player=*reinterpret_cast<const u32*>(sound+0xC14+8*4);
    if (!player || *reinterpret_cast<const u32*>(player+0x30)!=3) return false;
    outdoor::LoopMix mix;
    const u32 head=player+0x10;
    u32 node=*reinterpret_cast<const u32*>(head);
    for (unsigned i=0;i<3 && node!=head;++i) {
        if (!node) return false;
        const auto voice=node-0x108;
        mix.voice(voice,*reinterpret_cast<const u32*>(voice+0xB0),id);
        node=*reinterpret_cast<const u32*>(node);
    }
    const auto handles=reinterpret_cast<const u32*>(obj+0x44);
    if (node!=head || !mix.yieldDuplicate(handles[0],handles[1])) return false;
    if (!handles[0] && !handles[1]) return true;
    // A voice can still be audible for one update after the manager
    // muted its owner. Only release a live duplicate if the other copy
    // still has a grant. No entry scan for paused or absent copies.
    const auto entries=reinterpret_cast<const u32*>(mgr+0x10);
    for (unsigned i=0;i<52*4;i+=4) {
        const auto other=entries[i];
        if (entries[i+1]!=id || (entries[i+3]&255)!=1 || !other || other==obj) continue;
        const auto kept=reinterpret_cast<const u32*>(other+0x44);
        return kept[0]==mix.last || kept[1]==mix.last;
    }
    return false;
}
outdoor::Cue pickupDecision(const PickupCue& cue) {
    const auto player=cue.player;
    if (!inTown() || player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
        readyActor(cue.index)!=cue.actor || layout.key!=resident(storage()))
        return outdoor::Cue::cancel;
    // Action 196 is shared by all StartAnimation requests. Check the actual clip.
    return outdoor::pickupStep(cue.frames+1,
        *reinterpret_cast<const u8*>(player+0x1A9),
        *reinterpret_cast<const u16*>(player+0x8CA),
        *reinterpret_cast<const u32*>(player+0x153C),cue.expected);
}

Hook loopHook;
u32 holdLoop(u32 obj,u32 id) {
    // A support updates its child just before finishPickup. Avoid renewing
    // the child's motor on the transfer tick. Keep playing on failed pickup.
    if (pickupCue.actor && pickupCue.expected!=outdoor::Motion::pickup &&
        !outdoor::lowMount(pickupCue.expected) && pickupDecision(pickupCue)==outdoor::Cue::take &&
        *reinterpret_cast<const u32*>(pickupCue.actor+0x300)+8==obj &&
        loans[pickupCue.index].checkReturn(storage())==outdoor::Return::ok) return 0;
    if (redundantLoop(obj,id)) return 0;
    return reinterpret_cast<u32(*)(u32,u32)>(gameSite(0x820658))(obj,id);
}
Hook tvAudioHook,ftrStartHook,ftrUpdateHook,instStartHook,instUpdateHook,stereoStartHook,stereoUpdateHook,orgelStartHook,orgelUpdateHook;
// Public benches and the hammock share the furniture sound methods.
// Preserve the game's village projection for them, even mid-animation.
bool publicSeatAudio(const float* world) {
    const auto actor=outdoor::soundOwner(reinterpret_cast<u32>(workBuffer),reinterpret_cast<u32>(world));
    return actor && outdoor::publicSeat(*reinterpret_cast<const u32*>(actor),
                                       *reinterpret_cast<const u32*>(actor+0x5E4));
}
void startFurnitureAudio(float* relative,const float* world) {
    reinterpret_cast<void(*)(float*,const float*)>(0x1E5E70)(relative,world);
    // A first Display can precede publication of the first live slot.
    if ((listenerReady || creating<previewSlots) && !publicSeatAudio(world))
        outdoor::furnitureListener(relative,world,listener,20.f);
}
void furnitureAudio(float* relative,const float* world) {
    reinterpret_cast<void(*)(float*,const float*)>(0x1E5E70)(relative,world);
    if (listenerReady && !publicSeatAudio(world)) outdoor::furnitureListener(relative,world,listener);
}
// SoundTvBase projects the room mix from a fixed world origin at Y=0.
// Village height attenuation treats that as a cliff below the listener.
// Suppress it and the idle-camera fade only during this shared TV update.
void updateTelevision(u32 handle,u32 frame,u32 channel,const float* world) {
    using Update=void(*)(u32,u32,u32,const float*);
    if (!listenerReady) {
        reinterpret_cast<Update>(0x60508C)(handle,frame,channel,world);
        return;
    }
    float relative[3];
    furnitureAudio(relative,world);
    const auto source=*reinterpret_cast<const u32*>(handle);
    auto& faded=*reinterpret_cast<u8*>(source+4+0x39);
    auto& height=*reinterpret_cast<u8*>(source+4+0x37);
    const auto savedHeight=height;
    height=0;
    const bool restore=faded==1;
    if (restore) faded=0;
    reinterpret_cast<Update>(0x1DB7F0)(source,frame,channel,relative);
    height=savedHeight;
    if (restore) faded=1;
}
// The room manager uses a zero world origin after detaching a source.
// At town distances this silently kills the record loop before its fade.
// Keep the previous position through the detach, then use the origin
// as heard from the indoor reference listening position for the short tail.
unsigned recordTail=0;
void stereoAudio(float* relative,const float* world) {
    furnitureAudio(relative,world);
    if (!recordTail) return;
    const u32 mgr=*reinterpret_cast<const u32*>(manager);
    if (!listenerReady || !mgr || u32(world)!=0xAE5864) { recordTail=0; return; }
    if (recordTail>=7) {
        const auto source=reinterpret_cast<const float*>(mgr+0x724+8);
        relative[0]=source[0];
        relative[1]=(source[1]<0 ? source[1]/1.7f : source[1])-50.f;
    } else {
        outdoor::detachedRecord(relative);
    }
    --recordTail;
}
#include "Services.inc"
#include "Motion.inc"

bool boxReady(unsigned id,u32 vt,u32 method) {
    const auto loader=boxLoader.load();
    if (!outdoor::musicBoxMethod(tvTable.load(),vt,method) ||
        !matches(method,0xE92D4070) || !matches(method+0x10,0xE3540008) ||
        !matches(method+0x54,0xE5C54834) || !loader || !soundStage ||
        !matches(0x952CA4,soundStage)) return false;
    const auto get=reinterpret_cast<u32(*)(u32,u32)>((*reinterpret_cast<const u32* const*>(loader))[4]);
    return get(loader,1456) && get(loader,effectsData::waveFile) &&
           get(loader,effectsData::boxFile+id-outdoor::firstBox);
}

// Call the same guarded native method for a tap and a saved power change.
// Never replay one-shot actions when recreating a piece.
void switchPiece(unsigned i,u32 actor,u8 desired=0,u8 remaining=0) {
    const auto& piece=requests[i];
    const auto param=parameters(&piece.item);
    actionState=0xffff;
    if (!param) return;
    if (outdoor::family(param[17])==outdoor::Family::Instrument) {
        if (!desired) playNote(actor);
        return;
    }
    // The house dispatches even static decorations. Keep their transient
    // actor state local and never create a saved power change for it.
    const bool passive=outdoor::passiveDecoration(param[17],param[27],param[8]|(param[9]<<8),
                                                  (param[25]>>4)==1);
    if (passive && desired) return;
    const bool trigger=outdoor::momentary(param[17]);
    if (desired && trigger) return;
    const u32 vt=*reinterpret_cast<const u32*>(actor);
    u32 method=0;
    const bool linked=furnitureLinked() && Process::Read32(vt+0x98,method);
    const u32 tv=tvTable.load();
    if (linked && (outdoor::passiveClock(param[17],method) ||
                   outdoor::passiveCompass(tv,vt,method,param[17]))) return;
    const unsigned id=piece.item&0xffff;
    if (outdoor::musicBox(id)) {
        if (desired) return;
        if (!linked || param[17]!=64 || !boxReady(id,vt,method)) { event=MusicBusy; return; }
        const int phase=outdoor::musicBoxNext(*reinterpret_cast<const u8*>(actor+0x834));
        if (phase<0) return;
        if (!reinterpret_cast<bool(*)(u32,u32,int,int)>(method)(actor,phase,0,0)) {
            event=Declined;
            return;
        }
        if (boxOwner!=i && boxOwner!=~0u) finishMusicBox(true);
        boxOwner=i;
        boxPaused=phase==4;
        return;
    }
    const unsigned pose=linked ? outdoor::poseOffset(tv,vt,method,param[17]) : 0;
    unsigned states=0;
    if (linked) {
        if (pose) states=outdoor::poseStates(param[17]);
        else if (param[17]==62) states=outdoor::flushMethod(tv,vt,method) ? 2 : 0;
        else if (outdoor::family(param[17])==outdoor::Family::Effect)
            states=outdoor::effectSwitch(tv,vt,method,param[17]) ? 2 : 0;
        else states=outdoor::powerStates(tv,vt,method,trigger);
    }
    const unsigned offset=pose ? pose : 0x834;
    const bool supported=states && matches(method,0xE92D4070) &&
        matches(method+0x10,0xE3540000|states) &&
        matches(method+0x50,0x15C54000|offset);
    actionTable=vt;
    actionMethod=method;
    itemId=requests[i].item&0xffff;
    if (!supported) {
        if (!desired) event=NoSwitch;
        return;
    }
    auto state=reinterpret_cast<const volatile u8*>(actor+offset);
    const u32 before=*state;
    if (desired && outdoor::transitionPending(before,states,pose!=0)) {
        if (remaining) pendingPower[i]=remaining-1;
        return;
    }
    if (!pose && desired && (before==unsigned(desired-1) || before>1)) return;
    const int next=pose ? outdoor::poseTarget(param[17],before,desired,states) : outdoor::nextPower(states,before,trigger);
    if (next<0) return;
    bool ok=reinterpret_cast<bool(*)(u32,u32,int,int)>(method)(actor,next,-1,-1);
    actionState=(before<<8)|*state;
    const bool changed=ok && *state==next;
    if (desired) {
        if (!changed) event=Declined;
        return;
    }
    if (passive) return;
    // A wall trigger flips its visual flags on contact. Its native update
    // owns any subsequent flashing and the separate animation reset.
    if (changed && trigger && piece.layer && (param[17]==3 || param[17]==4) &&
        outdoor::wallMount(param[25]>>4,param[23]&15).panel) {
        const auto on=*reinterpret_cast<const u8*>(actor+0x7A3);
        reinterpret_cast<void(*)(u32,u32,u32)>(gameSite(0x576F40))(actor,!on,0);
    }
    if (changed && trigger && outdoor::reactsToTrigger(itemId))
        reactToTrigger(actor);
    if (changed && !trigger) {
        // Village taps arrive after the material tick. Supply only the
        // missing first step. Restores and automatic changes keep their
        // normal fade and never replay a fluorescent start.
        if (outdoor::emitsLight(visuals[i])) {
            if (ownLight) { lampFade.tap=1u<<i; lampFade.fluorescent=0; }
            const auto power=*reinterpret_cast<const u8*>(actor+0x7A3);
            const auto material=*reinterpret_cast<const u32*>(actor+0x784);
            const auto shade=actor+0x768;
            const bool ready=outdoor::shadeReady(power,*reinterpret_cast<const u16*>(actor+0x764),material);
            if (ready && !power && (param[27]&0x30)==0x10 && shadeContact.active) {
                *reinterpret_cast<float*>(actor+0x770)=shadeContact.current;
                *reinterpret_cast<float*>(actor+0x774)=shadeContact.submitted;
                *reinterpret_cast<u32*>(actor+0x77C)=shadeContact.phase;
            }
            if (ready &&
                reinterpret_cast<bool(*)(u32,int,int,int)>(0x6A93C0)(
                    shade,power,1,(param[27]&0x30)==0x10)) {
                reinterpret_cast<u32(*)(u32)>(0x6A9590)(shade);
                const float rgba[]={1.f,1.f,1.f,*reinterpret_cast<const float*>(shade+8)};
                reinterpret_cast<void(*)(u32,const float*,int)>(0x4F22E0)(material,rgba,3);
                if (power && (param[27]&0x30)==0x10) lampFade.fluorescent=lampFade.tap;
            }
        }
        // The house starts a stopped motor after audio but before its
        // model advances. Supply just that first step here. Moving the
        // entire switch earlier also advances its loop and coast-down.
        if (outdoor::motorStart(param[17],states,before,next) &&
            matches(method-0x84,0xED950A0E) && matches(method-0x7C,0xEBFFE7DE) &&
            matches(method-0x58,0xEBFFE6B9)) {
            using Rate=void (__attribute__((pcs("aapcs-vfp"))) *)(u32,u32,float);
            using Advance=bool (__attribute__((pcs("aapcs-vfp"))) *)(u32,u32,float);
            reinterpret_cast<Rate>(0x571E50)(actor,31,*reinterpret_cast<const float*>(actor+0x838));
            reinterpret_cast<Advance>(0x570320)(actor,31,-10.f);
        }
        // The native routine checks the player's pose and owns the
        // animation lock. Saved power restoration returns above.
        const auto clips=reinterpret_cast<const u32*>(humanTable+0xE80);
        if (outdoor::warmsHands(piece.item&0xffff) && clips[4*608] && clips[4*609] &&
            clips[4*608]!=clips[4*12] && clips[4*609]!=clips[4*12])
            reinterpret_cast<bool(*)()>(0x5C1BE0)();
        layout.pieces[recordIndex[i]].power=next==(pose ? int(states-2) : 1) ? 2 : 1;
        dirty=true;
    }
    event=changed ? Switched : Declined;
}

// Only SetChairDistAt's lower-layer lookup needs the item descriptor.
// The game owns the actual sitting height, interpolation and exit.
const u32* seatItem(int x,int z,u32 layer,u32 field,u32 flags) {
    using Lookup=const u32*(*)(int,int,u32,u32,u32);
    const auto native=reinterpret_cast<Lookup>(0x4E03BC)(x,z,layer,field,flags);
    if (layer || flags || !used.load() || (progress.load()&15)!=15 || !inTown()) return native;
    const int i=previews.cells.slotAt(x,z);
    if (i<0 || !readyActor(i)) return native;
    const auto item=&requests[i].item;
    const auto param=parameters(item);
    if (!param || !outdoor::frontChair(param[17],param[23]&15)) return native;
    sittingActor=traces[i].actor.load();
    const int height=reinterpret_cast<int(*)(const u32*)>(gameSite(0x768CE4))(item);
    return height>0 && height<16 && outdoor::seatHeightAllowed(param[17],param[23]&15,height)
        ? item : native;
}

// Only GetSitdownOffset's outdoor branch. Keep the ordinary stage result
// for public works, indoor rooms, NPCs and untracked seats.
bool seatOffset(u32 mask,u32 stage) {
    const bool regular=reinterpret_cast<bool(*)(u32,u32)>(0x2F73C4)(mask,stage);
    if (!regular || !sittingActor || !inTown() || !findPreview(sittingActor)) return regular;
    const u32 player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
    return !player || !outdoor::sittingAction(*reinterpret_cast<const u8*>(player+0x1A9));
}

// The native chair constructor skips its animation controllers in
// town. Let its own class 17/18 check and model-bank setup run for
// our actors. The initial throw can precede publication of the slot.
bool chairAnimations(u32 actor) {
    if (reinterpret_cast<bool(*)(u32)>(gameSite(0x7516A0))(actor)) return true;
    if (!actor || (progress.load()&15)!=15 || !inTown()) return false;
    return findPreview(actor) || (creating<previewSlots &&
        *reinterpret_cast<const u32*>(actor+0x5E4)==requests[creating].item);
}

// UpdateFtrChairSitting skips the chair controller in the village. At
// its local-player stage check, run the same occupied-seat update as
// indoors. Leave the village exit and credits logic intact.
bool seatEffect(u32 mask,u32 stage) {
    const bool village=reinterpret_cast<bool(*)(u32,u32)>(0x2F73C4)(mask,stage);
    if (!village || !sittingActor || loading || (progress.load()&15)!=15 ||
        !inTown() || !findPreview(sittingActor)) return village;
    const u32 player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
    if (!player || *reinterpret_cast<const u8*>(player+0x1A9)!=124) return village;
    int x,z;
    reinterpret_cast<void(*)(int*,int*,u32)>(0x316FAC)(&x,&z,player+0x14);
    const int i=previews.cells.slotAt(x,z);
    if (i>=0 && readyActor(i)==sittingActor)
        reinterpret_cast<void(*)(u32)>(0x4E71F4)(player);
    return village;
}

// A vacant village tile can resolve to the actor in slot zero. Correct
// only the seated player's tile and adjacent probes, leaving NPCs and
// distant queries on the native path.
u32 seatGrid(u32 grid,int x,int z,u32 layer) {
    const auto native=HookContext::GetCurrent().OriginalFunction<u32,u32,int,int,u32>(grid,x,z,layer);
    if (grid!=0x9C7AD4 || layer || !used.load() || (progress.load()&15)!=15 ||
        !inTown() || (native && !findPreview(native))) return native;
    const u32 player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
    if (!player || *reinterpret_cast<const u8*>(player+0x1A9)!=124) return native;
    int px,pz;
    reinterpret_cast<void(*)(int*,int*,u32)>(0x316FAC)(&px,&pz,player+0x14);
    if (x<px-1 || x>px+1 || z<pz-1 || z>pz+1 ||
        previews.cells.slotAt(px,pz)<0) return native;
    const int slot=previews.cells.slotAt(x,z);
    if (slot<0) return 0;
    const u32 actor=traces[slot].actor.load();
    return findPreview(actor) && registered(actor) ? actor : native;
}

// The village normally substitutes hammock sounds for every bed.
// Keep its item comparison for public works. Our bed actors must use
// their own sound table on both entry and exit, as in a room.
bool useBedSoundTable(const u32* item,u32 id) {
    if (item && findPreview(reinterpret_cast<u32>(item)-0x5E4) && inTown()) return true;
    return reinterpret_cast<bool(*)(const u32*,u32)>(0x2FCC70)(item,id);
}

bool landingBlocked(u32 player,u32 yaw) {
    int x,z;
    reinterpret_cast<void(*)(int*,int*,u32)>(0x316FAC)(&x,&z,player+0x14);
    const int i=previews.cells.slotAt(x,z);
    if (i<0) return 0;
    const auto tile=outdoor::front(x,z,u16(yaw));
    const acnl_outdoor::Placement dest{requests[i].item,u16(tile.x),u16(tile.z),1,1,0};
    if (!actorsClear(dest)) return 1;
    landing=dest;
    ++walkRevision;
    return 0;
}

// The room clearance test can accept a landing occupied by a villager.
// Keep native refusals and only check the local outdoor seat's exit cell.
u32 __attribute__((pcs("aapcs-vfp"))) seatBlocked(const float* pos,u32 yaw,u32 side,u32 flags,float distance) {
    using Clear=u32 (__attribute__((pcs("aapcs-vfp"))) *)(const float*,u32,u32,u32,float);
    const u32 blocked=reinterpret_cast<Clear>(0x4E18B0)(pos,yaw,side,flags,distance);
    if (blocked) return blocked;
    if (!used.load() || !inTown()) return 0;
    const u32 player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
    if (!player || *reinterpret_cast<const u8*>(player+0x1A9)!=124) return 0;
    return landingBlocked(player,yaw);
}

// Bed sleep distinguishes rolling (2) from standing (3). Leave the
// native roll intact. Zero plays the existing blocked-side animation.
template<bool right>
u32 bedExit(u32 player,const float* behind,u32 yaw) {
    using Probe=u32(*)(u32,const float*,u32);
    const auto result=reinterpret_cast<Probe>(gameSite(right?0x76536C:0x765544))(player,behind,yaw);
    if (result!=3 || !used.load() || !inTown() ||
        player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0)) return result;
    return landingBlocked(player,yaw+(right?16384:-16384)) ? 0 : result;
}

// The class 18 special exit returns 3 before checking the floor. The
// village stick handler cannot act on 3. Continue to the native clearance
// check at 0x4E4C24 for this one outdoor item, including walking entry.
bool chairSpecialExit(u32 actor) {
    const bool special=reinterpret_cast<bool(*)(u32)>(gameSite(0x751A2C))(actor);
    if (!special || !findPreview(actor) || !inTown()) return special;
    return outdoor::specialExit(special,true,*reinterpret_cast<const u16*>(actor+0x5E4));
}

// The corner sofa's right-side probe looks up room-only furniture data.
// Match the native missing-item default and keep the subsequent tile,
// self-overlap and clearance checks. The argument points to actor + 0x5E4.
bool cornerExit(const u32* item) {
    if (item && findPreview(reinterpret_cast<u32>(item)-0x5E4) && inTown() &&
        !reinterpret_cast<u32(*)(const u32*)>(0x535110)(item)) return true;
    return reinterpret_cast<bool(*)(const u32*)>(gameSite(0x768D5C))(item);
}

// ItemIndoor byte 4 selects front-only use. Check the tapped actor,
// including its own rotation when it sits on top of a table.
bool usableSide(u32 player,const Arg& piece) {
    const auto indoor=reinterpret_cast<const u8*(*)(const u32*)>(0x535110)(&piece.item);
    return indoor && outdoor::interactionSide(indoor[4],piece.rotation,
        grip.player==player ? grip.axis : *reinterpret_cast<const u16*>(player+0x2E));
}

// Outdoor A branch. Use the actor's own state transition with the same
// sentinel arguments as its initializer. No ModuleIndoor action dispatch.
void interact(u32 player,unsigned i,u32 actor,bool continuing=false) {
    const Arg& piece=requests[i];
    const auto param=parameters(&piece.item);
    if (!param) return;
    using outdoor::Family;
    const auto group=outdoor::family(param[17]);
    if (continuing && group!=Family::Stereo && group!=Family::Dresser) return;
    if (outdoor::disposal(param[17]) || outdoor::fortune(param[17]) ||
        outdoor::scripted(param[17]) || outdoor::consoleGame(param[17])) {
        startSpecial(player,i,actor,param[17]);
        return;
    }
    if (param[17]==47) {
        piggyBank(i,actor);
        return;
    }
    if (group==Family::Bed) { event=Bed; return; }
    if (group==Family::Dresser) {
        if (outdoor::drawerApproach(piece.rotation,*reinterpret_cast<const u16*>(player+0x2E)))
            openStorage(player,i,actor,continuing);
        return;
    }
    if (group==Family::Stereo) {
        stereoAction(player,i,actor,continuing);
        return;
    }
    // The instrument sounded on press. Release must not replay the note.
    if (group==Family::Instrument) return;
    // Contact owns entry, including approach direction, height and exit.
    if (group==Family::Seat || (param[17]==53 && piece.layer)) return;
    if (!usableSide(player,piece)) return;
    // The room visits actors in table order. When the old box comes
    // later it gets its first closing update during this same frame.
    const unsigned id=piece.item&0xffff;
    if (boxOwner!=~0u && boxOwner!=i && !boxPaused && param[17]==64 &&
        outdoor::musicBox(id) && *reinterpret_cast<const u8*>(actor+0x834)==1) {
        const u32 old=readyActor(boxOwner);
        const auto vt=*reinterpret_cast<const u32*>(actor);
        u32 method=0;
        if (old && actorIndex(actor)<actorIndex(old) && furnitureLinked() &&
            Process::Read32(vt+0x98,method) && boxReady(id,vt,method))
            finishMusicBox(true);
    }
    // Dispatch after the native actor update, as in the house. Starting
    // in the input hook advances the animation and loop cutoff one tick.
    shadeContact.active=false;
    if (outdoor::emitsLight(visuals[i]) && (param[27]&0x30)==0x10 &&
        *reinterpret_cast<const u8*>(actor+0x7A3)==1 &&
        *reinterpret_cast<const u8*>(actor+0x780)==1 &&
        *reinterpret_cast<const float*>(actor+0x770)<1.f) {
        shadeContact={*reinterpret_cast<const float*>(actor+0x770),
                      *reinterpret_cast<const float*>(actor+0x774),
                      *reinterpret_cast<const u32*>(actor+0x77C),true};
    }
    switchSlot=i;
    switchActor=actor;
}

// The room owns one song, even while paused. On handoff a closed
// lid stays closed and loses its resume point. An open lid winds down.
// Otherwise only the native end of the voice should close the box.
void finishMusicBox(bool handoff) {
    const u32 actor=readyActor(boxOwner);
    if (!actor) return;
    const auto phase=*reinterpret_cast<const u8*>(actor+0x834);
    if (!handoff) {
        if (phase!=3 && phase!=7) return;
        const u32 audio=*reinterpret_cast<const u32*>(actor+0x300);
        if (!audio || *reinterpret_cast<const u32*>(audio+0x98)) return;
    }
    const auto vt=*reinterpret_cast<const u32*>(actor);
    const auto method=*reinterpret_cast<const u32*>(vt+0x98);
    if (outdoor::musicBoxMethod(tvTable.load(),vt,method) &&
        reinterpret_cast<bool(*)(u32,u32,int,int)>(method)(actor,phase==5 ? 1 : 0,0,0))
        boxOwner=~0u;
}

void finishSwitch() {
    const auto actor=switchActor;
    switchActor=0;
    if (inTown() && readyActor(switchSlot)==actor)
        switchPiece(switchSlot,actor);
    shadeContact.active=false;
}

int surfaceTarget(unsigned floor);

// An accessible drawer or stereo takes A before the object on its lid.
// Y and tabletop movement still target the upper object. A missing child
// must keep the restore gate closed even if the support has a menu.
int interactionTarget(u32 player,unsigned floor,outdoor::SurfaceUse* onPress=nullptr) {
    const int top=surfaceTarget(floor);
    if (top<0 || top==int(floor)) return top;
    if (!readyActor(top)) return -1;
    const auto& piece=requests[floor];
    const auto base=parameters(&piece.item);
    const auto upper=parameters(&requests[top].item);
    if (!base || !upper) return -1;
    const auto use=outdoor::surfaceUse(base[17],usableSide(player,piece),
                                       upper[17],usableSide(player,requests[top]));
    if (onPress) *onPress=use;
    return use==outdoor::SurfaceUse::lower ? int(floor) : top;
}

// A uses the collision face even when the placement pointer aims at a
// diagonal cell. Keep pickup, Display and seat probes independent.
int reachSlot(u32 player,int original,u16& axis) {
    const auto yaw=*reinterpret_cast<const u16*>(player+46);
    axis=outdoor::reachAxis(yaw);
    const int turn=s16(yaw-axis);
    if (turn>=-4096 && turn<4096) return original;
    const u32 cell=origin.load();
    const auto pos=reinterpret_cast<const float*>(player+20);
    int winner=-1;
    u32 chosen=0;
    for (unsigned n=0;n<2;++n) {
        const auto candidate=outdoor::reachAxis(yaw,n!=0);
        if (!outdoor::reachFacing(yaw,candidate)) break;
        const auto face=outdoor::front(cell>>16,cell&65535,candidate);
        const int slot=previews.cells.slotAt(face.x,face.z);
        if (slot<0) continue;
        const auto area=previews.cells.get(slot);
        if (!area) continue;
        const auto delta=outdoor::reachDelta(*area,pos[0],pos[2],candidate);
        if (outdoor::approachAt(delta.side,delta.depth)==outdoor::Approach::outside) continue;
        const auto param=parameters(&requests[slot].item);
        if (!param || (!outdoor::floorReach(param[17],param[23]&15) && !outdoor::supportMenu(param[17]))) continue;
        if (winner>=0 && !reachOrder.newer(recordIndex[slot],recordIndex[winner])) continue;
        winner=slot;
        axis=candidate;
        chosen=(u32(face.x)<<16)|u32(face.z);
    }
    if (winner>=0) {
        destination=chosen;
        return winner;
    }
    if (original>=0) {
        const auto param=parameters(&requests[original].item);
        if (param && (outdoor::floorReach(param[17],param[23]&15) || outdoor::supportMenu(param[17]))) return -1;
    }
    return original;
}

// Local UpdateAnimation only. Turn before the skeleton is evaluated.
// All other StartAnimation users retain their supplied speed and bearing.
bool turnOnPickup(u32 player,s16 target,int speed,s16 limit,s16 minimum) {
    if (pickupTurn.player==player && player &&
        *reinterpret_cast<const u16*>(player+0x8CA)==u16(pickupTurn.clip)) {
        target=s16(pickupTurn.target);
        speed=outdoor::pickupDivisor;
        minimum=outdoor::pickupMinimum;
    }
    return reinterpret_cast<bool(*)(u32,s16,int,s16,s16)>(gameSite(0x6542F4))(
        player,target,speed,limit,minimum);
}

bool pressTarget(u32 player,u32 checkOnly,int i,u16 axis,u32 actor);

bool decorationOnly(unsigned i) {
    if (requests[i].layer) return false;
    const auto& item=requests[i].item;
    const auto param=parameters(&item);
    if (!param || param[17]!=1) return false;
    const auto indoor=reinterpret_cast<const u8*(*)(const u32*)>(0x535110)(&item);
    return indoor && outdoor::ignoresFloorPress(param[17],requests[i].layer,indoor[4]);
}

bool press(u32 player,u32 checkOnly) {
    u16 axis=0;
    const int i=facingPreview(player,&axis);
    const u32 actor=i<0 ? 0 : readyActor(i,ActorUse::Reach);
    if (!actor || decorationOnly(i)) return reinterpret_cast<bool(*)(u32,u32)>(0x68988C)(player,checkOnly);
    return pressTarget(player,checkOnly,i,axis,actor);
}

// The shovel chooses its ground tile after the initial A probe. At
// corners it can differ from both the facing cell and the reach target.
// Use the native miss action before a hole can replace occupied ground.
u32 digRequest(u32 player,u32 action,const u8* data,u32 flags) {
    if (action==74 && data && used.load() && (progress.load()&15)==15 && inTown() &&
        player==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) &&
        previews.cells.slotAt(data[14],data[15])>=0) {
        action=75;
        data=nullptr;
    }
    return reinterpret_cast<u32(*)(u32,u32,const u8*,u32)>(0x64CBC8)(player,action,data,flags);
}

// Left-arm tools bypass the usual structure probe. Let a live furniture
// target take A at the last tool-use call, after higher priority actions.
bool toolPress(u32 player,const u32* item,u32 checkOnly) {
    using Use=bool(*)(u32,const u32*,u32);
    const auto use=reinterpret_cast<Use>(0x66A1D8);
    if (!player || !item || !(*reinterpret_cast<const u8*>(player+0x370)&1) ||
        !outdoor::heavyTool(u16(*item))) return use(player,item,checkOnly);
    u16 axis=0;
    const int i=facingPreview(player,&axis);
    const auto actor=i<0 ? 0 : readyActor(i,ActorUse::Reach);
    // A shovel can dig through the actor if this falls back to tool use.
    // Reserve the target without starting a reach on a passive decoration.
    if (actor && (decorationOnly(i) || pressTarget(player,checkOnly,i,axis,actor))) return true;
    return use(player,item,checkOnly);
}

void alignWall(u32 player,unsigned tick) {
    // Action 105 centres on the player's own cell, including when
    // reaching either half of a wide item. Stay on that cell.
    const u32 cell=origin.load();
    auto pos=reinterpret_cast<float*>(player+20);
    float dx=(cell>>16)*32.f+16.f-pos[0],dz=(cell&65535)*32.f+16.f-pos[2];
    if (dx < -16 || dx > 16 || dz < -16 || dz > 16) return;
    if (tick<9) approachStep(pos,dx,dz,1.f/float(9-tick));
    else {
        pos[0]+=dx;
        pos[2]+=dz;
        pos[3]=pos[0];
        pos[5]=pos[2];
    }
}

// A rear tap on a front-only instrument may target the support.
// Test the shutdown state on press. By dispatch the motor can be idle.
void strikeSupport(unsigned slot,u32 actor) {
    if (*reinterpret_cast<const u8*>(actor+0x834)>=2) return;
    switchSlot=slot;
    switchActor=actor;
}

bool pressTarget(u32 player,u32 checkOnly,int i,u16 axis,u32 actor) {
    if (reactionEnd.busy()) return !checkOnly;
    if (checkOnly) return true;
    if (topMotion.actor || pickupCue.actor) return true;
    if (!grip.player) {
        grip.player=player;
        grip.actor=actor;
        grip.index=i;
        // Retry a refused allocation once on a fresh approach.
        requestSlideBank(u16(requests[i].item));
        grip.axis=axis;
        grip.hold=outdoor::Hold{};
        auto use=outdoor::SurfaceUse::upper;
        const int target=interactionTarget(player,i,&use);
        const auto hit=target<0 ? 0 : readyActor(target);
        // Never dispatch an interaction against a partial restore. The child
        // may still be initializing even when the table is fully interactive.
        if (!hit) {
            grip.waiting=true;
            grip.upper=upperModifier;
            if (!playMotion(player,Motion::hold,7)) grip=Grip{};
            return true;
        }
        const auto param=parameters(&requests[target].item);
        if (param && target!=i && outdoor::wallMount(param[25]>>4,param[23]&15).panel) {
            grip.wallActor=hit;
            grip.wallUse=outdoor::wallSwitch(param[17],param[27]) &&
                         usableSide(player,requests[target]);
            if (grip.wallUse) {
                if (playMotion(player,Motion::wallUse)) alignWall(player,0);
                else grip=Grip{};
            }
            return true;
        }
        if (param && outdoor::gripOnPress(param[17],requests[target].layer!=0)) {
            // Instruments start with the reach. Other switches wait for release
            // so a drag cannot also toggle the furniture.
            const bool floorSwitch=target==i && outdoor::floorReach(param[17],param[23]&15);
            const bool align=floorSwitch || target!=i || outdoor::supportMenu(param[17]);
            if (align) {
                const auto approach=approachAtPress(player);
                if (approach==outdoor::Approach::outside) {
                    grip=Grip{};
                    return false;
                }
                grip.reachOnly=approach==outdoor::Approach::reach;
            }
            grip.drawer=outdoor::chest(param[17]);
            grip.releaseMenu=outdoor::releaseMenu(param[17]);
            // Check native permission before the reach takes ownership. The
            // ordinary menu request rejects an active animation, even ours.
            grip.continueReach=(grip.drawer || outdoor::family(param[17])==outdoor::Family::Stereo) &&
                reinterpret_cast<bool(*)(u32,bool)>(0x5C4B94)(1,true);
            grip.bin=outdoor::disposal(param[17]);
            // A tabletop lamp is classified as decoration. End its reach
            // on release like a floor switch, including the two-poll minimum.
            grip.simpleSwitch=floorSwitch || (target!=i && visuals[target]==outdoor::Visual::Lamp) ||
                              outdoor::family(param[17])==outdoor::Family::Switch ||
                              outdoor::reactsToTrigger(requests[target].item&0xffff);
            if (use==outdoor::SurfaceUse::strikeLower && readyActor(i)==actor) {
                strikeSupport(i,actor);
            } else if (use==outdoor::SurfaceUse::upper && !grip.reachOnly &&
                outdoor::family(param[17])==outdoor::Family::Instrument &&
                usableSide(player,requests[target])) {
                // The house starts a note on press, after the instrument's
                // update. Starting before it advances the voice by one tick.
                switchSlot=target;
                switchActor=hit;
            }
            if (!grip.reachOnly && outdoor::family(param[17])==outdoor::Family::Instrument) {
                // The return to idle accepts notes without a second reach.
                // A silent instrument over a menu hands this tap to the support.
                if (noteTail && returningInstrument==hit) {
                    grip=Grip{};
                    if (use==outdoor::SurfaceUse::quiet && target!=i && readyActor(i)==actor && !chestPlayer) {
                        interact(player,i,actor);
                        // No preceding drawer reach. The house holds the
                        // standing pose for two updates before opening.
                        if (chestPlayer==player && chestActor==actor) drawerDelay=2;
                    }
                    return true;
                }
                grip.instrument=hit;
                grip.simpleSwitch=true;
            }
            const auto id=requests[target].item&0xffff;
            const auto frames=!grip.reachOnly && outdoor::warmsHands(id) ? 5 : outdoor::gripFrames(param[17]);
            // Start the reach at frame zero so the hands meet on update four.
            const bool note=use==outdoor::SurfaceUse::quiet &&
                            outdoor::family(param[17])==outdoor::Family::Instrument;
            // The hand reaches a tabletop piece in four updates even
            // when that item has no switch or menu.
            const unsigned blend=target!=i || note || grip.simpleSwitch || outdoor::supportMenu(param[17]) ? 4 : 0;
            if (playMotion(player,Motion::hold,frames,nullptr,blend)) {
                if (align) {
                    grip.alignReach=true;
                    alignReach(player,0);
                }
                // Only the map can leave during the reach. The game
                // must still own the pockets until a tap is confirmed.
                if (grip.bin) prepareBinMap();
            }
        }
    }
    return true;
}

bool levelFootprint(const acnl_outdoor::Placement&,float);
// The active registry cannot see stored pieces waiting for terrain clearance.
bool storedClear(const acnl_outdoor::Placement& b) {
    const auto& active=liveActors.records;
    for (unsigned n=0;n<layoutSlots;++n) {
        const auto& p=layout.pieces[n];
        if (!p.item || p.support || active.has(n) || outdoor::distance(b.x,b.y,p)>4) continue;
        const auto param=parameters(&p.item);
        acnl_outdoor::Placement other{};
        if (!param || !outdoor::footprint(p.item,param[23],p.x,p.z,p.rotation,-1,-1,other) ||
            (b.x<other.endX() && other.x<b.endX() && b.y<other.endY() && other.y<b.endY()))
            return false;
    }
    return true;
}
int liveSlot(unsigned record) {
    return liveActors.slot(record);
}

unsigned surfaceShape(const u32* item) {
    const auto param=parameters(item);
    return param ? param[23]&15 : 16;
}

void finishMenuReach(u32 player,bool continuing) {
    const unsigned i=grip.index;
    const u32 floor=grip.actor,expected=grip.pendingMenu;
    grip=Grip{};
    if (facingPreview(player)!=int(i) || readyActor(i)!=floor) return;
    const int target=interactionTarget(player,i);
    if (target<0 || readyActor(target)!=expected) return;
    interact(player,target,expected,continuing);
}

int surfaceTarget(unsigned floor) {
    const u32 cell=destination.load();
    const auto top=layout.topAt(recordIndex[floor],cell>>16,cell&65535,surfaceShape);
    return top==layoutSlots ? int(floor) : liveSlot(top);
}

bool supportsItem(unsigned i,u32 actor,const u32* item,outdoor::WallMount* attachment=nullptr) {
    if (!actor) return false;
    const auto param=parameters(item);
    if (!param) return false;
    const auto mount=outdoor::wallMount(param[25]>>4,param[23]&15);
    if (attachment) *attachment=mount;
    if (mount.panel) return mount.panel==u16(requests[i].item);
    const auto bounds=previews.cells.get(i);
    if (!bounds || (param[23]&15)>2 ||
        ((param[25]>>4)!=2 && (param[25]>>4)!=3) ||
        !reinterpret_cast<bool(*)(u32)>(gameSite(0x75123C))(actor)) return false;
    const auto indoor=reinterpret_cast<const u8*(*)(const u32*)>(0x535110)(&requests[i].item);
    return indoor && indoor[3];
}

bool canSupport(unsigned i,const u32* item) {
    return supportsItem(i,readyActor(i),item);
}

bool canCarry(unsigned i) {
    for (unsigned n=0;n<layoutSlots;++n) {
        const auto& p=layout.pieces[n];
        if (p.support!=recordIndex[i]+1) continue;
        const int child=liveSlot(n);
        if (child<0 || !readyActor(child) || pickupCue.actor ||
            !previews.cells.get(i)->covers(p.x,p.z)) return false;
    }
    return true;
}

void commitMove(unsigned i,const acnl_outdoor::Registry<previewSlots>& pending,bool turning=false) {
    stream.invalidate();
    u32 compasses=0;
    layout.carry(recordIndex[i],*previews.cells.get(i),*pending.get(i),surfaceShape);
    for (unsigned j=0;j<previewSlots;++j) {
        if (!traces[j].actor.load()) continue;
        const auto& p=layout.pieces[recordIndex[j]];
        if (p.support!=recordIndex[i]+1) continue;
        requests[j].x=p.x;
        requests[j].z=p.z;
        requests[j].rotation=p.rotation;
        if (turning) {
            const auto param=parameters(&p.item);
            if (param && outdoor::family(param[17])==outdoor::Family::Compass) compasses|=1u<<j;
        }
    }
    const auto& from=*previews.cells.get(i);
    const auto& to=*pending.get(i);
    walkMotion={traces[i].actor.load(),i,outdoor::nav::sweep(from,to),compasses};
    ++walkRevision;
    previews.cells=pending;
}

bool validPivot(unsigned i,const acnl_outdoor::Placement& bounds,const float* pos) {
    const auto& p=requests[i];
    return outdoor::slideOrigin(bounds,p.x,p.z,pos[0],pos[2]) ||
        outdoor::farEnd(bounds,pos[0],pos[2],traces[i].x.load(),traces[i].z.load());
}

// The attachment matrix moves the model independently of the actor.
// Sync both position samples at rest without changing the surface height.
void commitTopPose(unsigned i,u32 child) {
    acnl_outdoor::Placement area{};
    if (!layout.upperBounds(recordIndex[i],surfaceShape,area)) return;
    auto pos=reinterpret_cast<float*>(child+0x14);
    pos[0]=pos[3]=area.centerX();
    pos[2]=pos[5]=area.centerZ();
    *reinterpret_cast<u16*>(child+0x2E)=requests[i].rotation<<14;
}

void updateTopMotion() {
    auto& t=topMotion;
    const auto actor=t.actor;
    if (!actor) return;
    if (traces[t.index].actor.load()!=actor || !registered(actor) || !findPreview(actor)) {
        t={};
        return;
    }
    if (!t.delta) {
        // A surface slide changes the local offsets only. The parent
        // continues to own collision and the child keeps its live state.
        const float blend=outdoor::surfaceProgress(++t.frames,t.pull);
        *reinterpret_cast<float*>(actor+0x610)=t.x+t.dx*blend;
        *reinterpret_cast<float*>(actor+0x618)=t.z+t.dz*blend;
        if (t.frames==outdoor::surfaceArrival) {
            commitTopPose(t.index,actor);
            t={};
        }
        return;
    }
    const auto yaw=*reinterpret_cast<const u16*>(actor+0x2E);
    const bool done=*reinterpret_cast<const u8*>(actor+0x5F8)==2;
    const unsigned arc=done ? 0x4000 : u16((int(yaw)-t.yaw)*t.delta);
    if (arc>0x4000) return;
    float x=t.x,z=t.z;
    outdoor::topTurnOffset(t.dx,t.dz,t.delta,arc,x,z);
    *reinterpret_cast<u16*>(actor+0x60E)=u16(t.relative+int(arc)*t.delta);
    *reinterpret_cast<float*>(actor+0x610)=x;
    *reinterpret_cast<float*>(actor+0x618)=z;
    if (done) {
        commitTopPose(t.index,actor);
        t={};
    }
}

// Synchronize the relative transform after the actor advances yaw and
// before either model matrix is built. Input polling is one update early.
void attachmentMatrix(u32 actor,Transform* matrix,u32 mode,u32 angle) {
    if (topMotion.actor==actor && topMotion.delta) updateTopMotion();
    reinterpret_cast<void(*)(u32,Transform*,u32,u32)>(gameSite(0x750A44))(actor,matrix,mode,angle);
}

// Match the ordinary indoor floor. State 4/5 already plays this cue
// on the furniture. Replace its material lookup only for our actors.
constexpr u32 floorSlide=0x010007D8, quarterTurn=0x010007DA;
u32 slideSound(u32 ground) {
    const u32 actor=ground-0x2E0;
    if (!findPreview(actor) || !inTown())
        return reinterpret_cast<u32(*)(u32)>(gameSite(0x6C6274))(ground);
    // The native wheel callback falls through here when it cannot find
    // the indoor grab record. Only a successful floor move reaches it.
    if (grip.actor!=actor || grip.upper || !grip.drag.active()) return floorSlide;
    const auto tv=tvTable.load();
    if (!outdoor::linkedTable(tv) || *reinterpret_cast<const u32*>(actor)!=tv-0x3948)
        return floorSlide;
    const auto param=parameters(&requests[grip.index].item);
    if (!param) return floorSlide;
    const int rate=outdoor::wheelRate(param[17],*reinterpret_cast<const u16*>(actor+0x2E),
        *reinterpret_cast<const u16*>(actor+0x608),grip.drag.pull);
    if (!rate) return floorSlide;
    const bool sounded=outdoor::wheelSound(param[17],rate) &&
        reinterpret_cast<bool(*)(u32)>(0x5719D4)(actor);
    if (rate>0) {
        using Forward=void (__attribute__((pcs("aapcs-vfp"))) *)(u32,u32,u32,u32,u32,float);
        reinterpret_cast<Forward>(0x572550)(actor,0,0,0,31,1.f);
    } else {
        using Reverse=void (__attribute__((pcs("aapcs-vfp"))) *)(u32,u32,u32,u32,float);
        reinterpret_cast<Reverse>(0x5740B8)(actor,0,0,31,-1.f);
    }
    return sounded ? ~0u : floorSlide;
}

// The indoor turn wrapper dispatches to AudioObjFurniture::StartSound
// after entering state 3. Independent tabletop slides bypass state 4/5.
void movementSound(u32 actor,u32 cue) {
    const u32 audio=*reinterpret_cast<const u32*>(actor+0x300);
    if (!audio) return;
    const u32 method=(*reinterpret_cast<const u32* const*>(audio))[0x30/4];
    if (method>=0x100000 && method<0x83A000)
        reinterpret_cast<void(*)(u32,u32)>(method)(audio,cue);
}

Event slideTop(unsigned base,int dx,int dz,bool pull) {
    const auto bounds=previews.cells.get(base);
    if (!bounds || topMotion.actor || !canCarry(base)) return MoveBlocked;
    const u32 cell=destination.load();
    const auto n=layout.slideTarget(recordIndex[base],*bounds,cell>>16,cell&65535,
                                    dx,dz,pull,surfaceShape);
    if (n==layoutSlots) return MoveBlocked;
    const int index=liveSlot(n);
    if (index<0) return MoveBlocked;
    const auto actor=readyActor(index);
    auto& piece=requests[index];
    if (mountFor(&piece.item).panel) return MoveBlocked;
    if (!actor || !piece.layer || !canSupport(base,&piece.item) ||
        *reinterpret_cast<const u16*>(actor+0x60C)!=actorIndex(readyActor(base))) return MoveBlocked;
    int lx=dx*32,lz=dz*32;
    outdoor::localShift(requests[base].rotation,lx,lz);
    movementSound(actor,floorSlide);
    topMotion={actor,unsigned(index),0,0,0,lx,lz,*reinterpret_cast<const float*>(actor+0x610),
               *reinterpret_cast<const float*>(actor+0x618),0,pull};
    auto& saved=layout.pieces[n];
    saved.x=piece.x=piece.x+dx;
    saved.z=piece.z=piece.z+dz;
    itemId=piece.item&0xffff;
    dirty=true;
    return pull ? Pull : Push;
}

Event turnTop(unsigned base,int delta) {
    const int index=surfaceTarget(base);
    if (index<0 || index==int(base) || !canCarry(base)) return MoveBlocked;
    auto& piece=requests[index];
    if (mountFor(&piece.item).panel) return MoveBlocked;
    const auto actor=readyActor(index);
    if (!actor || !piece.layer || !canSupport(base,&piece.item)) return MoveBlocked;
    const u8 next=(piece.rotation+delta+4)&3;
    acnl_outdoor::Placement area{};
    const u32 contact=destination.load();
    int x,z;
    if (!layout.turnArea(recordIndex[index],*previews.cells.get(base),contact>>16,contact&65535,
                         next,surfaceShape,x,z,area)) return MoveBlocked;
    acnl_outdoor::Placement prior{};
    if (topMotion.actor || !layout.upperBounds(recordIndex[index],surfaceShape,prior) ||
        *reinterpret_cast<const u16*>(actor+0x60C)!=actorIndex(readyActor(base))) return MoveBlocked;
    int dx=area.centerX()-prior.centerX(),dz=area.centerZ()-prior.centerZ();
    outdoor::localShift(requests[base].rotation,dx,dz);
    const TopMotion motion{actor,unsigned(index),*reinterpret_cast<const u16*>(actor+0x2E),
        *reinterpret_cast<const u16*>(actor+0x60E),delta,dx,dz,
        *reinterpret_cast<const float*>(actor+0x610),*reinterpret_cast<const float*>(actor+0x618),0,false};
    auto target=reinterpret_cast<u16*>(actor+0x608);
    const u16 old=*target;
    *target=u16(motion.yaw+delta*0x4000);
    if (!reinterpret_cast<bool(*)(u32,u32)>(0x570420)(actor,3)) {
        *target=old;
        return MoveBlocked;
    }
    movementSound(actor,quarterTurn);
    topMotion=motion;
    itemId=piece.item&0xffff;
    auto& saved=layout.pieces[recordIndex[index]];
    saved.x=piece.x=x;
    saved.z=piece.z=z;
    saved.rotation=piece.rotation=next;
    dirty=true;
    return Turn;
}

Event turnPiece(unsigned i,u32 actor,int delta) {
    auto bounds=previews.cells.get(i);
    if (!bounds) return MoveBlocked;
    auto& piece=requests[i];
    auto yaw=reinterpret_cast<const u16*>(actor+0x2E);
    auto target=reinterpret_cast<u16*>(actor+0x608);
    if (*reinterpret_cast<const u8*>(actor+0x5F8)!=2 ||
        *yaw!=(piece.rotation<<14) || *reinterpret_cast<const u32*>(actor+0x684)!=u32(bounds->width)*bounds->height)
        return MoveBlocked;
    const u8 next=(piece.rotation+delta+4)&3;
    const auto map=Game::GetCurrentMap();
    if (!map) return Blocked;
    if (!canCarry(i)) return MoveBlocked;
    auto pending=previews.cells;
    const acnl_outdoor::Map field{96,80,clearCell,reinterpret_cast<void*>(map)};
    const auto param=parameters(&piece.item);
    const auto pos=reinterpret_cast<const float*>(actor+0x14);
    const u32 playerCell=origin.load();
    const int px=playerCell>>16,pz=playerCell&65535;
    acnl_outdoor::Placement rotated{};
    int x=piece.x,z=piece.z;
    if (!outdoor::turnAnchor(*bounds,next,pos[0],pos[2],x,z)) return MoveBlocked;
    if (!param || !validPivot(i,*bounds,pos) ||
        !outdoor::footprint(piece.item,param[23],x,z,next,px,pz,rotated) ||
        !outdoor::reserveTurn(pending,i,rotated,px,pz,field,
            [&](const acnl_outdoor::Placement& swept) { return storedClear(swept) && actorsClear(swept) && levelFootprint(swept,pos[1]); }))
        return MoveBlocked;
    u16 old=*target;
    *target=next<<14;
    if (!reinterpret_cast<bool(*)(u32,u32)>(0x570420)(actor,3)) {
        *target=old;
        return MoveBlocked;
    }
    movementSound(actor,quarterTurn);
    piece.rotation=next;
    auto& saved=layout.pieces[recordIndex[i]];
    saved.x=piece.x=x;
    saved.z=piece.z=z;
    saved.rotation=next;
    dirty=true;
    commitMove(i,pending,true);
    return Turn;
}

bool levelTile(int x,int z,float height) {
    using RaisedOrWater=bool(*)(const float*,u32);
    typedef float (__attribute__((pcs("aapcs-vfp"))) *Height)(const float*,u32);
    const int offsets[][2]={{0,0},{-14,-14},{-14,14},{14,-14},{14,14}};
    for (auto& offset:offsets) {
        const float point[]={float(32*x+16+offset[0]),height,float(32*z+16+offset[1])};
        if (reinterpret_cast<RaisedOrWater>(gameSite(0x6C82C0))(point,0) ||
            reinterpret_cast<Height>(gameSite(0x6C57C0))(point,0)!=height) return false;
    }
    return true;
}

// UpdateWalk rebuilds this transient target from the action request on
// every tick. Keep arrival tied to the real goal until a route ends.
bool walkArrival(u32 action,u32 npc) {
    const bool arrived=reinterpret_cast<bool(*)(u32,u32)>(gameSite(0x75D8C4))(action,npc);
    if (arrived || (!liveActors.occupied && !shrinking.area.width) || action!=npc+0x78 || !inTown()) return arrived;
    using namespace outdoor::nav;
    const auto pos=reinterpret_cast<const float*>(npc+0x14);
    auto target=reinterpret_cast<float*>(action+4);
    const Point start{pos[0],pos[2]},goal{target[0],target[2]};
    static Search scratch{};
    static Route routes[16]{};
    static FloorIndex floorIndex{};
    floorIndex.refresh(walkRevision,previews.cells,liveActors.occupied & ~previews.upper);
    Route* route=nullptr;
    for (auto& entry:routes) {
        if (entry.owner==npc) { route=&entry; break; }
        if (!route && (!entry.owner || entry.revision!=walkRevision)) route=&entry;
    }
    if (!route) route=&routes[(npc>>4)&15];
    auto blocked=[](Point from,Point to) {
        if ((landing.width && crosses(from,to,landing)) ||
            (walkMotion.actor && crosses(from,to,walkMotion.area)) ||
            (shrinking.area.width && crosses(from,to,shrinking.area))) return true;
        for (auto bits=floorIndex.segment(from,to);bits;) {
            const auto p=previews.cells.get(outdoor::ActiveSet::take(bits));
            if (p && crosses(from,to,*p)) return true;
        }
        return false;
    };
    auto occupied=[](int x,int z) {
        if ((landing.width && landing.covers(x,z)) ||
            (walkMotion.actor && walkMotion.area.covers(x,z)) ||
            (shrinking.area.width && shrinking.area.covers(x,z))) return true;
        for (auto bits=floorIndex.cell(x,z);bits;) {
            const auto p=previews.cells.get(outdoor::ActiveSet::take(bits));
            if (p && p->covers(x,z)) return true;
        }
        return false;
    };
    void* map=nullptr;
    auto open=[&](int x,int z) {
        if (!map) map=reinterpret_cast<void*>(Game::GetCurrentMap());
        return clearGround(map,x,z) && levelTile(x,z,pos[1]);
    };
    Point next{};
    if (!route->steer(scratch,npc,walkRevision,start,goal,blocked,occupied,open,next)) return arrived;
    target[0]=next.x;
    target[2]=next.z;
    reinterpret_cast<void(*)(u32,u32)>(0x60E50C)(action,npc);
    return route->stop;
}

bool levelFootprint(const acnl_outdoor::Placement& p,float ground) {
    if (p.x<16 || p.y<16 || p.endX()>96 || p.endY()>80) return false;
    for (unsigned z=p.y;z<p.endY();++z)
        for (unsigned x=p.x;x<p.endX();++x)
            if (!levelTile(x,z,ground)) return false;
    return true;
}

Event slide(unsigned i,u32 actor,int dx,int dz,bool pull) {
    auto& piece=requests[i];
    auto bounds=previews.cells.get(i);
    if (!bounds) return MoveBlocked;
    const int x=piece.x+dx,z=piece.z+dz;
    const u32 map=Game::GetCurrentMap();
    if (!map || dx*dx+dz*dz!=1 || x<16 || z<16 ||
        *reinterpret_cast<const u8*>(actor+0x5F8)!=2 ||
        *reinterpret_cast<const u8*>(actor+0x7A4) ||
        *reinterpret_cast<const u32*>(actor+0x684)!=u32(bounds->width)*bounds->height) return MoveBlocked;
    if (!canCarry(i)) return MoveBlocked;
    auto pending=previews.cells;
    const acnl_outdoor::Map field{96,80,clearCell,reinterpret_cast<void*>(map)};
    if (bounds->x+dx<16 || bounds->y+dz<16 ||
        pending.move(i,bounds->x+dx,bounds->y+dz,piece.rotation,field)!=acnl_outdoor::Result::ok) return Blocked;
    const auto pos=reinterpret_cast<const float*>(actor+0x14);
    // Native actors can report the anchor tile while the model uses
    // the center of the occupied cells. Translate only verified pivots.
    if (!validPivot(i,*bounds,pos) ||
        !storedClear(*pending.get(i)) ||
        !actorsClear(*pending.get(i)) || !levelFootprint(*pending.get(i),pos[1])) return MoveBlocked;
    if (pull) {
        // Recheck the retreat after the wind-up. The translated furniture
        // footprint alone says nothing about the space behind the player.
        const int rx=grip.retreat.x+dx, rz=grip.retreat.z+dz;
        const acnl_outdoor::Placement retreat{1,u16(rx),u16(rz),1,1,0};
        if (rx<16 || rz<16 || rx>=96 || rz>=80 || !storedClear(retreat) ||
            !actorsClear(retreat) || !levelTile(rx,rz,pos[1]) ||
            pending.slotAt(rx,rz)>=0 || !clearGround(field.context,rx,rz))
            return MoveBlocked;
    }
    // Match the native slide target. The actor owns interpolation,
    // its registration and the final collision transform.
    struct Slide { float x,y,z; u16 yaw; };
    auto target=reinterpret_cast<Slide*>(actor+0x5FC);
    const Slide old=*target;
    target->x=pos[0]+dx*32;
    target->y=pos[1];
    target->z=pos[2]+dz*32;
    // Both native paths take the player's facing. State 5 applies
    // negative travel along that axis while state 4 moves forward.
    target->yaw=outdoor::slideYaw(dx,dz,pull);
    if (!reinterpret_cast<bool(*)(u32,u32)>(0x570420)(actor,pull ? 5 : 4)) {
        *target=old;
        return MoveBlocked;
    }
    commitMove(i,pending);
    piece.x=x;
    piece.z=z;
    auto& saved=layout.pieces[recordIndex[i]];
    saved.x=x;
    saved.z=z;
    dirty=true;
    destination=(u32(x)<<16)|u32(z);
    return pull ? Pull : Push;
}

// Only wardrobe withdrawal can transfer ownership. Streaming retains
// the original selection. Picking up the source stops it after shrink.
bool transferStereo(unsigned from) {
    const auto inv=storage();
    const u32 mgr=*reinterpret_cast<const u32*>(manager);
    if (!mgr || !musicActive() || !layout.key || resident(inv)!=layout.key ||
        !outdoor::registeredSong(songLibrary(inv),currentSong)) return false;
    for (unsigned i=0;i<previewSlots;++i) {
        if (i==from || !loans[i].intact(inv) ||
            !outdoor::supportBacked(layout,recordIndex[i],inv)) continue;
        const u32 actor=readyActor(i);
        if (!actor) continue;
        const auto param=parameters(&requests[i].item);
        if (!param || !outdoor::stereo(param[17])) continue;
        const unsigned index=actorIndex(actor);
        if (index==38 || !layout.moveSong(recordIndex[from],recordIndex[i],currentSong)) continue;
        setStereoKind(mgr,param);
        *reinterpret_cast<u32*>(mgr+0x850)=index;
        musicSource=actor;
        stereoPose(actor,StereoPhase::wait);
        if (shuffling()) shuffleRecord=recordIndex[i];
        dirty=true;
        return true;
    }
    return false;
}

void unlinkChild(u32 parent,unsigned child) {
    if (!parent || child>=38 || !findPreview(parent) || !registered(parent)) return;
    auto links=reinterpret_cast<u32*>(parent+0x61C);
    outdoor::removeChild(links,links[4],child);
}

void finishWalkMotion() {
    if (!walkMotion.actor) return;
    const auto actor=walkMotion.actor;
    if (traces[walkMotion.index].actor.load()==actor && registered(actor)) {
        const auto state=*reinterpret_cast<const u8*>(actor+0x5F8);
        if (state>=3 && state<=5) return;
        // While the parent moves, its matrix carries the model. Commit
        // the child's own pose only when the parent reaches idle.
        if (state==2 && *reinterpret_cast<const u32*>(actor+0x62C)) {
            const auto parent=actorIndex(actor);
            for (auto bits=liveActors.occupied;bits;) {
                const unsigned i=outdoor::ActiveSet::take(bits);
                if (!requests[i].layer ||
                    layout.pieces[recordIndex[i]].support!=recordIndex[walkMotion.index]+1) continue;
                const auto child=readyActor(i);
                if (child && *reinterpret_cast<const u16*>(child+0x60C)==parent)
                    commitTopPose(i,child);
            }
        }
    }
    walkMotion={};
    ++walkRevision;
}

void finishShrink() {
    const u32 actor=shrinking.actor;
    if (!actor) return;
    if (inTown() && shrinking.slot<38) {
        const u32 current=reinterpret_cast<const u32*>(table)[shrinking.slot];
        if (current==actor && *reinterpret_cast<const u8*>(actor+0x5F8)==6) {
            if (++shrinking.age<=12) return;
            // A missing support can stop a child's native updates.
            reinterpret_cast<void(*)(u32)>(0x51FBA4)(actor);
        } else if (current) {
            if (shrinking.area.width) ++walkRevision;
            shrinking={};
            return;
        }
        unlinkChild(shrinking.parent,shrinking.slot);
    }
    if (shrinking.area.width) ++walkRevision;
    shrinking={};
}

// Only inspect loans during normal local play. A menu can temporarily
// remove an item during drag and drop, so wait until the menu closes.
// Retirement frees only the live actor. Its dresser slot and placement
// remain owned until an explicit pickup or withdrawal.
void retire(unsigned i,u32 actor,bool pickup=false) {
    if (topMotion.actor==actor) topMotion={};
    if (grip.actor==actor) grip=Grip{};
    if (musicSource==actor) {
        if (pickup) shuffleResident=0;
        else {
            const auto inv=storage();
            if ((!loans[i].intact(inv) || !outdoor::supportBacked(layout,recordIndex[i],inv)) &&
                !transferStereo(i)) shuffleResident=0;
        }
    }
    if (!pickup) stopStereo(actor);
    // The generic actor destructor leaves the old slot in the table.
    // Clear only a reciprocal link before the game can reuse that slot.
    const auto support=layout.pieces[recordIndex[i]].support;
    const int base=support ? liveSlot(support-1) : -1;
    const u32 parent=base<0 ? 0 : traces[base].actor.load();
    const unsigned child=actorIndex(actor);
    const bool linked=parent && registered(parent) && child<38 &&
        *reinterpret_cast<const u16*>(actor+0x60C)==actorIndex(parent);
    // State 6 owns the shrink, particle, cue and final destruction.
    if (pickup && reinterpret_cast<bool(*)(u32,u32)>(0x570420)(actor,6)) {
        if (const auto bounds=previews.cells.get(i)) shrinking.area=*bounds;
        if (actor==musicSource) pickupFade=8;
        shrinking.actor=actor;
        shrinking.slot=child;
        shrinking.parent=linked ? parent : 0;
        // The tabletop cue arrives after the support has updated its
        // children. Run the first shrink step on the transfer tick.
        // Low mounts transfer before this update, like floor pickups.
        if (linked && !outdoor::lowMount(pocketSound.expected) &&
            *reinterpret_cast<const u8*>(actor+0x5F8)==6 &&
            *reinterpret_cast<const float*>(actor+0x2EC)==1.f)
            reinterpret_cast<void(*)(u32)>(0x571A18)(actor);
    } else {
        if (pickup) stopStereo(actor);
        if (linked) unlinkChild(parent,child);
        reinterpret_cast<void(*)(u32)>(0x51FBA4)(actor);
    }
    traces[i].actor.store(0);
    if (walkMotion.actor==actor) walkMotion={};
    if (switchActor==actor) { switchActor=0; shadeContact.active=false; }
#ifndef OUTDOOR_LIGHT_TRIAL
    lampSamples.retire(i);
#else
    lampFade.pending.retire(i);
#endif
    ++walkRevision;
    if (boxOwner==i) boxOwner=~0u;
    if (stream.groundScan.slot==i) stream.groundScan.hits=0;
    liveActors.remove(i,recordIndex[i]);
    visuals[i]=outdoor::Visual::None;
    pendingPower[i]=0;
    previews.release(i);
    loans[i]={};
    if (used.load()) --used;
}
// Stationary actors restored after the table finished initializing can
// receive a parent and one matrix but never join its update list.
void checkAttachment(unsigned i) {
    const auto actor=traces[i].actor.load();
    if (!actor || !requests[i].layer || requests[i].type ||
        !traces[i].matrices.load() || traces[i].matrices.load()>=30 ||
        !registered(actor) || !findPreview(actor) ||
        *reinterpret_cast<const u8*>(actor+0xE)!=1 ||
        *reinterpret_cast<const u8*>(actor+0xF) ||
        *reinterpret_cast<const u8*>(actor+0x5F8)!=2) return;
    const auto support=layout.pieces[recordIndex[i]].support;
    if (!support) return;
    const int base=liveSlot(support-1);
    if (base<0) return;
    const u32 parent=readyActor(base,ActorUse::Restore);
    outdoor::WallMount mount{};
    if (!supportsItem(base,parent,&requests[i].item,&mount)) return;
    auto links=reinterpret_cast<u32*>(parent+0x61C);
    if (!outdoor::linkChild(links,links[4],actorIndex(parent),actorIndex(actor),
        *reinterpret_cast<const u16*>(actor+0x60C))) return;
    // The stationary actor rebuilds its local transform after the factory.
    // Reconciliation may repeat, so assign panel offsets, never accumulate.
    if (mount.panel) {
        *reinterpret_cast<float*>(actor+0x614)=mount.vertical;
        *reinterpret_cast<float*>(actor+0x618)=mount.forward;
    }
}

// An edit by another system can put a ground item beneath a live group.
// Retire the whole group only after every actor can be released safely.
void checkLiveGround(u32 player,const outdoor::Storage& inventory) {
    const u8 action=*reinterpret_cast<const u8*>(player+0x1A9);
    if ((action!=6 && action!=13) || grip.actor || topMotion.actor ||
        walkMotion.actor || pickupCue.actor || shrinking.actor) {
        stream.groundScan.hits=0;
        return;
    }
    const int i=stream.groundScan.check(previews.cells,liveActors.occupied & ~previews.upper,
        [](unsigned x,unsigned z) {
            auto item=Game::GetItemAtWorldCoords(x,z,Game::GetCurrentMap());
            if ((item && item->ID!=0x7FFE) || fieldRestricted(x,z)) return true;
            const auto garden=townSave();
            return garden && reservedByTown(garden,x,z);
        });
    if (i<0) return;
    const auto actor=readyActor(i);
    if (!actor || actor==sittingActor || resident(inventory)!=layout.key ||
        !loans[i].intact(inventory)) return;
    const unsigned n=recordIndex[i];
    u32 children=0;
    for (auto bits=liveActors.occupied & previews.upper;bits;) {
        const unsigned j=outdoor::ActiveSet::take(bits);
        if (layout.pieces[recordIndex[j]].support!=n+1) continue;
        if (!readyActor(j) || !loans[j].intact(inventory)) return;
        children|=1u<<j;
    }
    while (children) {
        const unsigned j=outdoor::ActiveSet::take(children);
        retire(j,traces[j].actor.load());
    }
    retire(i,actor);
    stream.dormant.set(n);
    stream.watchGround(n);
}

void reconcile(u32 player,bool entering=false) {
    if (!used.load() || player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
        !(entering ? offlineTown() : inTown()) || Game::BaseInvPointer()) return;
    const auto inventory=storage();
    if (!inventory.dresser || !layout.key) return;
    if (!entering) checkLiveGround(player,inventory);
    // Most updates only compare owned dresser slots. Recompute the 44-byte
    // resident key before the first action that can change state this tick.
    bool verified=false;
    for (auto bits=liveActors.occupied;bits;) {
        const unsigned i=outdoor::ActiveSet::take(bits);
        const bool attach=requests[i].layer && !requests[i].type &&
                          traces[i].matrices.load(std::memory_order_relaxed)<30;
        // During the fade only restore effects and parent links. Keep
        // inventory changes and retirements on the normal input path.
        if (entering && (requests[i].type || (!attach && !pendingPower[i]))) continue;
        auto& loan=loans[i];
        if (!loan.owner || loan.owner!=inventory.bag) continue;
        const bool intact=loan.intact(inventory);
        if (entering && !intact) continue;
        if (intact && !attach && !pendingPower[i]) continue;
        if (!verified) {
            if (resident(inventory)!=layout.key) return;
            verified=true;
        }
        if (intact && attach) checkAttachment(i);
        if (intact && !pendingPower[i]) continue;
        // A restored model can apply its saved state once initialized.
        // Keep the original wait for pocket throws and interactive actions.
        const u32 actor=readyActor(i,intact ? ActorUse::Restore : ActorUse::Interaction);
        if (!actor) continue;
        if (intact) {
            if (entering && layout.pieces[recordIndex[i]].song && Game::IsRoomLoading()) continue;
            const auto remaining=pendingPower[i];
            pendingPower[i]=0;
            auto& saved=layout.pieces[recordIndex[i]];
            const auto param=parameters(&saved.item);
            // Display and stationary creation can choose different poses.
            // Sample the first resting pose without triggering a transition.
            if (!saved.power && !saved.song && param && furnitureLinked()) {
                const auto vt=*reinterpret_cast<const u32*>(actor);
                u32 method=0;
                if (Process::Read32(vt+0x98,method)) {
                    const auto offset=outdoor::poseOffset(tvTable.load(),vt,method,param[17]);
                    if (offset && matches(method+0x50,0x15C54000|offset)) {
                        const u8 state=*reinterpret_cast<const u8*>(actor+offset);
                        const unsigned count=outdoor::poseStates(param[17]);
                        saved.power=outdoor::savedPose(state,count);
                        if (!saved.power && state<count) pendingPower[i]=remaining-1;
                        if (saved.power) dirty=true;
                    }
                }
                continue;
            }
            if (saved.song && param && outdoor::stereo(param[17]))
                playStereo(i,actor,saved.song);
            else if (saved.power) switchPiece(i,actor,saved.power,remaining);
            continue;
        }
        // Never mint a replacement when the player withdraws a reserved item.
        bool waiting=false;
        for (unsigned j=0;j<previewSlots;++j) {
            if (!traces[j].actor.load() || layout.pieces[recordIndex[j]].support!=recordIndex[i]+1) continue;
            if (const auto child=readyActor(j)) retire(j,child);
            else waiting=true;
        }
        if (waiting) continue;
        retire(i,actor);
        layout.detach(recordIndex[i]);
        stream.invalidate();
        dirty=true;
        event=Detached;
    }
}

// Some chairs stop the walking action at the collision face without
// ever requesting action 121. Reuse the native sit request on contact.
void walkToSeat(u32 player) {
    const auto stamp=reinterpret_cast<const u8*>(player+0x90C);
    const auto pos=reinterpret_cast<const float*>(player+0x14);
    if (!stamp[19] || stamp[16]!=1 || stamp[14] || stamp[15] ||
        pos[0]!=pos[3] || pos[2]!=pos[5]) { contactSeat={}; return; }
    // The engine can refresh previous XZ before this hook. Count actual
    // stationary input samples before doing a furniture lookup.
    if (!contactSeat.update(pos[0],pos[2],*reinterpret_cast<const u16*>(player+0x2E))) return;
    const int i=facingPreview(player);
    if (i<0 || !readyActor(i)) return;
    const auto& piece=requests[i];
    const auto param=parameters(&piece.item);
    if (!param || !outdoor::frontChair(param[17],param[23]&15)) return;
    const u32 cell=origin.load(), contact=destination.load();
    outdoor::Target target{int(contact>>16),int(contact&65535),piece.rotation};
    const float x=target.x*32+16, z=target.z*32+16;
    if (!outdoor::seatContact(pos[0]-x,pos[2]-z,pos[3]-x,pos[5]-z,facing.load())) return;
    const int height=reinterpret_cast<int(*)(const u32*)>(gameSite(0x768CE4))(&piece.item);
    outdoor::SeatEntry entry;
    if (!outdoor::seatHeightAllowed(param[17],param[23]&15,height) ||
        !entry.resolve(param[17],param[23]&15,target,cell>>16,cell&65535) ||
        !actorsClear({piece.item,u16(target.x),u16(target.z),1,1,0})) return;
    using Sit=bool(*)(const float*,u32,u32,u32);
    itemId=piece.item&0xffff;
    event=reinterpret_cast<Sit>(0x5C4E40)(pos,entry.angle,entry.side,0) ? Seat : SeatBusy;
}

// The house forwards each turn to the child actors in its room list.
// Village tables have native attachment links but no indoor child list.
// Mirror the reset on the last windup update and the direction on each
// rotation update. The compass itself owns the impulse and settling.
void turnCompasses() {
    const auto parent=walkMotion.actor;
    if (!parent || traces[walkMotion.index].actor.load()!=parent || !inTown() ||
        !registered(parent) || *reinterpret_cast<const u8*>(parent+0x5F8)!=3 ||
        !furnitureLinked()) return;
    const auto delay=*reinterpret_cast<const u16*>(parent+0x5C8);
    if (delay>1) return;
    const auto yaw=*reinterpret_cast<const u16*>(parent+0x2E);
    const auto target=*reinterpret_cast<const u16*>(parent+0x608);
    const auto slot=actorIndex(parent);
    for (auto mask=walkMotion.compasses;mask;) {
        const unsigned i=outdoor::ActiveSet::take(mask);
        const auto child=readyActor(i);
        if (!child || *reinterpret_cast<const u16*>(child+0x60C)!=slot) continue;
        const auto vt=*reinterpret_cast<const u32*>(child);
        const auto tv=tvTable.load();
        if (!outdoor::linkedTable(tv) || vt!=tv-0x2ACD4+0x2663C) continue;
        const u32 reset=*reinterpret_cast<const u32*>(vt+0xFC);
        const u32 advance=*reinterpret_cast<const u32*>(vt+0x100);
        if (!outdoor::compassTurn(tv,vt,reset,advance)) continue;
        if (delay) reinterpret_cast<void(*)(u32)>(reset)(child);
        else reinterpret_cast<void(*)(u32,bool)>(advance)(child,s16(target-yaw)<0);
    }
}

// Follow the same root transform cleared by 0x1AC034 on arrival. The
// collision origin stays at the start of the step until that handoff.
void followDragAudio(u32 player) {
    const u32 model=reinterpret_cast<u32(*)(u32)>(0x4ECC40)(player+0x22C);
    if (!model) return;
    const u32 skeleton=*reinterpret_cast<const u32*>(model+0x220);
    if (!skeleton) return;
    const auto getTransforms=reinterpret_cast<u32(*)(u32)>((*reinterpret_cast<u32**>(skeleton))[3]);
    const u32 transforms=getTransforms(skeleton);
    if (!transforms) return;
    const u32 root=*reinterpret_cast<const u32*>(transforms+4);
    if (root) grip.drag.followStep(listener,grip.retreat,*reinterpret_cast<const float*>(root+0x2C));
}

void restoreVillage(u32 player,bool entering=false);
bool input(u32 player) {
    if (noteTail) --noteTail;
    const bool ok=HookContext::GetCurrent().OriginalFunction<bool,u32>(player);
#ifdef OUTDOOR_BENCHMARK
    benchmark::sample(player);
#endif
    if (walkMotion.compasses && player &&
        player==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0)) turnCompasses();
    if (topMotion.actor && !topMotion.delta && (progress.load()&15)==15 &&
        player && player==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0)) updateTopMotion();
    // The village manager and map are available during the door fade,
    // before the general room-loading flag clears. The last spawn can
    // end loading before its first matrix, so keep settling saved states
    // for the rest of the door action.
    if (!ok && player && (loading || entryFade) && (progress.load()&15)==15 &&
        *reinterpret_cast<const u8*>(player+0x1A9)==72 && arena.ready(*reinterpret_cast<const u32*>(manager))) {
        entryFade=true;
        reconcile(player,true);
        // Each request still checks the live heaps and accounts for
        // every pending model. Never spin on a blocked or retiring actor.
        if (untilPoll>1) --untilPoll;
        else for (unsigned n=0;n<4 && loading;++n) {
            const auto before=liveActors.occupied;
            restoreVillage(player,true);
            if (!(liveActors.occupied&~before)) break;
        }
    }
    // Storage and the playlist can suppress input without moving the
    // listener. Keep furniture spatialized throughout the native menu.
    // The last record player can still be audible during pickup.
    listenerReady=player && (liveActors.occupied || pickupFade || recordTail) && (progress.load()&15)==15 && !loading &&
        player==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
    if (listenerReady) __builtin_memcpy(listener,reinterpret_cast<const void*>(player+0x14),sizeof(listener));
    // Picking up the last piece can stop listener updates on the same tick.
    if (landing.width && (!liveActors.occupied || (listenerReady &&
        !outdoor::nav::keepLanding(landing,*reinterpret_cast<const u8*>(player+0x1A9),{listener[0],listener[2]})))) {
        landing={};
        ++walkRevision;
    }
    if (listenerReady && grip.player==player && !grip.upper && grip.drag.moving())
        followDragAudio(player);
    if (ok && player && (progress.load()&15)==15) {
        entryFade=false;
        if (!loading) reconcile(player);
        const auto action=*reinterpret_cast<const u8*>(player+0x1A9);
        stream.groundTick(action);
        auto& removal=stream.removal;
        if (removal.finished(action,reinterpret_cast<const u8*>(player+0x8CA),stream.dormant)) {
            const auto x=removal.x,z=removal.z;
            removal={};
            if (inTown() && clearGround(reinterpret_cast<void*>(Game::GetCurrentMap()),x,z) &&
                stream.retryGround(layout,x,z,surfaceShape)) untilPoll=1;
        }
        if (reactionEnd.busy() || action==196)
            reactionEnd.update(action,*reinterpret_cast<const u16*>(player+0x8CA));
        if (!outdoor::sittingAction(action)) sittingActor=0;
        if (!loading && !grip.actor && used.load() && action==13) walkToSeat(player);
        else contactSeat={};
        if (stream.edgeCount) {
            const auto pos=reinterpret_cast<const float*>(player+0x14);
            if (stream.playerMoved({pos[0],pos[2]})) untilPoll=1;
        }
        if (stream.visitorMoved([](const acnl_outdoor::Placement& area) {
            return actorsClear(area);
        })) untilPoll=1;
        // Check a tile crossing promptly while walking. Standing still
        // keeps the 12-update poll, including for camera-only motion.
#ifdef OUTDOOR_HARDWARE32
        const unsigned crossingPoll=actorLimit==32 && (!poolMethod || routing.extra) ? 1u : streamPoll;
#else
        constexpr unsigned crossingPoll=streamPoll;
#endif
        if (untilPoll>crossingPoll && !loading && stream.view.x) {
            const auto pos=reinterpret_cast<const float*>(player+0x14);
            const float dx=pos[0]-stream.view.x*32, dz=pos[2]-stream.view.z*32;
            if (dx<0 || dx>=32 || dz<0 || dz>=32) {
                unsigned delay=crossingPoll;
#ifdef OUTDOOR_HARDWARE32
                // After a jump the camera can still point at the previous
                // cluster. Preserve the settle time for that case.
                if (poolMethod && !outdoor::adjacentStep(dx,dz)) delay=streamPoll;
#endif
                if (untilPoll>delay) untilPoll=delay;
            }
        }
        if ((!grip.actor || grip.waiting) && --untilPoll==0) {
            untilPoll=idlePoll;
            restoreVillage(player);
        }
    }
    if (!player || player!=grip.player) return ok;
    const unsigned i=grip.index;
    const u32 gripActor=grip.actor;
    auto stamp=reinterpret_cast<u8*>(player+0x90C);
    const bool held=(stamp[15]&0x40)!=0;
    auto consume=[&] {
        for (unsigned k=0;k<14;++k) stamp[k]=0;
        stamp[16]=stamp[17]=0;
    };
    if (grip.holdBlend) {
        gripPose(player,Motion::hold,float(grip.holdBlend));
        grip.holdBlend=0;
    }
    auto finishMove=[&](bool turned) {
        if (readyActor(i)!=gripActor || facingPreview(player)!=int(i)) {
            grip=Grip{};
            return;
        }
        // Action 196 delays pivot selection until release. Match the
        // indoor return to hold before accepting another stick input.
        if (turned && !grip.upper) {
            const auto area=previews.cells.get(i);
            if (area && outdoor::hasEndPivot(*area) &&
                (*reinterpret_cast<const u16*>(gripActor+0x764)&0x1000))
                reinterpret_cast<void(*)(u32,u32,u32)>(0x5738CC)(gripActor,player+0x14,0);
        }
        // A completed move passes through one grip frame even on an
        // early release. Only the ongoing A check may extend that pose.
        grip.hold.done=false;
        if (playMotion(player,Motion::hold,2)) {
            gripPose(player,Motion::hold,entryBlend,false);
            grip.holdBlend=turned ? 2 : 4;
        }
    };
    // Re-strike during the final hand pose. The indoor action stays
    // continuous, even when the first tap lasted only one poll.
    if (grip.instrument && (grip.finishReach || grip.hold.ticks==1) &&
        ok && held && stamp[14]==0x40 && stamp[19] &&
        inTown() && readyActor(i)==gripActor && facingPreview(player)==int(i) &&
        *reinterpret_cast<const u8*>(player+0x1A9)==196 &&
        *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold)) {
        auto use=outdoor::SurfaceUse::upper;
        const int target=interactionTarget(player,i,&use);
        if (target<0 || readyActor(target)!=grip.instrument) {
            grip=Grip{};
            return ok;
        }
        if (use==outdoor::SurfaceUse::strikeLower) {
            strikeSupport(i,gripActor);
        } else if (use==outdoor::SurfaceUse::upper && usableSide(player,requests[target])) {
            switchSlot=target;
            switchActor=grip.instrument;
        }
        if (grip.finishReach) {
            grip.finishReach=false;
            grip.hold={};
            *reinterpret_cast<u16*>(player+0x5C0)=6;
            return ok;
        }
    }
    if (grip.finishReach) {
        if (grip.instrument) {
            returningInstrument=grip.instrument;
            noteTail=3;
        }
        if (ok && inTown() && traces[i].actor.load()==gripActor && readyActor(i)==gripActor &&
            *reinterpret_cast<const u8*>(player+0x1A9)==196 &&
            *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold))
            alignReach(player,grip.hold.ticks+2,true);
        grip=Grip{};
        return ok;
    }
    // Indoors a rejected slide holds the last wind-up frame until A
    // or the attempted direction is released. Keep checking ownership,
    // without another placement request or another refusal sound.
    if (grip.braced) {
        const unsigned direction=grip.hold.blocked;
        const auto clip=direction==3 ? Motion::pullBegin : Motion::pushBegin;
        if (!inTown() || traces[i].actor.load()!=gripActor || !registered(gripActor) ||
            *reinterpret_cast<const u8*>(player+0x1A9)!=196 ||
            *reinterpret_cast<const u16*>(player+0x8CA)!=u16(clip)) {
            grip=Grip{};
            return ok;
        }
        const bool pressing=held && stamp[16]==direction;
        consume();
        if (pressing) *reinterpret_cast<u16*>(player+0x5C0)=2;
        else {
            grip.braced=false;
            if (playMotion(player,Motion::hold,2)) {
                gripPose(player,Motion::hold,entryBlend,false);
                grip.holdBlend=4;
            } else grip=Grip{};
        }
        return ok;
    }
    if (grip.turnRemaining) {
        consume();
        if (!inTown() || traces[i].actor.load()!=gripActor || !registered(gripActor)) grip=Grip{};
        else if (!--grip.turnRemaining) finishMove(true);
        else updateTurnPose(player,grip.turnRemaining);
        return ok;
    }
    auto& drag=grip.drag;
    if (drag.active()) {
        consume();
        if (!inTown() || traces[i].actor.load()!=gripActor || !registered(gripActor)) {
            grip=Grip{};
            return ok;
        }
        const auto& step=grip.retreat;
        const int dx=drag.pull ? step.dx : -step.dx, dz=drag.pull ? step.dz : -step.dz;
        ++drag.tick;
        if (drag.tick==2 || (drag.tick==outdoor::windupFrames+2 && !grip.upper)) {
            const auto motion=drag.clip(grip.upper);
            gripPose(player,motion,float(outdoor::moveBlend(motion)));
        }
        if (drag.tick==outdoor::windupFrames+1) {
            if (*reinterpret_cast<const u8*>(player+0x1A9)!=196 ||
                *reinterpret_cast<const u16*>(player+0x8CA)!=u16(drag.pull ? Motion::pullBegin : Motion::pushBegin) ||
                readyActor(i)!=gripActor || facingPreview(player)!=int(i)) {
                grip=Grip{};
                return ok;
            }
            const auto result=grip.upper ? slideTop(i,dx,dz,drag.pull) :
                slide(i,gripActor,dx,dz,drag.pull);
            event=result;
            if (result!=Push && result!=Pull) {
                Game::PlaySound(0x396);
                const unsigned direction=drag.pull ? 3 : 1;
                drag={};
                grip.hold.reject(direction);
                grip.braced=true;
                *reinterpret_cast<u16*>(player+0x5C0)=2;
                return ok;
            }
            // A tabletop slide has no player step to absorb a walking root.
            const u16 yaw=outdoor::slideYaw(dx,dz,drag.pull);
            playMotion(player,drag.clip(grip.upper),outdoor::slideFrames,&yaw);
        }
        if (drag.finished()) {
            // The player clip supplies root motion until the last frame.
            // Apply the validated one-tile change once, without walking.
            if (!grip.upper) {
                auto pos=reinterpret_cast<float*>(player+0x14);
                // Carry the collision origin along with the clip root.
                // Otherwise a pull sweeps through the newly occupied tile.
                auto previous=reinterpret_cast<float*>(player+0x20);
                previous[0]=pos[0]=drag.x+32*dx;
                previous[2]=pos[2]=drag.z+32*dz;
                // EndFtrPush and EndFtrPull clear the model's local root
                // after moving the actor. Otherwise the next pose blends
                // in another tile of translation on top of that move.
                reinterpret_cast<void(*)(u32)>(0x1AC034)(player);
            }
            drag={};
            finishMove(false);
        }
        return ok;
    }
    if (!ok || !stamp[19] || (stamp[14]&~0x40) || !inTown() ||
        traces[i].actor.load()!=gripActor) {
        grip=Grip{};
        return ok;
    }
    // The native talk request refuses a player still finishing the reach.
    // Wait only for our own clip, and discard the tap if its target moves.
    if (grip.pendingMenu) {
        const auto action=*reinterpret_cast<const u8*>(player+0x1A9);
        if (action==196 && *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold)
            && ++grip.menuWait<=8) return ok;
        if (action==6) finishMenuReach(player);
        else grip=Grip{};
        return ok;
    }
    if (grip.waiting) {
        if (facingPreview(player)!=int(i) || readyActor(i,ActorUse::Reach)!=gripActor ||
            *reinterpret_cast<const u8*>(player+0x1A9)!=196 ||
            *reinterpret_cast<const u16*>(player+0x8CA)!=u16(Motion::hold)) {
            grip=Grip{};
            return ok;
        }
        const int target=interactionTarget(player,i);
        const auto gate=grip.startup.poll(held,readyActor(i) && target>=0 && readyActor(target));
        if (gate==outdoor::GripGate::cancel) { grip=Grip{}; return ok; }
        if (gate==outdoor::GripGate::wait) {
            auto remaining=reinterpret_cast<u16*>(player+0x5C0);
            if (*remaining<2) *remaining=2;
            if (grip.hold.ticks<outdoor::grabFrames-1) ++grip.hold.ticks;
            consume();
            return ok;
        }
        // A freshly streamed child may have become ready during the reach.
        const auto param=parameters(&requests[target].item);
        grip.drawer=param && outdoor::chest(param[17]);
        grip.releaseMenu=param && outdoor::releaseMenu(param[17]);
        grip.bin=param && outdoor::disposal(param[17]);
        if (grip.bin) prepareBinMap();
        grip.waiting=false;
    }
    // During a short switch reach, keep the original face through contact
    // corrections. A sustained grab still needs a fresh facing check.
    bool following=false;
    if (!grip.hold.done && grip.alignReach && grip.simpleSwitch && grip.hold.ticks<10 &&
        listenerReady && inTown()) {
        const auto p=reinterpret_cast<const float*>(player+20);
        const auto area=previews.cells.get(i);
        following=area && outdoor::followReach(outdoor::reachDelta(*area,p[0],p[2],grip.axis));
    }
    if (!grip.hold.done && ((!following && facingPreview(player,grip.alignReach ? &grip.axis : nullptr)!=int(i)) ||
                            readyActor(i)!=gripActor)) {
        grip=Grip{};
        return ok;
    }
    // Indoor wall switches make contact on update ten. A sustained press
    // instead grabs the support, without switching its mounted item.
    if (grip.wallActor) {
        const auto target=surfaceTarget(i);
        if (target<0 || readyActor(target)!=grip.wallActor ||
            (grip.wallUse && (*reinterpret_cast<const u8*>(player+0x1A9)!=196 ||
              *reinterpret_cast<const u16*>(player+0x8CA)!=u16(Motion::wallUse)))) {
            grip=Grip{};
            return ok;
        }
        ++grip.hold.ticks;
        if (grip.wallUse) alignWall(player,grip.hold.ticks);
        if (grip.hold.ticks<9) {
            if (held) consume();
            return ok;
        }
        if (!held) {
            if (grip.wallUse) interact(player,target,grip.wallActor);
            grip=Grip{};
            return ok;
        }
        grip.wallActor=0;
        if (!playMotion(player,Motion::hold,7)) grip=Grip{};
        consume();
        return ok;
    }
    using outdoor::Gesture;
    // Keep the grip active while waiting for a direction.
    // Never extend a menu, a replacement clip or a released button.
    if (held && !grip.hold.done && *reinterpret_cast<const u8*>(player+0x1A9)==196 &&
        *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold)) {
        auto remaining=reinterpret_cast<u16*>(player+0x5C0);
        if (*remaining<2) *remaining=2;
    }
    if (grip.alignReach && !grip.hold.done && grip.hold.ticks<12 &&
        *reinterpret_cast<const u8*>(player+0x1A9)==196 &&
        *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold))
        alignReach(player,grip.hold.ticks+1,
                   !held && outdoor::warmsHands(requests[i].item&0xffff),held);
    // Keep the two-poll minimum reach even on a one-poll tap.
    if (!held && (grip.simpleSwitch || grip.drawer) && !grip.hold.ticks) {
        ++grip.hold.ticks;
        return ok;
    }
    const auto gesture=grip.hold.update(held,stamp[16],grip.simpleSwitch || grip.releaseMenu || grip.drawer);
    itemId=requests[i].item&0xffff;
    // Every sustained grab uses the same final hold pose. Let go on
    // the release update, including after a completed slide or turn.
    if (gesture==Gesture::cancel && grip.hold.ticks>=outdoor::grabFrames &&
        *reinterpret_cast<const u8*>(player+0x1A9)==196 &&
        *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold)) {
        auto remaining=reinterpret_cast<u16*>(player+0x5C0);
        if (*remaining==1) *remaining=0;
        queueReachReturn(player,true);
    }
    if (gesture==Gesture::tap) {
        auto use=outdoor::SurfaceUse::upper;
        const int target=interactionTarget(player,i,&use);
        if (use==outdoor::SurfaceUse::quiet && target>=0) {
            const auto base=parameters(&requests[i].item);
            const auto top=parameters(&requests[target].item);
            if (base && top && outdoor::supportMenu(base[17]) &&
                outdoor::family(top[17])==outdoor::Family::Instrument) {
                queueReachReturn(player);
                if (outdoor::chest(base[17])) selectorReach=player;
            }
        }
        if (use==outdoor::SurfaceUse::quiet || use==outdoor::SurfaceUse::strikeLower) {
            if (grip.instrument && grip.hold.ticks<11 &&
                *reinterpret_cast<const u8*>(player+0x1A9)==196 &&
                *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold)) {
                *reinterpret_cast<u16*>(player+0x5C0)=outdoor::reachTail(grip.hold.ticks,false);
                grip.finishReach=true;
            } else grip=Grip{};
            return ok;
        }
        const auto actor=target<0 ? 0 : readyActor(target);
        if (actor) {
            itemId=requests[target].item&0xffff;
            const auto param=parameters(&requests[target].item);
            if (param && binBusy(param[17],actor)) {
                grip=Grip{};
                return ok;
            }
            // A side or rear tap ends with the ordinary short reach.
            // Queuing storage here would extend that clip for the drawer.
            if (param && outdoor::chest(param[17]) &&
                !outdoor::drawerApproach(requests[target].rotation,
                                         *reinterpret_cast<const u16*>(player+0x2E))) {
                if (*reinterpret_cast<const u8*>(player+0x1A9)==196 &&
                    *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold))
                    *reinterpret_cast<u16*>(player+0x5C0)=outdoor::reachTail(grip.hold.ticks,false);
                if (grip.alignReach && grip.hold.ticks<11) grip.finishReach=true;
                else grip=Grip{};
                return ok;
            }
            const bool reaching=*reinterpret_cast<const u8*>(player+0x1A9)==196;
            const bool service=param && outdoor::menuGrip(param[17]);
            if (reaching && (service || grip.simpleSwitch) && param &&
                !outdoor::chest(param[17]) &&
                *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold)) {
                auto remaining=reinterpret_cast<u16*>(player+0x5C0);
                if (grip.simpleSwitch) {
                    queueReachReturn(player);
                    *remaining=outdoor::reachTail(grip.hold.ticks,!grip.reachOnly && outdoor::warmsHands(itemId));
                }
                // The menu replaces the hand pose on release, after
                // at least two reach updates including the initial press.
                else if (grip.continueReach) *remaining=grip.hold.ticks ? 1 : 2;
                else if (grip.releaseMenu) *remaining=grip.hold.ticks ? 0 : 1;
                else if (*remaining==1) *remaining=0;
            }
            if (service && reaching && outdoor::chest(param[17]) &&
                *reinterpret_cast<const u16*>(player+0x8CA)==u16(Motion::hold)) {
                *reinterpret_cast<u16*>(player+0x5C0)=grip.hold.ticks ? 2 : 3;
                drawerFrame=outdoor::drawerReachFrame(grip.hold.ticks);
            }
            if (service && reaching) {
                if (target==int(i) && outdoor::supportMenu(param[17])) {
                    const auto area=previews.cells.get(i);
                    const auto pos=reinterpret_cast<const float*>(player+20);
                    const unsigned steps=outdoor::drawerSteps(param[17]);
                    if (area) {
                        const auto delta=outdoor::reachDelta(*area,pos[0],pos[2],grip.axis);
                        const float side=pos[(grip.axis&0x4000) ? 2 : 0];
                        if (reachPlayer==player || delta.side) {
                            serviceTurn={player,reachPlayer==player ? reachYaw : grip.axis,
                                grip.axis,side,side+delta.side,delta.depth,0,u8(steps),(param[23]&15)==0,param[17]==26};
                        }
                    }
                }
                grip.pendingMenu=actor;
                return ok;
            }
            if (!grip.reachOnly) interact(player,target,actor);
        } else event=WaitForActor;
    }
    // A contact-only target can still transition to a long grab.
    if (held && grip.hold.ticks==outdoor::tapLimit &&
        *reinterpret_cast<const u8*>(player+0x1A9)==6)
        playMotion(player,Motion::hold,7);
    if (gesture==Gesture::grab) {
        grip.upper=grip.upper || upperModifier;
        event=Grab;
        if (*reinterpret_cast<const u8*>(player+0x1A9)!=196)
            playMotion(player,Motion::hold,7);
    }
    // After the one-shot reach, the room loops the 18-frame grip.
    if (gesture==Gesture::grab) grip.holdBlend=1;
    if (gesture==Gesture::turnLeft || gesture==Gesture::turnRight) {
        const bool left=gesture==Gesture::turnLeft;
        const int delta=outdoor::turnDelta(left);
        grip.upper=grip.upper || upperModifier;
        const auto result=grip.upper ? turnTop(i,delta) :
            turnPiece(i,gripActor,delta);
        if (result==Turn) {
            playMotion(player,outdoor::turnClip(left),outdoor::turnFrames);
            grip.turnRemaining=outdoor::turnFrames;
        } else {
            Game::PlaySound(0x396);
            grip.hold.reject(stamp[16]);
        }
        event=result;
    }
    if (gesture==Gesture::push || gesture==Gesture::pull) {
        const u32 cell=origin.load();
        auto& step=grip.retreat;
        const u32 contact=destination.load();
        const auto bounds=previews.cells.get(i);
        if (!bounds || !bounds->covers(contact>>16,contact&65535) ||
            !step.start(contact>>16,contact&65535,cell>>16,cell&65535)) event=MoveBlocked;
        else {
            grip.upper=grip.upper || upperModifier;
            const bool pull=gesture==Gesture::pull;
            const auto pos=reinterpret_cast<const float*>(player+0x14);
            outdoor::Drag start{1,pull,pos[0],pos[2]};
            const u16 yaw=outdoor::slideYaw(-step.dx,-step.dz,false);
            // Allow the refusal and return updates. An accepted slide
            // still replaces this clip on the normal sixth update.
            if (playMotion(player,start.clip(),outdoor::windupFrames+2,&yaw)) {
                drag=start;
                // Memory can become available while the player holds A.
                // Give the sound worker the wind-up without delaying motion.
                if (!grip.upper) requestSlideBank(u16(requests[i].item));
            } else event=MoveBlocked;
        }
    }
    if (held || drag.active()) consume();
    else if (gesture==Gesture::tap && grip.alignReach && grip.hold.ticks<11 &&
             (grip.reachOnly || (!outdoor::warmsHands(itemId) && !outdoor::reactsToTrigger(itemId))))
        grip.finishReach=true;
    else grip=Grip{};
    return ok;
}

// RequestPickUpAt checks the point twelve units forward. This can be
// inside the player's tile even when the furniture search looks ahead.
bool groundPickupFirst(u32 player) {
    float point[3];
    reinterpret_cast<void(*)(u32,float*)>(gameSite(0x7635C0))(player,point);
    int x,z;
    reinterpret_cast<void(*)(int*,int*,const float*)>(0x316FAC)(&x,&z,point);
    return !clearGround(reinterpret_cast<void*>(Game::GetCurrentMap()),x,z);
}

int pickupTarget(u32 player,bool& far) {
    outdoor::Target ahead{};
    if (!liveActors.occupied || (progress.load()&15)!=15 || !inTown() ||
        player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
        !facingCell(player,ahead)) return -1;
    const u32 cell=origin.load();
    const int x=cell>>16,z=cell&65535;
    const auto pos=reinterpret_cast<const float*>(player+0x14);
    const u16 yaw=*reinterpret_cast<const u16*>(player+0x2E);
    int support=-1,blocked=-1;
    bool groundChecked=false;
    const int nearSlot=outdoor::pickupNear(x,z,pos[0],pos[2],yaw,[&](int tx,int tz,unsigned step,float squared) {
        const int floor=previews.cells.slotAt(tx,tz);
        // A far corner can be within its own 81.6-unit reach while
        // the intervening cell lies just outside the 49.6-unit radius.
        if (!step) support=floor;
        if (floor>=0 && outdoor::pickupRange(squared,true)) {
            // A ground item can appear before the live scan reaches this
            // slot. Let native pickup handle the occupied tile first.
            if (!step) {
                auto item=Game::GetItemAtWorldCoords(tx,tz,Game::GetCurrentMap());
                if (item && item->ID!=0x7FFE) return -2;
            }
            if (step && !groundChecked) {
                if (groundPickupFirst(player)) return -2;
                groundChecked=true;
            }
            bool loaded=false;
            const auto child=layout.topAt(recordIndex[floor],tx,tz,surfaceShape,&loaded);
            if (child!=layoutSlots) {
                const int slot=liveSlot(child);
                return slot<0 ? -2 : slot;
            }
            // A loaded table cannot be taken. Search the other near
            // cells before reaching over it, keeping the base for feedback.
            if (loaded) {
                if (!step) blocked=floor;
                return -1;
            }
            if (outdoor::pickupRange(squared,false) &&
                (tx==x || tz==z || reinterpret_cast<bool(*)(int,int,int,int)>(0x69168C)(x,z,tx,tz)))
                return floor;
        }
        return -1;
    });
    if (nearSlot!=-1 || support<0) return nearSlot;
    int tx,tz;
    if (!outdoor::pickupAcross(x,z,ahead,pos[0],pos[2],tx,tz) ||
        !previews.cells.get(support)->covers(tx,tz)) return blocked;
    const auto child=layout.topAt(recordIndex[support],tx,tz,surfaceShape);
    if (child==layoutSlots) return blocked;
    if (!groundChecked && groundPickupFirst(player)) return -2;
    far=true;
    return liveSlot(child);
}

bool pickup(u32 player,int x,int z,u32 a,u32 b,u32 checkOnly) {
    using Native=bool(*)(u32,int,int,u32,u32,u32);
    auto original=reinterpret_cast<Native>(0x66055C);
    bool far=false;
    const int i=pickupTarget(player,far);
    if (i<0) return original(player,x,z,a,b,checkOnly);
    if (checkOnly) return true;
    if (topMotion.actor || grip.actor) { event=WaitForActor; return true; }
    if (layout.carries(recordIndex[i])) { event=ClearTable; return true; }
    const u32 actor=readyActor(i);
    itemId=requests[i].item&0xffff;
    if (!actor) {
        event=WaitForActor;
        return true;
    }
    if (pickupCue.actor || shrinking.actor) return true;
    const auto result=loans[i].checkReturn(storage());
    if (result==outdoor::Return::full) {
        // TryStartPickUp uses SysPlayer message 24. Keep ownership and
        // attachment unchanged and let the game handle dismissal.
        const float target[]={*reinterpret_cast<const float*>(actor+0x554),
            *reinterpret_cast<const float*>(actor+0x564)+(requests[i].layer ? 0.f : 20.f),
            *reinterpret_cast<const float*>(actor+0x574)};
        using Message=bool(*)(u32,u8,u8,const float*);
        if (!reinterpret_cast<Message>(0x67EBD8)(player,24,0,target)) event=PocketsFull;
        return true;
    }
    if (result!=outdoor::Return::ok) {
        event=Changed;
        return true;
    }
    auto clip=outdoor::pickupClip(requests[i].layer!=0,far);
    if (requests[i].layer) {
        const auto param=parameters(&requests[i].item);
        if (param && outdoor::wallMount(param[25]>>4,param[23]&15).panel)
            clip=(param[25]>>4)==4 ? Motion::pickupWall : Motion::pickupLowWall;
    }
    if (playMotion(player,clip)) {
        // Capture the model centre before removing the actor. Its pivot
        // can be a different tile after turning a rectangular piece.
        const auto pos=reinterpret_cast<const float*>(player+0x14);
        float dx=*reinterpret_cast<const float*>(actor+0x554)-pos[0];
        float dz=*reinterpret_cast<const float*>(actor+0x574)-pos[2];
        if (clip==Motion::pickupWall || clip==Motion::pickupLowWall) {
            // Use the indoor wall face, independent of the panel's visual offset.
            acnl_outdoor::Placement bounds{};
            if (layout.upperBounds(recordIndex[i],surfaceShape,bounds)) {
                const auto direction=requests[i].rotation;
                dx=bounds.centerX()+(direction==1 ? 16 : direction==3 ? -16 : 0)-pos[0];
                dz=bounds.centerZ()+(direction==0 ? 16 : direction==2 ? -16 : 0)-pos[2];
            }
        }
        pickupTurn={player,playerDirection(dx,dz),clip};
        pickupCue.expected=clip;
        pickupCue.player=player;
        pickupCue.actor=actor;
        pickupCue.index=i;
        // StartAnimation installs action 196 synchronously. Sample floor
        // contact now so the actor starts shrinking on its first update.
        if (!requests[i].layer || outdoor::lowMount(clip)) finishPickup();
    } else event=Busy;
    return true;
}

// Delay ownership transfer until the pickup cue. No player or dresser
// mutation on an interrupted animation, scene change or a changed slot.
void finishPickup() {
    finishWalkMotion();
    finishShrink();
    if (pocketSound.player) {
        const auto current=inTown()?reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0):0;
        if (!current) pocketSound={};
        else if (pocketSound.due(current,*reinterpret_cast<const u8*>(current+0x1A9),
                *reinterpret_cast<const u16*>(current+0x8CA),*reinterpret_cast<const u32*>(current+0x153C)))
            reinterpret_cast<void(*)(u32,u32,u32)>(0x68D724)(current,0x01000557,0);
    }
    if (!pickupCue.actor) return;
    const auto player=pickupCue.player;
    const auto i=pickupCue.index;
    const auto actor=pickupCue.actor;
    const auto expected=pickupCue.expected;
    const auto cue=pickupDecision(pickupCue);
    ++pickupCue.frames;
    if (cue==outdoor::Cue::wait) return;
    pickupCue=PickupCue{};
    if (cue!=outdoor::Cue::take) return;
    const auto result=loans[i].restore(storage());
    if (result!=outdoor::Return::ok) {
        event=result==outdoor::Return::full ? PocketsFull : Changed;
        return;
    }
    pocketSound.player=player;
    pocketSound.expected=expected;
    retire(i,actor,true);
    layout.pieces[recordIndex[i]]={};
    stream.invalidate();
    dirty=true;
    event=Removed;
}

#ifdef OUTDOOR_HARDWARE32
bool savedTV() {
    for (const auto& piece : layout.pieces) {
        if (!piece.item) continue;
        const auto param=parameters(&piece.item);
        if (param && param[17]==41) return true;
    }
    return false;
}
// Wait for the first offline town admission. The building resource
// managers have finished their initial reservations by this point.
void expandModelPool(u32 mgr) {
    using namespace outdoor;
    arena.checkedCapacity=true;
    const u32 old=arena.heap;
    const u32 expected=modelBudget(actorLimit,arena.descriptorParent!=arena.parent);
    u32 parent=0;
    // poolStatus is reached only from guarded Display or restore.
    if (!offlineTown() ||
        !matches(old,expHeapType) || !matches(old+32,expected) ||
        !matches(old+36,arena.parent) || !matches(old+usedCountOffset,0) ||
        !matches(expHeapType+0x10,0x55DE3C) ||
        !Process::Read32(structureSite,parent) || parent<0x14000000 || parent>=0x40000000 ||
        (parent&3) || !matches(parent,expHeapType) || !matches(parent+32,structureBytes) ||
        !matches(parent+36,arena.parent)) return;
    const bool fullCluster=!poolMethod && actorLimit==32 && stream.lastTop<layoutSlots &&
        !stream.rebuild && layout.singleGroupWithTops();
    const auto space=largestBlock(parent);
    const bool canGrow=poolMethod && actorLimit==32 &&
        space>=singlePoolLimit+structureReserve+4096;
    const bool tv=canGrow && savedTV();
    // As with the single-pool path, never resize after admitting a model.
    const bool tables=tv && tablePoolFits(actorLimit,space) && layout.streamedTops();
    const u32 expandedModels=tables ? tableBudget(space) :
        expandedModelBytes(actorLimit,space,!poolMethod || (canGrow && !tv),fullCluster,poolMethod!=0);
    if (!expandedModels) return;

    // Use the same native factory, lock and bank name. A temporary
    // allocator keeps the stage heap intact if the allocation fails.
    const auto first=mgr+firstAllocator;
    u32 temp[2]={*reinterpret_cast<const u32*>(first),0};
    const auto create=reinterpret_cast<bool(*)(u32,u32,u32,u32,u32,u32)>(0x31765C);
    if (!create(u32(temp),expandedModels,parent,old+0x10,1,1) || !temp[1]) return;
    const auto destroy=reinterpret_cast<void(*)(u32)>(0x55DE3C);
    const u32 next=temp[1];
    auto bank=[first](unsigned i)->u32& {
        return *reinterpret_cast<u32*>(first+4+i*bankStride);
    };
    if (!matches(next,expHeapType) || !matches(next+32,expandedModels) ||
        !matches(next+36,parent) || !matches(structureSite,parent) ||
        largestBlock(parent)<structureReserve || !matches(old+usedCountOffset,0) ||
        !arena.replaceEmpty(mgr,next,bank)) {
        destroy(next);
        return;
    }
    selectSmallestFit(actorLimit,expandedModels,expandedModels,expHeapType,0,
                      *reinterpret_cast<u8*>(next+modeOffset));
    arena.structureParent=parent;
    modelPoolBytes=expandedModels;
    destroy(old);
}
#endif

#ifdef OUTDOOR_HARDWARE32
// The expanded pool returned its original block to the stage. Only
// borrow part of that space when a settled request nears the reserve.
bool routeModels(u32 mgr,unsigned occupied,unsigned pending,u32& models,u32& stage,
                 bool differentItem,bool customizedFloor) {
    using namespace outdoor;
    if (!poolMethod || !arena.structureParent) return true;
    // Select only on creation. Stage space drops after the allocation.
#ifdef OUTDOOR_SPARE_TRIAL
    const u32 actual=routing.extra ? 0 : modelPoolBytes.load();
    const u32 primary=routingBudget(actual);
#else
    const u32 primary=routing.extra ? 0 : modelPoolBytes.load();
#endif
    auto bytes=routing.extra ? routing.bytes : extraBudget(actorLimit,primary,stage);
    const bool lateTV=lateTVBudget(primary,bytes,stage);
    const bool balanceLast=primary==reducedModels && bytes==smallFallbackBytes;
    const bool wideEntry=earlyWideBank(primary,bytes,occupied,models,stage) &&
        stream.visitorCount==1 && !stream.singleBlockedTile();
    // A single southbound obstruction needs the last primary allocation.
    // Let needsExtra open the bank at its normal threshold in that case.
    const bool narrowEntry=earlyNarrowBank(primary,bytes,occupied,models,stage) &&
        (previews.upper & liveActors.occupied);
    const bool early=narrowEntry || ((wideEntry ||
        (earlyTableBank(primary,bytes,occupied,stream.visitorCount,models,stage,stream.view.dz<0) &&
         !(stream.view.dz>0 && stream.singleBlockedTile()))) &&
        !stream.rebuild && stream.retained.exceeds(actorLimit));
#ifdef OUTDOOR_SPARE_TRIAL
    const bool seekSpare=!routing.spareDeclined && spareCandidate(primary,bytes,stage,occupied,customizedFloor);
#else
    constexpr bool seekSpare=false;
#endif
    if (!routing.extra && (pending || !bytes || (!seekSpare && !early && !needsExtra(bytes,models,[&]{
        // In constrained pools, start the second bank before the last
        // five slots fill if a tabletop model is already live.
        if ((balanceLast || bytes==balancedBytes || (primary==reducedWithPage && bytes==smallFallbackBytes)) &&
            occupied>=27 &&
            (previews.upper & liveActors.occupied)) return true;
        return !stream.rebuild && stream.retained.exceeds(actorLimit);
    },lateTV && occupied==31,primary)))) return true;
    // BankTable<FtrModelBank,50> has a seven-byte bitmap after the banks.
    if (!matches(mgr+0x14,modelTable) || !matches(mgr+0x18,nativeSlots) ||
        !matches(modelTable+8,poolMethod)) return false;
    auto bank=[mgr](unsigned i)->u32& {
        return *reinterpret_cast<u32*>(mgr+firstAllocator+4+i*bankStride);
    };
    const auto bits=reinterpret_cast<const u8*>(mgr+0x408);
    if (!routing.extra) {
        // Reject an inconsistent allocator table before taking any stage space.
        if (!routing.valid(arena.heap,nativeSlots,*reinterpret_cast<const u16*>(mgr+0x1C),
                           bits,bank)) return false;
        bool carriedTV=false;
        if (lateTV) bytes=tvFallbackBytes;
        else bytes=reserveTV(bytes,stage,[&]{
            if (savedTV()) return true;
            const auto bag=storage().bag;
            if (!bag) return false;
            for (const auto& item : bag->items) {
                if (!outdoor::placeableId(item & 0xffff)) continue;
                const auto param=parameters(&item);
                if (param && param[17]==41) {
                    carriedTV=true;
                    return true;
                }
            }
            return false;
        });
        if (carriedTV) bytes=tvFallbackBytes;
        if (primary==extendedTables && bytes==smallFallbackBytes) bytes=tvRoomyBytes;
        u32 temp[2]={*reinterpret_cast<const u32*>(mgr+firstAllocator),0};
        const auto create=reinterpret_cast<bool(*)(u32,u32,u32,u32,u32,u32)>(0x31765C);
        if (!create(u32(temp),bytes,arena.parent,arena.heap+0x10,1,1) || !temp[1])
            return true;
        const u32 next=temp[1];
        stage=largestBlock(arena.parent);
        if (!matches(next,expHeapType) || !matches(next+32,bytes) ||
            !matches(next+36,arena.parent) || !matches(next+usedCountOffset,0) ||
            stage<secondaryReserve) {
            reinterpret_cast<void(*)(u32)>(0x55DE3C)(next);
            return true;
        }
        selectSmallestFit(actorLimit,bytes,bytes,expHeapType,0,
                          *reinterpret_cast<u8*>(next+modeOffset));
        // The compact building profile leaves the bigger extent at the
        // far end. Prefer the smaller extent and verify the result.
        // Reject any loss of contiguous stage space, even with the TV off.
        if (seekSpare && (bytes==tvFallbackBytes || bytes==tvRoomyBytes) &&
            stage>=secondaryReserve+nextTVBytes+32) {
            u32 slot[2]={temp[0],0};
            const u32 direction=stage>180*1024 ? 1u : ~0u;
            if (create(u32(slot),spareBytes,arena.parent,arena.heap+0x10,direction,1) && slot[1]) {
                const u32 spare=slot[1];
                if (matches(spare,expHeapType) && matches(spare+32,spareBytes) &&
                    matches(spare+36,arena.parent) && matches(spare+usedCountOffset,0) &&
                    spareFits(stage,largestBlock(arena.parent),largestBlock(spare))) {
                    routing.spare=spare;
#ifdef OUTDOOR_SPARE_TRIAL
                    routing.allowOverflow=actual==narrowTables;
#endif
                    modelPoolBytes+=spareBytes;
                } else reinterpret_cast<void(*)(u32)>(0x55DE3C)(spare);
            }
        }
        if (seekSpare && !routing.spare) {
            // Roll back the early secondary as well. Revert to normal
            // timing for later attempts on this visit.
            reinterpret_cast<void(*)(u32)>(0x55DE3C)(next);
            routing.spareDeclined=true;
            stage=largestBlock(arena.parent);
            return true;
        }
        routing.extra=next;
        routing.bytes=bytes;
        routing.lateTV=lateTV;
        routing.balanceLast=balanceLast;
        routing.configureRecovery(primary,models,stream.visitorCount!=0);
        if (early && wideEntry) routing.entryWide(stream.visitors[0].record,stream.view.dz);
        if (tableRouting(primary,bytes)) routing.switchKiB=tableSwitch/1024;
        else if (carriedTV || (lateTV && earlySwitch(occupied,models))) routing.switchKiB=128;
        modelPoolBytes+=bytes;
    }
    if (!matches(routing.extra,expHeapType) || !matches(routing.extra+32,bytes) ||
        !matches(routing.extra+36,arena.parent)) return false;
    const auto available=largestBlock(routing.extra);
#ifdef OUTDOOR_SPARE_TRIAL
    const bool keepSecondary=routing.keepSecondary(occupied,pending,models,available,
                                                   stream.view.dz,customizedFloor);
#endif
    routing.secondary=(early && available>=modelBytes) ||
        routing.select(occupied,pending,models,available,bits,bank,differentItem,stream.visitorCount!=0);
    if (routing.spare) {
        const u32 spare=routing.spare;
        if (!matches(spare,expHeapType) || !matches(spare+32,spareBytes) ||
            !matches(spare+36,arena.parent)) return false;
#ifdef OUTDOOR_SPARE_TRIAL
        const auto opening=routing.wantsSpare(occupied,pending,models,available,customizedFloor)
#else
        const auto opening=(pending ? routing.useSpare : customizedFloor && occupied>=16)
#endif
            ? largestBlock(spare) : 0;
        routing.chooseSpare(occupied,pending,models,available,opening,customizedFloor,bits,bank);
#ifdef OUTDOOR_SPARE_TRIAL
        routing.sampleApproach(pending,stream.view.dz,available);
        if (keepSecondary) routing.secondary=true;
#endif
        if (routing.useSpare) models=opening;
    }
    if (!routing.useSpare && routing.secondary) models=available;
    return routing.route(arena.heap,nativeSlots,*reinterpret_cast<const u16*>(mgr+0x1C),bits,bank);
}
#endif
Event poolStatus([[maybe_unused]] bool differentItem=false,
                 [[maybe_unused]] bool customizedFloor=false) {
    blocks=blockBytes=used=managerPtr=poolPtr=0;
    u32 mgr,size,count,buffer;
    if (!Process::Read32(manager,mgr) || !Process::Read32(pool,size) ||
        !Process::Read32(pool+4,count) || !Process::Read32(pool+8,buffer)) return Unreadable;
    managerPtr=mgr;
    poolPtr=buffer;
    blocks=count==nativeSlots ? actorLimit : count;
    blockBytes=size;
    if (!furnitureLinked()) return NotLinked;
    if (!mgr) return NoManager;
    if (!arena.ready(mgr)) return Unready;
    if ((progress.load()&15)!=15) return Unready;
    if (!buffer) return NoBuffer;
    if (buffer!=reinterpret_cast<u32>(workBuffer) || count!=nativeSlots || size!=outdoor::workBytes) return WrongSize;
    u32 occupied=0;
    // The guarded game table is the same one used by registered().
    // A single local pass avoids 38 process-memory checks per spawn.
    const auto entries=reinterpret_cast<const u32*>(table);
    unsigned workers=0;
    for (u32 i=0;i<38;++i) {
        const auto actor=entries[i];
        if (!actor) continue;
        // Native seats own work blocks but have no layout reservations.
        // Count them separately, retaining their physical slots.
        const auto offset=actor-buffer;
        if (offset<sizeof(workBuffer) && offset%size==0 &&
            outdoor::townWorker(*reinterpret_cast<const u32*>(actor),
                                *reinterpret_cast<const u32*>(actor+0x5E4),
                                *reinterpret_cast<const u8*>(actor+0x5F8)) &&
            !findPreview(actor)) {
            ++workers;
            continue;
        }
        ++occupied;
    }
    used=occupied;
    unsigned reserved=0,pending=0;
    for (const auto& trace:traces) if (trace.actor.load()) {
        ++reserved;
        pending+=trace.matrices.load()==0;
    }
    if (occupied+workers>=nativeSlots || occupied>=actorLimit || reserved>=actorLimit) return Full;
    if (occupied!=reserved) return Unready;
    if (!matches(0x952C48,arena.parent)) return Unready;
    const u32 first=mgr+outdoor::firstAllocator+4;
#ifdef OUTDOOR_HARDWARE32
    if (!routing.owns(arena.heap,*reinterpret_cast<const u32*>(first))) return Unready;
#else
    if (!matches(first,arena.heap)) return Unready;
#endif
#ifdef OUTDOOR_HARDWARE32
    if (actorLimit>24 && !occupied && !arena.checkedCapacity)
        expandModelPool(mgr);
    if (arena.structureParent && !matches(outdoor::structureSite,arena.structureParent)) return Unready;
#endif
    u32 a,b;
    auto models=largestBlock(arena.heap);
    auto stage=occupied>=outdoor::baselineSlots ? largestBlock(arena.parent) : 0;
#ifdef OUTDOOR_HARDWARE32
    // Never borrow stage space for a request already blocked by graphics.
    if (!graphicsSpace(0,a) || !graphicsSpace(1,b)) return Unready;
    if (outdoor::roomForGraphics(pending,a,b) && outdoor::roomOnStage(occupied,stage) &&
        !routeModels(mgr,occupied,pending,models,stage,differentItem,customizedFloor)) return Unready;
#endif
    modelRoom=models;
    stageRoom=stage;
    // Releasing a model cannot grow the stage heap. Report that limit
    // first even when the model heap is also short of space.
    if (!outdoor::roomOnStage(occupied,stage)) return LowMemory;
    if (!outdoor::roomForModel(pending,models)) return pending ? WaitForActor : ModelFull;
#ifndef OUTDOOR_HARDWARE32
    if (!graphicsSpace(0,a) || !graphicsSpace(1,b)) return Unready;
#endif
#ifdef OUTDOOR_HARDWARE
    graphicsRoom[0]=a;
    graphicsRoom[1]=b;
#endif
    if (!outdoor::roomForGraphics(pending,a,b)) {
        graphicsRoom[0]=a;
        graphicsRoom[1]=b;
        return pending ? WaitForActor : GraphicsFull;
    }
    return None;
}
u32 spawn(size_t index,u32 player,Arg request,u8 power=0) {
    requests[index]=request;
    const auto param=parameters(&requests[index].item);
    visuals[index]=param ? outdoor::visualType(request.item&65535,param[17],param[27]) :
                           outdoor::Visual::None;
    auto& trace=traces[index];
    trace.matrices=0;
    trace.intervalUs=trace.stageFree=0;
    trace.flight=0;
    if (!listenerReady) __builtin_memcpy(listener,reinterpret_cast<const void*>(player+0x14),sizeof(listener));
    creating=index;
    const u32 actor=reinterpret_cast<u32(*)(const Arg*)>(factory)(&requests[index]);
    creating=previewSlots;
    // A single queued bank serves all large slide actors until town unload.
    if (actor) requestSlideBank(u16(request.item));
    if (actor && param && outdoor::family(param[17])==outdoor::Family::Instrument)
        for (unsigned i=0;i<effectsData::instrumentCount;++i)
            if (effectsData::instruments[i].item==u16(request.item)) instrumentQueue|=1u<<i;
    if (actor && param && request.layer && request.type) {
        const auto mount=outdoor::wallMount(param[25]>>4,param[23]&15);
        if (mount.panel) {
            *reinterpret_cast<float*>(actor+0x614)+=mount.vertical;
            *reinterpret_cast<float*>(actor+0x618)+=mount.forward;
        }
    }
    if (!actor) previews.release(index);
    else if (param && !request.type && power==1 &&
             (param[17]==1 || param[17]==2 || param[17]==6 || param[17]==61)) {
        // Stationary creation defaults to on even for a saved off switch.
        // Correct the flags before its first update. Keep the native state
        // check in switchPiece once the model is ready.
        const u32 vt=*reinterpret_cast<const u32*>(actor);
        const auto tv=tvTable.load();
        if (outdoor::linkedTable(tv) && vt) {
            const auto method=*reinterpret_cast<const u32*>(vt+0x98);
            if (param[17]==61 ? outdoor::effectSwitch(tv,vt,method,61) :
                                 outdoor::powerStates(tv,vt,method)==2)
                reinterpret_cast<void(*)(u32,u32,u32)>(gameSite(0x576F40))(actor,0,0);
        }
    }
    else if (param && param[17]==7 && !request.type && (param[25]>>4)<4) {
        // Seed the native switch before the first stationary update. A late
        // correction starts an unwanted loop and ten frames of coast-down.
        const u32 vt=*reinterpret_cast<const u32*>(actor);
        const auto tv=tvTable.load();
        if (outdoor::linkedTable(tv) && vt==tv-0x2ACD4+0x26E08 &&
            outdoor::powerStates(tv,vt,*reinterpret_cast<const u32*>(vt+0x98))==3)
            reinterpret_cast<void(*)(u32,u32,u32)>(gameSite(0x576F40))(
                actor,outdoor::motorPower(u16(request.item),power),0);
    }
    else if (param && param[17]==10 && !request.type && power) {
        // Seed the saved switch before the first actor update. Replaying
        // the full lid transition here also plays its one-shot sound.
        const u32 vt=*reinterpret_cast<const u32*>(actor);
        const auto tv=tvTable.load();
        if (outdoor::linkedTable(tv) && vt==tv-0x2ACD4+0x2883C &&
            outdoor::poseOffset(tv,vt,*reinterpret_cast<const u32*>(vt+0x98),10))
            reinterpret_cast<void(*)(u32,u32,u32)>(gameSite(0x576F40))(actor,power==2,0);
    }
    else if (param && param[17]==41 && !request.type) {
        // A stationary village TV otherwise starts on, even when Display
        // left it off. Set its initial flags before the first model update.
        const auto tv=tvTable.load();
        if (outdoor::linkedTable(tv) && *reinterpret_cast<const u32*>(actor)==tv)
            reinterpret_cast<void(*)(u32,u32,u32)>(gameSite(0x576F40))(actor,power==2,0);
    }
    else if (param && param[17]==63) {
        // The village factory assumes these devices are on, even during
        // an off Display. Seed both switch bits before stationary actors
        // initialize. Display already created its sound object, so match
        // its initial power before the first loop request as well.
        const auto tv=tvTable.load();
        if (outdoor::monitorActor(tv,*reinterpret_cast<const u32*>(actor))) {
            reinterpret_cast<void(*)(u32,u32,u32)>(gameSite(0x576F40))(actor,power==2,0);
            const auto audio=*reinterpret_cast<const u32*>(actor+0x300);
            if (request.type && audio && (*reinterpret_cast<const u32* const*>(audio))[2]==0x2C53F4 &&
                *reinterpret_cast<const u8*>(audio+8+0x8D)==0 &&
                *reinterpret_cast<const u8*>(actor+0x834)==0)
                *reinterpret_cast<u8*>(audio+8+0x78)=0;
        }
    }
    return actor;
}
bool groundEmpty(const acnl_outdoor::Placement& area,void* map) {
    if (!map || area.x<16 || area.y<16 || area.endX()>96 || area.endY()>80) return false;
    const auto garden=townSave();
    if (!garden) return false;
    for (unsigned z=area.y;z<area.endY();++z)
        for (unsigned x=area.x;x<area.endX();++x)
            if (!clearGround(map,x,z) || reservedByTown(garden,x,z)) return false;
    return true;
}
Event restoreOne(unsigned n,outdoor::Storage inventory,u32 player,bool probe=false) {
    auto& p=layout.pieces[n];
    u8 shape=0;
    acnl_outdoor::Placement bounds{};
    if (eligible(&p.item,&shape,p.support!=0)!=Listed ||
        !outdoor::footprint(p.item,shape,p.x,p.z,p.rotation,-1,-1,bounds)) {
        return Stored;
    }
    if (p.support>layoutSlots) return Stored;
    const u32 model=p.support ?
        outdoor::panelModel(p.item,u16(layout.pieces[p.support-1].item)) : p.item;
    if (model!=p.item && eligible(&model,nullptr,true)!=Listed) return Stored;
    // Top items attach to existing collision. Only a floor restore can
    // push the player. Apply the same test before evicting a distant actor.
    const auto pos=reinterpret_cast<const float*>(player+0x14);
    if (p.support) {
        if (bounds.covers(stream.view.x,stream.view.z)) return Waiting;
    } else if (!outdoor::clearOfPlayer(bounds,{pos[0],pos[2]})) {
        stream.waitForPlayer(n,bounds);
        return Waiting;
    }
    size_t index;
    if (p.support) {
        const int base=liveSlot(p.support-1);
        if (base<0) return Waiting;
        const auto parent=readyActor(base,ActorUse::Restore);
        if (!parent) return Waiting;
        const auto& support=layout.pieces[p.support-1];
        outdoor::WallMount mount{};
        if (!supportsItem(base,parent,&model,&mount) ||
            (mount.panel && !mount.fits(u16(support.item),support.rotation,p.rotation)) ||
            !layout.fitsOn(p.support-1,*previews.cells.get(base),bounds,surfaceShape,n)) return Stored;
        if (probe) return Listed;
        if (!previews.reserveTop(index)) return Stored;
    } else {
        // Only a floor piece adds a walking obstacle. Like pocket Display,
        // a mount or tabletop item uses its validated support's collision.
        if (!actorsClear(bounds)) {
            stream.waitForVisitor(n,bounds);
#ifdef OUTDOOR_HARDWARE32
            if (stream.visitorCount==1 && stream.visitors[0].record==n && !stream.singleBlockedTile())
                routing.blockedWide(n,stream.view.dz);
#endif
            return Waiting;
        }
        const acnl_outdoor::Map field{96,80,clearCell,reinterpret_cast<void*>(Game::GetCurrentMap())};
        if (!levelFootprint(bounds,p.height)) {
            // A wall can fail the height test before reserve checks the map.
            if (!probe && !groundEmpty(bounds,field.context)) stream.watchGround(n);
            return Stored;
        }
        if (probe) {
            for (unsigned x=bounds.x;x<bounds.endX();++x)
                for (unsigned z=bounds.y;z<bounds.endY();++z)
                    if (x>=field.width || z>=field.height || previews.cells.slotAt(x,z)>=0 || !field.clear(field.context,x,z)) return Stored;
            return Listed;
        }
        if (!previews.reserve(p.pocket,bounds,field,index)) {
            // Ground items and entrances can disappear during the visit.
            // A full registry or overlapping display stays dormant.
            if (!groundEmpty(bounds,field.context)) stream.watchGround(n);
            return Stored;
        }
    }
    // PLACE_TYPE_DEFAULT builds a stationary actor with no pocket throw.
    const u32 actor=spawn(index,player,{model,p.x,p.z,p.rotation,u8(p.support!=0),0,{}},p.power);
    if (!actor) return Refused;
    auto& loan=loans[index];
    loan.owner=inventory.bag;
    loan.pocket=p.pocket;
    loan.shelf=p.shelf;
    loan.item=p.item;
    recordIndex[index]=n;
    pendingPower[index]=(p.power || p.song) ? powerBudget : 0;
    publishActor(index,actor);
    ++used;
    return Restored;
}
// One transition per call. A blocked spot stays stored until the next
// approach. Standing over a spot only postpones that particular actor.
void restoreVillage(u32 player,bool entering) {
#ifdef OUTDOOR_HARDWARE32
    const auto replacement=routing.takeReplacement();
#else
    constexpr outdoor::ModelReplacement replacement{};
#endif
    if (player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
        (!entering && Game::IsRoomLoading()) || !offlineTown() ||
        Game::BaseInvPointer() || !Game::GetCurrentMap()) return;
    const auto inventory=storage();
    const u32 key=resident(inventory);
    if (!key || !inventory.dresser) return;
    if (loading) {
        openLayout(key);
        if (resetReachOrder) {
            reachOrder.enter(layout.pieces);
            resetReachOrder=false;
        }
    }
    if (layoutError || key!=layout.key) { loading=false; return; }
    int px,pz;
    reinterpret_cast<void(*)(int*,int*,u32)>(0x316FAC)(&px,&pz,player+0x14);
    if (px<16 || px>=96 || pz<16 || pz>=80) return;
    if (pickupCue.actor || topMotion.actor || shrinking.actor) return;
    if (stream.reconcile(layout,inventory,liveActors,stream.rebuild ? layoutSlots : 12)) {
        dirty=true;
        event=Changed;
    }
    int cx=px,cz=pz;
    if (const auto camera=Camera::GetInstance()) {
        const auto pos=reinterpret_cast<const float*>(camera+4);
        if (pos[0]>=512 && pos[0]<3072 && pos[2]>=512 && pos[2]<2560) {
            cx=int(pos[0])/32;
            cz=int(pos[2])/32;
        }
    }
#ifdef OUTDOOR_HARDWARE32
    stream.refresh(layout,px,pz,cx,cz,actorLimit==32 && !poolMethod);
#else
    stream.refresh(layout,px,pz,cx,cz);
#endif
    if (!entering && stream.groundDelay==1) {
        auto map=reinterpret_cast<void*>(Game::GetCurrentMap());
        stream.pollGround(layout,surfaceShape,[&](const acnl_outdoor::Placement& area) {
            return groundEmpty(area,map);
        });
    }
#ifdef OUTDOOR_HARDWARE32
    // The horizon exposes the next northern row. Only shift the replacement
    // view. Selection, collision and admission use the real player tile.
#ifdef OUTDOOR_SPARE_TRIAL
    auto order=stream.view.replacementView(actorLimit==32 && routing.extra &&
                                           routing.bytes==outdoor::compactBytes);
    // Keep the rear rank stable when the heap recovers. Only use it for
    // retirement while a free slot is waiting for a model allocation.
    const bool trimmed=order.trimRear(routing.allowOverflow,stream.visitorCount!=0);
    const auto& view=trimmed && (liveActors.occupied==0xffffffffu ||
        modelRoom.load()>=outdoor::modelBytes) ? stream.view : order;
#else
    const auto view=stream.view.replacementView(actorLimit==32 && routing.extra &&
                                                routing.bytes==outdoor::compactBytes);
#endif
    // Group local restores on town entry or after a distant jump.
    // Preserve the normal order on walking approaches.
    const bool group=actorLimit>24 && !view.dx && !view.dz;
    const bool lookAhead=actorLimit==32 && routing.extra;
#else
    const auto& view=stream.view;
    constexpr bool group=false;
    constexpr bool lookAhead=false;
#endif
    // next clears deferrals at the end of a pass. A villager may move
    // or a table may finish initializing before control returns.
    const bool retryEntry=entering && stream.deferred.any();
#ifdef OUTDOOR_HARDWARE32
    const bool fullView=lookAhead && liveActors.occupied==0xffffffffu;
    const bool checkAhead=fullView && (routing.lateTV || routing.bytes==outdoor::compactBytes);
    using Tie=outdoor::Stream::Tie;
    auto tie=Tie::Ordinary;
#ifdef OUTDOOR_SPARE_TRIAL
    // On a northbound replacement, avoid spending a tight opening
    // on a customized model before an equally ranked plain piece.
    if (lookAhead && view.dz<0 && !stream.visitorCount &&
        routing.plainReturn(__builtin_popcount(liveActors.occupied),modelRoom.load()))
        tie=Tie::Plain;
    if (view.dz>0 && !stream.visitorCount && routing.plainApproach(modelRoom.load()))
        tie=Tie::Plain;
    if (routing.eastFirst(view.dx,view.dz,stream.visitorCount!=0)) tie=Tie::East;
    // Before the regular secondary switch. The byte counter includes
    // the other heaps after creation, so use the stored profile then.
    if (group && __builtin_popcount(liveActors.occupied)<27 &&
        (routing.allowOverflow || modelPoolBytes.load()==outdoor::narrowTables))
        tie=Tie::SouthGroup;
#endif
    if (routing.spare && stream.visitorCount && view.dz) {
        tie=Tie::Plain;
#ifdef OUTDOOR_SPARE_TRIAL
        if (routing.allowOverflow) {
            if (stream.eastByVisitor(layout,view)) tie=Tie::East;
            else if (stream.wideQueue(view)) tie=Tie::Ordinary;
        }
#endif
    }
    else if (stream.visitorCount==1 && view.dz && routing.preferTiedLoad(stream.singleBlockedTile())) {
        if (stream.singleBlockedTile() || routing.bytes==outdoor::smallFallbackBytes ||
            (routing.southEntry && routing.wideRecord==stream.visitors[0].record)) tie=Tie::Plain;
        else if (routing.preferReturn(stream.visitors[0].record,view.dz))
            tie=view.dz>0 ? Tie::PlainFloor : Tie::Plain;
        else if (routing.approachZ>0 && view.dz>0 && routing.wideRecord==stream.visitors[0].record)
            tie=Tie::PlainTop;
    }
#else
    constexpr bool checkAhead=false;
    constexpr auto tie=outdoor::Stream::Tie::Ordinary;
#endif
    const unsigned candidate=stream.next(layout,liveActors,group,checkAhead,
#ifdef OUTDOOR_SPARE_TRIAL
        trimmed || order.z!=stream.view.z ? &order : nullptr,tie,routing.allowOverflow);
#else
        view.z!=stream.view.z ? &view : nullptr,tie);
#endif
    const auto incoming=candidate==layoutSlots ? nullptr :
        &outdoor::anchor(layout,layout.pieces[candidate]);

    // A settled view has no possible victim. Ownership checks above
    // still run, including the rotating audit of distant reservations.
    if (!incoming && stream.allRetained(liveActors)) {
        loading=retryEntry;
        if (retryEntry) untilPoll=streamPoll;
        return;
    }

    // Release children first. Keep the nearest group together when the
    // actor or memory budget fills, and avoid swapping equal-distance rows.
#ifdef OUTDOOR_HARDWARE32
    const bool extendedRow=checkAhead && (stream.tied>=4 || stream.moreAhead);
    const bool advance=incoming && fullView &&
        (checkAhead || routing.bytes==outdoor::tvFallbackBytes || routing.bytes==outdoor::tvRoomyBytes) &&
        view.rowAhead(*incoming,checkAhead);
    const bool endRow=advance && !extendedRow && view.forward(*incoming)==5;
#else
    constexpr bool advance=false, extendedRow=false, endRow=false;
#endif
#ifdef OUTDOOR_SPARE_TRIAL
    const bool preferTop=routing.allowOverflow && !stream.visitorCount &&
                         view.dz>0 && !view.dx && modelRoom.load()<outdoor::modelBytes;
#endif
    unsigned farthest=0, victim=previewSlots;
    u32 parents=0;
    for (auto bits=liveActors.occupied & previews.upper;bits;) {
        const unsigned child=outdoor::ActiveSet::take(bits);
        const auto support=layout.pieces[recordIndex[child]].support;
        if (support) {
            const int base=liveSlot(support-1);
            if (base>=0) parents|=1u<<base;
        }
    }
    for (auto bits=liveActors.occupied;bits;) {
        const unsigned i=outdoor::ActiveSet::take(bits);
        const auto& p=layout.pieces[recordIndex[i]];
        const auto& base=outdoor::anchor(layout,p);
        const unsigned d=view.range(base);
#ifdef OUTDOOR_HARDWARE32
        // For equally distant candidates prefer freeing the same model
        // and customization. Keep the first match and all eligibility checks.
        if (d<farthest) continue;
#ifdef OUTDOOR_SPARE_TRIAL
        if (d==farthest) {
            if (!incoming || victim==previewSlots) continue;
            const auto& prior=layout.pieces[recordIndex[victim]];
            const bool match=routing.preferMatchingModels() &&
                             p.item==layout.pieces[candidate].item && prior.item!=p.item;
            // A tabletop model can release the secondary opening before
            // another floor model has to be unloaded from the primary.
            if (!match && !(preferTop && p.support && !prior.support)) continue;
        }
#else
        if (d==farthest && (!incoming || victim==previewSlots ||
            !routing.preferMatchingModels() ||
            p.item!=layout.pieces[candidate].item ||
            layout.pieces[recordIndex[victim]].item==p.item)) continue;
#endif
#else
        if (d<=farthest) continue;
#endif
        if (d<=outdoor::keepRadius && !(advance && (endRow ?
            view.trailingEnd(base,d) : view.behindCamera(base,d,extendedRow))) &&
            (!incoming || !view.replace(base,*incoming,lookAhead))) continue;
        const auto actor=traces[i].actor.load();
        if (!actor || actor==sittingActor || actor==grip.actor ||
            (d<=outdoor::keepRadius && actor==musicSource)) continue;
        if ((parents&(1u<<i)) || !readyActor(i)) continue;
        farthest=d;
        victim=i;
    }
    bool drain=farthest>outdoor::keepRadius;
#ifdef OUTDOOR_SPARE_TRIAL
    if (drain && routing.spare && !entering && incoming &&
        view.refillAfterJump(layout.pieces[recordIndex[victim]],
                             __builtin_popcount(liveActors.occupied),actorLimit)) {
        routing.northReturn=!stream.visitorCount && layout.pieces[recordIndex[victim]].z<view.z;
        drain=false;
    }
#endif
    if (drain) {
        retire(victim,traces[victim].actor.load());
        untilPoll=incoming ? 1 : streamPoll;
        return;
    }
    if (!incoming) { loading=false; return; }
    const auto& request=layout.pieces[candidate];
    if (!outdoor::backed(request,inventory)) {
        layout.detach(candidate);
        stream.invalidate();
        dirty=true;
        event=Changed;
        return;
    }
    // A full registry skips poolStatus. Check the stage only when a
    // replacement is possible, before sacrificing a retained actor.
    const unsigned occupied=__builtin_popcount(liveActors.occupied);
    Event status=occupied>=actorLimit ? Full : poolStatus(
        replacement.matches(candidate,request.item),!request.support && (request.item>>16));
    if (status==Full && victim!=previewSlots && occupied>=outdoor::baselineSlots &&
        (!matches(0x952C48,arena.parent) ||
         !outdoor::roomOnStage(occupied,largestBlock(arena.parent))))
        status=LowMemory;
    if (status!=None) {
#ifdef OUTDOOR_HARDWARE32
        if (status==LowMemory && routing.extra) routing.recovering=true;
#endif
        const bool pressure=status==LowMemory || status==ModelFull || status==GraphicsFull || status==Full;
        if (pressure && status!=LowMemory && victim!=previewSlots) {
            // Never sacrifice a live piece for an occupied or blocked tile.
            const Event eligibleNow=restoreOne(candidate,inventory,player,true);
            if (eligibleNow==Listed) {
#ifdef OUTDOOR_HARDWARE32
                if (routing.lateTV && !routing.recovering && occupied==32 &&
                    layout.pieces[recordIndex[victim]].item!=request.item)
                    routing.replacement={candidate,request.item};
#endif
                retire(victim,traces[victim].actor.load());
                untilPoll=1;
                return;
            }
            stream.deferred.set(candidate);
            // The player or visitor queue took this footprint out of the
            // search. Check the next candidate before a tile change resets it.
            if (eligibleNow==Waiting && !stream.nearby.has(candidate)) untilPoll=1;
        }
        if (entering && status==WaitForActor) { untilPoll=1; return; }
        if (loading && pressure) event=status;
        loading=false;
        return;
    }
    const Event result=restoreOne(candidate,inventory,player);
#ifdef OUTDOOR_HARDWARE32
    if (result==Restored && request.support && !poolMethod)
        stream.rememberFit(candidate,liveActors);
#endif
    if (result==Waiting) {
        stream.deferred.set(candidate);
        untilPoll=(entering || !stream.nearby.has(candidate)) ? 1 : streamPoll;
        if (!entering) loading=false;
        return;
    }
    if (result!=Restored) stream.dormant.set(candidate);
    else untilPoll=entering || view.range(*incoming)<=6 ? 1 : streamPoll;
    if (entering && result==Stored) {
        if (storedAnnounced) return;
        storedAnnounced=true;
    }
    if ((loading && !restoreAnnounced) || result!=Restored) {
        if (result==Restored) restoreAnnounced=true;
        itemId=layout.pieces[candidate].item&65535;
        event=result;
    }
}
Event preview(u32 owner) {
    if (!inTown()) return Busy;
    if (loading) return Waiting;
    if (pickupCue.actor) return Busy;
    const u32 slot=*reinterpret_cast<u32*>(owner+0xCC);
    if (slot>=16) return Invalid;
    auto item=reinterpret_cast<const u32*(*)(u32,u32)>(gameSite(0x724098))(owner+0x1EC0,slot);
    u8 shape=0;
    if (!item || *item!=selected || eligible(item,&shape)!=Listed) return Invalid;
    const auto inventory=storage();
    if (!layout.key || layoutError || resident(inventory)!=layout.key) return LayoutBad;
    for (const auto& loan:loans)
        if (loan.owner && !loan.intact(inventory)) return Changed;
    if (!inventory.bag || inventory.bag->items[slot]!=selected ||
        inventory.bag->appearance[slot]) return Invalid;
    // A withdrawal may precede the next streaming sample. Do not reassign
    // that shelf while an inactive record still claims it.
    for (const auto& record:layout.pieces)
        if (record.item && !outdoor::backed(record,inventory)) return Changed;
    unsigned n=0;
    while (n<layoutSlots && layout.pieces[n].item) ++n;
    if (n==layoutSlots) return LayoutFull;
    const int shelf=inventory.available();
    if (shelf<0) return StorageFull;
    Event status=poolStatus();
    if (status!=None) return status;
    // Match FindPlaceOfPlayer. VapeCord GetRotation reads +0x2C (pitch).
    const u32 player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
    const u32 map=Game::GetCurrentMap();
    outdoor::Target pos{};
    if (!map || !facingCell(player,pos)) return Blocked;
    const u32 cell=origin.load();
    const acnl_outdoor::Map field{96,80,clearCell,reinterpret_cast<void*>(map)};
    size_t index;
    const float ground=*reinterpret_cast<const float*>(player+0x18);
    if (!(ground>=0 && ground<=248) || ground!=u8(ground)) return Blocked;
    const int base=previews.cells.slotAt(pos.x,pos.z);
    u8 support=0;
    // Only the request uses the wall model. The loan still owns selected.
    const u16 supportId=base>=0 ? u16(requests[base].item) : 0;
    const u32 model=placeMounts ? outdoor::panelModel(selected,supportId) : selected;
    bool mounting=false;
    if (placeMounts) {
        if (model!=selected) {
            if (eligible(&model,&shape)!=Listed) return Invalid;
            item=&model;
        }
        const auto mount=mountFor(item);
        // Dual-use pieces keep their ordinary form on tables and bare ground.
        const u16 required=mount.panel ? mount.panel :
            (supportId==0x2fe3 || supportId==0x2f3c ? outdoor::dualPanel(u16(selected)) : 0);
        if (required && required!=supportId)
            return required==0x2fe3 ? NeedSimplePanel : NeedGlassPartition;
        mounting=mount.panel!=0;
        if (mounting && !mount.fits(supportId,requests[base].rotation,pos.rotation)) return FacePanel;
    }
    if (base>=0) {
        const auto nBase=recordIndex[base];
        if (layout.pieces[nBase].height!=ground || !canSupport(base,item)) return Blocked;
        const auto& tableBounds=*previews.cells.get(base);
        if (!outdoor::findAnchor(*item,shape,pos.x,pos.z,pos.rotation,cell>>16,cell&65535,
                [&](const acnl_outdoor::Placement& area) {
                    return layout.fitsOn(nBase,tableBounds,area,surfaceShape);
                },pos.x,pos.z)) return mounting && layout.carries(nBase) ? PanelOccupied : Blocked;
        if (!previews.reserveTop(index)) return Full;
        support=nBase+1;
    } else {
        // Only report a person for a footprint that would otherwise fit.
        // Release rejected cells before searching the other side.
        bool person=false;
        if (!outdoor::findAnchor(*item,shape,pos.x,pos.z,pos.rotation,cell>>16,cell&65535,
                [&](const acnl_outdoor::Placement& bounds) {
                    if (!storedClear(bounds) || !levelFootprint(bounds,ground) ||
                        !previews.reserve(slot,bounds,field,index)) return false;
                    if (actorsClear(bounds,&person)) return true;
                    previews.release(index);
                    return false;
                },pos.x,pos.z)) return person ? PersonInWay : Blocked;
    }
    // PLACE_TYPE_DISPLAY starts the native throw and furniture growth states.
    const u32 actor=spawn(index,player,{*item,u8(pos.x),u8(pos.z),pos.rotation,u8(support!=0),1,{}});
    if (!actor) return Refused;
    if (!loans[index].store(inventory,slot,shelf,selected)) {
        reinterpret_cast<void(*)(u32)>(0x51FBA4)(actor);
        previews.release(index);
        return Invalid;
    }
    recordIndex[index]=n;
    stream.forgetGround(n);
    stream.dormant.clear(n);
    stream.invalidate();
    const auto param=parameters(&selected);
    pendingPower[index]=(param && outdoor::poseStates(param[17])) ? powerBudget : 0;
    reachOrder.display(n);
    layout.pieces[n]={selected,u8(pos.x),u8(pos.z),pos.rotation,u8(slot),u8(shelf),u8(ground),0,0,support};
    dirty=true;
    publishActor(index,actor);
    ++used;
    reinterpret_cast<void(*)(u32,u32)>(0x26DBFC)(owner+0x1EC0,slot);
    return Sent;
}
void putDown(u32 owner) {
    auto secondary=reinterpret_cast<u8*>(owner+0x1E9C);
    if (!choiceOwner || choiceOwner!=owner || !*secondary || Game::GetRoom()!=0)
        return HookContext::GetCurrent().OriginalFunction<void,u32>(owner);
    *secondary=0;
    choiceOwner=0;
    event.store(preview(owner));
    // Return to State_Main using the native pointer-to-member pair.
    reinterpret_cast<void(*)(u32,u32,u32)>(gameSite(0x8166C4))(owner+0xA4,0x19CC34,0);
}
}
void PrepareOutdoorMemory() {
#ifndef OUTDOOR_HARDWARE
    if (!System::IsCitra() || Process::GetTitleID()!=outdoor::eurWelcome) return;
#endif
    if (!edition.select(Process::GetTitleID(),matches)) { failures.record(0x6B1FFC,0,0); return; }
    const bool verified=profile();
    if (!requiredWord(0x7F2008,0x7B1C68) || !verified) return;
    memoryReady=outdoor::reserveModules(matches,[](u32 site,u32 value) { Process::Patch(site,value); });
}
void AddOutdoor(PluginMenu* menu) {
    menu->Callback(report);
    const bool accepted=memoryReady && profile() && outdoor::budgetReady(matches);
    // Optional on unverified revisions. Do not disable the entire profile.
    snowballTable=accepted && matches(0x225F28,0xE59F1028) &&
        matches(0x225F38,0xE59F101C) && matches(0x225F3C,0xE7910100) &&
        matches(0x225F58,0x9506A0) && matches(0x225F5C,0x997C30);
#ifndef OUTDOOR_WALL_TRIAL
    placeMounts=accepted && File::Exists("E:/Vapecord/OutdoorWalls.flag")==1;
#endif
#if defined(OUTDOOR_HARDWARE) || defined(OUTDOOR_CAPACITY_TRIAL) || defined(OUTDOOR_POOL_TRIAL)
#ifdef OUTDOOR_CAPACITY_TRIAL
    actorLimit=16;
#else
    const bool newer=System::IsNew3DS();
    actorLimit=newer ? 16 : 12;
#endif
    File config;
    char limit[4]={};
    if (File::Open(config,"E:/Vapecord/OutdoorLimit.txt",File::READ)==File::SUCCESS) {
        const auto n=config.GetSize();
        if (n && n<=sizeof(limit) && config.Read(limit,n)==File::SUCCESS)
            actorLimit=outdoor::testLimit(limit,n,actorLimit,previewSlots);
    }
#ifdef OUTDOOR_HARDWARE32
#ifdef OUTDOOR_POOL_TRIAL
    const bool requestPool=actorLimit>24;
#else
    const bool requestPool=actorLimit>24 && File::Exists("E:/Vapecord/OutdoorPool.flag")==1;
#endif
    poolMethod=accepted && requestPool ? outdoor::verifiedBitmap(edition.late,matches) : 0;
#endif
#ifdef OUTDOOR_SPARE_TRIAL
    const auto line=Utils::Format("Outdoor pool trial + spare | cap %u | profile %u\n",actorLimit,unsigned(accepted));
#elif defined(OUTDOOR_POOL_TRIAL)
    const auto line=Utils::Format("Outdoor pool trial | cap %u | profile %u\n",actorLimit,unsigned(accepted));
#elif defined(OUTDOOR_CAPACITY_TRIAL)
    const auto line=Utils::Format("Outdoor density trial | cap %u | profile %u\n",
                                  actorLimit,unsigned(accepted));
#else
#ifdef OUTDOOR_HARDWARE32
    constexpr auto prefix="Outdoor HW32";
#else
    constexpr auto prefix="Outdoor HW1";
#endif
    const auto& first=failures.entries[0];
    auto line=Utils::Format("%s | title %08X | %s | %s | cap %u | shifts %u/%u/%u | memory %u | profile %u | mismatch %08X expected %08X read %08X | walls %u\n",
        prefix,u32(Process::GetTitleID()),System::IsCitra() ? "emulator" : "hardware",
        newer ? "New" : "Old",actorLimit,edition.audio,edition.stats,edition.late,
        unsigned(memoryReady),unsigned(accepted),first.site,first.expected,first.observed,unsigned(placeMounts));
#ifdef OUTDOOR_HARDWARE32
    if (requestPool) line+=Utils::Format("Outdoor extra model pool | method %08X\n",poolMethod);
#endif
    for (unsigned i=1;i<failures.count;++i) {
        const auto& miss=failures.entries[i];
        line+=Utils::Format("Outdoor guard %u | mismatch %08X expected %08X read %08X\n",
            i+1,miss.site,miss.expected,miss.observed);
    }
#endif
    File log("E:/Vapecord/PlaceAnything.log",File::RWC|File::APPEND|File::SYNC);
    log.Write(line.data(),line.size());
#endif
    if (!accepted) { event=Unsupported; return; }
    renderDiagnostics=File::Exists("E:/Vapecord/TraceFurniture.flag")==1;
    recordHook.Initialize(0x53FCAC,reinterpret_cast<u32>(&recordInput)).SetFlags(USE_LR_TO_RETURN);
    benchLoopHook.Initialize(0x630A00,reinterpret_cast<u32>(&furnitureLoop)).SetFlags(USE_LR_TO_RETURN);
    chairInitHook.Initialize(0x18D108,reinterpret_cast<u32>(&chairAnimations)).SetFlags(USE_LR_TO_RETURN);
    chairLoopHook.Initialize(0x18D000,reinterpret_cast<u32>(&furnitureLoop)).SetFlags(USE_LR_TO_RETURN);
    frontClearHook.Initialize(0x4E4C24,reinterpret_cast<u32>(&seatBlocked)).SetFlags(USE_LR_TO_RETURN);
    leftClearHook.Initialize(0x4E4B4C,reinterpret_cast<u32>(&seatBlocked)).SetFlags(USE_LR_TO_RETURN);
    rightClearHook.Initialize(0x4E4EB4,reinterpret_cast<u32>(&seatBlocked)).SetFlags(USE_LR_TO_RETURN);
    chairExitHook.Initialize(0x4E4BC4,reinterpret_cast<u32>(&chairSpecialExit)).SetFlags(USE_LR_TO_RETURN);
    indoorParamsHook.Initialize(0x610F98,reinterpret_cast<u32>(&needIndoorParams)).SetFlags(USE_LR_TO_RETURN);
    seatOffsetHook.Initialize(gameSite(0x6E5218),reinterpret_cast<u32>(&seatOffset)).SetFlags(USE_LR_TO_RETURN);
    seatItemHook.Initialize(0x682D60,reinterpret_cast<u32>(&seatItem)).SetFlags(USE_LR_TO_RETURN);
    seatEffectHook.Initialize(0x67C71C,reinterpret_cast<u32>(&seatEffect)).SetFlags(USE_LR_TO_RETURN);
    bedLeftHook.Initialize(0x6575DC,reinterpret_cast<u32>(&bedExit<false>)).SetFlags(USE_LR_TO_RETURN);
    bedRightHook.Initialize(0x65764C,reinterpret_cast<u32>(&bedExit<true>)).SetFlags(USE_LR_TO_RETURN);
    bedInHook.Initialize(0x690E5C,reinterpret_cast<u32>(&useBedSoundTable)).SetFlags(USE_LR_TO_RETURN);
    bedOutHook.Initialize(0x6911B0,reinterpret_cast<u32>(&useBedSoundTable)).SetFlags(USE_LR_TO_RETURN);
    seatGridHook.InitializeForMitm(0x4E90F8,reinterpret_cast<u32>(&seatGrid));
    cornerExitHook.Initialize(0x4E4D60,reinterpret_cast<u32>(&cornerExit)).SetFlags(USE_LR_TO_RETURN);
    poseHook.Initialize(0x611E84,reinterpret_cast<u32>(&loadPose)).SetFlags(USE_LR_TO_RETURN);
    lightHook.Initialize(0x1908D8,reinterpret_cast<u32>(&lightPath)).SetFlags(USE_LR_TO_RETURN);
#ifdef OUTDOOR_LIGHT_TRIAL
    secondPointHook.Initialize(0x1908FC,reinterpret_cast<u32>(&createPoints)).SetFlags(USE_LR_TO_RETURN);
#endif
    lightUpdateHook.Initialize(0x2AE1E0,reinterpret_cast<u32>(&lightUpdate)).SetFlags(USE_LR_TO_RETURN);
    lightDrawHook.Initialize(0x2AE0B8,reinterpret_cast<u32>(&lightDraw)).SetFlags(USE_LR_TO_RETURN);
    musicUpdateHook.Initialize(0x693924,reinterpret_cast<u32>(&musicUpdate)).SetFlags(USE_LR_TO_RETURN);
    musicExitHook.Initialize(0x69124C,reinterpret_cast<u32>(&musicExit)).SetFlags(USE_LR_TO_RETURN);
    effectHook.Initialize(0x2FF020,reinterpret_cast<u32>(&loadSequence)).SetFlags(USE_LR_TO_RETURN);
    clearSoundHook.Initialize(0x2BD0F8,reinterpret_cast<u32>(&clearStageAudio)).SetFlags(USE_LR_TO_RETURN);
    groupHook.Initialize(gameSite(0x6B1FFC),reinterpret_cast<u32>(&stageAudioGroup)).SetFlags(USE_LR_TO_RETURN);
    soundHook.Initialize(0x611968,reinterpret_cast<u32>(&soundSetup)).SetFlags(USE_LR_TO_RETURN);
    shortResetHook.InitializeForMitm(0x4E7508,reinterpret_cast<u32>(&shortResetAnimation));
    resetHook.InitializeForMitm(0x4E7A14,reinterpret_cast<u32>(&resetAnimation));
    startSaveHook.Initialize(0x5CCE70,reinterpret_cast<u32>(&startGarden)).SetFlags(USE_LR_TO_RETURN);
    prepareHook.Initialize(0x608660,reinterpret_cast<u32>(&prepareCommit)).SetFlags(USE_LR_TO_RETURN);
    prepareNetHook.Initialize(0x609C64,reinterpret_cast<u32>(&prepareCommit)).SetFlags(USE_LR_TO_RETURN);
    commitHook.Initialize(0x60908C,reinterpret_cast<u32>(&committed)).SetFlags(USE_LR_TO_RETURN);
    drawPlayerHook.Initialize(0x68C4FC,reinterpret_cast<u32>(&drawFurniturePlayer)).SetFlags(USE_LR_TO_RETURN);
    drawExchangeHook.Initialize(0x68C524,reinterpret_cast<u32>(&drawFurniturePlayer)).SetFlags(USE_LR_TO_RETURN);
    inputHook.InitializeForMitm(0x68CF20,reinterpret_cast<u32>(&input));
    pickupYawHook.Initialize(0x678438,reinterpret_cast<u32>(&turnOnPickup)).SetFlags(USE_LR_TO_RETURN);
    digHook.Initialize(0x66389C,reinterpret_cast<u32>(&digRequest)).SetFlags(USE_LR_TO_RETURN);
    toolHook.Initialize(0x67BB9C,reinterpret_cast<u32>(&toolPress)).SetFlags(USE_LR_TO_RETURN);
    pressHook.Initialize(0x67BA58,reinterpret_cast<u32>(&press)).SetFlags(USE_LR_TO_RETURN);
    unloadHook.Initialize(0x691228,reinterpret_cast<u32>(&unload)).SetFlags(USE_LR_TO_RETURN);
    pickupHook.Initialize(0x677D5C,reinterpret_cast<u32>(&pickup)).SetFlags(USE_LR_TO_RETURN);
    throwHook.Initialize(0x571D50,reinterpret_cast<u32>(&throwItem)).SetFlags(USE_LR_TO_RETURN);
    attachmentHook.Initialize(0x5704B4,reinterpret_cast<u32>(&attachmentMatrix)).SetFlags(USE_LR_TO_RETURN);
    matrixHook.Initialize(0x570578,reinterpret_cast<u32>(&modelMatrix)).SetFlags(USE_LR_TO_RETURN);
    loadHook.Initialize(0x6A4C84,reinterpret_cast<u32>(&loadModule)).SetFlags(USE_LR_TO_RETURN);
    moduleHook.Initialize(0x6A4944,reinterpret_cast<u32>(&moduleInfo)).SetFlags(USE_LR_TO_RETURN);
    buildHook.Initialize(0x5B4778,reinterpret_cast<u32>(&buildStage)).SetFlags(USE_LR_TO_RETURN);
    pullSoundHook.Initialize(0x571554,reinterpret_cast<u32>(&slideSound)).SetFlags(USE_LR_TO_RETURN);
    pushSoundHook.Initialize(0x57171C,reinterpret_cast<u32>(&slideSound)).SetFlags(USE_LR_TO_RETURN);
    npcWalkHook.Initialize(gameSite(0x6E9E4C),reinterpret_cast<u32>(&walkArrival)).SetFlags(USE_LR_TO_RETURN);
    graphicsAHook.Initialize(0x69043C,reinterpret_cast<u32>(&makeGraphics<0>)).SetFlags(USE_LR_TO_RETURN);
    graphicsBHook.Initialize(0x6905DC,reinterpret_cast<u32>(&makeGraphics<1>)).SetFlags(USE_LR_TO_RETURN);
    workHook.Initialize(0x690278,reinterpret_cast<u32>(&initWork)).SetFlags(USE_LR_TO_RETURN);
    bankHook.Initialize(0x690324,reinterpret_cast<u32>(&makeBank)).SetFlags(USE_LR_TO_RETURN);
    finalizerHook.InitializeForMitm(0x690EA4,reinterpret_cast<u32>(&finishBanks));
    capacityHook.Initialize(0x690268,reinterpret_cast<u32>(&capacity)).SetFlags(USE_LR_TO_RETURN);
    fieldHook.Initialize(0x68FA38,reinterpret_cast<u32>(&fieldForFurniture)).SetFlags(USE_LR_TO_RETURN);
    actionHook.InitializeForMitm(0x19ADE0,reinterpret_cast<u32>(&putDown));
    labelHook.Initialize(0x19C490,reinterpret_cast<u32>(&setChoice)).SetFlags(USE_LR_TO_RETURN);
    choiceHook.Initialize(0x19C07C,reinterpret_cast<u32>(&offer)).SetFlags(USE_LR_TO_RETURN);
    mapExitHook.Initialize(0x2B2AFC,reinterpret_cast<u32>(&mapFinished)).SetFlags(USE_LR_TO_RETURN);
    loopHook.Initialize(0x2D2A48,reinterpret_cast<u32>(&holdLoop)).SetFlags(USE_LR_TO_RETURN);
    ftrStartHook.Initialize(0x2C5410,reinterpret_cast<u32>(&startFurnitureAudio)).SetFlags(USE_LR_TO_RETURN);
    ftrUpdateHook.Initialize(0x2C54FC,reinterpret_cast<u32>(&furnitureAudio)).SetFlags(USE_LR_TO_RETURN);
    instStartHook.Initialize(0x324370,reinterpret_cast<u32>(&startFurnitureAudio)).SetFlags(USE_LR_TO_RETURN);
    instUpdateHook.Initialize(0x324458,reinterpret_cast<u32>(&furnitureAudio)).SetFlags(USE_LR_TO_RETURN);
    // The shared programme handle projects the nearest TV separately
    // from its switch sound. Use the same listener as furniture updates.
    tvAudioHook.Initialize(0x3439D8,reinterpret_cast<u32>(&updateTelevision)).SetFlags(USE_LR_TO_RETURN);
    stereoStartHook.Initialize(0x32CF94,reinterpret_cast<u32>(&furnitureAudio)).SetFlags(USE_LR_TO_RETURN);
    stereoUpdateHook.Initialize(0x32D088,reinterpret_cast<u32>(&stereoAudio)).SetFlags(USE_LR_TO_RETURN);
    orgelStartHook.Initialize(0x32D194,reinterpret_cast<u32>(&startFurnitureAudio)).SetFlags(USE_LR_TO_RETURN);
    orgelUpdateHook.Initialize(0x32D2B4,reinterpret_cast<u32>(&furnitureAudio)).SetFlags(USE_LR_TO_RETURN);
    Hook* hooks[]={&mapExitHook,&loopHook,&ftrStartHook,&ftrUpdateHook,&instStartHook,&instUpdateHook,&tvAudioHook,&stereoStartHook,&stereoUpdateHook,&orgelStartHook,&orgelUpdateHook,
                   &pushSoundHook,&pullSoundHook,&npcWalkHook,&graphicsAHook,&graphicsBHook,&workHook,&finalizerHook,&bankHook,&indoorParamsHook,&seatOffsetHook,&seatItemHook,&seatGridHook,&bedLeftHook,&bedRightHook,&bedInHook,&bedOutHook,&seatEffectHook,&frontClearHook,&leftClearHook,&rightClearHook,&cornerExitHook,&chairExitHook,&chairInitHook,&chairLoopHook,&benchLoopHook,&recordHook,&poseHook,&lightHook,&lightUpdateHook,&lightDrawHook,
#ifdef OUTDOOR_LIGHT_TRIAL
                   &secondPointHook,
#endif
                   &drawPlayerHook,&drawExchangeHook,&effectHook,&clearSoundHook,&groupHook,&musicUpdateHook,&musicExitHook,&soundHook,&inputHook,&pressHook,&digHook,&toolHook,&pickupYawHook,&unloadHook,&pickupHook,&throwHook,&attachmentHook,&matrixHook,&fieldHook,&capacityHook,&loadHook,&moduleHook,&buildHook,
                   &actionHook,&labelHook,&choiceHook,&shortResetHook,&resetHook,&startSaveHook,&prepareHook,&prepareNetHook,&commitHook};
    unsigned installed=0;
    for (auto hook:hooks) {
        if (hook->Enable()!=HookResult::Success) {
            while (installed) hooks[--installed]->Disable();
            event=Failed;
            return;
        }
        ++installed;
    }
    OSD::Run(drawRecords);
    event=Supported;
}
}
