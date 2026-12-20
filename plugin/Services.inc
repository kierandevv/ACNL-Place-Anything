// Included in the private Outdoor namespace. Keep all native calls on the
// game thread. The plugin menu thread only consumes status notifications.
Hook musicUpdateHook, musicExitHook;
u32 chestPlayer=0;
u8 drawerFrame=6;
// A silent tabletop note can leave the next selector in the hand pose.
// Keep the one-shot request separate from the short return to idle.
u32 selectorReach=0,reachReturn=0;
bool returningGrip=false;
void queueReachReturn(u32 player,bool sustained=false) {
    reachReturn=player;
    returningGrip=sustained;
}
void returnFromReach(u32 player,bool sustained);
outdoor::SongChoice songChoice{};
bool selectingSong=false;
uint32_t* songLibrary(outdoor::Storage s) {
    return s.bag ? reinterpret_cast<uint32_t*>(reinterpret_cast<u32>(s.bag)-0x6BD0+0x8F9C) : nullptr;
}
u32 musicInstance=0, musicSource=0;
bool stereoFadeChanged=false,tailHeightChanged=false;
unsigned currentSong=outdoor::noSong;
// The track persists in the layout. Shuffle mode lasts for this session.
u32 shuffleResident=0;
unsigned shuffleRecord=outdoor::layoutSlots;
bool shuffling() { return shuffleResident && shuffleResident==layout.key; }

bool menuIdle() {
    return reinterpret_cast<bool(*)()>(gameSite(0x6D18A0))();
}

unsigned chestSlot=previewSlots;
u32 chestActor=0;
bool drawerClip(u32 player,u16 id,bool waiting,bool closing,unsigned reachFrame=6);
outdoor::DrawerMotion drawer{};
unsigned drawerAge=0,drawerDelay=0;
bool drawerClosing=false,drawerPending=false;

bool requestStorage() {
    return reinterpret_cast<bool(*)()>(gameSite(0x6D201C))();
}

bool closeIdleMap() {
    auto request=reinterpret_cast<volatile u8*>(0x94FD25);
    if (*request!=2) return false;
    *request=0;
    return true;
}

bool binClosedMap=false;
void prepareBinMap() {
    if (!binClosedMap && menuIdle()) binClosedMap=closeIdleMap();
}

bool binBusy(unsigned kind,u32 actor) {
    return kind==76 && outdoor::compacting(kind,*reinterpret_cast<const u8*>(actor+0x834));
}

// The four-state dresser method is specific to this ModuleFtr build.
bool drawerPose(unsigned slot,u32 actor,bool opening) {
    if (!actor || slot>=previewSlots || readyActor(slot)!=actor || !furnitureLinked()) return false;
    const u32 base=tvTable.load()-0x2ACD4;
    const u32 vt=base+0x24478, method=base+0x1164;
    if (!matches(actor,vt) || !matches(vt+0x98,method) ||
        !matches(method,0xE92D4070) || !matches(method+0x10,0xE3540004) ||
        !matches(method+0x50,0x15C54834)) return false;
    const auto state=*reinterpret_cast<const u8*>(actor+0x834);
    const int target=outdoor::drawerTarget(state,opening);
    if (target<0) return false;
    // The standing service runs after furniture updates. Supply the
    // first native step once, on entry to opening or closing only.
    // ModuleFtr uses channel mask 31 and -10 to retain the clip speed.
    if (!reinterpret_cast<bool(*)(u32,u32,int,int)>(method)(actor,target,-1,-1)) return false;
    reinterpret_cast<bool(*)(u32,u32,float)>(gameSite(0x570320))(actor,0x1F,-10.f);
    return true;
}

bool enterStanding(u32 player,bool continuing,bool preservePose);
bool drawerContinues=false;
void openStorage(u32 player,unsigned slot,u32 actor,bool continuing) {
    if (chestPlayer || !menuIdle() ||
        !enterStanding(player,continuing,true)) {
        event=Busy;
        return;
    }
    selectorReach=0;
    chestPlayer=player;
    drawerContinues=continuing;
    const auto param=parameters(&requests[slot].item);
    const unsigned kind=param ? param[17] : 0;
    // Requesting storage also starts the master fade. Let the opening
    // cue run until the hand reaches its hold pose, even on short clips.
    drawer=outdoor::drawerMotion(kind);
    drawerPending=drawer.frames!=0;
    if (!drawerPending && !requestStorage()) {
        event=Declined;
        return;
    }
    // Start the normal map close with the short drawer. UpdateMap
    // consumes request 0. Leave pending transitions and map flags alone.
    if (kind==23 || kind==26) closeIdleMap();
    chestSlot=slot;
    chestActor=actor;
    drawerAge=0;
    drawerDelay=0;
    drawerClosing=false;
    event=StorageOpened;
}

// Only one resident service can own the standing pose. The engine runs
// the dialogue, advances its timer and owns the item selection UI.
struct SpecialService {
    // Consoles and the manual embed a secondary message interface. Keep the two header
    // words and all fourteen method slots, including the text callbacks.
    u32 dialogue[16]{}, original=0;
    u32 interface() const { return reinterpret_cast<u32>(dialogue+2); }
    void detach() {
        if (original && actor && matches(actor+0x12C,interface()))
            *reinterpret_cast<u32*>(actor+0x12C)=original;
        original=0;
    }
    u32 actor=0;
    unsigned slot=0,kind=0;
    outdoor::Disposal selection{};
    unsigned startDelay=0;
    bool ending=false,pickerPending=false;

    void beginEffect() const {
        if (outdoor::disposal(kind)) {
            reinterpret_cast<void(*)(u32)>(0x5719D4)(actor);
        } else {
            signal(4);
            if (outdoor::fortune(kind)) phase(1);
        }
    }

