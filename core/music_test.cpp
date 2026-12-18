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
        assert(choice.begin(bag,owned) && choice.disabled==0xfff8);
        assert(!choice.confirm(bag,owned,255,1));
        assert(!choice.confirm(bag,owned,1,0));
        assert(!choice.confirm(bag,owned,1,255));
        bag.items[2]^=0x10000;
        assert(!choice.confirm(bag,owned,2,1));
        bag.items[2]^=0x10000;
        assert(!choice.confirm(bag,owned,3,1));
        ++bag.items[0];
        assert(!choice.confirm(bag,owned,0,1));
        --bag.items[0];
        assert(!registeredSong(owned,i));
        assert(choice.confirm(bag,owned,1,1));
        assert(registeredSong(owned,i) && bag.items[1]==emptyItem);
        assert(!choice.confirm(bag,owned,0,1) && bag.items[0]==firstSong+i);
        assert(choice.begin(bag,owned));
        assert(choice.selection(bag,0,1)==i && !choice.confirm(bag,owned,0,1));
        assert(bag.items[0]==firstSong+i && bag.items[2]==0x10000+firstSong+i);
        owned[i/32]=0;
        assert(choice.confirm(bag,owned,2,1) && bag.items[2]==emptyItem);
        assert(registeredSong(owned,i));
    }
    // Remove every valid record and register it again, including the
    // final partial word. Occupied or flagged pockets are unavailable.
    for (unsigned i=0;i<songCount;++i) {
        uint32_t bits[3]={0xffffffff,0xffffffff,0xffffffff};
        Inventory bag{};
        bag.items[3]=bag.items[9]=emptyItem;
        bag.appearance[3]=1;
        RecordRemoval removal;
        assert(removal.begin(bag,bits,noSong)==Return::changed);
        assert(removal.begin(bag,nullptr,i)==Return::changed);
        assert(removal.begin(bag,bits,i)==Return::ok);
        bag.items[9]=0x2a28;
        assert(removal.confirm(bag,bits)==Return::full);
        assert(registeredSong(bits,i) && bag.items[9]==0x2a28);
        assert(removal.begin(bag,bits,i)==Return::full);
        bag.items[9]=emptyItem;
        assert(removal.confirm(bag,bits)==Return::changed);
        assert(removal.begin(bag,bits,i)==Return::ok);
        bits[i/32]&=~(1u<<(i%32));
        assert(removal.confirm(bag,bits)==Return::changed && bag.items[9]==emptyItem);
        bits[i/32]=0xffffffff;
        assert(removal.begin(bag,bits,i)==Return::ok);
        assert(removal.confirm(bag,bits)==Return::ok);
        assert(bag.items[9]==firstSong+i && bag.items[3]==emptyItem);
        assert(!registeredSong(bits,i));
        assert(removal.confirm(bag,bits)==Return::changed);
        SongChoice choice{};
        assert(choice.begin(bag,bits) && choice.confirm(bag,bits,9,1));
        assert(bag.items[9]==emptyItem);
        for (auto word:bits) assert(word==0xffffffff);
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
