// Private EUR WA Azahar experiment. The engine creates, schedules and
// tears down both processes. Never allocate one per piece of furniture.
Hook secondPointHook;
// The first callback scans both groups. Route the manual event only
// after grouping, so switching one point cannot restart its neighbour.
struct TrialSwitches {
    u32 tap=0, fluorescent=0;
    outdoor::LampSwitchFade fades[2]{};
    float shades[2]{};
    outdoor::LampSamples pending;
    bool stopping[2]{};

    // With both points occupied, a dark fluorescent startup must not
    // move a neighbour's light. Include it on the update after the
    // first visible shade sample, bounded like the independent fade.
    void beginScan(bool busy) {
        // A tap on another fixture must not release a waiting slot.
        pending.begin(busy && fluorescent ? tap : 0,fluorescent);
    }

    bool visible(unsigned slot,bool lit,u32 actor) {
        if (!lit || !(pending.active&(1u<<slot))) return lit;
        const float previous=pending.sample(slot,true,*reinterpret_cast<const float*>(actor+0x770));
        return previous>0.f;
    }

    void route(unsigned index,u32 before,u32 after) {
        if (tap && ((!before && after==tap) || (!after && before==tap))) {
            // If interrupted during startup, keep the last submitted
            // sample and full tint for the shorter remaining decay.
            stopping[index]=!after && fades[index].follows(tap);
            if (stopping[index]) return;
            fades[index].tap=tap;
            fades[index].fluorescent=fluorescent;
            shades[index]=0.f;
        }
    }

    bool apply(unsigned index,u32 before,u32 after,float* color,float& end,u8& on) {
        auto& fade=fades[index];
        if (fade.tap && fade.tap==fade.fluorescent) {
            for (unsigned i=0;i<3;++i) {
                fade.prior[i]=color[i];
                fade.prior[i+3]=color[i+4];
            }
        }
        if (after) stopping[index]=false;
        if (stopping[index]) {
            const float gain=fade.submitted;
            on=gain>0.f;
            end=on ? 90.f : 0.f;
            for (unsigned i=0;i<3;++i) {
                color[i]=gain*fade.prior[i];
                color[i+4]=gain*fade.prior[i+3];
            }
            if (!on) { fade.source=0; stopping[index]=false; }
            fade.submitted=gain>.2f ? gain-.2f : 0.f;
            return true;
        }
        return fade.apply(before,after,color,end,on,shades[index]);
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
