#include "motion.hpp"
#include <cassert>
#include <cmath>
#include <initializer_list>

using namespace outdoor;
int main() {
    for (unsigned kind:{1,11,12,14,23,25,36,38,39,40,43,44,45,46,47,49,54,55,56,57,58,59,62,65,75,76,79,80,83,84}) assert(gripOnPress(kind));
    for (unsigned kind:{0,16,19,20,53,61}) assert(!gripOnPress(kind));
    assert(gripFrames(80)==6 && menuGrip(80));
    assert(gripFrames(79)==7 && menuGrip(79));
    for (unsigned script=0;script<6;++script)
        for (unsigned next=0;next<5;++next) {
            assert(consolePhase(79,script,next)==((script==3 && !next) || (script==4 && next==2)));
            assert(consolePhase(80,script,next)==(script==2 && next<2));
            assert(!consolePhase(84,script,next));
        }
    for (unsigned kind:{49,54,56,75,76,83,84}) assert(gripFrames(kind)==6 && menuGrip(kind));
    for (unsigned k=0;k<256;k++) {
        assert(consoleGame(k)==(k==79 || k==80));
        assert(scripted(k)==(k==56 || k==83 || k==84));
        assert(fortune(k)==(k==49 || k==54));
        assert(disposal(k)==(k==75 || k==76));
    }
    assert(gripFrames(38)==6 && gripFrames(23)==6 && gripFrames(45)==7);
    assert(pickupStep(1,6,12,88)==Cue::wait);
    assert(pickupStep(4,196,37,4)==Cue::wait);
    assert(pickupStep(7,196,37,6)==Cue::take);
    assert(pickupStep(7,196,168,6)==Cue::cancel);
    assert(pickupStep(7,6,37,6)==Cue::cancel);
    assert(pickupStep(7,196,37,14)==Cue::cancel);
    assert(pickupStep(19,196,37,0)==Cue::cancel);
    assert(motionReady(Motion::pickup,1,1,2));
    assert(motionReady(Motion::hold,1,1,2));
    for (auto m:{Motion::push,Motion::pull,Motion::left,Motion::right,Motion::highSwitch}) {
        assert(!motionReady(m,1,1,2));
        assert(!motionReady(m,3,2,2));
        assert(!motionReady(m,3,0,2));
        assert(motionReady(m,3,1,2));
    }
    assert(lampType(0x2C7E,1,0x16) && lampType(0x2FAA,1,0x1A));
    assert(!lampType(0x2B2B,1,0x0E) && !lampType(0x2C51,59,0x30));
    assert(restoringDark(true,1) && !restoringDark(false,1));
    assert(!restoringDark(true,0) && !restoringDark(true,2));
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
    NearestLamp lamp;
    lamp.offer(c,player);
    lamp.offer(bad,player);
    assert(!lamp.found);
    lamp.offer(b,player);
    lamp.offer(a,player);
    lamp.offer(b,player);
    assert(lamp.found && lamp.x==96 && lamp.y==136 && lamp.z==16);
}

