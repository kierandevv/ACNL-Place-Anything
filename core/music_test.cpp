#include "music.hpp"
#include <cassert>

int main() {
    using namespace outdoor;
    ThemeFade mix;
    using Fade=ThemeFade;
    assert(mix.update(1,true,0,true,0.f,0)==Fade::None);
    assert(mix.update(1,true,0,true,1.f,4)==Fade::None);
    assert(mix.update(1,true,0,false,1.f,0)==Fade::None);
    assert(mix.update(1,true,96*96,true,1.f,0)==Fade::None);
    assert(mix.update(1,true,95*95,true,1.f,0)==Fade::Lower);
    assert(mix.update(1,true,127*127,true,Fade::quiet,0)==Fade::None);
    assert(mix.update(1,true,128*128,true,Fade::quiet,0)==Fade::Restore);
    assert(mix.update(1,false,0,true,Fade::quiet,0)==Fade::None);
    assert(mix.update(1,true,0,true,1.f,0)==Fade::Lower);
    assert(mix.update(1,false,0,true,0.f,0)==Fade::None && !mix.owner);
    assert(mix.update(1,true,0,true,1.f,0)==Fade::Lower);
    assert(mix.update(2,false,0,true,Fade::quiet,0)==Fade::None && !mix.owner);
    assert(mix.update(2,true,0,true,1.f,0)==Fade::Lower);
    assert(mix.update(2,false,0,true,Fade::quiet,0)==Fade::Restore);

    assert(stereo(38) && stereo(39) && stereo(40));
    assert(!stereo(37) && !stereo(41));
    assert(nextSong(nullptr,noSong)==noSong);
    for (unsigned i=0;i<songCount;++i) {
        uint32_t owned[3]={};
        Inventory bag{};
        SongChoice choice{};
        assert(!choice.begin(bag,owned));
        bag.items[0]=firstSong+i;
        bag.items[1]=firstSong+i;
        bag.items[2]=0x10000+firstSong+i;
        bag.items[3]=firstSong+i;
        bag.appearance[3]=1;
        assert(choice.begin(bag,owned) && choice.disabled==0xfffc);
        assert(!choice.confirm(bag,owned,255,1));
        assert(!choice.confirm(bag,owned,1,0));
        assert(!choice.confirm(bag,owned,1,255));
        assert(!choice.confirm(bag,owned,2,1));
        assert(!choice.confirm(bag,owned,3,1));
        ++bag.items[0];
        assert(!choice.confirm(bag,owned,0,1));
        --bag.items[0];
        assert(!registeredSong(owned,i));
        assert(choice.confirm(bag,owned,1,1));
        assert(registeredSong(owned,i) && bag.items[1]==emptyItem);
        assert(!choice.confirm(bag,owned,0,1) && bag.items[0]==firstSong+i);
        assert(!choice.begin(bag,owned));
    }
    uint32_t library[3]={0,0,0xf8000000};
    assert(nextSong(library,noSong)==noSong);
    for (unsigned a=0;a<songCount;++a) {
        for (unsigned b=a;b<songCount;++b) {
            library[a/32]|=1u<<(a%32);
            library[b/32]|=1u<<(b%32);
            assert(nextSong(library,noSong)==a);
            assert(nextSong(library,a)==(a==b ? noSong : b));
            assert(nextSong(library,b)==noSong);
            library[a/32]=library[b/32]=0;
        }
    }
}