    bool valid() const {
        if (!actor || slot>=previewSlots || readyActor(slot)!=actor || !furnitureLinked()) return false;
        const auto inv=storage();
        if (!layout.key || resident(inv)!=layout.key || !loans[slot].intact(inv)) return false;
        const u32 base=tvTable.load()-0x2ACD4;
        if (outdoor::consoleGame(kind)) {
            const bool handheld=kind==79;
            const u32 vt=base+(handheld?0x29A94:0x2A790);
            const u32 script=vt+(handheld?0x26C:0x270);
            const u32 query=base+(handheld?0x21B3C:0x21DC4);
            const u32 method=base+(handheld?0x1DB54:0x6198);
            const u32 callback=base+(handheld?0x16F38:0x18CA8);
            return matches(actor,vt) && matches(vt+0x50,callback) &&
                matches(callback,0xE92D4070) && matches(callback+0x10,0xE59030F0) &&
                matches(vt+0x98,method) && matches(method,0xE92D4070) &&
                matches(method+0x10,handheld?0xE3540004:0xE3540002) &&
                matches(method+0x50,0x15C54834) && matches(script-8,0xFFFFFED4) &&
                matches(script+12,query) && matches(query,0xE92D40F8) &&
                matches(query+4,0xE2405F4B) &&
                matches(actor+0x12C,original?interface():script);
        }
        if (outdoor::scripted(kind)) {
            const u32 table=base+(kind==56?0x2AF68:kind==83?0x28FF8:0x29550);
            const u32 signal=base+(kind==56?0x1D720:kind==83?0xEB10:0x167D0);
            // Reject an incompatible animation method before starting a
            // script that would wait indefinitely for it to finish.
            if (kind==83) {
                const u32 script=base+0x29274,query=base+0x218B0;
                if (!matches(script-8,0xFFFFFED4) || !matches(script+12,query) ||
                    !matches(query,0xE2400F4B) || !matches(query+4,0xEAFFB64D) ||
                    !matches(actor+0x12C,original?interface():script)) return false;
            }
            if (kind==84) {
                const u32 method=base+0x6D18;
                if (!matches(table+0x98,method) || !matches(method,0xE92D4070) ||
                    !matches(method+0x10,0xE3540002) || !matches(method+0x50,0x15C54834))
                    return false;
            }
            return matches(actor,table) && matches(table+0x50,signal) &&
                matches(signal,0xE92D4070) && matches(signal+0x10,0xE59030F0);
        }
        const bool trash=outdoor::disposal(kind);
        const u32 vt=base+(trash?0x278B4:0x285A0);
        const u32 method=base+(trash?0x9E3C:0xD7CC);
        return matches(actor,vt) && matches(vt+0x98,method) &&
            matches(method,0xE92D4070) &&
            matches(method+0x10,trash?0xE3540003:0xE3540006) &&
            matches(method+0x50,trash?0x15C54834:0x15C54838) &&
            (trash || matches(vt+0x50,base+0xDB30));
    }

    bool phase(unsigned state) const {
        const auto method=*reinterpret_cast<const u32*>(*reinterpret_cast<const u32*>(actor)+0x98);
        return reinterpret_cast<bool(*)(u32,u32,int,int)>(method)(actor,state,-1,-1);
    }

    void signal(unsigned code) const {
        const auto callback=*reinterpret_cast<const u32*>(*reinterpret_cast<const u32*>(actor)+0x50);
        reinterpret_cast<void(*)(u32,u32)>(callback)(actor,code);
    }
} special;

// A missing system reader can leave the game waiting indefinitely.
// Probe only on manual use and retain the town description on failure.
bool readerInstalled() {
    u16 version=0;
    return R_SUCCEEDED(APT_GetAppletProgramInfo(APPID_INSTRUCTION_MANUAL,0x11,&version)) &&
        version!=0;
}

// Let the native script handle all choices, checks and stage transitions.
// Answer only its own-room question once, on the selected town actor.
u32 serviceRoomQuery(u32 self,u32* answer,u32 message) {
    const auto query=*reinterpret_cast<const u32*>(special.original+12);
    const auto result=reinterpret_cast<u32(*)(u32,u32*,u32)>(query)(self,answer,message);
    const auto command=*reinterpret_cast<const u32*>(message+4);
    if (self==special.actor+0x12C && command &&
        *reinterpret_cast<const u16*>(command+10)==(special.kind==83?0x61:0x62)) {
        special.detach();
        if (result==1 && answer && *answer==1 &&
            !*reinterpret_cast<const u32*>(command+4) && inTown() && special.valid())
            *answer=0;
    }
    return result;
}

unsigned consoleState() {
    return *reinterpret_cast<const u8*>(special.actor+(special.kind==79?0x840:0x8DC));
}

// The scripts wait for their own clips. Leave completion flags to the game.
bool serviceAnimation(u32 actor,u32 next) {
    if (!actor || special.actor!=actor || !chestPlayer || !inTown()) return false;
    if (special.kind==84) {
        if (next!=1 || *reinterpret_cast<const u8*>(actor+0x840)!=1) return false;
    } else if (!outdoor::consoleGame(special.kind) ||
               !outdoor::consolePhase(special.kind,consoleState(),next)) return false;
    return special.valid() && special.phase(next);
}

// The town map and its list share an exit animation. Advance the
// paired controllers only during these short services. Native code
// still unbinds the layout and releases the menu request.
Hook mapExitHook;
bool mapFinished(u32 map) {
    const auto done=reinterpret_cast<bool(*)(u32)>(gameSite(0x74FDCC));
    const auto step=reinterpret_cast<void(*)(u32)>(0x569074);
    unsigned extra=0;
    if (binClosedMap) extra=5;
    else if (chestPlayer && chestActor && drawer.clip==159 && drawerPending && drawerAge==2) extra=3;
    for (unsigned i=0;i<extra && !done(map);++i) {
        step(map);
        step(map+0x19C);
    }
    return done(map);
}

void startSpecial(u32 player,unsigned slot,u32 actor,unsigned kind) {
    if (chestPlayer || !menuIdle() || !inTown() || binBusy(kind,actor)) { event=Busy; return; }
    special={};
    special.actor=actor;
    special.slot=slot;
    special.kind=kind;
    if (!special.valid() || !reinterpret_cast<bool(*)(u32,bool)>(0x5C43E0)(1,true)) {
        special.actor=0;
        event=Declined;
        return;
    }
    chestPlayer=player;
    if (outdoor::disposal(kind)) {
        special.selection.before=*storage().bag;
        special.pickerPending=true;
    } else if (outdoor::consoleGame(kind) || (kind==83 && readerInstalled())) {
        auto& script=*reinterpret_cast<u32*>(actor+0x12C);
        special.original=script;
        const auto source=reinterpret_cast<const u32*>(script-8);
        for (unsigned i=0;i<16;++i) special.dialogue[i]=source[i];
        special.dialogue[5]=reinterpret_cast<u32>(&serviceRoomQuery);
        script=special.interface();
    }
    // The room starts these actor cues one tick after the reach ends.
    // Enter the lid pose now. Keep the picker one update behind its cue.
    if (outdoor::disposal(kind)) special.phase(1);
    special.startDelay=outdoor::serviceCueDelay(kind);
    if (!special.startDelay) special.beginEffect();
}

