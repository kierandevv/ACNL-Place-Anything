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
    none, back, play, stop, add, random, up, down, close, eject, cancel, confirm, outside, earlier, later, track, firstRow
};
// Normalized pan at the house menu's sound anchors on a 320-pixel screen.
constexpr float recordPan(RecordButton button) {
    return button==RecordButton::eject ? -90.f/160 :
           button==RecordButton::add ? 90.f/160 :
           button==RecordButton::earlier || button==RecordButton::later ? 127.f/160 :
           button==RecordButton::cancel ? -60.f/160 :
           button==RecordButton::confirm ? 60.f/160 : 0.f;
}
// The selector slides before it accepts input and leaves before the
// standing action ends. Values are Y offsets in bottom-screen pixels.
constexpr unsigned recordHidden=240;
inline unsigned recordEntry(unsigned wait) {
    if (wait>11) return recordHidden;
    return wait==11 ? 188 : wait==10 ? 102 : wait==9 ? 30 : 0;
}
inline unsigned recordExit(unsigned wait) {
    if (wait<5) return recordHidden;
    return wait==5 ? 188 : wait==6 ? 102 : wait==7 ? 30 : 0;
}
enum class RecordPrompt : unsigned { none, removal, full, empty, duplicate, guide, library };
inline bool recordWarning(RecordPrompt prompt) {
    return prompt==RecordPrompt::full || prompt==RecordPrompt::empty || prompt==RecordPrompt::duplicate;
}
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
    if (guidePage(prompt) || recordWarning(prompt)) return pressed&1 ? B::cancel : B::none;
    if (pressed&2) return B::cancel;
    if (pressed&1) return prompt==RecordPrompt::removal ? B::confirm : B::cancel;
    return B::none;
}
constexpr unsigned rowsPerPage=4;
inline RecordButton recordKey(unsigned pressed) {
    using B=RecordButton;
    if (pressed&2) return B::back;
    // In the song list, only B and vertical navigation use buttons.
    // The guide and transfer prompts have their own confirmation keys.
    if (pressed&64) return B::up;
    if (pressed&128) return B::down;
    return B::none;
}
inline RecordButton recordTouch(unsigned x,unsigned y) {
    using B=RecordButton;
    if (x>=320 || y>=240) return B::none;
    if (x>=273 && x<305 && y>=16 && y<155) {
        if (y<42) return B::earlier;
        if (y<140) return B::track;
        return y<142 ? B::none : B::later;
    }
    if (x>=48 && x<272 && y>=6 && y<141)
        return y<33 ? B::random : B(unsigned(B::firstRow)+(y-33)/27);
    if (y>=155 && y<192 && x>=36 && x<284)
        return x<106 ? B::eject : x<214 ? B::stop : B::add;
    return y>=196 && y<231 && x>=100 && x<220 ? B::close : B::none;
}
// Both the arrows and D-pad advance immediately, on update 12 and
// every third update thereafter. Never accumulate an unbounded timer.
constexpr bool recordDirection(RecordButton key) {
    return key==RecordButton::up || key==RecordButton::down;
}
struct RecordRepeat {
    RecordButton held=RecordButton::none;
    unsigned wait=0;
    bool step(RecordButton key) {
        // Up and Down share a repeat timer across a direct reversal.
        const bool changed=key!=held && !(recordDirection(key) && recordDirection(held));
        held=key;
        if (changed) {
            wait=11;
        } else {
            if (key==RecordButton::none || --wait) return false;
            wait=3;
        }
        return key!=RecordButton::none;
    }
};
// Poll once per game update. Touch selection has a longer transition
// when the previous row must fade out first. A committed transition
// owns its countdown even if B or Close is pressed during a fade.
struct RecordTransition {
    RecordButton pending=RecordButton::none;
    RecordButton touch=RecordButton::none;
    bool inside=false;
    RecordButton highlight() const { return inside ? touch : pending; }
    unsigned remaining=0;
    bool selected=false;
    // Stop clears the live shuffle owner, but the open list still has
    // Shuffle selected until Play, a manual choice or a menu reset.
    bool pausedShuffle=false;
    unsigned inputWait=0;
    bool closeAfterSong=false;
    bool fadingRow() const {
        return selected && (pending==RecordButton::random ? remaining==6 :
                            pending>=RecordButton::firstRow && remaining==7);
    }
    // Keep the original target until lift. Crossing onto another button
    // cannot turn a cancelled gesture into a different command.
    RecordButton onRelease(RecordButton key,RecordButton contact,bool track,bool& released) {
        using B=RecordButton;
        released=false;
        // Back can interrupt the main list. A and B in a dialog
        // never override a button already held with the stylus.
        if (key==B::back && (touch==B::none || contact!=B::none)) {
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
        // A row tap can be followed by B on the very next update.
        // The room queues that close behind the song, never in place
        // of it. Later presses are ignored through the busy interval.
        if (inputWait && --inputWait) {
            if (inputWait==23 && key==B::back && pending>=B::firstRow)
                closeAfterSong=true;
            if (!remaining && (inputWait>1 || contact!=key)) return B::none;
        }
        const bool track=!remaining && (key==B::close || key==B::eject || key==B::add || key==B::random ||
                         key>=B::firstRow || (key==B::stop && (playing || selected)));
        bool released;
        key=onRelease(key,contact,track,released);
        if (!remaining && (key==B::back || key==B::close)) {
            pending=B::back;
            remaining=23;
            return B::none;
        }
        if (remaining) {
            if (--remaining) return B::none;
            key=pending;
            pending=B::none;
            if (closeAfterSong) {
                closeAfterSong=false;
                pending=B::back;
                remaining=selected ? 24 : 30;
            }
            return key;
        }
        if (key==B::stop) {
            if (!playing && !selected) return B::none;
            if (released && playing) inputWait=12;
            pending=playing ? B::stop : B::play;
            // Shuffle publishes the random selection one tick ahead of binding.
            remaining=(released ? 5 : 10) + (!playing && !pausedShuffle);
        } else if (key==B::random && released) {
            pending=key;
            inputWait=24;
            remaining=selected ? 16 : 10;
        } else if (key>=B::firstRow) {
            pending=key;
            if (released) inputWait=24;
            remaining=selected ? 17 : 11;
        } else return key;
        return B::none;
    }
};
struct Playlist {
    uint8_t ids[songCount]{};
    unsigned count=0,cursor=0,first=0;
    bool canShuffle() const { return count>=3; }
    unsigned start() const { return first; }
    unsigned limit() const { return count>rowsPerPage ? count-rowsPerPage : 0; }
    void reveal() {
        if (cursor<first) first=cursor;
        if (cursor>=first+rowsPerPage) first=cursor-rowsPerPage+1;
    }
    void scroll(RecordButton key) {
        if (key==RecordButton::earlier && first) --first;
        if (key==RecordButton::later && first<limit()) ++first;
    }
    // 80 pixels of travel scaled by the registered library. The
    // remaining track is occupied by the thumb. Half rows round down.
    unsigned thumbTop() const { return 40+(count ? first*80/count : 0); }
    unsigned thumbHeight() const { return 100-(count ? limit()*80/count : 0); }
    bool onThumb(unsigned y) const {
        // Include the two-pixel touch margin before rounding for display.
        return y*count>=38*count+80*first && y*count<=142*count-80*(limit()-first);
    }
    // Keep the grip offset in units of 1/count pixel. Each row
    // contributes 80 such units. The thumb's centre spans two rows.
    int grip(unsigned y) const {
        return onThumb(y) ? (int(y)-50)*int(count)-80*int(first+rowsPerPage/2) : 0;
    }
    void seek(int y,int anchor=0) {
        const int offset=(y-50)*int(count)-anchor-80*int(rowsPerPage/2)+39;
        first=offset<=0 ? 0 : unsigned(offset)/80;
        if (first>limit()) first=limit();
    }
    void open(const uint32_t* library,unsigned current) {
        first=count=cursor=0;
        for (unsigned n=0;n<songCount;++n) {
            if (!registeredSong(library,n)) continue;
            if (n==current) cursor=count;
            ids[count++]=uint8_t(n);
        }
        // Reopening places the current song at the top unless there
        // are too few songs left to fill the four visible rows.
        first=cursor<limit() ? cursor : limit();
    }
    void afterRemoval(const uint32_t* library,unsigned current) {
        const auto previous=first;
        open(library,current);
        first=previous<limit() ? previous : limit();
    }
    // Only follow an automatic song change if the cursor was on the
    // playing row. Browsing a different page must survive a transition.
    void follow(unsigned previous,unsigned next) {
        if (cursor>=count || ids[cursor]!=previous) return;
        for (unsigned n=0;n<count;++n)
            if (ids[n]==next) { cursor=n; return; }
    }
    unsigned rowSong(RecordButton key) const {
        const unsigned row=unsigned(key)-unsigned(RecordButton::firstRow);
        return row<rowsPerPage && start()+row<count ? ids[start()+row] : noSong;
    }
    bool selectedRow(RecordButton key) const {
        return key>=RecordButton::firstRow && cursor<count && rowSong(key)==ids[cursor];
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
        if (key==B::up && cursor) --cursor;
        if (key==B::down && cursor+1<count) ++cursor;
        reveal();
        return noSong;
    }
};
// Scroll gestures own the initial contact. Moving over a song while
// dragging cannot select it. Releasing a direction commits only once.
struct RecordNavigation {
    RecordRepeat repeat;
    int anchor=0;
    bool dragging=false,browsing=false;
    bool update(Playlist& list,RecordButton key,unsigned y,bool selected) {
        using B=RecordButton;
        const bool step=repeat.step(key);
        if (key==B::track) {
            if (!dragging) {
                anchor=list.grip(y);
                dragging=true;
            }
            list.seek(int(y),anchor);
        } else dragging=false;
        if (step) {
            if (recordDirection(key)) {
                // A touch scroll leaves the selected song unchanged. When
                // it is out of view, the first step starts on the first visible row.
                if ((!selected && !browsing) || list.cursor<list.start() ||
                    list.cursor>=list.start()+rowsPerPage)
                    list.cursor=list.start();
                else list.choose(key,noSong,0);
                browsing=true;
            } else list.scroll(key);
        }
        if (browsing && !recordDirection(key)) {
            browsing=false;
            return true;
        }
        return false;
    }
};
}
