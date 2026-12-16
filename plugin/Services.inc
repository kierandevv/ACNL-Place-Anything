// Included in the private Outdoor namespace. Keep all native calls on the
// game thread. The plugin menu thread only consumes status notifications.
Hook musicUpdateHook, musicExitHook;
u32 chestPlayer=0;
u32 musicInstance=0, musicSource=0;
unsigned currentSong=outdoor::noSong;

bool menuIdle() {
    return reinterpret_cast<bool(*)()>(0x6D18A0)();
}

void openChest(u32 player) {
    if (chestPlayer || !menuIdle() ||
        !reinterpret_cast<u32(*)(u32,bool)>(0x5C43E0)(1,true)) {
        event=Busy;
        return;
    }
    chestPlayer=player;
    const bool opened=reinterpret_cast<bool(*)()>(0x6D201C)();
    event=opened ? StorageOpened : Declined;
}

void finishChest() {
    if (!chestPlayer || !menuIdle()) return;
    const u32 player=chestPlayer;
    chestPlayer=0;
    if (inTown() && player==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) &&
        *reinterpret_cast<const u8*>(player+0x1A9)==15)
        reinterpret_cast<void(*)(bool)>(0x5C616C)(false);
}

// The native update locates the sound source through the game's actor
// table. Its indices are independent of the three outdoor preview slots.
bool musicActive() {
    return musicInstance && *reinterpret_cast<const u32*>(0x94D558)==musicInstance;
}
// The extension supplies instrument banks, while three shared sequences
// belong to the house group. Queue one native request at a time on heap 4.
void loadEffects() {
    if (!soundQueue || !soundStage || !matches(0x952CA4,soundStage)) return;
    const u32 loader=*reinterpret_cast<const u32*>(0x94CD20);
    if (!loader || reinterpret_cast<bool(*)(u32,u32)>(0x71CF7C)(loader,4)) return;
    effectHeap=*reinterpret_cast<const u32*>(loader+0x24);
    if (soundQueue<=3) {
        reinterpret_cast<int(*)(u32,u32,u32)>(0x2BCF14)(loader,outdoor::effects[soundQueue-1],4);
        ++soundQueue;
    } else { soundQueue=0; effectHeap=0; }
}
bool musicUpdate() {
    if (soundQueue) loadEffects();
    finishChest();
    return musicActive() || reinterpret_cast<bool(*)()>(0x692FB0)();
}
bool musicExit() {
    effectHeap=0;
    soundQueue=0;
    const bool active=musicActive();
    musicInstance=musicSource=chestPlayer=0;
    currentSong=outdoor::noSong;
    return active || reinterpret_cast<bool(*)()>(0x692FB0)();
}

bool startMusicService() {
    if (musicActive()) return *reinterpret_cast<const u8*>(musicInstance+0x18)!=0;
    const u32 heap=*reinterpret_cast<const u32*>(0x952C48);
    if (!soundStage || !matches(0x952CA4,soundStage) || !matches(0x94D558,0) ||
        *reinterpret_cast<const u8*>(0x94E455) || largestBlock(heap)<0x6000) return false;
    reinterpret_cast<void(*)()>(0x58CD78)();
    musicInstance=*reinterpret_cast<const u32*>(0x94D558);
    if (!musicInstance) {
        reinterpret_cast<void(*)()>(0x58CDA0)();
        return false;
    }
    reinterpret_cast<void(*)()>(0x58CD50)();
    return *reinterpret_cast<const u8*>(musicInstance+0x18)!=0;
}

void stopStereo(u32 actor) {
    if (actor!=musicSource || !musicActive()) return;
    const u32 mgr=*reinterpret_cast<const u32*>(manager);
    if (mgr) {
        reinterpret_cast<void(*)(u32,int)>(0x3313A8)(mgr+0x71C,0);
        *reinterpret_cast<int*>(mgr+0x850)=-1;
        *reinterpret_cast<int*>(mgr+0x854)=-1;
    }
    musicSource=0;
    currentSong=outdoor::noSong;
}

void playStereo(unsigned slot,u32 actor,unsigned resume=0) {
    const auto inv=storage();
    const u32 mgr=*reinterpret_cast<const u32*>(manager);
    if (!mgr || !inv.bag || !layout.key || resident(inv)!=layout.key) return;
    auto library=reinterpret_cast<const uint32_t*>(reinterpret_cast<u32>(inv.bag)-0x6BD0+0x8F9C);
    if (resume && (!outdoor::registeredSong(library,resume-1) || musicSource)) return;
    const unsigned song=resume ? resume-1 : outdoor::nextSong(library,currentSong);
    if (song==outdoor::noSong) {
        const bool playing=musicSource!=0;
        if (playing) {
            stopStereo(musicSource);
            for (auto& record:layout.pieces) record.song=0;
            dirty=true;
        }
        event=playing ? MusicOff : NoRecords;
        return;
    }
    const auto entries=reinterpret_cast<const u32*>(table);
    unsigned index=0;
    while (index<38 && entries[index]!=actor) ++index;
    if (index==38 || !startMusicService()) { event=MusicBusy; return; }
    if (musicSource) stopStereo(musicSource);
    *reinterpret_cast<u32*>(mgr+0x850)=index;
    *reinterpret_cast<u32*>(mgr+0x854)=song;
    reinterpret_cast<void(*)(u32,u32)>(0x331414)(mgr+0x71C,song);
    currentSong=song;
    musicSource=actor;
    if (!resume) {
        for (auto& record:layout.pieces) record.song=0;
        layout.pieces[recordIndex[slot]].song=song+1;
        dirty=true;
    }
    event=MusicOn;
}

// The native instrument normally registers its chord tracker during
// indoor initialization. Outdoors the service may only exist on first A.
void playNote(u32 actor) {
    const u32 base=tvTable.load()-0x2ACD4;
    u32 audio=0,vt=0,info=0,sound=0;
    if (!furnitureLinked() || !matches(actor,base+0x28D64) ||
        !matches(base+0x28D64+0x98,base+0xE4A4) ||
        !Process::Read32(actor+0x300,audio) || !audio || !Process::Read32(audio,vt) ||
        !matches(vt+0x74,0x32C00C) || !matches(vt+0x78,0x32C0A0) ||
        !Process::Read32(audio+0x84,info) || !info || !Process::Read32(info,sound) ||
        !sound || !startMusicService()) { event=MusicBusy; return; }
    reinterpret_cast<void(*)(u32)>(0x32C00C)(audio);
    if (!matches(audio+0xA0,musicInstance+0x244)) { event=MusicBusy; return; }
    const u8 note=reinterpret_cast<u8(*)(u32)>(0x32C0A0)(audio);
    actionState=note;
    event=matches(audio+0xA4,0) ? MusicBusy : Note;
}
