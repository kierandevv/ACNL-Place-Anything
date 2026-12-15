#include "core/game_api/Game.hpp"
#include "core/HUD.hpp"
#include "placement.hpp"
#include "pocket.hpp"
#include "stage.hpp"
#include "render.hpp"
#include "module.hpp"
#include <atomic>

namespace CTRPluginFramework {
namespace {
Hook choiceHook, labelHook, actionHook;
constexpr u32 factory=0x68FFC4, manager=0x94F320, pool=0x98AF24, table=0x9C7A14;
struct Arg { u32 item; u8 x,z,rotation,layer,type,padding[3]; };
static_assert(sizeof(Arg)==12);
Arg request{};
acnl_outdoor::Registry<1> records;
u32 choiceOwner=0, selected=0;
bool attempted=false;

enum Event : u32 { None, Supported, Unsupported, Failed, Listed, Blocked, Busy,
                   NoManager, Full, Invalid, Sent, Refused, Limit, Large, Wall, Unreadable, WrongSize, NoBuffer, Unready, NotLinked };
const char* messages[] = {
    "", "Pocket Display enabled", "Unsupported game or emulator", "Hook conflict",
    "Display available", "Clear the tile ahead", "Offline town only",
    "Furniture pool unavailable", "No actor headroom", "Selection changed",
    "Actor requested. Item kept.", "Game declined actor", "Restart for another preview",
    "Large furniture pending", "Wall furniture pending",
    "Pool read failed", "Unexpected pool size", "Pool allocation failed", "Town setup incomplete", "Furniture module not linked"
};
std::atomic<u32> event{None}, itemId{0}, blocks{0}, blockBytes{0}, used{0};
bool matches(u32 address,u32 value) {
    u32 observed;
    return Process::Read32(address,observed) && observed==value;
}
using outdoor::StageInfo;
using outdoor::Command;
using outdoor::previewSlots;
Hook loadHook, moduleHook, buildHook, capacityHook, fieldHook;
std::atomic<u32> progress{0}, managerPtr{0}, poolPtr{0};
std::atomic<u32> tvTable{0}, tvMethod{0}, netSpace{0}, dllSpace{0}, route{0};
enum Step : u32 { ModuleRequested=1, ManagerRequested=2, Sized=4, ScanSkipped=8,
                  LayoutMismatch=16, ModeSkipped=32, MissingModule=64 };

Hook matrixHook, scaleHook, drawHook;
using outdoor::Transform;
using outdoor::Scale;
struct PreviewTrace {
    std::atomic<u32> actor{0}, matrices{0}, draws{0}, scales{0}, lifts{0}, resets{0};
    std::atomic<u32> node{0}, flags{0};
    std::atomic<int> x{0}, y{0}, z{0}, sx{0}, sy{0}, sz{0}, bodyY{0};
    float ground=0, playerY=0;
} trace;

bool isPreview(u32 actor) {
    return actor && actor==trace.actor.load() && (progress.load()&15)==15 &&
        *reinterpret_cast<const u32*>(actor+0x5E4)==request.item;
}

// Intercept only the main furniture model, after the game builds its 3x4
// matrix. Never write actor position, collision, shadow or map data.
void modelMatrix(u32 node,const Transform* source) {
    auto original=reinterpret_cast<void(*)(u32,const Transform*)>(0x4EDB98);
    u32 actor=node-0x1B4;
    if (!isPreview(actor)) return original(node,source);
    Transform local=*source;
    if (trace.matrices.load()<180) {
        trace.x=outdoor::fixed(local.m[3]);
        trace.y=outdoor::fixed(local.m[7]);
        trace.z=outdoor::fixed(local.m[11]);
        trace.bodyY=outdoor::fixed(*reinterpret_cast<const float*>(actor+0x18));
        trace.node=*reinterpret_cast<const u32*>(node+4);
        ++trace.matrices;
    }
    if (outdoor::alignFloor(local,trace.ground,trace.playerY)) {
        if (trace.lifts.load()<180) ++trace.lifts;
        return original(node,&local);
    }
    original(node,source);
}
void modelScale(u32 node,const Scale* source) {
    auto original=reinterpret_cast<void(*)(u32,const Scale*)>(0x4EDAB8);
    if (!isPreview(node-0x1B4)) return original(node,source);
    if (trace.scales.load()<180) {
        trace.sx=outdoor::fixed(source->x);
        trace.sy=outdoor::fixed(source->y);
        trace.sz=outdoor::fixed(source->z);
        ++trace.scales;
    }
    // Allow the initial appearance animation before correcting a zero scale.
    if (trace.scales.load()>30 && outdoor::collapsed(*source)) {
        const Scale normal{1,1,1};
        if (trace.resets.load()<180) ++trace.resets;
        return original(node,&normal);
    }
    original(node,source);
}
void drawPosition(u32 actor,float* out) {
    reinterpret_cast<void(*)(u32,float*)>(0x57361C)(actor,out);
    if (isPreview(actor) && trace.draws.load()<180) {
        trace.flags=*reinterpret_cast<const u16*>(actor+0x764);
        ++trace.draws;
    }
}
void reportRender() {
    static u32 frames=0;
    const u32 actor=trace.actor.load();
    if (!actor || frames>=150) return;
    ++frames;
    if (frames!=15 && frames!=60 && frames!=150) return;
    auto text=Utils::Format("Render %u actor %08X model %08X flags %04X | matrices %u draws %u scales %u | xyz %d %d %d bodyY %d ground %d playerY %d | scale %d %d %d | lifts %u resets %u\n",
        frames,actor,trace.node.load(),trace.flags.load(),trace.matrices.load(),
        trace.draws.load(),trace.scales.load(),trace.x.load(),trace.y.load(),trace.z.load(),
        trace.bodyY.load(),outdoor::fixed(trace.ground),outdoor::fixed(trace.playerY),
        trace.sx.load(),trace.sy.load(),trace.sz.load(),trace.lifts.load(),trace.resets.load());
    File file("E:/Vapecord/PlaceAnything.log",File::RWC|File::APPEND|File::SYNC);
    file.Write(text.data(),text.size());
}

// The caller at 6A4944 reads only Info::modules. Keep every other stage
// lookup untouched, including the village field and transition data.
const StageInfo* moduleInfo(u32 stage) {
    auto info=reinterpret_cast<const StageInfo*(*)(u32)>(0x5B47F0)(stage);
    static StageInfo village;
    trace.actor.store(0);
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
    bool valid=Process::Read32(outdoor::tvImport,ptr) && outdoor::linkedTable(ptr) &&
        Process::Read32(ptr+8,method) && outdoor::linkedMethod(method);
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

u32 capacity(u32 stage) {
    if (stage==0 && (progress.load()&ManagerRequested)) {
        progress.fetch_or(Sized);
        return previewSlots;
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

void report() {
    reportRender();
    u32 code=event.exchange(None);
    if (!code) return;
    auto text=Utils::Format("%s | item %04X | slots %u/%u | block %u | setup %02X | manager %08X | buffer %08X | route %u | DLL %X net %X | TV %08X fn %08X\n",
        messages[code], itemId.load(), used.load(), blocks.load(), blockBytes.load(),
        progress.load(),managerPtr.load(),poolPtr.load(),
        route.load(),dllSpace.load(),netSpace.load(),tvTable.load(),tvMethod.load());
    File file("E:/Vapecord/PlaceAnything.log",File::RWC|File::APPEND|File::SYNC);
    file.Write(text.data(),text.size());
    HUD::Notify(messages[code]);
}

bool profile() {
    return System::IsCitra() && Process::GetTitleID()==0x0004000000198F00ULL &&
        matches(0x570578,0xEBFDF586) && matches(0x570574,0xE2840F6D) &&
        matches(0x56EE04,0xEBFDFB2B) && matches(0x56EDFC,0xE2841FBB) &&
        matches(0x57510C,0xEBFFF942) && matches(0x573E7C,0xEB054742) &&
        matches(0x6A4C84,0xEBFB1606) && matches(0x6A4C68,0xE5972004) &&
        matches(0x56A2F8,0xE58420CC) && matches(0x7F1FC4,0xE59FC03C) &&
        matches(0x956404,0x7F1FA0) && matches(0x5206A0,0xE12FFF33) &&
        matches(0x6A4944,0xEBFC3FA9) && matches(0x6A4948,0xE5908010) &&
        matches(0x5B4778,0xEBFFFCA9) && matches(0x690268,0xEBFC98AE) &&
        matches(0x68FA38,0xEB0057C1) && matches(0x95735C,outdoor::villageInfo) &&
        matches(0x88B534,0x95B690) && matches(0x88B538,1) &&
        matches(0x95B690,0x928590) && matches(0x928590,0x727446) &&
        matches(0x88B524,0x90000) && matches(0x88B528,0xAC2AC0) &&
        matches(0x19C07C,0xEB034A03) && matches(0x19C490,0xEB112001) &&
        matches(0x19ADE0,0xE92D4070) && matches(0x19EE88,0xE350002A) &&
        matches(0x19AE0C,0xEB1624A1) && matches(0x84A3DC,0x19CC34) &&
        matches(0x8166C4,0xE92D47F0) && matches(0x19C09C,0xE3A02016) &&
        matches(0x19C0C4,0xE3A02031) && matches(0x19C0AC,0xE3A0002A) &&
        matches(factory,0xE92D40F8) && matches(0x690070,0xEBFBAD25) &&
        matches(0x690078,manager-4) && matches(0x690564,pool) &&
        matches(0x4E9720,table) && matches(0x88919C,38);
}
bool inTown() {
    return Game::GetRoom()==0 && !Game::IsRoomLoading() && !Game::IsGameSaving() &&
           Game::GetGameMode()==Game::OFFLINE && Game::GetOnlinePlayerCount()==0;
}
Event eligible(const u32* item) {
    if (!item || (*item&0xffff)<0x29DF || (*item&0xffff)>0x30CB) return Invalid;
    if (!reinterpret_cast<u32(*)(const u32*)>(0x30B798)(item)) return Invalid;
    if (reinterpret_cast<u32(*)(const u32*)>(0x303C5C)(item)) return Wall;
    auto param=reinterpret_cast<const u8*(*)(const u32*)>(0x53589C)(item);
    if (!param) return Invalid;
    return (param[0x17]&15)>1 ? Large : Listed;
}
// Replace only the pocket menu's two-choice predicate. The game constructs
// both translated rows and its own Cancel entry, with no extra array writes.
u32 offer(u32 window,const u32* item) {
    choiceOwner=0;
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
bool clearCell(void* map,uint16_t x,uint16_t z) {
    auto item=Game::GetItemAtWorldCoords(x,z,reinterpret_cast<u32>(map));
    return item && item->ID==0x7FFE && Game::GetLockedSpotIndex(x,z,0)==0xFFFFFFFF;
}
Event preview(u32 owner) {
    if (!inTown()) return Busy;
    if (attempted) return Limit;
    const u32 slot=*reinterpret_cast<u32*>(owner+0xCC);
    if (slot>=16) return Invalid;
    auto item=reinterpret_cast<const u32*(*)(u32,u32)>(0x724098)(owner+0x1EC0,slot);
    if (!item || *item!=selected || eligible(item)!=Listed) return Invalid;
    blocks=blockBytes=used=managerPtr=poolPtr=0;
    u32 mgr,size,count,buffer;
    if (!Process::Read32(manager,mgr) || !Process::Read32(pool,size) ||
        !Process::Read32(pool+4,count) || !Process::Read32(pool+8,buffer)) return Unreadable;
    managerPtr=mgr;
    poolPtr=buffer;
    blocks=count;
    blockBytes=size;
    if (!furnitureLinked()) return NotLinked;
    if (!mgr) return NoManager;
    if ((progress.load()&15)!=15) return Unready;
    if (!buffer) return NoBuffer;
    if (count!=previewSlots || size!=2944) return WrongSize;
    u32 occupied=0;
    for (u32 i=0;i<38;++i) {
        u32 entry;
        if (!Process::Read32(table+4*i,entry)) return Unreadable;
        occupied+=entry!=0;
    }
    used=occupied;
    if (occupied+1>=count) return Full;
    auto player=PlayerClass::GetInstance();
    u32 x,z,map=Game::GetCurrentMap();
    if (!map || !player->GetWorldCoords(&x,&z) || x>=96 || z>=80) return Blocked;
    auto pos=outdoor::front(x,z,player->GetRotation());
    if (pos.x<16 || pos.z<16 || pos.x>=96 || pos.z>=80) return Blocked;
    const acnl_outdoor::Map field{96,80,clearCell,reinterpret_cast<void*>(map)};
    size_t index;
    if (records.place({*item,u16(pos.x),u16(pos.z),1,1,pos.rotation},field,index)
        !=acnl_outdoor::Result::ok) return Blocked;
    request={*item,u8(pos.x),u8(pos.z),pos.rotation,0,0,{}};
    const float* coords=player->GetCoordinates();
    trace.playerY=coords ? coords[1] : -1000.0f;
    trace.ground=reinterpret_cast<float(*)(u32,u32,u32)>(0x6C5B8C)(pos.x,pos.z,0);
    attempted=true;
    // Same game thread as indoor PlaceFurniture. No inventory clear or field write.
    const u32 actor=reinterpret_cast<u32(*)(const Arg*)>(factory)(&request);
    trace.actor.store(actor);
    return actor ? Sent : Refused;
}
void putDown(u32 owner) {
    auto secondary=reinterpret_cast<u8*>(owner+0x1E9C);
    if (!choiceOwner || choiceOwner!=owner || !*secondary || Game::GetRoom()!=0)
        return HookContext::GetCurrent().OriginalFunction<void,u32>(owner);
    *secondary=0;
    choiceOwner=0;
    event.store(preview(owner));
    // Return to State_Main using the native pointer-to-member pair.
    reinterpret_cast<void(*)(u32,u32,u32)>(0x8166C4)(owner+0xA4,0x19CC34,0);
}
}
void PrepareOutdoorMemory() {
    if (!profile()) return;
    outdoor::reserveModules(matches,[](u32 site,u32 value) { Process::Patch(site,value); });
}
void AddOutdoor(PluginMenu* menu) {
    menu->Callback(report);
    if (!profile()) { event=Unsupported; return; }
    matrixHook.Initialize(0x570578,reinterpret_cast<u32>(&modelMatrix)).SetFlags(USE_LR_TO_RETURN);
    scaleHook.Initialize(0x56EE04,reinterpret_cast<u32>(&modelScale)).SetFlags(USE_LR_TO_RETURN);
    drawHook.Initialize(0x57510C,reinterpret_cast<u32>(&drawPosition)).SetFlags(USE_LR_TO_RETURN);
    loadHook.Initialize(0x6A4C84,reinterpret_cast<u32>(&loadModule)).SetFlags(USE_LR_TO_RETURN);
    moduleHook.Initialize(0x6A4944,reinterpret_cast<u32>(&moduleInfo)).SetFlags(USE_LR_TO_RETURN);
    buildHook.Initialize(0x5B4778,reinterpret_cast<u32>(&buildStage)).SetFlags(USE_LR_TO_RETURN);
    capacityHook.Initialize(0x690268,reinterpret_cast<u32>(&capacity)).SetFlags(USE_LR_TO_RETURN);
    fieldHook.Initialize(0x68FA38,reinterpret_cast<u32>(&fieldForFurniture)).SetFlags(USE_LR_TO_RETURN);
    actionHook.InitializeForMitm(0x19ADE0,reinterpret_cast<u32>(&putDown));
    labelHook.Initialize(0x19C490,reinterpret_cast<u32>(&setChoice)).SetFlags(USE_LR_TO_RETURN);
    choiceHook.Initialize(0x19C07C,reinterpret_cast<u32>(&offer)).SetFlags(USE_LR_TO_RETURN);
    Hook* hooks[]={&matrixHook,&scaleHook,&drawHook,&fieldHook,&capacityHook,&loadHook,&moduleHook,&buildHook,
                   &actionHook,&labelHook,&choiceHook};
    unsigned installed=0;
    for (auto hook:hooks) {
        if (hook->Enable()!=HookResult::Success) {
            while (installed) hooks[--installed]->Disable();
            event=Failed;
            return;
        }
        ++installed;
    }
    event=Supported;
}
}
