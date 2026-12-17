// Diagnostic build only. Use a single target seat in an isolated offline room.
// No file calls during entry, sitting or standing. Discard overlong trials.
namespace seat_trace {
struct Frame {
    u64 tick;
    u32 room, item, action, clip, frame, cue, handle, joints;
    float phase, matrices[8][12], pose[5][3];
    u32 secondCue, secondHandle;
};
static_assert(sizeof(Frame)==496, "Unexpected seat trace layout");
static Frame samples[400];
static unsigned count;
static u32 target;

static bool supported() {
    return matches(0x2C5450,0xE280204C) && matches(0x2C5454,0xE590004C) &&
           matches(0x2C545C,0x159030B0) && matches(0x2C5470,0xE5922004) &&
           matches(0x2C5478,0x159220B0) && matches(0x4ECB44,0xE92D4070) && matches(0x57022C,0xE59012D0) &&
           matches(0x70A7B0,0xE3520000) && matches(0x745958,0xE5940220) &&
           matches(0x745960,0xE5911018) && matches(0x745968,0xE5900004);
}

static void joints(Frame& row,u32 actor,u32 node) {
    // The captain's seat has material animation only.
    if (!*reinterpret_cast<const u32*>(actor+0x2D0)) return;
    const auto model=*reinterpret_cast<const u32*>(node+4);
    if (!model) return;
    const auto rig=*reinterpret_cast<const u32*>(model+0x220);
    if (!rig) return;
    const auto methods=*reinterpret_cast<const u32*>(rig);
    if (!methods) return;
    const auto method=*reinterpret_cast<const u32*>(methods+0x18);
    if (!method) return;
    const auto table=reinterpret_cast<const u32*(*)(u32)>(method)(rig);
    if (!table || !table[1]) return;
    row.joints=reinterpret_cast<u32(*)(u32)>(0x4ECB44)(node);
    if (row.joints>8) return;
    const auto matrix=reinterpret_cast<const float*>(table[1]);
    for (unsigned j=0;j<row.joints;++j)
        for (unsigned k=0;k<12;++k) row.matrices[j][k]=matrix[j*16+k];
}

__attribute__((noinline)) void sample(u32 actor,u32 node) {
    const auto item=*reinterpret_cast<const u16*>(actor+0x5E4);
    if (item!=0x2F8D && item!=0x2C71 && item!=0x2B42 && item!=0x2E51) return;
    const auto player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
    if (!player || Game::IsRoomLoading() || Game::GetGameMode()!=Game::OFFLINE) {
        count=target=0;
        return;
    }
    const auto action=*reinterpret_cast<const u8*>(player+0x1A9);
    const auto frame=*reinterpret_cast<const u32*>(player+0x153C);
    if (action==123 && !frame) {
        const auto pos=reinterpret_cast<const float*>(player+0x14);
        const auto seat=reinterpret_cast<const float*>(actor+0x14);
        const float dx=seat[0]-pos[0],dz=seat[2]-pos[2];
        if (dx*dx+dz*dz>32.f*32.f || !supported()) return;
        target=actor;
        count=0;
    }
    if (actor!=target) return;
    if (action<123 || action>126) {
        if (count && samples[count-1].action==126) {
            File out("E:/Vapecord/SeatTrace2.bin",File::RWC|File::APPEND);
            const u32 header[]={0x32544153,count}; // SAT2, then number of frames
            if (out.IsOpen() && out.Write(header,sizeof(header))==0)
                out.Write(samples,count*sizeof(Frame));
        }
        count=target=0;
        return;
    }
    if (count>=400) {
        count=target=0;
        return;
    }
    Frame& row=samples[count++];
    row={};
    row.tick=svcGetSystemTick();
    row.item=item;
    row.room=Game::GetRoom();
    row.action=action;
    row.clip=*reinterpret_cast<const u16*>(player+0x5E2);
    row.frame=frame;
    const auto sound=*reinterpret_cast<const u32*>(actor+0x300);
    if (sound) {
        // Match the game's two-slot query. The cached cue at +0x54
        // can outlive playback and does not identify both voices.
        row.handle=*reinterpret_cast<const u32*>(sound+0x4C);
        row.secondHandle=*reinterpret_cast<const u32*>(sound+0x50);
        if (row.handle) row.cue=*reinterpret_cast<const u32*>(row.handle+0xB0);
        if (row.secondHandle) row.secondCue=*reinterpret_cast<const u32*>(row.secondHandle+0xB0);
    }
    using Phase=float (__attribute__((pcs("aapcs-vfp"))) *)(u32);
    row.phase=reinterpret_cast<Phase>(0x57022C)(actor);
    using Bone=bool(*)(u32,float*,int,int);
    for (unsigned j=0;j<5;++j) {
        const auto bone=*reinterpret_cast<const int*>(player+0x250+(j?j+1:0)*4);
        if (!reinterpret_cast<Bone>(0x70A7B0)(player+0x1B4,row.pose[j],bone,0)) {
            count=target=0;
            return;
        }
    }
    joints(row,actor,node);
}
}
