// Private game-thread adapter. HumanAnimTable owns registration and release.
// Never dispatch a ModuleIndoor player action from the village.
Hook poseHook, lightHook, lightUpdateHook, lightDrawHook;
using outdoor::Motion;
constexpr u32 humanTable=0xA14B5C;
bool loadPose(u32 tableAddr,u32 stageHeap) {
    const bool regular=reinterpret_cast<bool(*)(u32,u32)>(gameSite(0x6E49C8))(tableAddr,stageHeap);
    if (tableAddr!=humanTable || reinterpret_cast<u32(*)()>(0x2F73AC)()!=0 ||
        Game::GetGameMode()!=Game::OFFLINE) return regular;

    // Bank 1 consumes 0x42000 aligned bytes. Bank 9 adds a 29,211-byte file.
    // Continue a pending request even after its allocation reduces headroom.
    static bool pending=false;
    const auto heap=*reinterpret_cast<const u32*>(0x952C98);
    if (!heap || (!pending && largestBlock(heap)<0x80000)) return regular;
    // Indoors the loader also requests the shared campsite bank.
    // Without it warming IDs resolve to the idle fallback.
    const auto load=reinterpret_cast<bool(*)(u32,u32,u32)>(gameSite(0x6E5070));
    const bool furniture=load(tableAddr,heap,1);
    const bool warming=load(tableAddr,heap,9);
    pending=!furniture || !warming;
    return regular && !pending;
}

using PlayPose=bool (__attribute__((pcs("aapcs-vfp"))) *)(u32,u32,u32,u8,float,float,float,float,float,u8);
outdoor::Approach approachAtPress(u32 player) {
    const auto pos=reinterpret_cast<const float*>(player+20);
    const auto area=previews.cells.get(grip.index);
    if (!area) return outdoor::Approach::outside;
    const u16 axis=grip.axis;
    const auto delta=outdoor::reachDelta(*area,pos[0],pos[2],axis);
    return outdoor::approachAt(delta.side,delta.depth);
}
u16 playerDirection(float x,float z) {
    using Angle=s16 (__attribute__((pcs("aapcs-vfp"))) *)(float,float);
    return reinterpret_cast<Angle>(0x5657F0)(x,z);
}

// The player moves along the game's quantized heading.
// Axis-aligned steps need no rotation.
void approachStep(float* pos,float dx,float dz,float weight) {
    if (dx && dz) {
        float step[]={0.f,0.f,__builtin_sqrtf(dx*dx+dz*dz)};
        reinterpret_cast<void(*)(float*,u16)>(0x569D54)(step,playerDirection(dx,dz));
        dx=step[0];
        dz=step[2];
    }
    pos[0]+=dx*weight;
    pos[2]+=dz*weight;
}
void alignReach(u32 player,unsigned tick,bool last=false,bool held=false) {
    auto pos=reinterpret_cast<float*>(player+20);
    auto yaw=reinterpret_cast<u16*>(player+46);
    const u16 axis=grip.axis;
    const int turn=s16(axis-*yaw);
    const bool facing=outdoor::reachFacing(*yaw,axis);
    if (!grip.simpleSwitch && !facing) return;
    const auto area=previews.cells.get(grip.index);
    if (!area) return;
    const auto delta=outdoor::reachDelta(*area,pos[0],pos[2],axis);
    const int side=(axis&0x4000) ? 2 : 0;
    const int forward=2-side;
    const float sign=(axis&0x8000) ? -1.f : 1.f;
    const float gap=delta.depth-31.f;
    const float lateral=delta.side;
    const u16 nextYaw=*yaw+turn/int(tick<8 ? 8-tick : 1);
    // Keep the original interpolation for an uninterrupted approach.
    // Re-evaluate only after a correction outside our previous step.
    if (!tick) grip.linearReach=gap>0 || lateral*lateral<=0.1f;
    else if (grip.simpleSwitch && (pos[0]!=grip.nextX || pos[2]!=grip.nextZ || !facing))
        grip.shifted=true;
    if (grip.shifted) {
        const bool small=outdoor::smallReachStep(delta,tick);
        grip.linearReach=gap>0 || small;
        // Release completes alignment but cannot change the last held decision.
        if (held) grip.reachOnly=!outdoor::reachContact(delta,small,nextYaw,axis);
    }
    if (grip.linearReach && gap>=0 && gap<=(grip.shifted ? 2.f : 1.f) && lateral>=-14.f && lateral<=14.f) {
        const float weight=1.f/float(tick<10 ? 10-tick : 1);
        const float depth=sign*gap;
        approachStep(pos,side ? depth : lateral,side ? lateral : depth,weight);
        if (last) pos[forward+3]=pos[forward];
    } else pos[side]+=outdoor::reachShift(lateral,tick);
    if (last && lateral) pos[side+3]=pos[side];
    grip.nextX=pos[0];
    grip.nextZ=pos[2];
    // Action 196 quantizes its own target in steps of 256. Finish
    // the smaller indoor approach step after that action updates.
    if (turn) {
        reachPlayer=player;
        reachFinal=last;
        reachYaw=nextYaw;
    }
}

