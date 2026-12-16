#pragma once
#include <stdint.h>

namespace outdoor {
constexpr unsigned songCount=91;
constexpr unsigned noSong=songCount;
inline bool stereo(unsigned kind) { return kind>=38 && kind<=40; }
inline bool registeredSong(const uint32_t* library,unsigned song) {
    return library && song<songCount && (library[song/32] & (1u<<(song%32)));
}
// Cycling past the final owned track stops playback. Never select padding
// bits or add a record to a resident's library as a side effect.
inline unsigned nextSong(const uint32_t* library,unsigned current) {
    for (unsigned i=current<songCount ? current+1 : 0;i<songCount;++i)
        if (registeredSong(library,i)) return i;
    return noSong;
}
}
