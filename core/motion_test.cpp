#include "motion.hpp"
#include <cassert>
#include <cmath>
#include <initializer_list>

using namespace outdoor;
int main() {
    for (int sign : {-1,1}) for (bool eastWest : {false,true}) {
        Retreat step{};
        assert(step.start(32,32,32+(eastWest ? sign : 0),32+(eastWest ? 0 : sign)));
        Drag drag{windupFrames+3,false,0,0};
        float ear[]={100,112,200};
        drag.followStep(ear,step,13.5f);
        assert(ear[0]==100-step.dx*13.5f && ear[2]==200-step.dz*13.5f);
        drag.followStep(ear,step,-13.5f);
        drag.followStep(ear,step,NAN);
        drag.followStep(ear,step,33);
        assert(ear[0]==100 && ear[1]==112 && ear[2]==200);
    }
    ReachOrder<180> order{};
    static_assert(sizeof(order)==360,"two bytes per record");
    struct Cell { uint8_t x,z; } places[180]{};
    places[0]={41,30};
    places[179]={40,29};
    places[5]={39,29};
    places[6]={48,16};
    places[7]={16,32};
    order.enter(places);
    assert(order.newer(0,179) && order.newer(179,5));
    assert(order.newer(6,0) && order.newer(7,6));
    order.display(5);
    order.display(170);
    assert(order.newer(170,5) && order.newer(5,179));
    order.display(5);
    assert(order.newer(5,170) && order.newer(170,179));
    for (unsigned i=0;i<720;++i) {
        const auto slot=(i*17)%180;
        order.display(slot);
        for (unsigned j=0;j<180;++j) assert(order.newer(slot,j)==(slot!=j));
    }
    order.enter(places);
    assert(order.newer(179,5));
    for (unsigned quarter=0;quarter<4;++quarter) {
        const uint16_t axis=quarter<<14;
        for (int side : {-1,1}) {
            for (int delta : {0,4096,8191,8192,8193,10922,10923}) {
                const uint16_t yaw=axis+side*delta;
                assert(reachFacing(yaw,axis)==(delta<=10922));
                assert(reachAxis(yaw)==axis || reachAxis(yaw,true)==axis);
            }
        }
    }
    for (int sign : {-1,1}) {
        for (unsigned steps : {0u,4u,5u,7u}) {
            uint16_t yaw=uint16_t(sign*2732);
            const int chest[]={2732,2049,1537,1153,769,385,0,0,0,0};
            const int five[]={2732,2049,1537,1230,923,616,308,0,0,0};
            const int safe[]={2732,2049,1537,1318,1099,880,660,440,220,0};
            const int music[]={2732,2049,1537,1025,513,1,0,0,0,0};
            for (unsigned age=1;age<10;++age) {
                yaw=serviceYaw(yaw,0,age,steps);
                assert(int16_t(yaw)==sign*(steps==4 ? chest : steps==5 ? five : steps==7 ? safe : music)[age]);
            }
        }
    }
    for (float start : {237.284f,242.716f}) {
        for (unsigned steps : {0u,4u,5u,7u}) {
            float pos=start;
            for (unsigned age=0;age<=serviceDuration(steps);++age)
                pos=serviceLateral(pos,240.f,age,steps);
            assert(pos==(steps ? 240.f : int(start*4)*0.25f));
        }
    }
    assert(serviceDuration(4)==10 && serviceDuration(7)==12);
    assert(drawerSteps(23)==4 && drawerSteps(24)==7 && drawerSteps(25)==5 && !drawerSteps(26));
    assert(linearDrawer(.12361f,4) && !linearDrawer(.13614f,4));
    assert(linearDrawer(-.15312f,5) && !linearDrawer(.17014f,5));
    assert(linearDrawer(-.19168f,7) && !linearDrawer(.25172f,7));
    assert(!linearDrawer(0.f,0));
    float fine=240.15312f;
    for (unsigned age=3;age<=9;++age) {
        fine=serviceLateral(fine,240.f,age,5,true);
        if (age==3) assert(std::abs(fine-240.12250f)<.00003f);
    }
    assert(fine==240.f);
    float edge=229.71526f;
    for (unsigned age=0;age<=serviceDuration(7);++age)
        edge=serviceLateral(edge,240.f,age,7);
    assert(edge==240.f);
    for (bool pull:{false,true}) {
        assert(surfaceProgress(0,pull)==0 && surfaceProgress(2,pull)==0);
        for (unsigned f=3;f<=surfaceArrival;++f)
            assert(surfaceProgress(f,pull)>surfaceProgress(f-1,pull));
        assert(surfaceProgress(surfaceArrival,pull)==1 && surfaceProgress(99,pull)==1);
    }
    assert(surfaceProgress(3,true)>surfaceProgress(3,false));
    assert(surfaceProgress(22,true)<surfaceProgress(22,false));

    // Indoor desktop TV diagonally ahead, from the Y press to the
    // last rotation update. The tabletop item disappears at +11.
    uint16_t yaw=32768;
    for (int angle:{31840,31015,30282,29630,29050,28535,28077,27670,27308,26986,
                   26700,26444,26188,25932,25676,25420,25164,24908,24652,24410}) {
        yaw=pickupYaw(yaw,24410);
        assert(yaw==angle);
        assert(pickupYaw(uint16_t(-yaw),uint16_t(-24410))==uint16_t(-pickupYaw(yaw,24410)));
    }
    assert(pickupYaw(65535,12)==12 && pickupYaw(20,65520)==65520);
    assert(pickupYaw(65530,300)==250 && pickupYaw(250,300)==300);

    for (auto expected:{Motion::pickup,Motion::pickupTop,Motion::pickupFar,
                       Motion::pickupWall,Motion::pickupLowWall}) {
        PocketSound cue{};
        const unsigned frame=(expected==Motion::pickup || expected==Motion::pickupWall)?21:23;
        const auto clip=uint16_t(expected);
        assert(!cue.due(7,196,clip,frame));
        cue.expected=expected;
        cue.player=7;
        for (unsigned t=0;t<28;++t) assert(cue.due(7,196,clip,t)==(t==frame));
        assert(!cue.due(7,196,clip,frame));
        cue.player=7;
        assert(!cue.due(7,196,159,frame-2) && !cue.player);
        cue.player=7;
        assert(!cue.due(7,6,clip,frame) && !cue.player);
        cue.player=7;
        assert(!cue.due(8,196,clip,frame) && !cue.player);
        cue.player=7;
        assert(!cue.due(7,196,clip,frame+1) && !cue.player);
    }
    for (unsigned kind:{1,2,3,4,5,6,7,8,9,10,11,12,14,15,16,17,18,19,20,23,25,35,36,38,39,40,41,42,43,44,45,46,47,48,49,51,54,55,56,57,58,59,60,61,62,63,65,75,76,79,80,83,84}) assert(gripOnPress(kind));
    for (unsigned kind:{0,53}) assert(!gripOnPress(kind));
    assert(gripOnPress(53,true) && !gripOnPress(0,true));
    for (unsigned kind:{2,3,4,5,6,7,8,9,10,41,42,51,61,63}) assert(gripFrames(kind)==6);
    assert(turnDelta(true)==-1 && turnDelta(false)==1);
    assert(unsigned(turnClip(true))==165 && unsigned(turnClip(false))==164);
    for (unsigned n=0;n<=turnFrames;++n) {
        assert(turnPose(n,196,164)==(n==23 || n==11));
        assert(turnPose(n,196,165)==(n==23 || n==11));
        assert(!turnPose(n,196,159));
        assert(!turnPose(n,6,165));
    }
    for (auto clip:{Motion::pushBegin,Motion::pullBegin,Motion::push,Motion::pull})
        assert(moveBlend(clip)==3);
    assert(moveBlend(Motion::left)==8 && moveBlend(Motion::right)==8);
    assert(!moveBlend(Motion::pickup) && !moveBlend(Motion::pickupTop) && !moveBlend(Motion::hold));
    assert(gripFrames(80)==5 && menuGrip(80));
    assert(gripFrames(79)==5 && menuGrip(79));
    for (unsigned script=0;script<6;++script)
        for (unsigned next=0;next<5;++next) {
            assert(consolePhase(79,script,next)==((script==3 && !next) || (script==4 && next==2)));
            assert(consolePhase(80,script,next)==(script==2 && next<2));
            assert(!consolePhase(84,script,next));
        }
    for (unsigned kind:{49,54,56,75,76,83,84}) assert(gripFrames(kind)==5 && menuGrip(kind));
    for (unsigned h=1;h<grabFrames;++h) {
        const unsigned frame=drawerReachFrame(h-1);
        assert(frame==(h<2 ? 4 : h>=16 ? 18 : h+2));
    }
    assert(storageRequestAge(drawerMotion(23))==10);
    assert(storageRequestAge(drawerMotion(25))==12);
    for (unsigned age : {6u,10u,13u,20u,21u}) {
        const auto length=settledFrames(21,age);
        assert(length==(age==21 ? 21 : age+1));
        assert(settledFrames(length,age+1)==length);
    }
    assert(drawerMotion(23).clip==179 && drawerMotion(23).frames==10);
    assert(drawerMotion(24).clip==181 && drawerMotion(24).frames==16);
    assert(drawerMotion(25).clip==183 && drawerMotion(25).frames==11);
    assert(drawerMotion(26).clip==159 && drawerMotion(26).frames==21);
    for (unsigned k=0;k<256;k++) {
        assert(bool(drawerMotion(k).frames)==bool(drawerMotion(k).clip));
        assert(bool(drawerMotion(k).clip)==(k>=23 && k<=26));
        const bool two=k==56 || k==75 || k==76 || k==83 || k==84;
        const bool one=k==49 || k==54 || k==79 || k==80;
        assert(serviceCueDelay(k)==(two ? 2u : one ? 1u : 0u));
        assert(releaseMenu(k)==(two || one || family(k)==Family::Stereo));
        assert(menuGrip(k)==(releaseMenu(k) || family(k)==Family::Dresser));
        assert(consoleGame(k)==(k==79 || k==80));
        assert(scripted(k)==(k==56 || k==83 || k==84));
        assert(fortune(k)==(k==49 || k==54));
        for (unsigned phase=0;phase<4;++phase)
            assert(compacting(k,phase)==(k==76 && phase==2));
        assert(disposal(k)==(k==75 || k==76));
    }
    for (unsigned kind:{1,2,3,4,6,7,8,9,10,41,42,45,46,48,57,58,59,60,61,63}) {
        assert(floorReach(kind,0));
        for (unsigned shape=1;shape<6;++shape) assert(floorReach(kind,shape)==(shape<=4));
    }
    for (unsigned kind:{5,16,23,35,39,47,49,51,56,75,79})
        assert(!floorReach(kind,0));
    // A wide model can change its actor pivot without changing tiles.
    // Every position between the end centres is a valid straight reach.
    for (uint8_t rot=0;rot<4;++rot) {
        const acnl_outdoor::Placement area{0x2A5F,7,11,2,1,rot};
        const float cx=area.centerX(),cz=area.centerZ();
        const float halfX=rot&1 ? 0 : 16;
        const float halfZ=rot&1 ? 16 : 0;
        for (int sign:{-1,1}) {
            for (int off:{-30,-16,-10,0,10,16,30}) {
                auto ns=reachDelta(area,cx+off,cz+sign*(31+halfZ),sign==1 ? 0x8000 : 0);
                auto ew=reachDelta(area,cx+sign*(31+halfX),cz+off,sign==1 ? 0xC000 : 0x4000);
                assert(ns.depth==31 && ew.depth==31);
                assert(ns.side==(std::abs(off)<=halfX ? 0 : (off<0 ? -halfX : halfX)-off));
                assert(ew.side==(std::abs(off)<=halfZ ? 0 : (off<0 ? -halfZ : halfZ)-off));
            }
        }
        const acnl_outdoor::Placement large{0x2F48,7,10,3,2,rot};
        auto edge=reachDelta(large,large.endX()*32-10.f,large.endY()*32+15.f,0x8000);
        assert(edge.depth==31 && edge.side==-6);
        const acnl_outdoor::Placement square{0x2C1A,7,10,2,2,rot};
        auto near=reachDelta(square,246,399,0x8000);
        auto corner=reachDelta(square,278,399,0x8000);
        assert(near.depth==31 && !near.side && corner.side==-6 && corner.depth==31);
    }
    assert(approachAt(14,31)==Approach::use);
    assert(approachAt(-14,31)==Approach::use);
    assert(approachAt(14.01f,31)==Approach::outside);
    assert(approachAt(-14.01f,31)==Approach::outside);
    assert(approachAt(0,32)==Approach::reach);
    assert(approachAt(0,32.01f)==Approach::outside);
    assert(approachAt(0.25f,31.18f)==Approach::use);
    assert(approachAt(0.25f,31.24f)==Approach::reach);
    assert(approachAt(0,31.31f)==Approach::use);
    assert(approachAt(0,31.35f)==Approach::reach);
    assert(approachAt(0,0)==Approach::outside);
    assert(approachAt(NAN,31)==Approach::outside);
    assert(approachAt(0,NAN)==Approach::outside);
    assert(followReach({15,33}) && followReach({-15,30}));
    assert(!followReach({15.01f,31}) && !followReach({0,33.01f}));
    assert(!followReach({NAN,31}) && !followReach({0,NAN}));
    for (unsigned t=1;t<=6;++t) {
        const float remaining=float(10-t);
        assert(smallReachStep({0,31+.031f*remaining},t));
        assert(!smallReachStep({0,31+.032f*remaining},t));
    }
    assert(!smallReachStep({.25f,31.25f},1));
    assert(reachContact({14,31},false,0x8000,0x8000));
    assert(!reachContact({15,31},true,0x8000,0x8000));
    assert(!reachContact({0,31.5f},false,0x8000,0x8000));
    assert(!reachContact({0,31},true,0x4000,0x8000));
    assert(std::abs(reachShift(14,0)-1.22034f)<0.0001f);
    for (float start:{-6.f,-3.f,0.f,3.f,6.f}) {
        float x=start;
        for (unsigned i=0;i<12;++i) {
            x+=reachShift(-x,i);
            assert(std::abs(x)<=std::abs(start));
            if (i==5) assert(std::abs(x-start*0.4526f)<0.004f);
        }
        assert(x==0);
    }
    assert(!reachShift(16,1) && !reachShift(-16,0) && !reachShift(2,13));
    assert(reachShift(.02995f,10)==.02995f);
    assert(reachShift(.03172f,10)<.03172f);
    for (float x:{-14.f,14.f}) {
        for (unsigned tick=0;tick<12;++tick) x+=reachShift(-x,tick);
        assert(std::abs(std::abs(x)-.0041f)<.0001f);
        assert(x+reachShift(-x,12)==0.f);
    }
    ReactionEnd end{};
    end.update(196,159);
    assert(!end.busy());
    end.update(196,619);
    assert(end.busy());
    for (unsigned i=1;i<=3;++i) {
        end.update(6,12);
        assert(end.busy()==(i<=2));
    }
    end.update(196,619);
    end.update(13,14);
    assert(!end.busy());
    assert(reactsToTrigger(0x2B22) && !reactsToTrigger(0x2B23));
    assert(warmsHands(0x2B36) && warmsHands(0x2C19) && warmsHands(0x2C1A));
    assert(!warmsHands(0x2C44) && !warmsHands(0x2B35) && !warmsHands(0x2C1B));
    assert(gripFrames(38)==5 && gripFrames(23)==6 && gripFrames(45)==6);
    assert(slideYaw(0,-1,false)==0x8000 && slideYaw(0,1,true)==0x8000);
    assert(slideYaw(1,0,false)==0x4000 && slideYaw(-1,0,true)==0x4000);
    assert(slideYaw(0,1,false)==0 && slideYaw(0,-1,true)==0);
    assert(slideYaw(-1,0,false)==0xC000 && slideYaw(1,0,true)==0xC000);
    for (unsigned yaw=0;yaw<65536;yaw+=0x4000) {
        for (bool pull:{false,true}) {
            for (unsigned kind:{43u,44u}) {
                const uint16_t axis=yaw+(kind==44 ? 0x4000 : 0);
                assert(wheelRate(kind,yaw,axis,pull)==(pull ? -1 : 1));
                assert(wheelRate(kind,yaw,axis^0x8000,pull)==(pull ? 1 : -1));
                assert(!wheelRate(kind,yaw,axis^0x4000,pull));
                assert(!wheelRate(kind,yaw,axis^0xC000,pull));
                assert(wheelSound(kind,1) && !wheelSound(kind,0));
                assert(wheelSound(kind,-1)==(kind==43));
            }
            assert(!wheelRate(42,yaw,yaw,pull) && !wheelSound(42,1));
        }
    }
    for (bool pull:{false,true}) {
        Drag d{1,pull,0,0};
        for (;d.tick<=6;++d.tick) assert(d.active() && !d.moving() && unsigned(d.clip())==(pull?160:162));
        for (;d.tick<=31;++d.tick) {
            assert(!d.finished() && unsigned(d.clip())==(pull?161:163));
            assert(d.clip(true)==Motion::hold);
        }
        assert(d.finished());
    }
    assert(pickupStep(1,196,170,0,Motion::pickupLowWall)==Cue::take);
    assert(pickupStep(4,196,169,3,Motion::pickupWall)==Cue::wait);
    assert(pickupStep(5,196,169,4,Motion::pickupWall)==Cue::take);
    assert(pickupStep(5,196,170,4,Motion::pickupWall)==Cue::cancel);
    assert(pickupClip(false,true)==Motion::pickup);
    assert(pickupClip(true,true)==Motion::pickupFar);
    assert(pickupStep(4,196,167,3,Motion::pickupFar)==Cue::wait);
    assert(pickupStep(5,196,167,4,Motion::pickupFar)==Cue::take);
    assert(pickupStep(5,196,166,4,Motion::pickupFar)==Cue::cancel);
    assert(pickupStep(5,196,167,4,Motion::pickupTop)==Cue::cancel);
    assert(pickupStep(3,196,166,2,Motion::pickupTop)==Cue::wait);
    assert(pickupStep(4,196,166,3,Motion::pickupTop)==Cue::wait);
    assert(pickupStep(5,196,166,4,Motion::pickupTop)==Cue::take);
    assert(pickupStep(4,196,37,3,Motion::pickupTop)==Cue::cancel);
    assert(pickupStep(4,196,166,3)==Cue::cancel);
    assert(pickupStep(2,196,37,1)==Cue::take);
    assert(pickupStep(1,6,12,88)==Cue::wait);
    assert(pickupStep(1,196,37,0)==Cue::take);
    assert(pickupStep(1,196,166,0,Motion::pickupTop)==Cue::wait);
    assert(pickupStep(7,196,37,6)==Cue::take);
    assert(pickupStep(7,196,168,6)==Cue::cancel);
    assert(pickupStep(7,6,37,6)==Cue::cancel);
    assert(pickupStep(7,196,37,14)==Cue::cancel);
    assert(pickupStep(19,196,37,0)==Cue::cancel);
    assert(motionReady(Motion::pickup,1,1,2));
    assert(motionReady(Motion::hold,1,1,2));
    for (auto m:{Motion::push,Motion::pull,Motion::left,Motion::right,Motion::pickupTop,Motion::pushBegin,Motion::pullBegin}) {
        assert(!motionReady(m,1,1,2));
        assert(!motionReady(m,3,2,2));
        assert(!motionReady(m,3,0,2));
        assert(motionReady(m,3,1,2));
    }
    assert(lampType(0x2C7E,1,0x16) && lampType(0x2FAA,1,0x1A));
    assert(!lampType(0x2B2B,1,0x0E) && !lampType(0x2C51,59,0x30));
    for (auto use:{ActorUse::Restore,ActorUse::Reach,ActorUse::Interaction}) {
        assert(requiredMatrices(use,true)==30);
        assert(requiredMatrices(use,false)==(use==ActorUse::Interaction ? 30 : 1));
    }
    assert(restoringDark(true,1) && !restoringDark(false,1));
    assert(!restoringDark(true,0) && !restoringDark(true,2));
    assert(emitsLight(visualType(0x2AFC,61,0x22)));
    assert(emitsLight(visualType(0x2D7B,61,0x22)));
    assert(emitsLight(visualType(0x2DD9,61,0x22)));
    assert(emitsLight(visualType(0x2C7C,61,0x2E)));
    // Validate every hint, including empty, moved and recycled slots.
    {
        uint32_t entries[38]{};
        for (unsigned i=0;i<38;++i) {
            uint8_t hint=255;
            entries[i]=123;
            assert(visualRegistered(entries,123,hint) && hint==i);
            assert(visualRegistered(entries,123,hint));
            entries[i]=456;
            const unsigned next=(i+1)%38;
            entries[next]=123;
            assert(visualRegistered(entries,123,hint) && hint==next);
            entries[next]=0;
            assert(!visualRegistered(entries,123,hint) && hint==38);
            assert(!visualRegistered(entries,0,hint));
            entries[i]=0;
        }
    }
    assert(emitsLight(visualType(0x2FAA,1,0x1A)));
    assert(!emitsLight(visualType(0x2E77,61,0x0A)));
    assert(!emitsLight(Visual::None));
    assert(visualType(0x2C7C,61,0x2E)==Visual::LitEffect);
    assert(visualType(0x2E77,61,0x0A)==Visual::Effect);
    assert(visualType(0x2C7E,1,0x16)==Visual::Lamp);
    assert(visualType(0x2C44,2,0x0A)==Visual::None);
    assert(lampType(0x2C7C,61,0x2E) && lampType(0x2CA0,61,0x26));
    assert(!lampType(0x2B35,61,0x06) && !lampType(0x2FCE,61,0x0E));
    assert(!lampType(0x2C43,61,0x0A) && !lampType(0x2C7C,62,0x2E));
    assert(lampType(0x2A28,1,0x2A));
    assert(!lampType(0x2A14,1,0x20));
    assert(!lampType(0x2f28,41,0x20));
    assert(!lampType(0x2a5e,39,0x0a));
    assert(shadeReady(1,0x1611,1) && shadeReady(0,0x169F,1));
    assert(!shadeReady(255,0x1611,1) && !shadeReady(0,0x1611,0));
    assert(!shadeReady(1,0x1411,1));
    const float a[]={96,112,16}, b[]={144,112,16}, c[]={500,112,16};
    const float player[]={16,112,16},bad[]={NAN,0,16};
    {
        LampSamples samples;
        constexpr uint32_t high=1u<<31;
        samples.begin(high,high);
        assert(!samples.mixing && samples.sample(31,true,0.f)==0.f);
        samples.finish();
        samples.begin(1,1);
        assert(samples.mixing && samples.sample(31,true,.1f)==0.f);
        assert(samples.sample(0,true,0.f)==0.f);
        samples.finish();
        samples.begin(high,0);
        assert(samples.sample(31,false,2.98e-8f)==.1f);
        samples.finish();
        assert(samples.active==high); // slot zero disappeared
        samples.begin(0,0);
        assert(samples.sample(31,false,0.f)==0.f);
        samples.finish();
        assert(!samples.active && !samples.mixing);
        for (unsigned i=0;i<=36;++i) {
            samples.begin(i ? 0 : high,high);
            assert(samples.sample(31,true,0.f)==(i==36 ? 1.f : 0.f));
            samples.finish();
        }
        assert(!samples.active);
        samples.begin(high,high);
        samples.begin(1,0);
        samples.retire(31);
        assert(samples.mixing);
        samples.retire(0);
        assert(!samples.active && !samples.mixing);
    }
    {
        LampSwitchFade fade;
        float color[]={1,.5f,0,9,.25f,.125f,0};
        uint8_t active=0;
        float end=0;
        constexpr uint32_t bit=1u<<31;
        for (bool lit : {true,false}) {
            fade.tap=bit;
            const auto mask=lit ? bit : 0u;
            for (unsigned t=0;t<=5;++t) {
                if (lit) {
                    color[0]=1; color[1]=.5f;
                    color[4]=.25f; color[5]=.125f;
                }
                assert(fade.apply(t ? mask : (mask^bit),mask,color,end,active));
                const auto level=lit ? t : 5-t;
                assert(active==(level!=0) && end==(level ? 90.f : 0.f));
                if (level) {
                    assert(std::fabs(color[0]-.2f*level)<.00001f);
                    assert(color[1]==color[0]*.5f && color[4]==color[0]*.25f);
                    assert(color[5]==color[4]*.5f && !color[2] && !color[6]);
                }
                assert(color[3]==9);
            }
            assert(!fade.apply(mask,mask,color,end,active));
        }
        // Restores, pickups and other light sources keep the native path.
        assert(!fade.apply(0,1,color,end,active));
        assert(!fade.apply(1,0,color,end,active));
        fade.tap=bit;
        assert(!fade.apply(1,bit|1,color,end,active));
        fade.tap=bit;
        assert(fade.apply(0,bit,color,end,active));
        assert(!fade.apply(bit,bit|1,color,end,active));
        assert(!fade.apply(bit|1,bit,color,end,active));
    }
    {
        LampSwitchFade fade;
        uint8_t on=0;
        float radius=0;
        fade.tap=fade.fluorescent=4;
        assert(fade.follows(4) && !fade.follows(2));
        float last=0;
        unsigned frame=0;
        for (float shade : {0.f,0.f,.1f,.2f,.3f,.2f,.1f,.3f,.4f,.5f,.4f,.3f,.3f,.5f,.7f,.9f,1.f,1.f}) {
            float color[]={1,0,0,1,.25f,0,0};
            assert(fade.apply(frame++ ? 4 : 0,4,color,radius,on,shade));
            assert(on==(last>0) && radius==(on ? 90.f : 0.f));
            if (on) assert(color[0]==last && color[4]==last*.25f);
            last=shade;
        }
        assert(!fade.follows(4));
        float color[]={1,0,0,1,.25f,0,0};
        // Switching off during the unlit delay must not flash full colour.
        fade.tap=4;
        assert(fade.apply(0,4,color,radius,on,0) && !on);
        fade.tap=4;
        assert(!fade.apply(4,0,color,radius,on,0) && !on);
        // A stalled controller cannot leave the point disabled indefinitely.
        fade.tap=4;
        for (unsigned i=0;i<36;++i) assert(fade.apply(i ? 4 : 0,4,color,radius,on,0));
        assert(on && !fade.follows(4));
    }
    {
        LampSwitchFade fade;
        float color[]={.32f,.32f,.32f,1,.08f,.08f,.08f};
        float xyz[]={1360,136,912};
        uint8_t on=1;
        float end=100;
        for (bool adding : {true,false}) {
            uint32_t from=adding ? 1 : 3, to=adding ? 3 : 1;
            fade.tap=2;
            const float z=adding ? 944 : 912;
            fade.capture(from,to,color,xyz,1360,136,z);
            for (unsigned i=0;i<=5;++i) {
                color[0]=adding ? .64f : .32f;
                color[4]=color[0]*.25f;
                xyz[2]=z;
                assert(!fade.apply(i ? to : from,to,color,end,on,1,xyz));
                const float fraction=(adding ? i : 5-i)*.2f;
                assert(std::fabs(color[0]-.32f*(1+fraction))<.00001f);
                assert(color[4]==color[0]*.25f && color[1]==.32f);
                assert(std::fabs(xyz[2]-(912+32*fraction))<.0001f);
                assert(end==100 && on);
            }
        }
        // A lamp within range can occupy a panel or the next tile.
        // Reject distant, invalid and unrelated pivots.
        fade.tap=2;
        fade.capture(1,3,color,xyz,1360,136,976);
        assert(fade.shared);
        fade.capture(1,3,color,xyz,1357,148,944);
        assert(fade.shared);
        fade.capture(1,3,color,xyz,1360,136,1009);
        assert(fade.shared && fade.separated);
        fade.capture(1,3,color,xyz,1360,136,1169);
        assert(!fade.shared);
        fade.capture(1,3,color,xyz,1360,137,1008);
        assert(fade.shared && fade.separated);
        fade.capture(1,3,color,xyz,1360,149,1008);
        assert(!fade.shared);
        fade.capture(1,3,color,xyz,1360,136,NAN);
        assert(!fade.shared);
        fade.capture(1,3,color,xyz,1360,160,944);
        assert(!fade.shared);
        fade.capture(1,7,color,xyz,1360,136,944);
        assert(!fade.shared);
        fade.capture(1,3,color,xyz,1360,136,944);
        assert(fade.shared);
        fade.fluorescent=2;
        assert(!fade.apply(1,3,color,end,on,0,xyz));
        assert(fade.follows(2));
        assert(!fade.apply(3,7,color,end,on,0,xyz));
        assert(!fade.follows(2));
        fade.tap=2;
        fade.capture(1,3,color,xyz,1360,136,944);
        assert(!fade.apply(1,3,color,end,on,0,xyz));
        xyz[2]=1009;
        assert(!fade.apply(3,3,color,end,on,0,xyz));
        assert(!fade.follows(2) && xyz[2]==1009);

        // A resident passes the midpoint while the second bulb starts.
        // Keep the twelve-step walk independent of the changing gain.
        xyz[2]=912;
        fade.tap=2;
        fade.capture(1,3,color,xyz,1360,136,944);
        assert(!fade.apply(1,3,color,end,on,.3f,xyz));
        color[0]=.64f;
        xyz[2]=944;
        assert(!fade.apply(3,3,color,end,on,.2f,xyz));
        assert(std::fabs(xyz[2]-921.6f)<.001f);
        LampTransition moving;
        moving.sources=3;
        moving.nearest=2;
        NearestLamp next;
        next.found=true;
        next.x=1360; next.y=136; next.z=912;
        next.sources=3;
        next.nearest=1;
        for (unsigned j=1;j<=12;++j) {
            const bool crossed=moving.nearest!=next.nearest;
            moving.move(xyz,next);
            color[0]=.64f;
            assert(!fade.apply(3,3,color,end,on,.2f,xyz,crossed));
            assert(std::fabs(xyz[2]-(921.6f-.8f*j))<.001f);
            assert(std::fabs(color[0]-.384f)<.0001f);
        }
    }
    {
        // No intermediate light in the gap. Both switch directions
        // visit exactly the same intensities and endpoints in reverse.
        for (float lift : {0.f,12.f}) for (float distance : {97.f,128.f,256.f}) {
            LampSwitchFade fade;
            float color[]={.32f,.32f,.32f,1,.08f,.08f,.08f};
            float xyz[]={1360,136,944-distance};
            float end=100;
            uint8_t on=1;
            for (bool adding : {true,false}) {
                const unsigned from=adding ? 1 : 3, to=adding ? 3 : 1;
                const float z=adding ? 944 : 944-distance;
                fade.tap=2;
                fade.capture(from,to,color,xyz,1360,adding ? 136+lift : 136,z);
                for (unsigned i=0;i<=5;++i) {
                    color[0]=adding ? .64f : .32f;
                    color[4]=color[0]*.25f;
                    xyz[1]=adding ? 136+lift : 136;
                    xyz[2]=z;
                    assert(!fade.apply(i ? to : from,to,color,end,on,1,xyz));
                    const float levels[]={.32f,.16f,.16f,.32f,.48f,.64f};
                    const unsigned k=adding ? i : 5-i;
                    assert(std::fabs(color[0]-levels[k])<.00001f);
                    assert(color[4]==color[0]*.25f && color[3]==1);
                    assert(xyz[1]==(k<2 ? 136 : 136+lift));
                    assert(xyz[2]==(k<2 ? 944-distance : 944));
                    assert(end==100 && on);
                }
            }
            fade.tap=fade.fluorescent=2;
            fade.capture(1,3,color,xyz,1360,136,944);
            const float samples[]={0,.1f,.2f,.1f,.3f,1,1};
            for (unsigned i=0;i<7;++i) {
                color[0]=.64f;
                xyz[2]=944;
                assert(!fade.apply(i ? 3 : 1,3,color,end,on,samples[i],xyz));
                const float want=i<2 ? (i ? .16f : .32f) : .64f*samples[i-1];
                assert(std::fabs(color[0]-want)<.00001f);
                assert(xyz[2]==(i<2 ? 944-distance : 944));
            }
        }
    }
    {
        // Three tiles apart, hold each endpoint and attenuate the sweep.
        LampSwitchFade fade;
        float color[]={.32f,.32f,.32f,1,.08f,.08f,.08f};
        float xyz[]={1360,136,848};
        float end=100;
        uint8_t on=1;
        fade.tap=2;
        fade.capture(1,3,color,xyz,1360,136,944);
        for (unsigned i=0;i<=5;++i) {
            color[0]=.64f;
            color[4]=.16f;
            xyz[2]=944;
            assert(!fade.apply(i ? 3 : 1,3,color,end,on,1,xyz));
            const float u=.2f*i;
            const float expected=.32f*(1+u)/(1+8*u*(1-u));
            assert(std::fabs(color[0]-expected)<.00001f);
            assert(color[4]==color[0]*.25f);
            assert(std::fabs(xyz[2]-(848+96*u))<.0001f);
        }
    }
    {
        // Crossing two tiles apart at 40% startup must not discard the
        // switch attenuation. The material finishes before the walk.
        LampSwitchFade fade;
        float color[]={.32f,.32f,.32f,1,.08f,.08f,.08f};
        float xyz[]={1360,136,880};
        float end=100;
        uint8_t on=1;
        fade.tap=fade.fluorescent=2;
        fade.capture(1,3,color,xyz,1360,136,944);
        assert(!fade.apply(1,3,color,end,on,.4f,xyz));
        color[0]=.64f; color[4]=.16f; xyz[2]=944;
        assert(!fade.apply(3,3,color,end,on,.5f,xyz));
        fade.finishWalk(color,0);
        const float initial=1-1/1.72f;
        assert(std::fabs(fade.loss-initial)<.00001f);
        for (int remaining=11;remaining>=0;--remaining) {
            color[0]=.64f; color[4]=.16f;
            xyz[2]=880+25.6f*remaining/12;
            assert(!fade.apply(3,3,color,end,on,1,xyz,remaining==11));
            fade.finishWalk(color,remaining);
            const float target=remaining==11 ? .48f : .64f;
            assert(std::fabs(color[0]-target*(1-initial*remaining/12))<.00001f);
            assert(color[4]==color[0]*.25f && color[3]==1);
        }
        assert(!fade.loss);
    }
    NearestLamp lamp;
    lamp.offer(c,player);
    lamp.offer(bad,player);
    assert(!lamp.found);
    lamp.offer(b,player);
    lamp.offer(a,player);
    lamp.offer(b,player);
    assert(lamp.found && lamp.x==96 && lamp.y==136 && lamp.z==16);
    const float mount[]={48,112,19};
    lamp.offer(mount,player,36);
    lamp.offer(a,player);
    assert(lamp.x==48 && lamp.y==148 && lamp.z==19);
    float colors[8]={0,0,0,1,0,0,0,1};
    lamp.apply(colors);
    assert(colors[0]==.32f && colors[1]==.235f && colors[2]==.14f);
    const float orange[]={.4f,.2f,0},red[]={.4f,0,0},invalid[]={.1f,NAN,.1f};
    const float far[]={272,112,16},mid[]={208,112,16};
    NearestLamp mix;
    mix.offer(a,player,24,orange);
    mix.offer(b,player,24,red);
    mix.offer(c,player,24,orange);
    mix.offer(bad,player,24,red);
    mix.offer(a,player,24,invalid);
    mix.offer(far,player,24,orange);
    mix.apply(colors);
    assert(mix.x==96 && mix.rgb[0]==.8f && mix.rgb[1]==.2f);
    assert(std::abs(colors[0]-.64f)<1e-6f && std::abs(colors[1]-.16f)<1e-6f);
    assert(colors[2]==0 && colors[3]==1 && colors[4]==colors[0]/4 && colors[7]==1);
    NearestLamp reverse;
    reverse.offer(b,player,24,red);
    reverse.offer(a,player,24,orange);
    assert(reverse.rgb[0]==mix.rgb[0] && reverse.rgb[1]==mix.rgb[1]);
    reverse.offer(mid,player,24,red);
    assert(reverse.rgb[0]>.8f && reverse.rgb[0]<1.2f);
    for (unsigned i=0;i<32;++i) mix.offer(b,player,24,orange);
    mix.apply(colors);
    assert(std::abs(colors[0]-.8f)<1e-6f && colors[4]<=.200001f);
    assert(std::abs(colors[1]/colors[0]-mix.rgb[1]/mix.rgb[0])<1e-6f);
    assert(lampCeiling(24,0)==1 && lampCeiling(12,60)==1);
    assert(lampCeiling(5,0)==1 && lampCeiling(19,0)==1);
    assert(lampCeiling(8,0)==.5f && lampCeiling(16,0)==.5f);
    for (unsigned t=0;t<1440;++t) {
        const auto current=lampCeiling(t/60,t%60);
        const auto next=lampCeiling((t+1)/60%24,(t+1)%60);
        assert(current>=.5f && current<=1 && std::abs(current-next)<.003f);
        if (t<480) assert(next<=current);
        else if (t>=960) assert(next>=current);
        else assert(next==current);
    }
    NearestLamp day;
    day.offer(a,player,24,orange);
    day.apply(colors,lampCeiling(12,0));
    assert(std::abs(colors[0]-.32f)<1e-6f);
    day.offer(b,player,24,red);
    day.apply(colors,lampCeiling(12,0));
    assert(std::abs(colors[0]-.4f)<1e-6f && std::abs(colors[1]-.1f)<1e-6f);
    day.apply(colors,lampCeiling(17,30));
    assert(std::abs(colors[0]-.6f)<1e-6f);

    LampTransition blend;
    float xyz[3]={};
    const float otherSide[]={176,112,16};
    auto pairAt=[&](const float* listener) {
        NearestLamp pair;
        pair.offer(a,listener,24,orange,1);
        pair.offer(b,listener,36,red,1u<<31);
        return pair;
    };
    const auto left=pairAt(player), right=pairAt(otherSide);
    assert(left.sources==0x80000001u && right.sources==left.sources);
    blend.move(xyz,left);
    assert(xyz[0]==96 && xyz[1]==136);
    for (int k=1;k<=12;++k) {
        blend.move(xyz,right);
        assert(xyz[0]==96+4*k && xyz[1]==136+k && xyz[2]==16);
    }
    blend.move(xyz,left);
    assert(xyz[0]==140);
    blend.move(xyz,right);
    assert(xyz[0]>140 && xyz[0]<141);
    // Pickup or switch off the near emitter during the transition.
    NearestLamp alone;
    alone.offer(a,player,24,orange,1);
    blend.move(xyz,alone);
    assert(xyz[0]==96 && !blend.remaining);
    NearestLamp carried;
    carried.offer(b,player,24,orange,1);
    blend.move(xyz,carried);
    assert(xyz[0]==144);
    blend.move(xyz,{});
    assert(!blend.sources && !blend.remaining && xyz[0]==144);
    blend.move(xyz,left);
    assert(xyz[0]==96);
    NearestLamp distant;
    distant.offer(a,otherSide,24,orange,1);
    distant.offer(mid,otherSide,24,red,1u<<31);
    blend.move(xyz,distant);
    assert(xyz[0]==208 && !blend.remaining);

    // With one colour buffer, hold the outgoing pivot until dark.
    // Reverse at every stage, including before the point changes ends.
    for (float lift : {0.f,12.f}) for (unsigned turn=1;turn<=12;++turn) {
        auto raised=distant;
        raised.y+=lift;
        LampTransition gap;
        float cast[]={.32f,.16f,.08f,1,.08f,.04f,.02f};
        gap.move(xyz,left,cast);
        float previous=.32f;
        for (unsigned tick=1;tick<=turn+12;++tick) {
            const auto& target=tick<=turn ? raised : left;
            const float oldX=xyz[0];
            if (!gap.move(xyz,target,cast)) {
                cast[0]=.32f; cast[4]=.08f;
                if (gap.dim) LampTransition::scalePoint(cast,(6-gap.dim)/6.f);
            }
            assert(xyz[0]==96 || xyz[0]==208);
            assert(xyz[1]==(xyz[0]==96 ? left.y : raised.y));
            assert(xyz[0]==oldX || !cast[0]);
            assert(std::fabs(previous-cast[0])<=.32f/6+.00001f);
            assert(cast[4]==cast[0]*.25f && cast[3]==1);
            previous=cast[0];
        }
        assert(xyz[0]==96 && !gap.dim && cast[0]==.32f);
    }

    // Newly streamed lights outside the handoff must not snap its pivot.
    LampTransition streamBlend;
    streamBlend.move(xyz,left);
    for (unsigned i=1;i<=12;++i) {
        auto incoming=right;
        if (i%2) incoming.sources|=4;
        streamBlend.move(xyz,incoming);
        assert(xyz[0]==96+4*i && xyz[1]==136+i);
    }
    streamBlend.move(xyz,left);
    assert(xyz[0]==140);
    streamBlend.move(xyz,alone);
    assert(xyz[0]==96 && !streamBlend.remaining);
    streamBlend.move(xyz,right);
    assert(xyz[0]==144 && !streamBlend.remaining);

    // Reversing in a two-tile aisle moves X from centre to +1 and -1.
    // Motion along Z must not force a new X measurement.
    LampTransition aisle;
    const float west[]={96,112,16}, east[]={160,112,16};
    const float west2[]={96,112,48}, east2[]={160,112,48};
    auto select=[&](float x,float z) {
        const float pos[]={x,112,z};
        NearestLamp scan;
        scan.listener=aisle.listen(pos);
        scan.offer(west,pos,24,red,1);
        scan.offer(east,pos,24,red,2);
        scan.offer(west2,pos,24,red,4);
        scan.offer(east2,pos,24,red,8);
        aisle.move(xyz,scan);
        return scan.nearest;
    };
    assert(select(128,16)==1 && select(129,48)==4 && select(127,16)==1);
    assert(select(130,16)==1 && select(131,16)==2);
    assert(select(128,48)==4);
    aisle.move(xyz,{});
    assert(select(129,48)==8);
    // Actual range is authoritative at both sides of the stream boundary.
    const float nearLimit[]={384,112,48}, beyond[]={385,112,48};
    const float held[]={128,48}, pos[]={129,112,48};
    NearestLamp edgeLamp;
    edgeLamp.listener=held;
    edgeLamp.offer(nearLimit,pos,24,red,1);
    edgeLamp.offer(beyond,pos,24,red,2);
    assert(edgeLamp.sources==1 && edgeLamp.found && edgeLamp.x==384);
    assert(edgeLamp.rgb[0]>0 && edgeLamp.rgb[0]<.01f);

    // Traversal order and switch states must not decide which side of
    // a lantern aisle receives the second point.
    const float centre[]={1328,112,944};
    const float columns[]={1264,1296,1360,1392};
    for (unsigned reverseOrder=0;reverseOrder<2;++reverseOrder) {
        for (unsigned switches=0;switches<4;++switches) {
            LampGroups groups{};
            for (unsigned i=0;i<32;++i) {
                const unsigned k=reverseOrder ? 31-i : i;
                const float loc[]={columns[k%4],112,816+32.f*(k/4)};
                groups.add(k,loc,24,switches&(1u<<(k%2)),centre,orange);
            }
            assert(groups.count==32 && groups.split()==(switches ? 0xccccccccu : 0u));
            groups.add(0,centre,24,true,centre,red);
            assert(groups.count==32);
        }
    }
    LampGroups groups{};
    groups.add(1,west,24,true,player,red);
    groups.add(31,east,24,false,player,nullptr);
    const uint32_t eastSlot=1u<<31, westSlot=1u<<1;
    assert(groups.count==2 && groups.split()==eastSlot);
    assert(groups.split(eastSlot,westSlot)==westSlot);
    assert(groups.split(eastSlot,0)==westSlot);
    assert(groups.split(0,westSlot)==westSlot);
    LampTransition fade;
    NearestLamp desk;
    desk.offer(east,player,24,orange,eastSlot);
    fade.move(xyz,desk);
    for (unsigned frame=1;frame<10;++frame) {
        fade.moveTrial(xyz,{},true);
        assert(!fade.sources && !fade.remaining && fade.nearest==eastSlot);
        assert(groups.split(fade.nearest,0)==westSlot);
    }
    fade.move(xyz,{});
    assert(!fade.nearest && groups.split(fade.nearest,0)==eastSlot);
    LampTransition shared;
    NearestLamp near, both;
    const float next[]={128,112,16};
    near.offer(west,player,24,orange,westSlot);
    both.offer(west,otherSide,24,orange,westSlot);
    both.offer(next,otherSide,24,orange,eastSlot);
    shared.moveTrial(xyz,near,false);
    for (int i=1;i<=8;++i) {
        shared.moveTrial(xyz,both,true);
        assert(xyz[0]==96+4*i);
    }
    shared.moveTrial(xyz,near,true);
    assert(xyz[0]==124);
    shared.moveTrial(xyz,both,true);
    assert(xyz[0]==124.5f);
    shared.moveTrial(xyz,{},true);
    shared.moveTrial(xyz,near,true);
    assert(xyz[0]>120 && xyz[0]<121);
    shared.moveTrial(xyz,desk,true);
    assert(xyz[0]==160 && !shared.remaining);
    shared.moveTrial(xyz,{},false);
    shared.moveTrial(xyz,both,false);
    assert(xyz[0]==128 && !shared.remaining);
    shared.moveTrial(xyz,right,true);
    assert(xyz[0]==144 && xyz[1]==148 && !shared.remaining);
    float prior[]={.32f, .32f, 0.f};
    for (unsigned i=1;i<=8;++i) {
        float nextColor[]={.64f,.32f,0.f,1.f,.16f,.08f,0.f,1.f};
        shared.blendTrial(nextColor,prior,8-i);
        assert(std::abs(1.f/nextColor[0]-((8-i)/.32f+i/.64f)/8.f)<.00001f);
        assert(nextColor[4]==nextColor[0]*.25f && nextColor[1]==.32f && nextColor[2]==0);
        prior[0]=nextColor[0];
    }
    LampGroups moving{};
    for (int i=-128;i<=128;++i) {
        moving.count=0;
        const float pivot[]={96.f+i,112,48};
        moving.add(31,pivot,24,true,player,orange);
        assert(moving.split(westSlot,eastSlot)==eastSlot);
        assert(moving.split(eastSlot,westSlot)==0);
        moving.add(1,west,24,true,player,red);
        assert(moving.split(westSlot,eastSlot)==eastSlot);
        assert(moving.split(eastSlot,westSlot)==westSlot);
    }
    const float distantRow[]={96,112,112};
    groups.add(32,distantRow,24,true,player,red);
    groups.add(3,bad,24,true,player,red);
    groups.add(4,far,24,true,player,red);
    assert(groups.count==2);
    groups.add(7,distantRow,24,false,player,nullptr);
    assert(groups.split()==0 && groups.split(0,westSlot)==westSlot);
    assert(groups.entries[0].tint[0]==red[0] && !groups.entries[2].coloured);
    // A dark lamp must not collapse the other two onto a single point.
    for (auto third : {west2,distantRow}) {
        for (unsigned bits=0;bits<8;++bits) {
            groups.count=0;
            groups.add(1,west,24,bits&1,player,red);
            groups.add(31,east,24,bits&2,player,red);
            groups.add(7,third,24,bits&4,player,red);
            const auto mask=groups.split(westSlot,eastSlot);
            if (bits==7 && third==distantRow) assert(mask==(1u<<7));
            else if (bits&2) assert(mask&eastSlot);
            if (bits&1) assert(!(mask&westSlot));
            if (bits==3 || bits>=5) {
                assert(groups.powered&mask);
                assert(groups.powered&~mask);
            }
        }
    }

    // Dark outliers on either side must not consume a point. When
    // depth also spans three tiles, use that split instead of the gap.
    for (float x : {0.f,256.f}) {
        const float dark[]={x,112,16};
        for (auto third : {west2,distantRow}) {
            groups.count=0;
            groups.add(1,west,24,true,player,red);
            groups.add(31,east,24,true,player,orange);
            groups.add(7,third,24,true,player,red);
            groups.add(5,dark,24,false,player,nullptr);
            assert(groups.count==4);
            const auto mask=groups.split(westSlot,eastSlot);
            assert(mask==(third==west2 ? eastSlot : (1u<<7)));
        }
    }

    // Compact mixed lights retain their colour groups through switch
    // history and actor order, including a dark piece beyond the table.
    for (bool reverse : {false,true}) {
        groups.count=0;
        if (reverse) groups.add(31,east,24,true,player,orange);
        groups.add(1,west,24,true,player,red);
        groups.add(7,west2,24,true,player,red);
        if (!reverse) groups.add(31,east,24,true,player,orange);
        const uint32_t reds=westSlot|(1u<<7);
        assert(groups.split(westSlot,eastSlot)==eastSlot);
        assert(groups.split(eastSlot,westSlot)==reds);
        assert(groups.split(westSlot,1u<<7)==reds);
        assert(groups.split(eastSlot,0)==reds);
        const float dark[]={256,112,16};
        groups.add(5,dark,24,false,player,nullptr);
        assert(groups.split(0,westSlot)==reds);
        groups.add(6,west2,24,true,player,nullptr);
        assert(!groups.byTint(0,0));
    }

    NearestLamp one, two;
    assert(overlapScale(one,two,1)==1.f);
    const float white[]={1,1,1};
    one.offer(west,west,24,white);
    assert(overlapScale(one,two,1)==1.f);
    two.offer(east,west,24,white);
    NearestLamp attenuated;
    attenuated.offer(east,player,24,white);
    assert(overlapScale(one,attenuated,1)>overlapScale(one,two,1));
    assert(std::abs(overlapScale(one,two,1)-.7048f)<1e-6f);
    assert(std::abs(overlapScale(two,one,.5f)-.7048f)<1e-6f);
    two.x=one.x+100;
    assert(overlapScale(one,two,1)==1.f);
    two.x=one.x;
    assert(overlapScale(one,two,1)==.5f);
    one.rgb[0]=one.rgb[2]=0;
    two.rgb[1]=0;
    assert(overlapScale(one,two,1)==1.f);
}