// Equipment has a separate arm animation. Ask PlayerModel::PlayToolAnim
// to remove that layer for the furniture clip. The normal animation
// change restores the equipped pose without transferring an inventory item.
void clearToolLayer(u32 player,float blend) {
    if (!*reinterpret_cast<const u8*>(player+0x370)) return;
    const u32 empty=0x7FFE;
    using ToolAnim=bool (__attribute__((pcs("aapcs-vfp"))) *)(u32,const u32*,bool,bool,float,bool,bool,bool);
    reinterpret_cast<ToolAnim>(0x1CFFA0)(player+0x1B4,&empty,false,false,blend,false,false,false);
}

void freeHands(u32 player,u16 clip,float blend) {
    if (*reinterpret_cast<const u8*>(player+0x1A9)!=196 ||
        *reinterpret_cast<const u16*>(player+0x8CA)!=clip) return;
    furniturePlayer=player;
    furnitureClip=clip;
    clearToolLayer(player,blend);
}

// Suppress only the tool argument on the two PlayerModel::Draw paths.
// Do not change outdoor flags, the tool bank scale or the equipped item.
bool drawFurniturePlayer(u32 model,bool showTool,bool skipExchange) {
    if (furniturePlayer && model==furniturePlayer+0x1B4) {
        const auto action=*reinterpret_cast<const u8*>(furniturePlayer+0x1A9);
        if ((action==196 && *reinterpret_cast<const u16*>(furniturePlayer+0x8CA)==furnitureClip) ||
            (action==6 && grip.pendingMenu && grip.player==furniturePlayer && furnitureClip==159) ||
            (action==15 && chestActor && chestPlayer==furniturePlayer && drawer.clip))
            showTool=false;
        else furniturePlayer=0;
    }
    return reinterpret_cast<bool(*)(u32,bool,bool)>(0x1D2D9C)(model,showTool,skipExchange);
}

// ModuleFtr +0x6E5C faces the player toward the interaction point.
// The room action can enter this reaction directly. Our outdoor reach
// already owns action 196, so start its replacement using the same pose.
void reactToTrigger(u32 actor) {
    // finishSwitch runs after the input hook releases its grip.
    const u32 player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
    constexpr u16 id=static_cast<u16>(Motion::reaction);
    const auto clips=reinterpret_cast<const u32*>(humanTable+0xE80);
    const auto banks=*reinterpret_cast<const u16*>(humanTable+0x35E2);
    if (!player || !outdoor::motionReady(Motion::reaction,banks,clips[4*id],clips[4*12]) ||
        *reinterpret_cast<const u8*>(player+0x1A9)!=196 ||
        *reinterpret_cast<const u16*>(player+0x8CA)!=u16(Motion::hold)) return;
    const auto point=reinterpret_cast<const float*>(actor+0x2E0);
    const auto pos=reinterpret_cast<const float*>(player+20);
    float delta[]={point[0]-pos[0],point[1]-pos[1],point[2]-pos[2]};
    reinterpret_cast<void(*)(float*)>(0x569EA8)(delta);
    const u16 yaw=playerDirection(delta[0],delta[2]);
    using Start=bool (__attribute__((pcs("aapcs-vfp"))) *)(u32,u16,u8,const u16*,float,u8,s16,int);
    // Let the game's interruption check handle walking and pickup.
    // The A probe rejects a second furniture press during the reaction.
    if (reinterpret_cast<Start>(0x677D88)(player,id,4,&yaw,0.f,1,0,-1))
        freeHands(player,id,0.f);
}

