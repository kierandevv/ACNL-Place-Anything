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
    none, back, play, stop, add, random, up, down, previous, next, close, eject, cancel, confirm, outside, firstRow
};
enum class RecordPrompt : unsigned { none, removal, full, empty, duplicate, guide, library };
inline bool guidePage(RecordPrompt prompt) {
    return prompt==RecordPrompt::guide || prompt==RecordPrompt::library;
}
// The room and town share one music tutorial per resident.
inline RecordPrompt openGuide(uint8_t& flags) {
    if (flags&4) return RecordPrompt::none;
    flags|=4;
    return RecordPrompt::guide;
}
inline RecordButton promptTouch(RecordPrompt prompt,unsigned x,unsigned y) {
    using B=RecordButton;
    if (y<158 || y>=200) return B::none;
    if (prompt!=RecordPrompt::none && prompt!=RecordPrompt::removal) return x>=100 && x<220 ? B::cancel : B::none;
    if (prompt!=RecordPrompt::removal) return B::none;
    if (x>=36 && x<152) return B::cancel;
    return x>=168 && x<284 ? B::confirm : B::none;
}
inline RecordButton promptKey(RecordPrompt prompt,unsigned pressed) {
    using B=RecordButton;
    if (prompt==RecordPrompt::none) return B::none;
    if (guidePage(prompt)) return pressed&1 ? B::cancel : B::none;
    if (pressed&2) return B::cancel;
    if (pressed&1) return prompt==RecordPrompt::removal ? B::confirm : B::cancel;
    return B::none;
}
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
    if (pressed&512) return B::eject;
    return B::none;
}
inline RecordButton recordTouch(unsigned x,unsigned y) {
    using B=RecordButton;
    if (x>=320 || y>=240) return B::none;
    if (y<36) return x<48 ? B::previous : x>=272 ? B::next : B::none;
    if (y<186) return B(unsigned(B::firstRow)+(y-36)/30);
    if (y>=193) return x<64 ? B::add : x<128 ? B::random : x<192 ? B::eject : x<256 ? B::stop : B::close;
    return B::none;
}
// Poll once per game update. Touch selection has a longer transition
// when the previous row must fade out first. A close cancels queued work.
struct RecordTransition {
    RecordButton pending=RecordButton::none;
    RecordButton touch=RecordButton::none;
    bool inside=false;
    RecordButton highlight() const { return inside ? touch : pending; }
    unsigned remaining=0;
    bool selected=false;
    bool fadingRow() const {
        return selected && pending>=RecordButton::firstRow && remaining==7;
    }
    // Keep the original target until lift. Crossing onto another button
    // cannot turn a cancelled gesture into a different command.
    RecordButton onRelease(RecordButton key,RecordButton contact,bool track,bool& released) {
        using B=RecordButton;
        released=false;
        if (key==B::back || (key==B::cancel && contact!=B::cancel)) {
            touch=B::none;
            inside=false;
        } else if (touch!=B::none) {
            if (contact!=B::none) {
                inside=contact==touch;
                return B::none;
            }
            key=inside ? touch : B::none;
            inside=false;
            touch=B::none;
            released=true;
        } else if (track && key!=B::none && key==contact) {
            touch=key;
            inside=true;
            return B::none;
        }
        return key;
    }
    RecordButton poll(RecordButton key,bool playing,RecordButton contact=RecordButton::none) {
        using B=RecordButton;
        const bool track=!remaining && (key==B::close || key==B::eject || key==B::add ||
                         key>=B::firstRow || (key==B::stop && (playing || selected)));
        bool released;
        key=onRelease(key,contact,track,released);
        if (pending!=B::back && (key==B::back || key==B::close)) {
            pending=B::back;
            remaining=23;
            return B::none;
        }
        if (remaining) {
            if (--remaining) return B::none;
            key=pending;
            pending=B::none;
            return key;
        }
        if (key==B::stop) {
            if (!playing && !selected) return B::none;
            pending=playing ? B::stop : B::play;
            remaining=playing ? (released ? 5 : 10) : (released ? 6 : 11);
        } else if (key>=B::firstRow) {
            pending=key;
            remaining=selected ? 17 : 11;
        } else return key;
        return B::none;
    }
};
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
    // Only follow an automatic song change if the cursor was on the
    // playing row. Browsing a different page must survive a transition.
    void follow(unsigned previous,unsigned next) {
        if (cursor>=count || ids[cursor]!=previous) return;
        for (unsigned n=0;n<count;++n)
            if (ids[n]==next) { cursor=n; return; }
    }
    unsigned start() const { return cursor/rowsPerPage*rowsPerPage; }
    unsigned pages() const { return count ? (count+rowsPerPage-1)/rowsPerPage : 1; }
    unsigned rowSong(RecordButton key) const {
        const unsigned row=unsigned(key)-unsigned(RecordButton::firstRow);
        return row<rowsPerPage && start()+row<count ? ids[start()+row] : noSong;
    }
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
            const auto song=rowSong(key);
            if (song!=noSong) cursor=start()+unsigned(key)-unsigned(B::firstRow);
            return song;
        }
        if (key==B::up) cursor=cursor ? cursor-1 : count-1;
        if (key==B::down) cursor=(cursor+1)%count;
        if (key==B::previous) cursor=start() ? start()-rowsPerPage : (pages()-1)*rowsPerPage;
        if (key==B::next) cursor=start()+rowsPerPage<count ? start()+rowsPerPage : 0;
        return noSong;
    }
};
}
