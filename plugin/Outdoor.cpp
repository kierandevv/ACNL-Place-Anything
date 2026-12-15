#include "core/game_api/Game.hpp"
#include "placement.hpp"
#include <atomic>

namespace CTRPluginFramework {
namespace {
constexpr u32 calc = 0x693838, create = 0x68FFC4;
constexpr u32 manager = 0x94F320, pool = 0x98AF24, table = 0x9C7A14;
constexpr u32 stage = 0x95733A;
constexpr u32 labChair = 0x2B42;
Hook tick;
Clock deadline;
enum State : u32 { Idle, Pending, Running, Rejected, Requested, Cancelled };
std::atomic<u32> state{Idle};
static_assert(std::atomic<u32>::is_always_lock_free);
struct Arg {
    u32 item;
    u8 x, z, rotation, layer, type, padding[3];
};
static_assert(sizeof(Arg) == 12);
Arg chair{};
u32 expectedManager, expectedMap;
acnl_outdoor::Registry<1> records;

bool matches(u32 address, u32 value) {
    u32 observed;
    return Process::Read32(address, observed) && observed == value;
}
bool profile() {
    return Process::GetTitleID() == 0x0004000000198F00ULL &&
        matches(create, 0xE92D40F8) && matches(create+12, 0xE5907004) &&
        matches(0x690070, 0xEBFBAD25) && matches(0x690078, manager-4) &&
        matches(0x690564, pool) && matches(0x4E9720, table) &&
        matches(0x2F73B8, stage-2) && matches(0x88919C, 38) &&
        matches(calc+8, 0xE2804E41) && (tick.IsEnabled() || matches(calc, 0xE92D40F0));
}
struct Snapshot { u32 mgr, size, count, buffer, used; u8 room; };
bool inspect(Snapshot& s) {
    if (!profile() || !Process::Read8(stage,s.room) ||
        !Process::Read32(manager,s.mgr) || !Process::Read32(pool,s.size) ||
        !Process::Read32(pool+4,s.count) || !Process::Read32(pool+8,s.buffer) ||
        s.count > 50) return false;
    s.used = 0;
    for (u32 i=0; i<s.count; ++i) {
        u32 entry;
        if (!Process::Read32(table+i*4,entry)) return false;
        s.used += entry != 0;
    }
    return true;
}
bool ready(const Snapshot& s) {
    return s.room == 0 && s.mgr && s.buffer && s.size == 2944 &&
        s.count == 38 && s.used + 4 < s.count &&
        !Game::IsRoomLoading() && !Game::IsGameSaving() &&
        Game::GetGameMode() == Game::OFFLINE && Game::GetOnlinePlayerCount() == 0;
}
bool empty(void*, uint16_t x, uint16_t z) {
    auto item = Game::GetItemAtWorldCoords(x,z,expectedMap);
    return item && item->ID == 0x7FFE && Game::GetLockedSpotIndex(x,z,0) == 0xFFFFFFFF;
}
// Run once on the manager's game thread. Never call the actor factory from the menu.
u32 onCalc(u32 self) {
    u32 expected = Pending;
    if (state.load() == Pending && state.compare_exchange_strong(expected, Running)) {
        Snapshot s{};
        u32 result = Cancelled;
        u32 x=0,z=0;
        if (deadline.GetElapsedTime() < Seconds(15) && self == expectedManager &&
            inspect(s) && ready(s) && s.mgr == self && Game::GetCurrentMap() == expectedMap &&
            PlayerClass::GetInstance()->GetWorldCoords(&x,&z) && x+1 == chair.x &&
            z == chair.z && empty(nullptr,chair.x,chair.z)) {
            using CreateActor = u32 (*)(const Arg*);
            result = reinterpret_cast<CreateActor>(create)(&chair) ? Requested : Rejected;
        }
        state.store(result);
    }
    return HookContext::GetCurrent().OriginalFunction<u32,u32>(self);
}
void outdoor(MenuEntry*) {
    Snapshot s{};
    if (!inspect(s)) {
        MessageBox("Place Anything", "Unsupported code or unavailable pool.")();
        return;
    }
    const char* labels[] = {"Ready","Waiting for manager","Running","Factory returned null",
                            "Actor requested","Cancelled"};
    u32 pending = Pending;
    if (state.load() == Pending && deadline.GetElapsedTime() >= Seconds(15))
        state.compare_exchange_strong(pending, Cancelled);
    auto status = state.load();
    auto summary = Utils::Format("Stage %02X   Manager %08X\nSlots %u/%u   Block %u B\n%s",
        unsigned(s.room),s.mgr,s.used,s.count,s.size,labels[status]);
    if (status != Idle || !System::IsCitra() || !ready(s)) {
        MessageBox("Place Anything", summary)();
        return;
    }
    u32 x=0,z=0;
    expectedManager = s.mgr;
    expectedMap = Game::GetCurrentMap();
    if (!expectedMap || !PlayerClass::GetInstance()->GetWorldCoords(&x,&z) ||
        x<16 || x>=94 || z<16 || z>=80 || !empty(nullptr,x+1,z)) {
        MessageBox("Place Anything", summary+"\nNeed a clear tile to the east.")();
        return;
    }
    if (!MessageBox("Experimental chair",summary+"\nTry one lab chair one tile east?\nMay crash. Use a test town only.\nQuit without saving.",DialogType::DialogYesNo)()) return;
    const acnl_outdoor::Map map{96,80,empty,nullptr};
    size_t slot = 0;
    if (records.place({labChair,u16(x+1),u16(z),1,1,0},map,slot) != acnl_outdoor::Result::ok)
        return;
    chair = {labChair,u8(x+1),u8(z),0,0,0,{}};
    tick.InitializeForMitm(calc,reinterpret_cast<u32>(&onCalc));
    if (tick.Enable() != HookResult::Success) {
        records.remove(slot);
        MessageBox("Furniture update hook unavailable.")();
        return;
    }
    deadline.Restart();
    state.store(Pending);
}
}
void AddOutdoor(PluginMenu* menu) {
    if (Process::GetTitleID() == 0x0004000000198F00ULL)
        menu->Append(new MenuEntry("Place Anything - lab", nullptr, outdoor));
}
}
