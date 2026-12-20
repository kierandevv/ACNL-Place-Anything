// Private EUR WA Azahar experiment. The engine creates, schedules and
// tears down both processes. Never allocate one per piece of furniture.
Hook secondPointHook;
// The first callback scans both groups. Route the manual event only
// after grouping, so switching one point cannot restart its neighbour.
struct TrialSwitches {
    u32 tap=0, fluorescent=0;
    outdoor::LampSwitchFade fades[2]{};
    float shades[2]{};

    void route(unsigned index,u32 before,u32 after) {
        if (tap && ((!before && after==tap) || (!after && before==tap))) {
            fades[index].tap=tap;
            fades[index].fluorescent=fluorescent;
            shades[index]=0.f;
        }
    }
} lampFade;

struct LightPair {
    u32 first=0, second=0;
    outdoor::LampTransition transition;
    outdoor::NearestLamp pending;
    outdoor::LampGroups groups;
    float exposure=1.f;
    unsigned exposureSteps=0;

    bool owns(u32 light) const {
        return light && (light==first || light==second) && matches(pointInstance,second);
    }
} lightPair;

u32 createPoints(u32 type,u32 manager,u32 arg,u32 kind) {
    const auto create=reinterpret_cast<u32(*)(u32,u32,u32,u32)>(0x529374);
    const auto primary=create(type,manager,arg,kind);
    u32 heap;
    if (!primary || !ownLight || !terrainLight || !System::IsCitra() ||
        Process::GetTitleID()!=outdoor::eurWelcome || !Process::Read32(0x952C48,heap) ||
        largestBlock(heap)<=0x20000) return primary;
    const auto extra=create(type,manager,arg,kind);
    if (!extra) return primary;
    lightPair.first=primary;
    lightPair.second=extra;
    const auto vt=*reinterpret_cast<const u32*>(extra);
    const auto enable=*reinterpret_cast<const u32*>(vt+0x44);
    reinterpret_cast<void(*)(u32,bool)>(enable)(extra,true);
    return primary;
}