// Start after the first standing update and before the next input is
// sampled. Starting in the actor update advances the greeting too soon.
void beginScriptedDialogue() {
    if (!special.actor || special.startDelay!=1 || !outdoor::scripted(special.kind)) return;
    if (!inTown() || !chestPlayer ||
        chestPlayer!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
        *reinterpret_cast<const u8*>(chestPlayer+0x1A9)!=15 || !special.valid()) return;
    special.startDelay=0;
    special.beginEffect();
}

// Return true once the service can hand the pose back to the game.
bool finishSpecial() {
    if (!inTown() || chestPlayer!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
        *reinterpret_cast<const u8*>(chestPlayer+0x1A9)!=15) return true;
    if (special.startDelay) {
        if (!--special.startDelay) {
            if (!special.valid()) return true;
            special.beginEffect();
        }
        return false;
    }
    if (special.pickerPending) {
        special.pickerPending=false;
        if (!special.valid()) return true;
        if (menuIdle() && reinterpret_cast<bool(*)()>(0x20E9C8)()) {
            binClosedMap=false; // The native picker reopens the map on exit.
            return false;
        }
        special.phase(0);
        event=Declined;
        return true;
    }
    if (!outdoor::disposal(special.kind)) {
        if (special.slot>=previewSlots || traces[special.slot].actor.load()!=special.actor ||
            !registered(special.actor)) return true;
        if (outdoor::consoleGame(special.kind)) {
            if (consoleState()>=2) return false;
            if (special.kind==80 && !special.ending) {
                special.ending=true;
                return false;
            }
            special.detach();
            if (special.valid()) special.signal(14);
            return true;
        }
        if (outdoor::scripted(special.kind)) {
            const unsigned offset=special.kind==56?0x834:special.kind==83?0x848:0x840;
            if (*reinterpret_cast<const u8*>(special.actor+offset)==1) return false;
            if (special.valid()) special.signal(14);
            return true;
        }
        // Unlike a pocket menu, dialogue can be active while menuIdle is true.
        if (*reinterpret_cast<const u8*>(special.actor+0x839)!=5 ||
            *reinterpret_cast<const u32*>(special.actor+0x834)!=0) return false;
        // The game consumes the final zero countdown on the next poll.
        if (!special.ending) {
            special.ending=true;
            return false;
        }
        if (!special.valid()) return true;
        special.signal(14);
        special.phase(3);
        return true;
    }
    if (!menuIdle()) {
        if (!special.selection.observed) {
            u32 menu=Game::BaseInvPointer(),object=0;
            u8 id=0;
            if (menu && Process::Read32(menu+12,object) && object &&
                Process::Read8(object+36,id) && id==0x2A)
                special.selection.observed=true;
        }
        return false;
    }
    if (!special.valid()) return true;
    const u8 result=*reinterpret_cast<const u8*>(0x94FD3B);
    const u16 mask=*reinterpret_cast<const u16*>(0x94FD44);
    const bool confirmed=special.selection.confirmed(*storage().bag,result,mask);
    const bool removed=confirmed && reinterpret_cast<bool(*)()>(0x20E8DC)();
    if (removed && special.kind==75) reinterpret_cast<void(*)(u32)>(0x57201C)(special.actor);
    const bool compact=removed && special.kind==76;
    if (special.phase(compact ? 2 : 0) && compact)
        reinterpret_cast<bool(*)(u32,u32,float)>(gameSite(0x570320))(special.actor,0x1F,-10.f);
    if (!removed && result==1) event=Changed;
    return true;
}

u16 playerDirection(float x,float z);
bool turningStereo(u32 player);
void finishRegistration(u32 player);
void resetRecords();
void finishServiceMenu() {
    // Action 196 hands back to idle one update before the storage
    // request can run. Preserve the hand pose across this transition.
    if (!chestPlayer && grip.pendingMenu && grip.player && inTown() &&
        grip.player==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) &&
        *reinterpret_cast<const u8*>(grip.player+0x1A9)==6 &&
        readyActor(grip.index)==grip.pendingMenu) {
        const auto param=parameters(&requests[grip.index].item);
        if (param && outdoor::chest(param[17])) {
            drawerClip(grip.player,159,false,false,drawerFrame);
            if (drawerFrame<outdoor::grabFrames) ++drawerFrame;
        }
    }
    if (!chestPlayer) return;
    if (special.actor) {
        if (!finishSpecial()) return;
        special.detach();
        special.actor=0;
    } else if (chestActor && drawer.clip && inTown() &&
               chestPlayer==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) &&
               *reinterpret_cast<const u8*>(chestPlayer+0x1A9)==15 &&
               readyActor(chestSlot)==chestActor) {
        if (drawerDelay) {
            --drawerDelay;
            return;
        }
        // Keep the normal storage menu and standing action. The indoor
        // player action handlers live in an unloaded module in town.
        // Class 26 uses the generic reach. The model determines when
        // the door stops. Reuse its measured duration on the way back.
        if (drawerPending && drawer.clip==159 && drawerAge>=2 &&
            *reinterpret_cast<const u8*>(chestActor+0x834)==3)
            drawer.frames=outdoor::settledFrames(drawer.frames,drawerAge);
        if (drawerPending && (!menuIdle() || drawerAge>=outdoor::storageRequestAge(drawer))) {
            drawerPending=false;
            if (!menuIdle() || !requestStorage()) event=Declined;
        }
        if (drawerPending || !menuIdle()) {
            // Class 26 keeps the original reach for the entire menu.
            if (!drawerAge && (!drawerContinues || drawer.clip!=159))
                drawerClip(chestPlayer,drawer.clip,false,false,drawerFrame);
            // The player pose is visible on the next update. Start the
            // drawer and its cue there as well, as in the house.
            if (drawerAge==1 && !drawerPose(chestSlot,chestActor,true)) {
                if (drawerPending && (!menuIdle() || !requestStorage())) event=Declined;
                drawerPending=false;
                chestActor=0;
                return;
            }
            if (drawer.clip!=159 && drawerAge==drawer.frames) drawerClip(chestPlayer,drawer.clip+1,true,false);
            if (drawerAge<=drawer.frames) ++drawerAge;
            return;
        }
        if (!drawerClosing) {
            drawerPose(chestSlot,chestActor,false);
            drawerClosing=true;
            drawerAge=0;
            if (drawer.clip!=159 && !drawerClip(chestPlayer,drawer.clip,false,true)) drawerAge=drawer.frames;
        }
        if (++drawerAge<drawer.frames) return;
    } else if (!menuIdle()) return;
    drawerPending=false;
    const u32 player=chestPlayer;
    chestPlayer=0;
    if (chestActor) {
        if (!drawerClosing && inTown()) drawerPose(chestSlot,chestActor,false);
        chestActor=0;
    }
    const bool songs=selectingSong;
    selectingSong=false;
    if (!inTown() || player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
        *reinterpret_cast<const u8*>(player+0x1A9)!=15) {
        if (songs) resetRecords();
        return;
    }
    if (songs) {
        finishRegistration(player);
        return;
    }
    reinterpret_cast<void(*)(bool)>(0x5C616C)(false);
}

