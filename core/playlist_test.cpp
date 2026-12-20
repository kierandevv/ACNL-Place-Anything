#include "playlist.hpp"
#include <cassert>
#include <initializer_list>
using namespace outdoor;
using B=RecordButton;
int main() {
    for (unsigned i=0;i<=23;++i) {
        const auto expected=i<5 ? 240u : i==5 ? 188u : i==6 ? 102u : i==7 ? 30u : 0u;
        assert(recordExit(i)==expected);
        if (i<=16) assert(recordEntry(16-i)==expected);
        if (i>16) assert(recordEntry(i)==recordHidden);
    }
    struct { PadSample pad; uint32_t reader; } sample={{1,2,3,4},0x12345678};
    sample.pad.consume();
    assert(!sample.pad.held && !sample.pad.pressed && !sample.pad.released && !sample.pad.stick);
    assert(sample.reader==0x12345678);
    assert(recordPan(B::eject)==-.5625f && recordPan(B::add)==.5625f);
    assert(recordPan(B::cancel)==-.375f && recordPan(B::confirm)==.375f);
    assert(recordPan(B::later)==.79375f && recordPan(B::earlier)==recordPan(B::later));
    assert(recordPan(recordTouch(103,45))==0 && recordPan(B::stop)==0);
    Playlist panel;
    for (unsigned mask=0;mask<4096;++mask) {
        const auto key=mask&2 ? B::back : mask&64 ? B::up : mask&128 ? B::down : B::none;
        assert(recordKey(mask)==key);
    }
    assert(recordTouch(160,20)==B::random && recordTouch(160,212)==B::close);
    assert(recordTouch(288,31)==B::earlier && recordTouch(288,143)==B::later);
    assert(recordTouch(288,110)==B::track && recordTouch(160,46)==B::firstRow);
    assert(recordTouch(70,170)==B::eject && recordTouch(160,170)==B::stop);
    assert(recordTouch(250,170)==B::add && recordTouch(320,10)==B::none);
    assert(recordTouch(27,36)==B::none && recordTouch(160,194)==B::none);
    using P=RecordPrompt;
    assert(promptTouch(P::removal,90,187)==B::cancel);
    assert(promptTouch(P::removal,220,187)==B::confirm);
    assert(promptTouch(P::removal,160,187)==B::none);
    assert(promptTouch(P::removal,220,203)==B::none);
    assert(promptTouch(P::full,160,187)==B::cancel);
    assert(promptTouch(P::full,220,187)==B::none);
    assert(promptKey(P::removal,3)==B::cancel && promptKey(P::removal,1)==B::confirm);
    assert(promptKey(P::full,1)==B::cancel && promptKey(P::none,1)==B::none);
    for (auto prompt : {P::full,P::empty,P::duplicate}) {
        assert(recordWarning(prompt));
        assert(promptKey(prompt,2)==B::none && promptKey(prompt,1)==B::cancel);
        assert(promptTouch(prompt,160,187)==B::cancel && promptTouch(prompt,160,73)==B::none);
    }
    for (unsigned i=0;i<256;++i) {
        uint8_t flags=i;
        assert(openGuide(flags)==((i&4) ? P::none : P::guide));
        assert(flags==(i|4) && openGuide(flags)==P::none);
    }
    for (auto page : {P::guide,P::library}) {
        assert(promptKey(page,2)==B::none && promptKey(page,1)==B::cancel);
        assert(promptTouch(page,160,187)==B::cancel);
        assert(promptTouch(page,160,73)==B::none);
    }
    RecordTransition transition;
    auto command=[&](B key,bool active,unsigned delay,B result) {
        assert(transition.poll(key,active)==B::none);
        for (unsigned i=1;i<delay;++i) assert(transition.poll(B::none,active)==B::none);
        assert(transition.poll(B::none,active)==result);
        assert(transition.poll(B::none,active)==B::none);
    };
    assert(transition.poll(B::stop,false)==B::none && !transition.remaining);
    command(B::firstRow,false,11,B::firstRow);
    transition.selected=true;
    command(B::stop,true,10,B::stop);
    command(B::stop,false,11,B::play);
    transition.pausedShuffle=true;
    command(B::stop,false,10,B::play);
    assert(transition.poll(B::stop,false,B::stop)==B::none);
    assert(transition.poll(B::none,false)==B::none && transition.remaining==5);
    for (unsigned i=1;i<5;++i) assert(transition.poll(B::none,false)==B::none);
    assert(transition.poll(B::none,false)==B::play);
    transition.pausedShuffle=false;
    assert(transition.poll(B::firstRow,true)==B::none);
    for (unsigned i=1;i<17;++i) {
        assert(transition.poll(B::none,true)==B::none);
        assert(transition.fadingRow()==(i==10));
    }
    assert(transition.poll(B::none,false)==B::firstRow);
    for (auto close : {B::back, B::close}) {
        for (unsigned offset=1;offset<=17;++offset) {
            assert(transition.poll(B::firstRow,true)==B::none);
            for (unsigned t=1;t<=17;++t)
                assert(transition.poll(t==offset ? close : B::none,true)==
                       (t==17 ? B::firstRow : B::none));
        }
    }
    command(B::close,true,23,B::back);
    command(B::back,false,23,B::back);
    for (B key : {B::firstRow, B::stop, B::close, B::random}) {
        for (bool playing : {false, true}) {
            RecordTransition tap;
            tap.selected=true;
            for (int i=0;i<110;++i) {
                assert(tap.poll(i ? B::none : key,playing,key)==B::none);
                assert(tap.highlight()==key && !tap.remaining);
            }
            assert(tap.poll(B::none,playing,B::outside)==B::none);
            assert(tap.highlight()==B::none);
            assert(tap.poll(B::none,playing,key)==B::none);
            assert(tap.highlight()==key);
            assert(tap.poll(B::none,playing)==B::none);
            assert(tap.remaining==(key==B::firstRow ? 17u : key==B::random ? 16u : key==B::close ? 23u : playing ? 5u : 6u));
        }
        RecordTransition drag;
        drag.selected=true;
        drag.poll(key,true,key);
        drag.poll(B::none,true,B(unsigned(B::firstRow)+1));
        assert(drag.poll(B::none,true)==B::none);
        assert(drag.touch==B::none && !drag.remaining && drag.highlight()==B::none);
        drag.poll(key,true,key);
        drag.poll(B::back,true,key);
        assert(drag.touch==B::none && drag.pending==B::back);
    }
    // R823 and R826–829. B immediately after a row queues a close
    // after the song request. Later taps and keys have distinct cutoffs.
    for (B target : {B::firstRow,B::random,B::stop}) {
        for (bool playing : {false,true}) {
            if (target==B::stop && !playing) continue;
            for (unsigned offset=0;offset<=32;++offset) {
                RecordTransition gesture;
                gesture.selected=playing;
                gesture.poll(target,playing,target);
                const unsigned ready=target==B::stop ? 12 : 24;
                const unsigned request=target==B::stop ? 5 :
                    (playing ? 17 : 11)-unsigned(target==B::random);
                const unsigned close=offset>=ready ? offset+23 :
                    offset==1 && target==B::firstRow ? 41 : 0;
                for (unsigned t=0;t<62;++t) {
                    const B key=gesture.poll(t==offset ? B::back : B::none,playing);
                    assert(key==(t==request ? target : close && t==close ? B::back : B::none));
                }
            }
        }
    }
    for (unsigned delay : {22u,23u,24u}) {
        RecordTransition gesture;
        gesture.poll(B::firstRow,false,B::firstRow);
        gesture.poll(B::none,false);
        for (unsigned tick=1;tick<delay;++tick) gesture.poll(B::none,true);
        gesture.poll(B::firstRow,true,B::firstRow);
        assert((gesture.touch==B::firstRow)==(delay>=23));
    }
    for (B key : {B::add, B::eject}) {
        RecordTransition tap;
        assert(tap.poll(key,true,key)==B::none);
        assert(tap.poll(B::none,true,B::outside)==B::none);
        assert(tap.poll(B::none,true)==B::none);
        assert(tap.poll(key,true,key)==B::none);
        assert(tap.poll(B::none,true)==key);
        assert(tap.poll(key,true)==key);
    }
    for (B key : {B::cancel, B::confirm}) {
        RecordTransition prompt;
        bool released=false;
        for (B end : {B::outside, B::cancel, B::confirm}) {
            assert(prompt.onRelease(key,key,true,released)==B::none && !released);
            for (int i=0;i<70;++i)
                assert(prompt.onRelease(B::none,end,false,released)==B::none && !released);
            const auto expected=end==key ? key : B::none;
            assert(prompt.highlight()==expected);
            assert(prompt.onRelease(B::none,B::none,false,released)==expected && released);
            assert(prompt.onRelease(B::none,B::none,false,released)==B::none && !released);
        }
        prompt.onRelease(key,key,true,released);
        assert(prompt.onRelease(B::cancel,B::outside,true,released)==B::none && !released);
        assert(prompt.onRelease(B::confirm,key,true,released)==B::none && !released);
        assert(prompt.onRelease(B::cancel,key,true,released)==B::none && !released);
        assert(prompt.onRelease(B::none,B::none,false,released)==key && released);
        assert(prompt.onRelease(B::none,B::none,false,released)==B::none);
        assert(prompt.onRelease(key,B::none,true,released)==key && !released);
    }
    for (unsigned n=0;n<=songCount;++n) {
        uint32_t bits[3]={0,0,0xf8000000};
        for (unsigned j=0;j<n;++j) bits[j/32]|=1u<<(j%32);
        panel.open(bits,noSong);
        assert(panel.count==n);
        assert(panel.canShuffle()==(n>=3));
        assert(panel.choose(B::play,noSong,0)==(n ? 0 : noSong));
        if (!n) {
            assert(panel.choose(B::random,0,0)==noSong);
            continue;
        }
        panel.choose(B::up,0,0);
        assert(panel.cursor==0);
        for (int y=40;y<=140;++y) {
            auto before=panel.start();
            panel.seek(y);
            assert(panel.cursor==0 && panel.start()>=before && panel.start()<=panel.limit());
            assert(panel.thumbTop()+panel.thumbHeight()<=140);
        }
        assert(panel.start()==panel.limit());
        for (unsigned first=0;first<=panel.limit();++first) {
            panel.first=first;
            RecordNavigation handle;
            unsigned y=panel.thumbTop()+panel.thumbHeight()/2;
            assert(panel.onThumb(y));
            for (int tick=0;tick<4;++tick) {
                assert(!handle.update(panel,B::track,y,false));
                assert(panel.first==first);
            }
        }
        unsigned last=panel.start();
        assert(panel.choose(recordTouch(60,130),0,0)==(last+3<n ? last+3 : noSong));
        panel.open(bits,0);
        assert(panel.cursor==0 && panel.start()==0);
        panel.seek(140);
        assert(panel.start()==last && panel.cursor==0);
        for (unsigned i=0;i<n;++i) {
            panel.open(bits,i);
            assert(panel.cursor==i);
            assert(panel.start()==(i<panel.limit() ? i : panel.limit()));
            for (unsigned seed=0;seed<2*n;++seed) {
                const auto id=panel.choose(B::random,i,seed);
                assert(id<n && (n==1 || id!=i));
            }
        }
    }
    uint32_t sparse[]={9,0,1u<<26};
    panel.open(sparse,3);
    assert(panel.rowSong(B::firstRow)==0 && panel.cursor==1);
    assert(panel.selectedRow(recordTouch(160,73)));
    assert(!panel.selectedRow(B::firstRow) && !panel.selectedRow(B::play));
    assert(!panel.selectedRow(recordTouch(160,130)));
    panel.first=1;
    assert(panel.selectedRow(B::firstRow) && !panel.selectedRow(recordTouch(160,73)));
    panel.first=0;
    assert(panel.rowSong(recordTouch(160,130))==noSong && panel.cursor==1);
    assert(panel.count==3 && panel.cursor==1 && panel.choose(B::play,3,0)==3);
    assert(panel.choose(recordTouch(160,100),3,0)==90);
    panel.follow(90,3);
    assert(panel.cursor==1);
    panel.follow(3,5);
    assert(panel.cursor==1);
    panel.follow(0,90);
    assert(panel.cursor==1);
    panel.open(nullptr,noSong);
    panel.follow(3,90);
    assert(panel.cursor==0);
    uint32_t all[]={~0u,~0u,~0u};
    uint32_t eighteen[]={0x3ffff,0,0};
    panel.open(eighteen,noSong);
    assert(panel.onThumb(79) && !panel.onThumb(80));
    panel.seek(110);
    assert(panel.start()==11 && panel.onThumb(128));
    assert(recordTouch(288,140)==B::none);
    panel.open(all,2);
    panel.seek(135);
    assert(panel.start()==87 && panel.ids[panel.cursor]==2);
    uint32_t removed[]={~4u,~0u,~0u};
    panel.afterRemoval(removed,noSong);
    assert(panel.start()==86 && panel.rowSong(B::firstRow)==87);
    panel.afterRemoval(sparse,3);
    assert(panel.start()==0 && panel.ids[panel.cursor]==3);
    panel.open(all,0);
    panel.follow(0,90);
    assert(panel.start()==0 && panel.cursor==90);
    panel.seek(140);
    assert(panel.choose(B::firstRow,90,0)==87);
    panel.follow(90,0);
    assert(panel.cursor==87);
    panel.open(all,noSong);
    RecordNavigation nav;
    for (int i=1;i<=60;++i) {
        assert(!nav.update(panel,B::later,143,false));
        assert(panel.start()==unsigned(i<12 ? 1 : 2+(i-12)/3));
        assert(panel.cursor==0);
    }
    nav.update(panel,B::none,0,false);
    nav.update(panel,B::track,135,false);
    assert(panel.start()==87);
    nav.update(panel,B::track,0,false);
    assert(panel.start()==0);
    nav.update(panel,B::none,0,false);
    for (unsigned tick=0;tick<20;++tick)
        assert(!nav.update(panel,B::down,0,false));
    assert(panel.cursor==3 && panel.start()==0);
    assert(nav.update(panel,B::none,0,false));
    assert(!nav.update(panel,B::none,0,false));
    nav.update(panel,B::down,0,true);
    assert(panel.cursor==4 && panel.start()==1);
    assert(nav.update(panel,B::none,0,true));

    // Reversing between repeat ticks changes the direction of the next
    // step without taking a second initial step.
    for (unsigned reverse : {13u,18u,19u}) {
        RecordNavigation move;
        panel.open(all,0);
        for (unsigned t=0;t<35;++t) {
            assert(!move.update(panel,t<reverse ? B::down : B::up,0,true));
            if (t==reverse) assert(panel.cursor==(reverse==13 ? 2u : 4u));
            if (t==14 && reverse==13) assert(panel.cursor==1);
        }
        assert(panel.cursor==0);
        assert(move.update(panel,B::none,0,true));
        assert(!move.update(panel,B::none,0,true));
    }
    for (B direction : {B::up,B::down}) {
        for (unsigned selected : {0u,90u,noSong}) {
            RecordNavigation move;
            panel.open(all,selected);
            panel.seek(90);
            const unsigned first=panel.start();
            assert(first>0 && first+rowsPerPage<90);
            assert(!move.update(panel,direction,0,selected!=noSong));
            assert(panel.cursor==first && panel.start()==first);
            assert(move.update(panel,B::none,0,selected!=noSong));
        }
    }
}
