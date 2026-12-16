// Test overlay only. Run in a disposable EUR WA profile. Never save a fixture.
namespace comparison {
struct Case { u16 index, item; u8 kind, shape; bool tap; };
constexpr Case cases[] = {
@CASES@
};
constexpr unsigned room = @ROOM@;
constexpr unsigned delayFrames = room ? 32 : 6;
constexpr bool followUp = @FOLLOW@;
constexpr unsigned count = sizeof(cases)/sizeof(Case);
constexpr const char* path = "E:/Vapecord/@LOG@.log";
bool armed=false, stopped=false, active=false, menuSeen=false;
unsigned index=0, age=0, warm=0, inputAge=0, initial=0, hits=0, cue=0, action=0;
u32 actor=0;
bool changed=false;

void emit(const std::string& message) {
    const auto& t=cases[index];
    auto line=Utils::Format("%u %04X %u %u %u ",t.index,t.item,t.kind,t.shape,t.tap)+message+"\n";
    File file(path,File::RWC|File::APPEND);
    if (!file.IsOpen() || file.Write(line.data(),line.size())!=File::SUCCESS) stopped=true;
}

// Arm only after the isolated profile has been marked before boot.
void prepare() {
    if (armed || stopped || !layout.key) return;
    if (!System::IsCitra() || Game::GetGameMode()!=Game::OFFLINE ||
        File::Exists("E:/Vapecord/DisposableComparison.flag")!=1 ||
        File::Exists(path)!=0) { stopped=true; return; }
    armed=true;
    for (auto& piece:layout.pieces) piece={};
}

// Called by the existing touch reader. A is held for five polls.
// Menu/seat recovery uses B or the stick, never a confirm or save command.
void pad(outdoor::PadSample& sample) {
    if (!armed || stopped || !inputAge || Game::GetRoom()!=room) return;
    unsigned tick=inputAge++;
    if (Game::BaseInvPointer()) menuSeen=true;
    u32 key=0;
    if (tick<=5) key=1;
    else if (followUp && tick>=72 && tick<800) {
        auto player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
        if (player) {
            const auto act=*reinterpret_cast<u8*>(player+0x1A9);
            if (act==124 && tick%36<13) sample.stick=u32(u16(room?-150:150))<<16;
            else if (tick%36<5 && (act!=6 || Game::BaseInvPointer() || tick<77)) key=2;
        }
    }
    static u32 previous=0;
    sample.held|=key;
    sample.pressed|=key&~previous;
    sample.released|=previous&~key;
    previous=key;
}

__attribute__((noinline)) void step(u32 player) {
    if (!armed || stopped || !player || index>=count || Game::IsRoomLoading() ||
        Game::GetRoom()!=room || Game::GetGameMode()!=Game::OFFLINE ||
        player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0)) return;
    const auto& t=cases[index];
    const auto act=*reinterpret_cast<const u8*>(player+0x1A9);
    auto xyz=reinterpret_cast<float*>(player+0x14);
    const auto yaw=*reinterpret_cast<const u16*>(player+0x2E);
    if (!active) {
        if (Game::BaseInvPointer() || act!=6 || (!room && loading)) return;
        if (++age<10) return;
        // Do not interpret an input facing an old fixture as a match.
        const int x=room?272:2096, z=room?431:2144;
        const s16 angle=s16(yaw-(room?0x8000:0));
        if (xyz[0]<x-5 || xyz[0]>x+5 || xyz[2]<z-6 || xyz[2]>z+6 ||
            angle<-0x1000 || angle>0x1000) return;
        age=warm=hits=cue=action=inputAge=0;
        menuSeen=changed=false;
        emit("begin");
        if (stopped) return;
        if (room) {
            static Arg request;
            request={t.item,8,u8(t.shape>=2?11:12),0,0,0,{}};
            actor=reinterpret_cast<u32(*)(const Arg*)>(factory)(&request);
            if (!actor) { emit("refused"); ++index; return; }
        } else {
            auto inv=storage();
            if (!inv.dresser || used.load() || layout.key!=resident(inv)) { stopped=true; return; }
            auto& p=layout.pieces[0];
            p={t.item,65,u8(t.shape==4?69:68),0,10,178,112,0,0,0};
            inv.dresser[p.shelf]=t.item;
            dormant=restoreIndex=0;
        }
        active=true;
        return;
    }
    if (!room) actor=traces[0].actor.load();
    if (!actor || !registered(actor) || *reinterpret_cast<u16*>(actor+0x5E4)!=t.item ||
        *reinterpret_cast<u8*>(actor+0x5F8)!=2 || (!room && !readyActor(0))) {
        if (++warm>180) { emit("timeout"); stopped=true; }
        return;
    }
    ++age;
    const unsigned offset=t.kind==8?0x83C:t.kind==42?0x8DC:0x834;
    auto bytes=reinterpret_cast<const u8*>(actor);
    u32 audio=*reinterpret_cast<const u32*>(actor+0x300);
    u32 handle=audio?*reinterpret_cast<const u32*>(audio+76):0;
    u32 sound=audio?*reinterpret_cast<const u32*>(audio+84):0;
    if (age==delayFrames) {
        initial=bytes[offset];
        auto pos=reinterpret_cast<const float*>(actor+0x14);
        const u32 vt=*reinterpret_cast<const u32*>(actor);
        emit(Utils::Format("ready %u %X %X %X %u %d %d %X %d %d", initial,vt,
            *reinterpret_cast<const u32*>(vt+0x98),sound,handle!=0,
            int(xyz[0]),int(xyz[2]),yaw,int(pos[0]),int(pos[2])));
        if (t.tap) inputAge=1;
    }
    if (age>delayFrames) {
        if (handle) ++hits;
        if (sound && sound!=~0u) cue=sound;
        if (act!=6) action=act;
        if (bytes[offset]!=initial) changed=true;
    }
    if (age<delayFrames+(t.tap?48:9)) return;
    if (Game::BaseInvPointer() || panel.visible || act!=6) {
        if (age>delayFrames+400) { emit("busy"); stopped=true; }
        return;
    }
    inputAge=0;
    emit(Utils::Format("end %u %X %u %u %u %u %u",bytes[offset],cue,hits,
        menuSeen?999:action,changed,room?0:layout.pieces[0].power,bytes[0x7A3]));
    if (room) reinterpret_cast<void(*)(u32)>(0x51FBA4)(actor);
    else { retire(0,actor); layout.pieces[0]={}; }
    actor=age=0;
    active=false;
    ++index;
}
}