// Suppress motion from the first interpolation step until the game
// has sampled frame zero. Replaced on the very next movement update.
constexpr float entryBlend=32.f;
bool playMotion(u32 player,Motion motion,s16 frames=0,const u16* yaw=nullptr,unsigned reachBlend=0) {
    if (!player || !inTown() || player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0)) return false;
    const u16 id=static_cast<u16>(motion);
    const auto clips=reinterpret_cast<const u32*>(humanTable+0xE80);
    const auto banks=*reinterpret_cast<const u16*>(humanTable+0x35E2);
    if (!outdoor::motionReady(motion,banks,clips[4*id],clips[4*12])) return false;
    // StartAnimation, pose REST. The clip length controls return to input.
    typedef bool (__attribute__((pcs("aapcs-vfp"))) *Start)(u32,u16,u8,const u16*,float,u8,s16,int);
    // State 6 plays the furniture's own pickup sound.
    const int effect=-1;
    if (!reinterpret_cast<Start>(0x677D88)(player,id,4,yaw,6.f,0,frames,effect)) return false;
    // Action 196 defaults to six frames of blending. Set the native
    // movement duration before the first model update, retaining its lock.
    const auto stepBlend=outdoor::moveBlend(motion);
    const auto blend=motion==Motion::hold ? reachBlend : stepBlend;
    if (blend && *reinterpret_cast<const u8*>(player+0x1A9)==196 &&
        *reinterpret_cast<const u16*>(player+0x8CA)==id)
        reinterpret_cast<PlayPose>(0x68D62C)(player,id,0,0,0.f,stepBlend ? 0.f : 1.f,stepBlend ? entryBlend : float(blend),6.f,6.f,15);
    // The hands are already on the furniture. Starting a slide clip
    // reactivates the tool layer, so clear it before the next pose.
    const bool sliding=motion==Motion::pushBegin || motion==Motion::pullBegin ||
                       motion==Motion::push || motion==Motion::pull ||
                       (motion==Motion::hold && grip.upper && grip.drag.moving());
    freeHands(player,id,sliding ? 0.f : 3.f);
    return true;
}

// Indoor movement begins at frame zero. Action 196 advances the
// animation on entry, so keep the first frame still and start playback
// at the next input update. The movement lock and audio run unchanged.
void gripPose(u32 player,Motion motion,float blend,bool advance=true) {
    const auto clip=u16(motion);
    if (*reinterpret_cast<const u8*>(player+0x1A9)!=196 ||
        *reinterpret_cast<const u16*>(player+0x8CA)!=clip) return;
    reinterpret_cast<PlayPose>(0x68D62C)(player,clip,motion==Motion::hold,0,0.f,
        advance ? 1.f : 0.f,blend,6.f,6.f,15);
    freeHands(player,clip,0.f);
}

// Silent notes and ordinary switches return to looping idle in three updates.
// Never replace another action that interrupted the return.
// Releasing a sustained grip takes eleven updates. This changes
// the visual transition only. The player can move immediately.
void returnFromReach(u32 player,bool sustained) {
    if (*reinterpret_cast<const u8*>(player+0x1A9)==6 &&
        *reinterpret_cast<const u16*>(player+0x5E2)==159)
        reinterpret_cast<PlayPose>(0x68D62C)(player,12,1,0,0.f,1.f,sustained ? 11.f : 3.f,6.f,6.f,15);
}

