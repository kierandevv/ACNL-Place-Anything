#include "core/game_api/Game.hpp"
#include "core/HUD.hpp"
#include "placement.hpp"
#include "pocket.hpp"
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
                   NoManager, Full, Invalid, Sent, Refused, Limit, Large, Wall };
const char* messages[] = {
    "", "Pocket Display enabled", "Unsupported game or emulator", "Hook conflict",
    "Display available", "Clear the tile ahead", "Offline town only",
    "Furniture pool unavailable", "No actor headroom", "Selection changed",
    "Actor requested. Item kept.", "Game declined actor", "Restart for another preview",
    "Large furniture pending", "Wall furniture pending"
};
std::atomic<u32> event{None}, itemId{0}, blocks{0}, blockBytes{0}, used{0};
void report() {
    u32 code=event.exchange(None);
    if (!code) return;
    auto text=Utils::Format("%s | item %04X | slots %u/%u | block %u\n",
        messages[code], itemId.load(), used.load(), blocks.load(), blockBytes.load());
    File file("E:/Vapecord/PlaceAnything.log",File::RWC|File::APPEND|File::SYNC);
    file.Write(text.data(),text.size());
    HUD::Notify(messages[code]);
}

bool matches(u32 address,u32 value) {
    u32 observed;
    return Process::Read32(address,observed) && observed==value;
}
bool profile() {
    return System::IsCitra() && Process::GetTitleID()==0x0004000000198F00ULL &&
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
    u32 mgr,size,count,buffer;
    if (!Process::Read32(manager,mgr) || !Process::Read32(pool,size) ||
        !Process::Read32(pool+4,count) || !Process::Read32(pool+8,buffer)) return NoManager;
    blocks=count;
    blockBytes=size;
    if (!mgr || !buffer || count!=38 || size!=2944) return NoManager;
    u32 occupied=0;
    for (u32 i=0;i<count;++i) {
        u32 entry;
        if (!Process::Read32(table+4*i,entry)) return NoManager;
        occupied+=entry!=0;
    }
    used=occupied;
    if (occupied+4>=count) return Full;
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
    attempted=true;
    // Same game thread as indoor PlaceFurniture. No inventory clear or field write.
    return reinterpret_cast<u32(*)(const Arg*)>(factory)(&request) ? Sent : Refused;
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
void AddOutdoor(PluginMenu* menu) {
    menu->Callback(report);
    if (!profile()) { event=Unsupported; return; }
    actionHook.InitializeForMitm(0x19ADE0,reinterpret_cast<u32>(&putDown));
    labelHook.Initialize(0x19C490,reinterpret_cast<u32>(&setChoice)).SetFlags(USE_LR_TO_RETURN);
    choiceHook.Initialize(0x19C07C,reinterpret_cast<u32>(&offer)).SetFlags(USE_LR_TO_RETURN);
    if (actionHook.Enable()!=HookResult::Success || labelHook.Enable()!=HookResult::Success ||
        choiceHook.Enable()!=HookResult::Success) {
        if (labelHook.IsEnabled()) labelHook.Disable();
        if (actionHook.IsEnabled()) actionHook.Disable();
        event=Failed;
        return;
    }
    event=Supported;
}
}
