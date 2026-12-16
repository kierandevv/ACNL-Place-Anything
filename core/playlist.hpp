#pragma once
#include "music.hpp"

namespace outdoor {
// The following word is a pointer to the game's touch reader, not input.
struct PadSample {
    uint32_t held,pressed,released,stick;
    void consume() { held=pressed=released=stick=0; }
};
static_assert(sizeof(PadSample)==16,"EUR pad sample layout");
enum class RecordButton : unsigned {
    none, back, play, stop, add, random, up, down, previous, next, firstRow
};
constexpr unsigned rowsPerPage=5;
inline RecordButton recordKey(unsigned pressed) {
    using B=RecordButton;
    if (pressed&2) return B::back;
    if (pressed&1) return B::play;
    if (pressed&1024) return B::stop;
    if (pressed&2048) return B::add;
    if (pressed&64) return B::up;
    if (pressed&128) return B::down;
    if (pressed&32) return B::previous;
    if (pressed&16) return B::next;
    if (pressed&256) return B::random;
    return B::none;
}
inline RecordButton recordTouch(unsigned x,unsigned y) {
    using B=RecordButton;
    if (x>=320 || y>=240) return B::none;
    if (y<36) return x<48 ? B::previous : x>=272 ? B::next : B::none;
    if (y<186) return B(unsigned(B::firstRow)+(y-36)/30);
    if (y>=193) return x<80 ? B::add : x<160 ? B::random : x<240 ? B::stop : B::back;
    return B::none;
}
struct Playlist {
    uint8_t ids[songCount]{};
    unsigned count=0,cursor=0;
    void open(const uint32_t* library,unsigned current) {
        count=cursor=0;
        for (unsigned n=0;n<songCount;++n) {
            if (!registeredSong(library,n)) continue;
            if (n==current) cursor=count;
            ids[count++]=uint8_t(n);
        }
    }
    unsigned start() const { return cursor/rowsPerPage*rowsPerPage; }
    unsigned pages() const { return count ? (count+rowsPerPage-1)/rowsPerPage : 1; }
    unsigned choose(RecordButton key,unsigned current,unsigned seed) {
        using B=RecordButton;
        if (!count) return noSong;
        if (key==B::play) return ids[cursor];
        if (key==B::random) {
            unsigned options=count;
            unsigned skip=count;
            for (unsigned n=0;n<count && count>1;++n)
                if (ids[n]==current) { skip=n; --options; break; }
            const auto pick=seed%options;
            cursor=pick+(pick>=skip);
            return ids[cursor];
        }
        if (key>=B::firstRow) {
            const unsigned row=unsigned(key)-unsigned(B::firstRow);
            if (row>=rowsPerPage || start()+row>=count) return noSong;
            cursor=start()+row;
            return ids[cursor];
        }
        if (key==B::up) cursor=cursor ? cursor-1 : count-1;
        if (key==B::down) cursor=(cursor+1)%count;
        if (key==B::previous) cursor=start() ? start()-rowsPerPage : (pages()-1)*rowsPerPage;
        if (key==B::next) cursor=start()+rowsPerPage<count ? start()+rowsPerPage : 0;
        return noSong;
    }
};
}