// Indoor action 104 holds frame zero for the first update. Align the
// outward reach and reverse it without blending across the apex. Both
// pose changes can restart the tool layer, even during a single grab.
void updateTurnPose(u32 player,unsigned remaining) {
    const auto clip=*reinterpret_cast<const u16*>(player+0x8CA);
    if (!outdoor::turnPose(remaining,*reinterpret_cast<const u8*>(player+0x1A9),clip) ||
        *reinterpret_cast<const u16*>(player+0x5E2)!=clip) return;
    const bool outward=remaining==outdoor::turnFrames-1;
    const float blend=outward ? float(outdoor::moveBlend(Motion(clip))) : 0.f;
    reinterpret_cast<PlayPose>(0x68D62C)(player,clip,0,0,0.f,outward ? 1.f : -1.f,blend,6.f,6.f,15);
    freeHands(player,clip,0.f);
}

// AcPlayer::PlayAnim changes the rendered pose without replacing the
// standing action that owns storage. Closing plays the opening in reverse.
bool drawerClip(u32 player,u16 id,bool waiting,bool closing,unsigned reachFrame) {
    const auto clips=reinterpret_cast<const u32*>(humanTable+0xE80);
    const auto banks=*reinterpret_cast<const u16*>(humanTable+0x35E2);
    if ((id!=159 && (id<179 || id>184)) || !outdoor::motionReady(Motion(id),banks,clips[4*id],clips[4*12])) return false;
    // The native start-frame setter wraps 18 back to zero. Use the
    // last representable float before the endpoint of the reach.
    const float frame=reachFrame==outdoor::grabFrames ? 17.999998f : float(reachFrame);
    const bool ok=reinterpret_cast<PlayPose>(0x68D62C)(player,id,waiting ? 1 : 0,0,id==159 ? frame : 0.f,
        closing ? -1.f : 1.f,(waiting || closing) ? 8.f : 2.f,6.f,6.f,15);
    if (ok) {
        furniturePlayer=player;
        furnitureClip=id;
        clearToolLayer(player,0.f);
    }
    return ok;
}

