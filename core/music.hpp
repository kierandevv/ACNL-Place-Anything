#pragma once
#include "interaction.hpp"
#include "loan.hpp"

namespace outdoor {
// Only borrow an idle town-theme fade. Another native target or a delayed
// return (e.g. a jingle) takes precedence. Separate radii prevent chatter.
struct ThemeFade {
    enum Action { None, Lower, Restore };
    static constexpr float quiet=0.1875f;
    uint32_t owner=0;

    Action update(uint32_t sound,bool playing,float distanceSquared,
                  bool themePlaying,float target,int delay) {
        if (!sound || delay || owner!=sound || target!=quiet) owner=0;
        if (!sound || delay) return None;
        if (owner) {
            if (playing && distanceSquared<128.f*128.f) return None;
            owner=0;
            return Restore;
        }
        if (playing && themePlaying && target==1.f && distanceSquared<96.f*96.f) {
            owner=sound;
            return Lower;
        }
        return None;
    }
};

constexpr unsigned songCount=91;
constexpr unsigned noSong=songCount;
inline bool stereo(unsigned kind) { return family(kind)==Family::Stereo; }
inline bool registeredSong(const uint32_t* library,unsigned song) {
    return library && song<songCount && (library[song/32] & (1u<<(song%32)));
}
constexpr unsigned firstSong=0x212B;
constexpr unsigned firstBox=0x21E4;
inline bool musicBox(unsigned id) {
    return id>=firstBox && id<firstBox+songCount;
}
inline bool placeableId(unsigned id) {
    return (id>=0x29DF && id<=0x30CB) || musicBox(id);
}
// The name in the confirmation prompt identifies a specific record.
// Recheck ownership and free space at the moment of transfer.
struct RecordRemoval {
    unsigned song=noSong;
    static unsigned freePocket(const Inventory& bag) {
        for (unsigned i=0;i<16;++i)
            if (bag.items[i]==emptyItem && !bag.appearance[i]) return i;
        return 16;
    }
    Return begin(const Inventory& bag,const uint32_t* library,unsigned selected) {
        song=noSong;
        if (!registeredSong(library,selected)) return Return::changed;
        if (freePocket(bag)==16) return Return::full;
        song=selected;
        return Return::ok;
    }
    Return confirm(Inventory& bag,uint32_t* library) {
        const unsigned id=song;
        song=noSong;
        if (!registeredSong(library,id)) return Return::changed;
        const auto slot=freePocket(bag);
        if (slot==16) return Return::full;
        bag.items[slot]=firstSong+id;
        library[id/32]&=~(1u<<(id%32));
        return Return::ok;
    }
};
// The room picker accepts record IDs with item flags but excludes gifts
// marked in the appearance array. Bind confirmation to the entire word.
struct SongChoice {
    uint16_t disabled;
    uint32_t items[16];
    bool begin(const Inventory& bag,const uint32_t* library) {
        disabled=0xffff;
        if (!library) return false;
        for (unsigned i=0;i<16;++i) {
            const unsigned song=uint16_t(bag.items[i])-firstSong;
            if (song>=songCount || bag.appearance[i]) continue;
            disabled&=~(1u<<i);
            items[i]=bag.items[i];
        }
        return disabled!=0xffff;
    }
    unsigned selection(const Inventory& bag,unsigned slot,unsigned result) const {
        if (slot>=16 || result!=1 || (disabled&(1u<<slot)) ||
            bag.items[slot]!=items[slot] || bag.appearance[slot]) return noSong;
        const unsigned song=uint16_t(items[slot])-firstSong;
        return song<songCount ? song : noSong;
    }
    bool confirm(Inventory& bag,uint32_t* library,unsigned slot,unsigned result) {
        const unsigned song=selection(bag,slot,result);
        if (!library || song==noSong || registeredSong(library,song)) return false;
        library[song/32]|=1u<<(song%32);
        bag.items[slot]=emptyItem;
        disabled=0xffff;
        return true;
    }
};
// Cycling past the final owned track stops playback. Never select padding
// bits or add a record to a resident's library as a side effect.
inline unsigned nextSong(const uint32_t* library,unsigned current) {
    for (unsigned i=current<songCount ? current+1 : 0;i<songCount;++i)
        if (registeredSong(library,i)) return i;
    return noSong;
}
}
