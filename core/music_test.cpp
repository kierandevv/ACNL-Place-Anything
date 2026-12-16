#include "music.hpp"
#include <cassert>

int main() {
    using namespace outdoor;
    assert(stereo(38) && stereo(39) && stereo(40));
    assert(!stereo(37) && !stereo(41));
    assert(nextSong(nullptr,noSong)==noSong);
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