bool ownLight=false, lampPalette=false, lampClock=false, terrainLight=false;
struct LampClass { u32 item; u8 index,slot; };
static_assert(sizeof(LampClass)==8);
outdoor::LampTransition lampTransition;
#ifndef OUTDOOR_LIGHT_TRIAL
outdoor::LampSwitchFade lampFade;
outdoor::LampSamples lampSamples;
#endif
LampClass lampClasses[previewSlots]{};
const float* lampTint(unsigned n,u32 actor,const float*& palette) {
    if (!lampPalette) return nullptr;
    auto& state=lampClasses[n];
    const auto item=requests[n].item;
    if (state.item!=item) {
        // The native resolver includes remake colours. Cache the index,
        // never the scene-owned palette pointer.
        state.index=reinterpret_cast<u8(*)(u32)>(gameSite(0x768520))(actor+0x5E4);
        state.item=item;
    }
    if (state.index>=10) return nullptr;
    if (!palette) palette=reinterpret_cast<const float*(*)()>(0x615404)();
    return palette ? palette+4+9*state.index : nullptr;
}
constexpr u32 pointInstance=0x94F6A4;
bool paletteWord(u32 site,u32 word) {
    return matches(gameSite(site),edition.expected(site,word));
}
#ifdef OUTDOOR_LIGHT_TRIAL
#include "light_trial.inc"
#endif
bool lightPath(u32 path) {
#ifdef OUTDOOR_LIGHT_TRIAL
    lightPair.first=lightPair.second=0;
    lightPair.transition={};
    lightPair.pending={};
    lightPair.groups.count=0;
#endif
    const bool existing=reinterpret_cast<bool(*)(u32)>(0x569FD4)(path);
    // Preserve existing maps and custom light files. Only this one check
    // requests the optional light. Its initializer keeps the game defaults.
    lampTransition={};
    lampFade={};
#ifndef OUTDOOR_LIGHT_TRIAL
    lampSamples={};
#endif
    ownLight=!existing && !reinterpret_cast<u32(*)()>(0x2F73AC)() &&
             Game::GetGameMode()==Game::OFFLINE && matches(pointInstance,0);
    // Colour lookup is optional on revisions with different code.
    lampPalette=ownLight && paletteWord(0x570164,0xEB07E0ED) &&
        paletteWord(0x768520,0xE92D4010) && paletteWord(0x768524,0xEB00011D) &&
        paletteWord(0x1E75BC,0xEB10B790) && paletteWord(0x615404,0xE59F0004) &&
        paletteWord(0x615408,0xE5900004) && paletteWord(0x61540C,0xE12FFF1E);
    lampClock=lampPalette && paletteWord(0x2FB41C,0xE59F0000) &&
        paletteWord(0x2FB420,0xE12FFF1E) && paletteWord(0x2FB424,0x00AD56B0);
    // ApplyParam copies the light-set byte into the fragment light index.
    terrainLight=ownLight && paletteWord(0x2AE064,0xE5D400A6) &&
        paletteWord(0x2AE068,0xE5840124);
    return existing || ownLight;
}
u32 lightUpdate(u32 light) {
    const auto regular=reinterpret_cast<u32(*)(u32)>(0x52110C)(light);
#ifdef OUTDOOR_LIGHT_TRIAL
    if (!ownLight || (!lightPair.owns(light) && !matches(pointInstance,light))) return regular;
    const bool secondary=light==lightPair.second;
    if (!secondary) {
        lightPair.pending={};
        lightPair.groups.count=0;
        lightPair.exposure=1.f;
        lampFade.beginScan(lampTransition.sources && lightPair.transition.sources);
    }
#else
    if (!ownLight || !matches(pointInstance,light)) return regular;
#endif
    auto on=reinterpret_cast<u8*>(light+0x244);
    auto end=reinterpret_cast<float*>(light+0x240);
    // Once the native fade is complete, an empty visual set needs
    // neither a player lookup nor a scan of the furniture table.
    if (!liveActors.visual && !*on && *end==0.f) return regular;
#ifdef OUTDOOR_LIGHT_TRIAL
    outdoor::NearestLamp primary;
    auto& lamp=secondary ? lightPair.pending : primary;
#else
    outdoor::NearestLamp lamp;
    float shade=1.f;
    lampSamples.begin(lampFade.tap,lampFade.fluorescent);
    const bool mixing=lampSamples.mixing;
#endif
    if ((progress.load()&15)==15 && (entryFade ? offlineTown() : inTown())) {
#ifdef OUTDOOR_LIGHT_TRIAL
        // Only the first callback visits actors and ticks materials.
        const u32 player=secondary ? 0 : reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
#else
        const u32 player=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0);
#endif
        // The collision origin advances only on the final slide update.
        // Reuse the root position already sampled for sound during a floor step.
        const auto playerPos=listenerReady && player && grip.player==player &&
            !grip.upper && grip.drag.moving() ? listener : reinterpret_cast<const float*>(player+0x14);
        const u32 tv=tvTable.load();
        // Scene-owned palette, shared only within this pass.
        const float* palette=nullptr;
        if (player && outdoor::linkedTable(tv)) for (auto bits=liveActors.visual;bits;) {
            const unsigned n=outdoor::ActiveSet::take(bits);
            using outdoor::Visual;
            const auto mode=visuals[n];
            if (mode==Visual::None) continue;
            const auto actor=traces[n].actor.load();
            if (!actor || !traces[n].matrices.load() ||
                !outdoor::visualRegistered(reinterpret_cast<const u32*>(table),actor,lampClasses[n].slot) ||
                *reinterpret_cast<const u32*>(actor+0x5E4)!=requests[n].item ||
                *reinterpret_cast<const u8*>(actor+0xE)!=1) continue;
            const auto vt=*reinterpret_cast<const u32*>(actor);
            if (vt!=tv-0x2ACD4+(mode==Visual::Lamp ? 0x2B764 : outdoor::effectTable)) continue;
            const bool emits=outdoor::emitsLight(mode);
            // The village skips the shade transition at 0x5700DC. Keep
            // the native material tick and never invoke the room manager.
            const bool dark=outdoor::restoringDark(pendingPower[n]!=0,layout.pieces[recordIndex[n]].power);
            const u8 power=dark ? 0 : *reinterpret_cast<const u8*>(actor+0x7A3);
            if (outdoor::shadeReady(power,*reinterpret_cast<const u16*>(actor+0x764),
                                    *reinterpret_cast<const u32*>(actor+0x784)))
                reinterpret_cast<bool(*)(u32,int,int,int)>(0x6A93C0)(actor+0x768,power,1,0);
            if (!emits) continue;
            const bool lit=!dark && *reinterpret_cast<const u8*>(actor+0x834)==1;
#ifndef OUTDOOR_LIGHT_TRIAL
            float gain=lit ? 1.f : 0.f;
            if (lampSamples.active&(1u<<n)) {
                const float current=*reinterpret_cast<const float*>(actor+0x770);
                const float previous=lampSamples.sample(n,lit,current);
                if (mixing) gain=previous;
            }
            if (!gain) continue;
            if (!mixing && lampFade.follows(1u<<n)) shade=*reinterpret_cast<const float*>(actor+0x770);
#else
            if (lit) for (unsigned j=0;j<2;++j)
                if (lampFade.fades[j].follows(1u<<n))
                    lampFade.shades[j]=*reinterpret_cast<const float*>(actor+0x770);
#endif
            auto pos=reinterpret_cast<const float*>(actor+0x14);
            float top[3], lift=24.f;
            if (requests[n].layer) {
                // Follow the uncurved pivot while the saved anchor is already moving.
                top[0]=traces[n].x.load(std::memory_order_relaxed)*.01f;
                top[1]=pos[1];
                top[2]=traces[n].z.load(std::memory_order_relaxed)*.01f;
                pos=top;
                const auto support=layout.pieces[recordIndex[n]].support;
                if (support && support<=layoutSlots)
                    lift=outdoor::supportLift(u16(layout.pieces[support-1].item));
            }
#ifdef OUTDOOR_LIGHT_TRIAL
            const bool visible=lampFade.visible(n,lit,actor);
            lightPair.groups.add(n,pos,lift,visible,playerPos,visible ? lampTint(n,actor,palette) : nullptr);
#else
            if (!lamp.listener) lamp.listener=lampTransition.listen(playerPos);
            const float* tint=lampTint(n,actor,palette);
            float scaled[3];
            if (tint && gain<1.f) {
                for (unsigned k=0;k<3;++k) scaled[k]=gain*tint[k];
                tint=scaled;
            }
            lamp.offer(pos,playerPos,lift,tint,1u<<n);
#endif
        }
#ifdef OUTDOOR_LIGHT_TRIAL
        if (player && lightPair.groups.count) {
            const u32 mask=lightPair.second ?
                lightPair.groups.split(lampTransition.nearest,lightPair.transition.nearest) : 0;
            for (unsigned i=0;i<lightPair.groups.count;++i) {
                const auto& e=lightPair.groups.entries[i];
                if (!e.on) continue;
                const u32 bit=1u<<e.slot;
                auto& target=(mask&bit) ? lightPair.pending : primary;
                auto& transition=(mask&bit) ? lightPair.transition : lampTransition;
                if (!target.listener) target.listener=transition.listen(playerPos);
                target.offer(e.pos,playerPos,e.lift,e.coloured ? e.tint : nullptr,bit);
            }
        }
#endif
    } else *end=0;
