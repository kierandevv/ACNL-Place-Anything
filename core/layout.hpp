#pragma once
#include "loan.hpp"
#include "preview.hpp"
#include "music.hpp"
#include "stage.hpp"

namespace outdoor {
// Little-endian EUR WA profile. Encode fields explicitly, never pointers.
struct Record {
    uint32_t item;
    uint8_t x,z,rotation,pocket,shelf,height;
    // 0 follows the native initial state, 1 requests off, 2 requests on.
    uint8_t power;
    uint8_t song; // 0 silent, otherwise registered track index + 1
    uint8_t support; // 0 floor, otherwise one-based layout record of the table
};
constexpr unsigned layoutSlots=24;
constexpr unsigned priorSize=46;
struct Layout {
    uint32_t key, generation;
    Record pieces[layoutSlots];

    using ShapeOf=unsigned (*)(const uint32_t*);
    bool upperBounds(unsigned n,ShapeOf shape,acnl_outdoor::Placement& out) const {
        const auto& p=pieces[n];
        const unsigned kind=shape(&p.item);
        return kind<=2 && footprint(p.item,kind,p.x,p.z,p.rotation,-1,-1,out);
    }

    unsigned topAt(unsigned slot,int x,int z,ShapeOf shape) const {
        for (unsigned i=0;i<layoutSlots;++i) {
            if (pieces[i].support!=slot+1) continue;
            acnl_outdoor::Placement b{};
            if (upperBounds(i,shape,b) && b.covers(x,z)) return i;
        }
        return layoutSlots;
    }

    bool fitsOn(unsigned slot,const acnl_outdoor::Placement& base,
                const acnl_outdoor::Placement& area,ShapeOf shape,unsigned skip=layoutSlots) const {
        if (!base.covers(area.x,area.y) || area.endX()>base.endX() || area.endY()>base.endY())
            return false;
        for (unsigned i=0;i<layoutSlots;++i) {
            if (i==skip || pieces[i].support!=slot+1) continue;
            acnl_outdoor::Placement b{};
            if (!upperBounds(i,shape,b) || (area.x<b.endX() && b.x<area.endX() &&
                area.y<b.endY() && b.y<area.endY())) return false;
        }
        return true;
    }

    // A push starts on the near cell. A pull selects the next cell
    // across the table and needs a vacant landing cell in front.
    unsigned slideTarget(unsigned slot,const acnl_outdoor::Placement& base,
                         int x,int z,int dx,int dz,bool pull,ShapeOf shape) const {
        if (slot>=layoutSlots || !base.covers(x,z) ||
            !((dx==0 && (dz==1 || dz==-1)) || (dz==0 && (dx==1 || dx==-1))))
            return layoutSlots;
        const int sx=x-(pull ? dx : 0),sz=z-(pull ? dz : 0);
        if (!base.covers(sx,sz) || (pull && topAt(slot,x,z,shape)!=layoutSlots))
            return layoutSlots;
        const unsigned n=topAt(slot,sx,sz,shape);
        acnl_outdoor::Placement area{};
        if (n==layoutSlots || !upperBounds(n,shape,area) ||
            !fitsOn(slot,base,area,shape,n)) return layoutSlots;
        area.x+=dx;
        area.y+=dz;
        return fitsOn(slot,base,area,shape,n) ? n : layoutSlots;
    }

    // Keep the contacted cell under the upper item. For a two-cell
    // object this can swap which end is the game's anchor.
    bool turnArea(unsigned n,const acnl_outdoor::Placement& base,int x,int z,
                  uint8_t next,ShapeOf shape,int& ax,int& az,acnl_outdoor::Placement& out) const {
        if (n>=layoutSlots || !pieces[n].support || next>3) return false;
        const auto& p=pieces[n];
        acnl_outdoor::Placement prior{};
        if (!upperBounds(n,shape,prior) || !prior.covers(x,z)) return false;
        return findAnchor(p.item,shape(&p.item),x,z,next,-1,-1,
            [&](const acnl_outdoor::Placement& area) {
                if (!fitsOn(p.support-1,base,area,shape,n)) return false;
                out=area;
                return true;
            },ax,az);
    }

    // Native furniture carries the model. Keep logical targeting and saves
    // in the same local frame as the rotating table.
    void carry(unsigned slot,const acnl_outdoor::Placement& old,
               const acnl_outdoor::Placement& next,ShapeOf shape) {
        const unsigned turn=(next.quarterTurns+4-old.quarterTurns)%4;
        for (auto& p:pieces) {
            if (p.support!=slot+1) continue;
            // A 2x2 top fills its entire support and always anchors at
            // the minimum corner. A 2x1 top rotates around its end tile.
            const bool square=shape(&p.item)==2;
            const int x=p.x-old.x,z=p.z-old.y;
            p.x=square ? next.x : next.x+(turn==1 ? z : turn==3 ? old.endY()-old.y-1-z : x);
            p.z=square ? next.y : next.y+(turn==1 ? old.endX()-old.x-1-x : turn==3 ? x : z);
            p.rotation=(p.rotation+turn)%4;
        }
    }