// The native update locates the sound source through the game's actor
// table. Its indices are independent of the outdoor actor slots.
bool musicActive() {
    return musicInstance && *reinterpret_cast<const u32*>(0x94D558)==musicInstance;
}
// The extension supplies instrument banks, while three shared sequences
// belong to the house group. Queue one native request at a time on heap 4.
void queueInstrument();
void loadEffects() {
    if (!soundQueue || !soundStage || !matches(0x952CA4,soundStage)) return;
    const u32 loader=*reinterpret_cast<const u32*>(0x94CD20);
    if (!loader || reinterpret_cast<bool(*)(u32,u32)>(gameSite(0x71CF7C))(loader,4)) return;
    effectHeap=*reinterpret_cast<const u32*>(loader+0x24);
    if (soundQueue<=3) {
        reinterpret_cast<int(*)(u32,u32,u32)>(0x2BCF14)(loader,outdoor::effects[soundQueue-1],4);
        ++soundQueue;
    } else { soundQueue=0; effectHeap=0; }
}
void finishMenuReach(u32 player,bool continuing=false);
void updateRecords();
void slideToPicker();
void trackFinished(u32 mgr,const uint32_t* library);
void finishSwitch();
void finishMusicBox(bool handoff);
// Use the game's town theme fader. Leave the stereo and the shared sound
// players alone. The existing music update runs on the game thread.
void mixStereo(bool active) {
    static outdoor::ThemeFade fade;
    if (!active && !fade.owner) return;
    const u32 sound=*reinterpret_cast<const u32*>(0x94D080);
    if (!sound) { fade.owner=0; return; }
    const u32 bgm=sound+0x754, fader=bgm+0xF4;
    float distanceSquared=0;
    bool playing=false;
    if (active && *reinterpret_cast<const u8*>(musicInstance+0x19)==7) {
        const u32 object=*reinterpret_cast<const u32*>(musicInstance+0x794);
        const u32 mgr=*reinterpret_cast<const u32*>(manager);
        if (mgr && object==mgr+0x724) {
            const float x=*reinterpret_cast<const float*>(object+8);
            const float z=*reinterpret_cast<const float*>(object+12);
            distanceSquared=x*x+z*z;
            playing=true;
        }
    }
    const auto action=fade.update(sound,playing,distanceSquared,
        *reinterpret_cast<const u8*>(bgm+0x14)==4,
        *reinterpret_cast<const float*>(fader+8),
        *reinterpret_cast<const int*>(bgm+0x108));
    if (action==outdoor::ThemeFade::None) return;
    const bool lower=action==outdoor::ThemeFade::Lower;
    using SetTarget=void (__attribute__((pcs("aapcs-vfp"))) *)(u32,float,int);
    reinterpret_cast<SetTarget>(0x1B0B20)(fader,lower ? outdoor::ThemeFade::quiet : 1.f,lower ? 12 : 30);
}

void restoreTailHeight(u32 mgr) {
    if (mgr && tailHeightChanged)
        *reinterpret_cast<u8*>(mgr+0x724+0x37)=1;
    tailHeightChanged=false;
}

void restoreStereoFade(u32 mgr) {
    restoreTailHeight(mgr);
    if (mgr && stereoFadeChanged)
        *reinterpret_cast<u8*>(mgr+0x724+0x39)=1;
    stereoFadeChanged=false;
}

void bindTrack(u32 mgr,unsigned song) {
    reinterpret_cast<void(*)(u32,u32)>(0x331414)(mgr+0x71C,song);
    if (matches(musicInstance+0x794,mgr+0x724)) {
        auto& fade=*reinterpret_cast<u8*>(mgr+0x724+0x39);
        if (fade==1) {
            fade=0;
            stereoFadeChanged=true;
        }
    }
}