#ifdef OUTDOOR_LIGHT_TRIAL
    auto& motion=secondary ? lightPair.transition : lampTransition;
    const auto before=motion.sources;
    if (!secondary) {
        if (lampFade.pending.active) lampFade.pending.finish();
        if (lampFade.tap) {
            lampFade.route(0,before,primary.sources);
            lampFade.route(1,lightPair.transition.sources,lightPair.pending.sources);
            lampFade.tap=0;
        }
        // Both intensities depend on overlap. Ease the stationary point
        // too when a switch changes the other group during a handoff.
        auto& steps=lightPair.exposureSteps;
        const auto& other=lightPair.transition;
        if (!primary.found || !lightPair.pending.found || !motion.sources || !other.sources)
            steps=0;
        else if (motion.sources!=primary.sources || other.sources!=lightPair.pending.sources)
            steps=7;
        else if (steps) --steps;
    }
    motion.moveTrial(reinterpret_cast<float*>(light+0xD8),lamp,*end>0.f);
    constexpr bool heldPoint=false;
#else
    if (lampSamples.active) lampSamples.finish();
    if (mixing) {
        lampFade={};
        // Gain already carries the shade fade. As for an isolated tap,
        // allow for the game's +10 radius step after this callback.
        *end=lamp.found ? 90.f : 0.f;
    }
    auto xyz=reinterpret_cast<float*>(light+0xD8);
    auto cast=reinterpret_cast<float*>(light+0xA8);
    const auto before=lampTransition.sources;
    const bool crossed=before==lamp.sources && lampTransition.nearest!=lamp.nearest;
    if (lampFade.tap) {
        lampFade.capture(before,lamp.sources,cast,xyz,lamp.x,lamp.y,lamp.z);
        lampTransition.dim=0;
    }
    const bool heldPoint=lampTransition.move(xyz,lamp,cast);