    bool carries(unsigned slot) const {
        for (const auto& p:pieces) if (p.item && p.support==slot+1) return true;
        return false;
    }

    void detach(unsigned slot) {
        for (auto& p:pieces) if (p.support==slot+1) p={};
        pieces[slot]={};
    }

    bool moveSong(unsigned from,unsigned to,unsigned song) {
        if (from>=layoutSlots || to>=layoutSlots || from==to || song>=songCount ||
            !pieces[from].item || pieces[from].song!=song+1 ||
            !pieces[to].item || pieces[to].power || pieces[to].song) return false;
        pieces[to].song=pieces[from].song;
        pieces[from].song=0;
        return true;
    }

    bool valid() const {
        if (!key) return false;
        for (unsigned i=0;i<layoutSlots;++i) {
            const Record& p=pieces[i];
            if (p.song>songCount || p.power>2 || (p.song && p.power)) return false;
            if (!p.item) {
                if (p.song || p.power || p.support) return false;
                continue;
            }
            const unsigned id=p.item&65535;
            if (id<0x29DF || id>0x30CB || p.x<16 || p.x>=96 || p.z<16 ||
                p.z>=80 || p.rotation>3 || p.pocket>=16 || p.shelf>=180 || p.height>248) return false;
            if (p.support) {
                if (p.support>layoutSlots) return false;
                const auto& base=pieces[p.support-1];
                if (!base.item || base.support || p.height!=base.height) return false;
                for (unsigned j=0;j<i;++j)
                    if (pieces[j].support && pieces[j].x==p.x && pieces[j].z==p.z) return false;
            }
            for (unsigned j=0;j<i;++j)
                if ((pieces[j].item && pieces[j].shelf==p.shelf) || (pieces[j].song && p.song)) return false;
        }
        return true;
    }
};
// Do not compare structure padding. The decoded records must match the
// intended write, including the full item word and every reservation.
inline bool sameLayout(const Layout& a,const Layout& b) {
    if (a.key!=b.key || a.generation!=b.generation) return false;
    for (unsigned i=0;i<layoutSlots;++i) {
        const auto& x=a.pieces[i];
        const auto& y=b.pieces[i];
        if (x.item!=y.item || x.x!=y.x || x.z!=y.z || x.rotation!=y.rotation ||
            x.pocket!=y.pocket || x.shelf!=y.shelf || x.height!=y.height ||
            x.power!=y.power || x.song!=y.song || x.support!=y.support) return false;
    }
    return true;
}
inline uint32_t fingerprint(const uint8_t* data,unsigned length) {
    uint32_t h=2166136261u;
    for (unsigned i=0;i<length;++i) h=(h^data[i])*16777619u;
    return h;
}
inline uint32_t residentKey(const uint8_t* id) {
    if (!id || !(id[0]|id[1]) || !(id[22]|id[23])) return 0;
    return fingerprint(id,44);
}
inline bool backed(const Record& p,Storage s) {
    return p.item && s.bag && s.dresser && p.shelf<180 && s.dresser[p.shelf]==p.item;
}
// Load at eight tiles and retire past eleven
// so walking across the threshold does not rebuild on every step.
constexpr unsigned loadRadius=8, keepRadius=11;
inline unsigned distance(int x,int z,const Record& other) {
    const int dx=other.x>x ? other.x-x : x-other.x;
    const int dz=other.z>z ? other.z-z : z-other.z;
    return dx>dz ? dx : dz;
}
// A player cannot retain pieces from both ends of a span wider than
// twice keepRadius. On a crowded placement only, check if any player
// position could actually keep all the conflicting anchors together.
inline bool overlapLimit(const Layout& layout,unsigned skip,int x,int z) {
    static_assert(layoutSlots<=32,"One bit per record");
    constexpr int side=keepRadius*2+1;
    uint32_t horizontal[side]={},vertical[side]={};
    for (unsigned j=0;j<layoutSlots;++j) {
        const auto& p=layout.pieces[j];
        if (j==skip || !p.item) continue;
        const auto& anchor=p.support ? layout.pieces[p.support-1] : p;
        const int dx=p.support==skip+1 ? 0 : anchor.x-x;
        const int dz=p.support==skip+1 ? 0 : anchor.z-z;
        if (dx<=-side || dx>=side || dz<=-side || dz>=side) continue;
        for (int a=dx>0?dx:0;a<side && a<side+dx;++a) horizontal[a]|=1u<<j;
        for (int a=dz>0?dz:0;a<side && a<side+dz;++a) vertical[a]|=1u<<j;
    }
    for (int i=0;i<side;++i) {
        if (!horizontal[i] || (i && horizontal[i]==horizontal[i-1])) continue;
        for (int j=0;j<side;++j) {
            if (j && vertical[j]==vertical[j-1]) continue;
            auto common=horizontal[i]&vertical[j];
            unsigned count=0;
            while (common) {
                if (++count>=previewSlots) return true;
                common&=common-1;
            }
        }
    }
    return false;
}
inline bool roomFor(const Layout& layout,unsigned skip,int x,int z) {
    unsigned nearby=0;
    for (unsigned j=0;j<layoutSlots;++j) {
        const auto& record=layout.pieces[j];
        if (j==skip || !record.item) continue;
        // Upper actors stream at the table anchor. A moving table takes
        // all its children with it, even at the load boundary.
        const auto& anchor=record.support ? layout.pieces[record.support-1] : record;
        if ((record.support==skip+1 || distance(x,z,anchor)<=loadRadius+keepRadius) &&
            ++nearby>=previewSlots) return !overlapLimit(layout,skip,x,z);
    }
    return true;
}
// Round robin prevents a record under the player from starving its neighbors.
// Active loans are reconciled separately, once their actors are safe to retire.
inline unsigned nextRecord(Layout& layout,Storage inventory,unsigned cursor,
                           int x,int z,uint32_t active,uint32_t& dormant,bool& changed) {
    unsigned candidate=layoutSlots;
    changed=false;
    for (unsigned j=0;j<layoutSlots;++j) {
        const unsigned n=(cursor+j)%layoutSlots;
        auto& p=layout.pieces[n];
        const uint32_t bit=1u<<n;
        if (!p.item || (active&bit)) continue;
        if (!backed(p,inventory)) {
            layout.detach(n);
            dormant&=~bit;
            changed=true;
            continue;
        }
        if (p.support && !(active&(1u<<(p.support-1)))) continue;
        const unsigned d=distance(x,z,p.support ? layout.pieces[p.support-1] : p);
        if (d>keepRadius) dormant&=~bit;
        if (candidate==layoutSlots && !(dormant&bit) && d<=loadRadius) candidate=n;
    }
    return candidate;
}
struct LayoutFile {
    uint8_t bytes[16+10*layoutSlots];
    void put(unsigned offset,uint32_t value) {
        for (unsigned i=0;i<4;++i) bytes[offset+i]=uint8_t(value>>(8*i));
    }
    uint32_t get(unsigned offset) const {
        uint32_t v=0;
        for (unsigned i=0;i<4;++i) v|=uint32_t(bytes[offset+i])<<(8*i);
        return v;
    }
    void encode(const Layout& layout) {
        put(0,0x03414C50); // PLA, version 3
        put(4,layout.key);
        put(8,layout.generation);
        for (unsigned i=0;i<layoutSlots;++i) {
            const auto& p=layout.pieces[i];
            unsigned n=12+i*10;
            if (p.support) put(0,0x04414C50);
            put(n,p.item);
            bytes[n+4]=p.x | (p.support ? 0x80 : 0);
            bytes[n+5]=p.z;
            bytes[n+6]=uint8_t(p.rotation | (p.power<<2) | (p.song<<4));
            bytes[n+7]=uint8_t(p.pocket | (p.song&0xf0));
            bytes[n+8]=p.shelf;
            // A tabletop item shares its support's ground height.
            bytes[n+9]=p.support ? p.support : p.height;
        }
        put(sizeof(bytes)-4,fingerprint(bytes,sizeof(bytes)-4));
    }
    bool decode(uint32_t key,Layout& out,unsigned length=16+10*layoutSlots) const {
        const bool legacy=get(0)==0x01414C50;
        const bool shortFile=legacy || get(0)==0x02414C50;
        const bool stacked=get(0)==0x04414C50;
        if (shortFile ? length!=priorSize : ((!stacked && get(0)!=0x03414C50) || length!=sizeof(bytes))) return false;
        if (get(4)!=key || !get(8) || get(length-4)!=fingerprint(bytes,length-4)) return false;
        Layout layout{key,get(8),{}};
        const unsigned count=shortFile ? 3 : layoutSlots;
        for (unsigned i=0;i<count;++i) {
            unsigned n=12+i*10;
            const uint8_t packed=bytes[n+6];
            if (legacy && (packed>3 || bytes[n+7]>15)) return false;
            layout.pieces[i]={get(n),bytes[n+4],bytes[n+5],uint8_t(packed&3),
                              uint8_t(bytes[n+7]&15),bytes[n+8],bytes[n+9],uint8_t((packed>>2)&3),
                              uint8_t((packed>>4)|(bytes[n+7]&0xf0)),0};
            auto& p=layout.pieces[i];
            if (stacked && (p.x&128)) {
                p.x&=127;
                p.support=p.height;
                if (!p.support || p.support>count) return false;
            }
        }
        for (auto& p:layout.pieces) if (p.support) p.height=layout.pieces[p.support-1].height;
        if (!layout.valid()) return false;
        out=layout;
        return true;
    }
};
// A missing slot is normal on a first save. Never let a failed decode or a
// file copied into the wrong slot displace the last usable generation.
inline bool considerLayout(Layout& current,unsigned slot,const Layout& candidate) {
    if (slot>1 || !candidate.generation || (candidate.generation&1)!=slot ||
        current.key!=candidate.key || !candidate.valid()) return false;
    if (candidate.generation>current.generation) current=candidate;
    return true;
}
static_assert(sizeof(LayoutFile)==256 && layoutSlots<=32,"Check file size and slot masks");
}
