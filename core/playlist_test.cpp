#include "playlist.hpp"
#include <cassert>
#include <initializer_list>
using namespace outdoor;
using B=RecordButton;
int main() {
    struct { PadSample pad; uint32_t reader; } sample={{1,2,3,4},0x12345678};
    sample.pad.consume();
    assert(!sample.pad.held && !sample.pad.pressed && !sample.pad.released && !sample.pad.stick);
    assert(sample.reader==0x12345678);
    Playlist panel;
    assert(recordKey(3)==B::back && recordKey(2048)==B::add);
    assert(recordTouch(0,35)==B::previous && recordTouch(271,35)==B::none);
    assert(recordTouch(319,35)==B::next && recordTouch(27,36)==B::firstRow);
    assert(recordTouch(80,193)==B::random && recordTouch(319,239)==B::close);
    assert(recordTouch(200,192)==B::none && recordTouch(320,10)==B::none);
    assert(recordTouch(127,210)==B::random && recordTouch(128,210)==B::eject);
    assert(recordTouch(191,210)==B::eject && recordTouch(192,210)==B::stop);
    assert(recordTouch(255,210)==B::stop && recordTouch(256,210)==B::close);
    assert(recordKey(512)==B::eject);
    using P=RecordPrompt;
    assert(promptTouch(P::removal,90,187)==B::cancel);
    assert(promptTouch(P::removal,220,187)==B::confirm);
    assert(promptTouch(P::removal,160,187)==B::none);
    assert(promptTouch(P::removal,220,203)==B::none);
    assert(promptTouch(P::full,160,187)==B::cancel);
    assert(promptTouch(P::full,220,187)==B::none);
    assert(promptKey(P::removal,3)==B::cancel && promptKey(P::removal,1)==B::confirm);
    assert(promptKey(P::full,1)==B::cancel && promptKey(P::none,1)==B::none);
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
    assert(transition.poll(B::firstRow,true)==B::none);
    for (unsigned i=1;i<17;++i) {
        assert(transition.poll(B::none,true)==B::none);
        assert(transition.fadingRow()==(i==10));
    }
    assert(transition.poll(B::none,false)==B::firstRow);
    assert(transition.poll(B::firstRow,true)==B::none);
    command(B::close,true,23,B::back);
    command(B::back,false,23,B::back);
    for (B key : {B::firstRow, B::stop, B::close}) {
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
            assert(tap.remaining==(key==B::firstRow ? 17u : key==B::close ? 23u : playing ? 5u : 6u));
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
        assert(prompt.onRelease(B::cancel,B::outside,true,released)==B::cancel && !released);
        assert(prompt.onRelease(B::none,B::none,false,released)==B::none);
        assert(prompt.onRelease(key,B::none,true,released)==key && !released);
    }
    for (unsigned n=0;n<=songCount;++n) {
        uint32_t bits[3]={0,0,0xf8000000};
        for (unsigned j=0;j<n;++j) bits[j/32]|=1u<<(j%32);
        panel.open(bits,noSong);
        assert(panel.count==n);
        assert(panel.choose(B::play,noSong,0)==(n ? 0 : noSong));
        if (!n) {
            assert(panel.choose(B::random,0,0)==noSong);
            continue;
        }
        panel.choose(B::up,0,0);
        assert(panel.cursor==n-1);
        unsigned last=panel.start();
        assert(panel.choose(recordTouch(60,185),0,0)==(last+4<n ? last+4 : noSong));
        panel.choose(B::next,0,0);
        assert(panel.cursor==0);
        panel.choose(B::previous,0,0);
        assert(panel.start()==last);
        for (unsigned i=0;i<n;++i) {
            panel.open(bits,i);
            assert(panel.cursor==i);
            for (unsigned seed=0;seed<2*n;++seed) {
                const auto id=panel.choose(B::random,i,seed);
                assert(id<n && (n==1 || id!=i));
            }
        }
    }
    uint32_t sparse[]={9,0,1u<<26};
    panel.open(sparse,3);
    assert(panel.rowSong(B::firstRow)==0 && panel.cursor==1);
    assert(panel.rowSong(recordTouch(10,185))==noSong && panel.cursor==1);
    assert(panel.count==3 && panel.cursor==1 && panel.choose(B::play,3,0)==3);
    assert(panel.choose(recordTouch(10,96),3,0)==90);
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
    panel.open(all,0);
    panel.follow(0,90);
    assert(panel.start()==90 && panel.cursor==90);
    panel.choose(B::previous,90,0);
    panel.follow(90,0);
    assert(panel.cursor==85);
}