#endif
    if (lamp.found && !heldPoint) {
        float ceiling=1.f;
        if (lampClock) {
            const auto clock=reinterpret_cast<const u8*>(0xAD56B0);
            ceiling=outdoor::lampCeiling(clock[7],clock[8]);
        }
        // Include the terrain set on our point only. Preserve player and
        // furniture lighting and retain the same mask during fade-out.
        if (terrainLight) *reinterpret_cast<u8*>(light+0xA6)|=2;
        auto color=reinterpret_cast<float*>(light+0xA8);
#ifdef OUTDOOR_LIGHT_TRIAL
        const float prior[]={color[0],color[1],color[2]};
#endif
        lamp.apply(color,ceiling);
#ifdef OUTDOOR_LIGHT_TRIAL
        if (!secondary && lightPair.pending.found)
            lightPair.exposure=outdoor::overlapScale(primary,lightPair.pending,ceiling);
        if (lightPair.exposure<1.f) for (unsigned i=0;i<3;++i) {
            color[i]*=lightPair.exposure;
            color[i+4]*=lightPair.exposure;
        }
        motion.blendTrial(color,prior,lightPair.exposureSteps);
#endif
    }
#ifdef OUTDOOR_LIGHT_TRIAL
    auto cast=reinterpret_cast<float*>(light+0xA8);
    if (!lampFade.apply(secondary,before,lamp.sources,cast,*end,*on))
        *on=lamp.found;
#else
    if (!heldPoint && lampTransition.dim)
        outdoor::LampTransition::scalePoint(cast,float(6-lampTransition.dim)/6.f);
    if (!lampFade.apply(before,lamp.sources,cast,*end,*on,shade,xyz,crossed))
        *on=lamp.found;
    lampFade.finishWalk(cast,lampTransition.remaining);
#endif
    return regular;
}
bool lightDraw(u32 mgr,u32 fragment) {
    if (ownLight && (matches(pointInstance,fragment-0x11C)
#ifdef OUTDOOR_LIGHT_TRIAL
        || lightPair.owns(fragment-0x11C)
#endif
        ) &&
        !(*reinterpret_cast<const float*>(fragment-0x11C+0x240)>0)) return false;
    return reinterpret_cast<bool(*)(u32,u32)>(0x190B88)(mgr,fragment);
}