unsigned pickupFade=0,reloadWait=0,recordResume=0;
bool reloadCancelled=false;
bool replacingRecord();
// The indoor selector cancels an unbound load after the audio update.
// Complete that stop before the next input sample, with a fallback
// before another music update or source change if input was skipped.
u32 cancelManager=0;
void finishStereoCancel() {
    const auto mgr=cancelManager;
    cancelManager=0;
    if (mgr && !musicSource && musicActive() && matches(manager,mgr) &&
        matches(musicInstance+0x794,mgr+0x724))
        reinterpret_cast<void(*)(u32,int)>(0x3313A8)(mgr+0x71C,6);
}
// Menu 62 brings the record loop back over eight updates. Scale
// only its final gain, leaving the song and master faders alone.
void resumeRecordLoop() {
    const auto mgr=*reinterpret_cast<const u32*>(manager);
    if (!mgr || !musicSource || !musicActive() || !matches(musicInstance+0x794,mgr+0x724)
        || *reinterpret_cast<const u8*>(musicInstance+0x19)!=7) {
        recordResume=0;
        return;
    }
    const u32 obj=mgr+0x724;
    // SetPosition consumes the previous gain before the mixer computes
    // the next one. The first two handle updates both see zero.
    const unsigned step=recordResume>8 ? 0 : 8-recordResume;
    --recordResume;
    if (!matches(obj+0x40,0) || (matches(obj+0x44,0) && matches(obj+0x48,0))) return;
    *reinterpret_cast<float*>(obj+0x1C)*=float(step)*0.125f;
}
void stopStereo(u32 actor,int fadeFrames=0,bool pickup=false,bool keepFade=false);
bool musicUpdate() {
    if (cancelManager) finishStereoCancel();
    // Only follow a shrinking source while it still owns its native slot.
    if (pickupFade) {
        const bool attached=musicSource==shrinking.actor && shrinking.slot<38 &&
            reinterpret_cast<const u32*>(table)[shrinking.slot]==musicSource;
        if (--pickupFade==0 || !attached) {
            pickupFade=0;
            if (musicSource) stopStereo(musicSource,6,true);
        }
    }
    if ((stereoFadeChanged || tailHeightChanged) && !musicSource && !recordTail && musicActive())
        restoreStereoFade(*reinterpret_cast<const u32*>(manager));
    // A D-pad release on the binding update can replace the pending
    // song. Let the selector publish its choice before binding.
    if (reloadWait && !(reloadWait==1 && replacingRecord()) &&
        --reloadWait==0 && musicSource && musicActive()) {
        const auto mgr=*reinterpret_cast<const u32*>(manager);
        if (mgr && matches(mgr+0x854,currentSong) && registered(musicSource)) {
            if (!pickupFade) *reinterpret_cast<u8*>(mgr+0x860)=shuffling();
            bindTrack(mgr,currentSong);
            if ((shuffling() || reloadCancelled) && *reinterpret_cast<const u8*>(musicInstance+0x19)==1 &&
                matches(musicInstance+0x20,15))
                *reinterpret_cast<u32*>(musicInstance+0x20)=16;
        }
    }
    mixStereo(musicSource && musicActive());
    if (reachPlayer) {
        const auto player=reachPlayer;
        reachPlayer=0;
        if (inTown() && player==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) &&
            ((*reinterpret_cast<const u8*>(player+0x1A9)==196 &&
              *reinterpret_cast<const u16*>(player+0x8CA)==u16(outdoor::Motion::hold)) ||
             (reachFinal && *reinterpret_cast<const u8*>(player+0x1A9)==6)))
            *reinterpret_cast<u16*>(player+46)=reachYaw;
    }
    if (serviceTurn.player) {
        auto& turn=serviceTurn;
        const auto player=turn.player;
        if (!inTown() || player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
            (grip.pendingMenu==0 && (*reinterpret_cast<const u8*>(player+0x1A9)!=15 ||
                (chestPlayer!=player && !turningStereo(player))))) {
            turn={};
        } else {
            const bool across=turn.axis&0x4000;
            auto pos=reinterpret_cast<float*>(player+20);
            const unsigned side=across ? 2 : 0;
            const bool opening=turn.steps && turn.age>2;
            const unsigned limit=outdoor::serviceDuration(turn.steps);
            if (turn.age==3) turn.linear=outdoor::linearDrawer(turn.target-turn.lateral,turn.steps);
            turn.lateral=outdoor::serviceLateral(turn.lateral,turn.target,turn.age,turn.steps,turn.linear);
            // A class 26 door keeps facing the contact point as the player settles.
            if (turn.age==1 && !turn.steps && !turn.door) turn.target=turn.lateral;
            if (turn.lateral!=pos[side]) pos[side]=pos[side+3]=turn.lateral;
            if (turn.age) {
                u16 goal=turn.axis;
                if (!opening && (turn.narrow || !turn.steps)) {
                    const float depth=(turn.axis&0x8000) ? -turn.depth : turn.depth;
                    const float shift=turn.target-turn.lateral;
                    goal=playerDirection(across ? depth : shift,across ? shift : depth);
                }
                turn.yaw=outdoor::serviceYaw(turn.yaw,goal,turn.age,turn.steps);
            }
            *reinterpret_cast<u16*>(player+46)=turn.yaw;
            if (++turn.age>limit) turn={};
        }
    }
    if (reachReturn) {
        const u32 player=reachReturn;
        if (!inTown() || player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0))
            reachReturn=0;
        else if (*reinterpret_cast<const u8*>(player+0x1A9)!=196) {
            reachReturn=0;
            returnFromReach(player,returningGrip);
        } else if (*reinterpret_cast<const u16*>(player+0x8CA)!=u16(outdoor::Motion::hold)) {
            reachReturn=0;
        }
    }
    if (pickupTurn.player) {
        const u32 player=pickupTurn.player;
        if (!inTown() || player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0) ||
            *reinterpret_cast<const u8*>(player+0x1A9)!=196 ||
            *reinterpret_cast<const u16*>(player+0x8CA)!=u16(pickupTurn.clip))
            pickupTurn={};
    }
    if (boxOwner!=~0u && !boxPaused) finishMusicBox(false);
    if (switchActor) finishSwitch();
    if (soundQueue) loadEffects();
    else if (instrumentQueue) queueInstrument();
    finishPickup();
    const bool pickingRecord=selectingSong;
    finishServiceMenu();
    if (!pickingRecord) updateRecords();
    else if (selectingSong) slideToPicker();
    if (recordResume) resumeRecordLoop();
    // Start the selector or drawer after the final reach step, before idle can
    // replace it. Other services wait for the ordinary standing action.
    if (grip.pendingMenu && (grip.releaseMenu || grip.drawer) && grip.player && inTown() &&
        grip.player==reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0)) {
        const auto player=grip.player;
        const auto action=*reinterpret_cast<const u8*>(player+0x1A9);
        if (action==6) finishMenuReach(player);
        else if (action==196 && grip.continueReach &&
                 *reinterpret_cast<const u16*>(player+0x8CA)==u16(outdoor::Motion::hold) &&
                 !*reinterpret_cast<const u16*>(player+0x5C0))
            finishMenuReach(player,true);
    }
    // A cancelled reach or sustained grab never opens a picker. Request
    // the map through the normal controller, leaving other menus alone.
    if (binClosedMap && !special.actor && (!grip.bin || grip.hold.ticks>=outdoor::grabFrames-1)) {
        binClosedMap=false;
        auto request=reinterpret_cast<volatile u8*>(0x94FD25);
        if (inTown() && menuIdle()) {
            // Withdraw an unprocessed close. Once consumed, ask for open.
            if (*request==0) *request=2;
            else if (*request==2) *request=1;
        }
    }
    // The native player signals natural completion after fade-out. Wait
    // until it has unloaded the old track, then repeat the saved selection.
    if (!reloadWait && musicSource && musicActive() && currentSong<outdoor::songCount &&
        *reinterpret_cast<const u8*>(musicInstance+0x54) &&
        !*reinterpret_cast<const u8*>(musicInstance+0x19) && inTown() &&
        (findPreview(musicSource) || (pickupFade && shrinking.actor==musicSource)) && registered(musicSource)) {
        const auto inv=storage();
        const u32 mgr=*reinterpret_cast<const u32*>(manager);
        if (mgr && inv.bag && resident(inv)==layout.key &&
            outdoor::registeredSong(songLibrary(inv),currentSong))
            trackFinished(mgr,songLibrary(inv));
    }
    return musicActive() || reinterpret_cast<bool(*)()>(0x692FB0)();
}
bool musicExit() {
    cancelManager=0;
    selectorReach=reachReturn=0;
    pickupFade=reloadWait=recordResume=0;
    reloadCancelled=false;
    mixStereo(false);
    recordTail=0;
    tailHeightChanged=false;
    instrumentQueue=0;
    selectorReady=false;
    boxLoader=0;
    effectHeap=0;
    soundQueue=0;
    const bool active=musicActive();
    resetRecords();
    selectingSong=false;
    special.detach();
    special.actor=0;
    binClosedMap=false;
    drawerPending=false;
    stereoFadeChanged=false;
    chestActor=musicInstance=musicSource=chestPlayer=0;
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

// The shared player owns the sound handle. Let the stereo actor advance
// from waiting (4) to playing (5) on its own update. During the synchronous
// transition, mark the track as already bound to avoid a second load.
enum class StereoPhase { idle, prepare, wait, advance };
bool stereoPose(u32 actor,StereoPhase next) {
    // During pickup only the registered shrinking source may advance.
    const bool retiring=next==StereoPhase::advance && pickupFade && actor==shrinking.actor && actor==musicSource;
    if (!actor || (!retiring && !findPreview(actor)) || !registered(actor) ||
        !matches(actor,0x8EA4A4) || !matches(0x8EA53C,0x18A190) ||
        *reinterpret_cast<const u8*>(actor+0x5F8)!=(retiring ? 6 : 2)) return false;
    const unsigned phase=*reinterpret_cast<const u8*>(actor+0x834);
    auto& bound=*reinterpret_cast<volatile u8*>(actor+0x8DC);
    if (bound) return false;
    if (next==StereoPhase::idle) {
        if (phase<3 || phase>7) return false;
    } else if (phase!=(next==StereoPhase::advance ? 5u : 0u)) return false;
    if (!matches(0x18A190,0xE92D4070) || !matches(0x18A1A0,0xE354000B) ||
        !matches(0x18A1E0,0x15C54834) || !matches(0x83E70C,0x18A6A4) ||
        !matches(0x83E72C,0x18C534) || !matches(0x83E734,0x18B448) ||
        !matches(0x18C958,0xE5D008DC) || !matches(0x18C964,0xE3500000) ||
        !matches(0x18C96C,0x1A000023)) return false;
    const auto change=reinterpret_cast<bool(*)(u32,u32,int,int)>(0x18A190);
    if (next==StereoPhase::advance) {
        // The house-only part of phase 5 starts the first transition.
        // Phase 7 can then follow the shared player's completion flag
        // itself, alternating with phase 6 while each new track loads.
        if (!matches(0x83E73C,0x18B530) || !matches(0x83E744,0x18A780) ||
            !matches(0x83E7A0,0x18B1FC) || !matches(0x83E7A8,0x18A31C) ||
            !matches(0x18A3B0,0xE3A01006) || !matches(0x18B240,0xE3A01007) ||
            !matches(0x18C7A8,0xE5D008DC) || !matches(0x18C7BC,0x0A000031) ||
            !matches(0x18B578,0xEB0004F2) || !matches(0x18A3A0,0xEB0008FC)) return false;
        return change(actor,7,-1,-1);
    }
    if (next==StereoPhase::prepare) {
        // The indoor initializer reads the room's song choice. Town uses
        // the shared player instead. Leave the actor's song unset so the
        // next update can advance to waiting without binding audio again.
        if (!matches(0x83E724,0x18BCA4) || !matches(0x83E788,0x18B730) ||
            !matches(0x18BCC8,0xEB0FAC9C) || !matches(0x18BCE0,0xE5C418DD) ||
            !matches(0x18B778,0xE3A01004) || !matches(0x18C97C,0xE1560005) ||
            !matches(0x18C980,0x2A00001E)) return false;
        if (!change(actor,3,-1,-1)) return false;
        *reinterpret_cast<u8*>(actor+0x8DD)=0xFF;
        return true;
    }
    if (next==StereoPhase::idle) return change(actor,0,-1,-1);
    bound=1;
    const bool waiting=change(actor,4,-1,-1);
    bound=0;
    if (waiting) reinterpret_cast<void(*)(u32,u32,u32)>(gameSite(0x576F40))(actor,1,0);
    return waiting;
}

// The room player shares one SoundObjFurnitureAudio across stereo sources.
// Town camera fades would attenuate its already indoor-relative depth again.
// Keep the native distance curve, master volume, filters and track fades.
void stopStereo(u32 actor,int fadeFrames,bool pickup,bool keepFade) {
    if (actor!=musicSource || !musicActive()) return;
    if (!pickup) stereoPose(actor,StereoPhase::idle);
    const u32 mgr=*reinterpret_cast<const u32*>(manager);
    if (mgr) {
        const bool attached=matches(musicInstance+0x794,mgr+0x724);
        const bool tail=fadeFrames && attached;
        if (!tail) restoreStereoFade(attached ? mgr : 0);
        else {
            // The detached origin also has Y zero. Do not interpret it as
            // a height change between the furniture and the listener.
            auto& height=*reinterpret_cast<u8*>(mgr+0x724+0x37);
            if (height==1) { height=0; tailHeightChanged=true; }
        }
        // The song takes its final spatial sample before StopMusic unbinds
        // the source. The mechanical loop keeps the previous mix for one
        // more update. Let the native player apply its faders to the song
        // without advancing the loop's cached distance or pan.
        if (tail && pickup) {
            const u32 obj=mgr+0x724;
            outdoor::detachedRecord(reinterpret_cast<float*>(obj+8),0.f);
            if (*reinterpret_cast<const u8*>(musicInstance+0x19)==7 &&
                *reinterpret_cast<const u32*>(musicInstance+16)) {
                u32 cached[6];
                auto spatial=reinterpret_cast<void*>(obj+0x18);
                __builtin_memcpy(cached,spatial,sizeof(cached));
                auto& counter=*reinterpret_cast<int*>(obj+0x40);
                const int previous=counter;
                counter=1;
                reinterpret_cast<void(*)(u32)>(0x3217F4)(musicInstance);
                __builtin_memcpy(spatial,cached,sizeof(cached));
                counter=previous;
            }
        }
        // Phase 9 is handing off the old handle. A replacement must
        // let the audio update finish that handoff before cancelling.
        const auto phase=*reinterpret_cast<const u8*>(musicInstance+0x19);
        if (tail && fadeFrames==6 && ((!pickup && phase==9) ||
            (phase==1 && matches(musicInstance+16,0) && *reinterpret_cast<const u32*>(musicInstance+0x20)>1)))
            cancelManager=mgr;
        else if (!keepFade)
            reinterpret_cast<void(*)(u32,int)>(0x3313A8)(mgr+0x71C,fadeFrames);
        recordTail=tail ? 8 : 0;
        *reinterpret_cast<int*>(mgr+0x850)=-1;
        *reinterpret_cast<int*>(mgr+0x854)=-1;
        *reinterpret_cast<u8*>(mgr+0x860)=0;
    }
    pickupFade=reloadWait=recordResume=0;
    reloadCancelled=false;
    musicSource=0;
    currentSong=outdoor::noSong;
}

unsigned actorIndex(u32 actor) {
    const auto entries=reinterpret_cast<const u32*>(table);
    unsigned index=0;
    while (index<38 && entries[index]!=actor) ++index;
    return index;
}

// The indoor selector sets the shared source's filter and record loop
// before loading the song. Update these even for a live source handoff.
void setStereoKind(u32 mgr,const u8* param) {
    const unsigned kind=param[8] | (unsigned(param[9])<<8);
    reinterpret_cast<void(*)(u32,unsigned)>(0x32D0DC)(mgr+0x71C,kind);
}

void playStereo(unsigned slot,u32 actor,unsigned selection,bool manual=false,bool shuffle=false,bool touchShuffle=false,
                unsigned fadeLeft=0) {
    const auto inv=storage();
    const u32 mgr=*reinterpret_cast<const u32*>(manager);
    if (!mgr || !inv.bag || !layout.key || resident(inv)!=layout.key) return;
    auto library=songLibrary(inv);
    if (!selection || !outdoor::registeredSong(library,selection-1) || (!manual && musicSource)) return;
    const unsigned song=selection-1;
    if (slot>=previewSlots) return;
    const auto param=parameters(&requests[slot].item);
    if (!param || !outdoor::stereo(param[17])) return;
    const unsigned index=actorIndex(actor);
    if (index==38 || !startMusicService()) { event=MusicBusy; return; }
    if (cancelManager) finishStereoCancel();
    if (musicSource) stopStereo(musicSource);
    if (manual) {
        shuffleResident=shuffle ? layout.key : 0;
        shuffleRecord=shuffle ? recordIndex[slot] : outdoor::layoutSlots;
    }
    // Nonzero makes the native player compute its own fade and end ticks.
    *reinterpret_cast<u8*>(mgr+0x860)=!touchShuffle && shuffling() && shuffleRecord==recordIndex[slot];
    recordTail=0;
    restoreTailHeight(mgr);
    setStereoKind(mgr,param);
    *reinterpret_cast<u32*>(mgr+0x850)=index;
    *reinterpret_cast<u32*>(mgr+0x854)=song;
    // Registration publishes the new selection before queuing its
    // load. Match the room player's overlap with the previous fade.
    // Shuffle publishes the selected song one update before binding.
    const auto phase=*reinterpret_cast<const u8*>(musicInstance+0x19);
    reloadCancelled=manual && !touchShuffle && phase==4;
    if (touchShuffle) reloadWait=1;
    else if (manual && phase==8 && fadeLeft) reloadWait=fadeLeft-1;
    else if (manual && (phase==8 || phase==4)) reloadWait=3;
    else reloadWait=0;
    if (!reloadWait) bindTrack(mgr,song);
    if (renderDiagnostics) event=MusicOn;
    currentSong=song;
    pickupFade=0;
    musicSource=actor;
    stereoPose(actor,touchShuffle ? StereoPhase::prepare : StereoPhase::wait);
    if (manual) {
        for (auto& record:layout.pieces) record.song=0;
        layout.pieces[recordIndex[slot]].song=song+1;
        dirty=true;
    }
}

#include "Playlist.inc"
bool turningStereo(u32 player) { return panel.player==player; }
void resetRecords() { panel.reset(); }

void trackFinished(u32 mgr,const uint32_t* library) {
    // The item has already moved into pockets during the shrink. Keep
    // following its native Shuffle flag until detach, without reading
    // or writing a placement slot that may already have been reused.
    const bool shuffle=pickupFade ? *reinterpret_cast<const u8*>(mgr+0x860)!=0 : shuffling();
    if (shuffle && stereoPose(musicSource,StereoPhase::advance)) return;
    if (shuffle && (pickupFade || (shuffleRecord<outdoor::layoutSlots &&
        layout.pieces[shuffleRecord].song==currentSong+1))) {
        outdoor::Playlist order;
        order.open(library,currentSong);
        const unsigned next=order.choose(Button::random,currentSong,u32(svcGetSystemTick()>>10));
        if (outdoor::registeredSong(library,next) && next!=currentSong) {
            *reinterpret_cast<u32*>(mgr+0x854)=next;
            if (!pickupFade) {
                layout.pieces[shuffleRecord].song=next+1;
                dirty=true;
            }
            if (panel.player) {
                // An open confirmation owns its own record ID. Moving the
                // cursor behind it cannot change which record is removed.
                if (!panel.navigation.browsing && !panel.transition.remaining &&
                    panel.transition.touch==Button::none && !panel.request.load())
                    panel.list.follow(currentSong,next);
                panel.refresh=true;
            }
            currentSong=next;
        }
    }
    // Consume the end signal with the selection. The room leaves four
    // polls before binding. Stop or unloading cancels reloadWait.
    if (shuffle) {
        *reinterpret_cast<u8*>(musicInstance+0x54)=0;
        reloadWait=4;
    } else reinterpret_cast<void(*)(u32,u32)>(0x331414)(mgr+0x71C,currentSong);
}

bool reserveInstrument(unsigned i) {
    if (instrumentBlocks[i].load()) return true;
    const auto size=effectsData::instrumentSize(i);
    if (!matches(outdoor::expHeapType+0x18,0x55DF28) ||
        !matches(outdoor::expHeapType+0x1C,0x55DB34)) return false;
    // After model admission the spare device block can be in either
    // parent. Keep headroom for the scene and later building activity.
    u32 stage=0,parent=0;
    if (!Process::Read32(0x952C48,stage) || stage<0x14000000 || stage>=0x40000000 ||
        !matches(stage,outdoor::expHeapType)) return false;
    if (largestBlock(stage)>=size+128*1024+4096) parent=stage;
    else if (!Process::Read32(outdoor::structureSite,parent) || parent<0x14000000 ||
             parent>=0x40000000 || !matches(parent,outdoor::expHeapType) ||
             !matches(parent+32,outdoor::structureBytes) || !matches(parent+36,stage) ||
             largestBlock(parent)<size+outdoor::structureReserve+4096) return false;
    const auto block=reinterpret_cast<u32(*)(u32,u32,int)>(0x55DF28)(parent,size,32);
    if (!block || (block&31)) return false;
    instrumentParents[i]=parent;
    instrumentBlocks[i]=block;
    return true;
}
void queueInstrument() {
    using namespace outdoor::effectsData;
    instrumentQueue&=~instrumentReadyMask.load();
    if (!instrumentQueue || !instrumentArchive.load() || !boxLoader.load() ||
        !soundStage || !matches(0x952CA4,soundStage)) return;
    const u32 mgr=*reinterpret_cast<const u32*>(0x94CD20);
    if (!mgr || !instrumentHeap.load() || !matches(mgr+0x24,instrumentHeap.load()) ||
        reinterpret_cast<bool(*)(u32,u32)>(gameSite(0x71CF7C))(mgr,4)) return;
    const unsigned i=__builtin_ctz(instrumentQueue);
    instrumentQueue&=~(1u<<i);
    if (!reserveInstrument(i)) return;
    instrumentJob=i+1;
    if (reinterpret_cast<int(*)(u32,u32,u32)>(0x2BCF14)(mgr,instruments[i].cue,4)<0)
        instrumentJob=0;
}
bool instrumentReady(u32 cue) {
    for (unsigned i=0;i<effectsData::instrumentCount;++i) {
        if (effectsData::instruments[i].cue!=cue) continue;
        if (instrumentReadyMask.load()&(1u<<i)) return true;
        instrumentQueue|=1u<<i;
        return false;
    }
    return true;
}

// The native instrument normally registers its chord tracker during
// indoor initialization. Outdoors the service may only exist on first A.
void playNote(u32 actor) {
    if (!furnitureLinked()) { event=MusicBusy; return; }
    const u32 base=tvTable.load()-0x2ACD4;
    u32 audio=0,vt=0,info=0,sound=0;
    if (!matches(actor,base+0x28D64) ||
        !matches(base+0x28D64+0x98,base+0xE4A4) ||
        !Process::Read32(actor+0x300,audio) || !audio || !Process::Read32(audio,vt) ||
        !matches(vt+0x74,0x32C00C) || !matches(vt+0x78,0x32C0A0) ||
        !Process::Read32(audio+0x84,info) || !info || !Process::Read32(info,sound) ||
        !sound || !startMusicService()) { event=MusicBusy; return; }
    if (!instrumentReady(sound)) { event=MusicBusy; return; }
    reinterpret_cast<void(*)(u32)>(0x32C00C)(audio);
    if (!matches(audio+0xA0,musicInstance+0x244)) { event=MusicBusy; return; }
    const u8 note=reinterpret_cast<u8(*)(u32)>(0x32C0A0)(audio);
    actionState=note;
    if (matches(audio+0xA4,0)) event=MusicBusy;
    else if (renderDiagnostics) event=Note;
}

// Use the native one-Bell operation only for the resident's own piggy bank.
void piggyBank(unsigned slot,u32 actor) {
    event=Declined;
    const auto inv=storage();
    if (slot>=previewSlots || readyActor(slot)!=actor || !inv.bag || !inv.dresser ||
        !layout.key || layout.key!=resident(inv) ||
        !loans[slot].intact(inv) || !inTown() || !furnitureLinked()) return;
    const u32 base=tvTable.load()-0x2ACD4;
    const u32 vt=base+0x26B74,method=base+0x6590;
    if (!matches(actor,vt) || !matches(vt+0x98,method) ||
        !matches(method,0xE92D4070) || !matches(method+0x10,0xE3540002) ||
        !matches(method+0x50,0x15C54834)) return;
    auto count=reinterpret_cast<u32(*)(outdoor::Inventory*)>(gameSite(0x71D6EC));
    const auto stats=reinterpret_cast<u32(*)()>(0x2FD030)();
    if (!stats || reinterpret_cast<u32(*)()>(0x5C6F20)()>=4) return;
    // The house counts pocket Bell bags as well as the wallet. Pass zero
    // to the actor when empty. Never debit a rejected request.
    const bool paid=count(inv.bag)>0;
    if (!reinterpret_cast<bool(*)(u32,u32,u32,u32)>(method)(actor,1,paid,0)) return;
    if (paid) {
        reinterpret_cast<void(*)(outdoor::Inventory*,u32)>(0x2C02C4)(inv.bag,1);
        reinterpret_cast<void(*)(u32,u32)>(gameSite(0x6B8478))(stats,1);
    }
    event=Switched;
}
