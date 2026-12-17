// Optional Azahar diagnostic. The game thread takes one tick sample per
// local input update. Only the plugin callback writes completed windows.
namespace benchmark {
constexpr unsigned samples=180;
struct Window {
    u32 magic=0x32425041, count=samples, active=0, slots=previewSlots;
    u32 stage=0, models=0, clock=268123480, reserved=0;
    u32 free[2]{},largest[2]{};
    u32 ticks[samples]{};
} window;
static_assert(sizeof(Window)==(12+samples)*4,"Benchmark format");
std::atomic<bool> ready{false};
u64 last=0;
unsigned index=0;

void reset() { index=0; last=0; }

void sample(u32 player) {
    if (ready.load(std::memory_order_acquire)) return;
    if (loading || !arena.heap || !player || !inTown() || Game::BaseInvPointer() ||
        player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0)) {
        reset();
        return;
    }
    // The game can retain retiring table entries after a dresser batch
    // change. Exclude those intervals from steady actor counts.
    const u32 count=__builtin_popcount(liveActors.occupied);
    if (count!=used.load()) { reset(); return; }
    const u64 now=svcGetSystemTick();
    if (!last || count!=window.active || now<=last || now-last>0xffffffffULL) {
        window.slots=actorLimit;
        window.active=count;
        index=0;
    } else {
        window.ticks[index++]=u32(now-last);
    }
    last=now;
    if (index!=samples) return;
    reset();
    if (!matches(manager,arena.owner) || !matches(0x952C48,arena.parent) ||
        !matches(arena.owner+outdoor::firstAllocator+4,arena.heap)) return;
    window.stage=largestBlock(arena.parent);
    window.models=largestBlock(arena.heap);
    for (unsigned area=0;area<2;++area) {
        if (!graphicsSpace(area,window.largest[area]) || !matches(0x906028,gameSite(0x74FAE8))) return;
        window.free[area]=reinterpret_cast<u32(*)(u32)>(gameSite(0x74FAE8))(graphics[area].heap);
    }
    ready.store(true,std::memory_order_release);
}
void flush() {
    if (!ready.load(std::memory_order_acquire)) return;
    File file("E:/Vapecord/FurnitureBench.bin",File::RWC|File::APPEND);
    if (file.IsOpen()) file.Write(&window,sizeof(window));
    ready.store(false,std::memory_order_release);
}
}
