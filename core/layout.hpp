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
// Every saved placement has one of the resident's 180 dresser items.
constexpr unsigned layoutSlots=180, oldSlots=24, oldSize=16+10*oldSlots;
constexpr unsigned priorSize=46;
struct Layout {
    uint32_t key, generation;
    Record pieces[layoutSlots];

    // Called once when sizing the empty model heap. More than one
    // registry of pieces needs the walking budget even at a full stop.
    bool singleGroupWithTops() const {
        unsigned count=0;
        bool tops=false;
        for (const auto& p:pieces) if (p.item) {
            if (++count>32) return false;
            if (p.support) tops=true;
        }
        return count==32 && tops;
    }

    // Count the complete saved layout once, before the first model allocation.
    bool streamedTops() const {
        unsigned count=0;
        bool tops=false;
        for (const auto& p:pieces) if (p.item) {
            ++count;
            if (p.support) tops=true;
            if (count>32 && tops) return true;
        }
        return false;
    }

    using ShapeOf=unsigned (*)(const uint32_t*);
    bool upperBounds(unsigned n,ShapeOf shape,acnl_outdoor::Placement& out) const {
        const auto& p=pieces[n];
        const unsigned kind=shape(&p.item);
        return kind<=2 && footprint(p.item,kind,p.x,p.z,p.rotation,-1,-1,out);
    }

    unsigned topAt(unsigned slot,int x,int z,ShapeOf shape,bool* loaded=nullptr) const {
        if (loaded) *loaded=false;
        for (unsigned i=0;i<layoutSlots;++i) {
            if (pieces[i].support!=slot+1) continue;
            if (loaded) *loaded=true;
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
        uint32_t shelves[6]={};
        bool music=false;
        for (unsigned i=0;i<layoutSlots;++i) {
            const Record& p=pieces[i];
            if (p.song>songCount || p.power>2 || (p.song && p.power)) return false;
            if (!p.item) {
                if (p.song || p.power || p.support) return false;
                continue;
            }
            const unsigned id=p.item&65535;
            if (!placeableId(id) || (musicBox(id) && (p.song || p.power)) || p.x<16 || p.x>=96 || p.z<16 ||
                p.z>=80 || p.rotation>3 || p.pocket>=16 || p.shelf>=180 || p.height>248) return false;
            if (p.support) {
                if (p.support>layoutSlots) return false;
                const auto& base=pieces[p.support-1];
                if (!base.item || base.support || p.height!=base.height) return false;
                for (unsigned j=0;j<i;++j)
                    if (pieces[j].support && pieces[j].x==p.x && pieces[j].z==p.z) return false;
            }
            auto& word=shelves[p.shelf/32];
            const uint32_t bit=1u<<(p.shelf%32);
            if ((word&bit) || (music && p.song)) return false;
            word|=bit;
            if (p.song) music=true;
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
// A stereo on a withdrawn table loses its display even when its own
// dresser slot is intact. Never hand playback to another departing child.
inline bool supportBacked(const Layout& layout,unsigned n,Storage s) {
    if (n>=layoutSlots) return false;
    const unsigned support=layout.pieces[n].support;
    return !support || (support<=layoutSlots && backed(layout.pieces[support-1],s));
}
// Preload a fringe around the view and retain a wider band
// so walking across the threshold does not rebuild on every step.
constexpr unsigned loadRadius=10, keepRadius=13;
// Offset in world units from the previous tile's minimum corner.
inline bool adjacentStep(float dx,float dz) {
    return dx>=-32 && dx<64 && dz>=-32 && dz<64;
}
inline unsigned distance(int x,int z,const Record& other) {
    const int dx=other.x>x ? other.x-x : x-other.x;
    const int dz=other.z>z ? other.z-z : z-other.z;
    return dx>dz ? dx : dz;
}
static_assert(previewSlots<=32 && layoutSlots<=180,"Review actor and shelf indices");
struct RecordSet {
    uint32_t words[(layoutSlots+31)/32]={};
    bool exceeds(unsigned limit) const {
        unsigned count=0;
        for (auto word:words) {
            count+=__builtin_popcount(word);
            if (count>limit) return true;
        }
        return false;
    }
    bool any() const {
        for (auto word:words) if (word) return true;
        return false;
    }
    bool has(unsigned n) const { return words[n/32]&(1u<<(n%32)); }
    void set(unsigned n) { words[n/32]|=1u<<(n%32); }
    void clear(unsigned n) { words[n/32]&=~(1u<<(n%32)); }
};
struct ActiveSet {
    uint32_t occupied=0, visual=0;
    RecordSet records{};
    uint8_t byRecord[layoutSlots]={};
    void add(unsigned i,unsigned n,bool hasVisual) {
        occupied|=1u<<i;
        records.set(n);
        if (hasVisual) visual|=1u<<i;
        byRecord[n]=uint8_t(i+1);
    }
    void remove(unsigned i,unsigned n) {
        occupied&=~(1u<<i);
        visual&=~(1u<<i);
        records.clear(n);
        byRecord[n]=0;
    }
    int slot(unsigned n) const {
        return n<layoutSlots ? int(byRecord[n])-1 : -1;
    }
    // Iterate a snapshot in ascending slot order. Call only on nonzero masks.
    static unsigned take(uint32_t& mask) {
        const unsigned i=__builtin_ctz(mask);
        mask&=mask-1;
        return i;
    }
};
// Nearby and retained record masks. Rebuild on a tile change or
// layout mutation, never while standing still with an unchanged layout.
struct View {
    int x=0,z=0,cx=0,cz=0,dx=0,dz=0;

    static int step(int n) { return (n>0)-(n<0); }
    bool update(int px,int pz,int cameraX,int cameraZ) {
        // Camera targets can belong to a previous scene during a warp.
        if (cameraX<px-4 || cameraX>px+4 || cameraZ<pz-4 || cameraZ>pz+4) {
            cameraX=px;
            cameraZ=pz;
        }
        if (x==px && z==pz && cx==cameraX && cz==cameraZ) return false;
        if (x!=px || z!=pz) {
            const bool walk=px-x>=-2 && px-x<=2 && pz-z>=-2 && pz-z<=2;
            dx=walk ? step(px-x) : 0;
            dz=walk ? step(pz-z) : 0;
        }
        x=px; z=pz; cx=cameraX; cz=cameraZ;
        return true;
    }
    unsigned range(const Record& p) const {
        const unsigned a=distance(x,z,p), b=distance(cx,cz,p);
        return a<b ? a : b;
    }
    bool near(const Record& p) const {
        return range(p)<=loadRadius || distance(x+dx,z+dz,p)<=loadRadius;
    }
    // Distance to the player or camera is primary. Break ties toward
    // movement and the centre of the view. A table always precedes its top.
    unsigned rank(const Record& p) const {
        return range(p)*64+2*distance(x+dx,z+dz,p)+distance(cx,cz,p);
    }
    View replacementView(bool horizon) const {
        View result=*this;
        if (horizon && !dx && dz<0) {
            result.z=z-1;
            result.cz=result.z;
        }
        return result;
    }
#ifdef OUTDOOR_SPARE_TRIAL
    // A trailing camera can promote the row we just retired over the
    // row ahead. Keep that row at player distance through the refill.
    bool trimRear(bool narrow,bool waiting) {
        if (!narrow || waiting || dx || dz>=0 || cz<=z) return false;
        cz=z;
        return true;
    }
#endif
    int forward(const Record& p) const {
        return dx*(int(p.x)-x)+dz*(int(p.z)-z);
    }
    // With the late-TV reserve, start the fifth row one crossing
    // earlier. A full row can take eight updates to replace and draw.
    bool rowAhead(const Record& next,bool extended=false) const {
        if ((dx!=0)==(dz!=0)) return false;
        const int lead=forward(next);
        return (lead==4 || (extended && lead==5)) && range(next)==unsigned(lead);
    }
    bool behindCamera(const Record& old,unsigned far,bool extended=false) const {
        return (far==5 || (extended && far==6)) &&
               forward(old)<=-6;
    }
    // At the end of a group keep the full two-tile player advantage.
    // The trailing camera may reduce the measured gap by one tile.
    bool trailingEnd(const Record& old,unsigned far) const {
        return far==6 && forward(old)<=-7;
    }
    // After a warp, refill instead of draining the entire distant row.
    // Leave two slots for a row north of the player, one to the south.
    bool refillAfterJump(const Record& old,unsigned occupied,unsigned limit) const {
        if (dx || dz || occupied>=limit) return false;
        const int delta=int(old.z)-z;
        return delta>int(keepRadius) || (delta < -int(keepRadius) && limit-occupied>=2);
    }
    bool replace(const Record& old,const Record& next,bool lookAhead=false) const {
        const unsigned far=range(old);
        const unsigned close=range(next);
        // Keep a two-tile gap to prevent back-and-forth swaps. With
        // extra model space start earlier for pieces ahead of a walker.
        if (far<close+2) return false;
        if (far>6 || (close<=2 && far>3)) return true;
        return lookAhead && far>4 && forward(next)>0;
    }
};
inline const Record& anchor(const Layout& layout,const Record& p) {
    return p.support ? layout.pieces[p.support-1] : p;
}
// EUR WA PlayerState action data. A temporarily empty tile during the
// full-pocket prompt is not a successful removal.
struct GroundRemoval {
    uint8_t x=0,z=0;

    bool finished(unsigned action,const uint8_t* data,const RecordSet& dormant) {
        const uint8_t* tile=nullptr;
        switch (action) {
        case 61: // PICK_UP_MAIN: layer, then fgobj::PlaceType
            if (!data[6] && data[7]==1) tile=data+4;
            break;
        case 64: // PULL_MAIN: weeds
            tile=data+4;
            break;
        case 65: case 66: // PICK_UP_SHOW_OFF: exclude full and release
            if (data[6]==3) tile=data+4;
            break;
        case 82: // SCOOP_FILL_HOLE
        case 93: // FILL_HOLE_MAIN: kick a hole or erase a pattern
            tile=data;
            break;
        case 62: return false; // PUT_AWAY follows a successful find.
        case 63: break; // PUT_AWAY_FAIL
        default: return x!=0;
        }
        if (!tile || tile[0]<16 || tile[0]>=96 || tile[1]<16 || tile[1]>=80) {
            x=0;
        } else if (!x && dormant.any()) {
            x=tile[0];
            z=tile[1];
        }
        return false;
    }
};
// Visit one live floor cell per normal update. Hold on a possible
// conflict until several consecutive samples agree. Never cache a map
// pointer or an actor address across updates.
struct LiveGround {
    uint8_t slot=0,dx=0,dz=0,hits=0;

    template<size_t N,class Occupied>
    int check(const acnl_outdoor::Registry<N>& cells,uint32_t floors,Occupied occupied) {
        if (!floors) { *this={}; return -1; }
        const uint32_t remaining=floors&(~0u<<slot);
        const unsigned i=__builtin_ctz(remaining ? remaining : floors);
        const auto area=cells.get(i);
        if (!area) { *this={}; return -1; }
        if (i!=slot || area->x+unsigned(dx)>=area->endX() ||
            area->y+unsigned(dz)>=area->endY()) {
            dx=dz=hits=0;
            slot=i;
        }
        const bool blocked=occupied(area->x+dx,area->y+dz);
        if (blocked && ++hits<8) return -1;
        hits=0;
        if (blocked || area->x+unsigned(++dx)>=area->endX()) {
            dx=0;
            if (blocked || area->y+unsigned(++dz)>=area->endY()) {
                dz=0;
                slot=i+1==N ? 0 : i+1;
            }
        }
        return blocked ? int(i) : -1;
    }
};

struct Stream {
    LiveGround groundScan{};
    View view{};
    RecordSet dormant{}, deferred{};
    RecordSet nearby{},retained{};
    // A full cluster can fit when its final large model is loaded last,
    // yet fail the next admission if that model moves earlier in the batch.
    RecordSet fitted{};
    uint8_t lastFit=layoutSlots;
    uint8_t lastTop=layoutSlots;
    bool repeatFit=false;
    void rememberFit(unsigned n,const ActiveSet& active) {
        if (n>=layoutSlots || active.occupied!=0xffffffffu || !active.records.has(n)) return;
        fitted=active.records;
        lastFit=uint8_t(n);
        repeatFit=false;
    }
    unsigned audit=0;
    bool rebuild=true;
    GroundRemoval removal{};

    // A ground item can also disappear without a player pickup action.
    // Sample at most one nearby blocked footprint per interval, twice
    // before readmission. Never retry a failed actor allocation this way.
    RecordSet blockedGround{}, observedClear{};
    uint8_t groundDelay=0, groundCursor=0;
    static constexpr uint8_t groundInterval=36;

    void watchGround(unsigned n) {
        blockedGround.set(n);
        observedClear.clear(n);
        if (!groundDelay) groundDelay=groundInterval;
    }
    void forgetGround(unsigned n) {
        blockedGround.clear(n);
        observedClear.clear(n);
    }
    void groundTick(unsigned action) {
        if (!groundDelay) return;
        if (action!=6 && action!=13) {
            if (groundDelay!=groundInterval) groundDelay=groundInterval;
            if (observedClear.any()) observedClear={};
        } else if (groundDelay>1) --groundDelay;
    }
    template<class Vacant>
    void pollGround(const Layout& layout,Layout::ShapeOf shape,Vacant vacant) {
        if (groundDelay!=1) return;
        groundDelay=groundInterval;
        const unsigned first=groundCursor/32;
        constexpr unsigned count=(layoutSlots+31)/32;
        for (unsigned j=0;j<=count;++j) {
            const unsigned w=(first+j)%count;
            blockedGround.words[w]&=dormant.words[w];
            auto bits=blockedGround.words[w]&nearby.words[w];
            if (!j) bits&=~0u<<(groundCursor%32);
            if (!bits) continue;
            const unsigned n=w*32+ActiveSet::take(bits);
            groundCursor=n+1==layoutSlots ? 0 : n+1;
            const auto& p=layout.pieces[n];
            acnl_outdoor::Placement area{};
            const unsigned kind=p.item && !p.support ? shape(&p.item) : 16;
            if (kind>4 || !footprint(p.item,kind,p.x,p.z,p.rotation,-1,-1,area)) {
                forgetGround(n);
            } else if (!vacant(area)) {
                observedClear.clear(n);
            } else if (!observedClear.has(n)) {
                observedClear.set(n);
            } else {
                forgetGround(n);
                dormant.clear(n);
                deferred.clear(n);
            }
            break;
        }
        if (!blockedGround.any()) groundDelay=0;
    }

    // A 30-unit diameter overlaps at most four distinct floor tiles.
    // Suppress blocked candidates until the player clears their edge or
    // the view is rebuilt. Keep no pointers across updates.
    struct Edge { uint8_t record,x,z,width,height; };
    uint8_t edgeCount=0;
    Edge edges[4]{};
    // Check one occupied footprint every three updates. Extra blocked
    // records stay on the ordinary retry path. Never retain NPC pointers.
    Edge visitors[4]{};
    uint8_t visitorCount=0, visitorIndex=0, visitorDelay=0;

#ifdef OUTDOOR_SPARE_TRIAL
    // Avoid reordering a distant row while the first three queued
    // footprints are wide. A fourth entry can arrive after the tie.
    bool wideQueue(const View& current) const {
        return current.dz>0 && visitorCount>=3 && visitors[0].width>1 &&
               visitors[1].width>1 && visitors[2].width>1;
    }

    // Fill the eastern end of distant rows first while passing a
    // single nearby obstruction. Nearby candidates keep their rank.
    bool eastByVisitor(const Layout& layout,const View& current) const {
        return visitorCount==1 && current.dz>0 &&
               current.range(layout.pieces[visitors[0].record])<=3;
    }
#endif

    bool singleBlockedTile() const {
        return visitorCount==1 && visitors[0].width==1 && visitors[0].height==1;
    }

    void waitForVisitor(unsigned n,const acnl_outdoor::Placement& area) {
        if (visitorCount==4 || n>=layoutSlots || !nearby.has(n)) return;
        visitors[visitorCount++]={uint8_t(n),uint8_t(area.x),uint8_t(area.y),
                                  uint8_t(area.endX()-area.x),uint8_t(area.endY()-area.y)};
        nearby.clear(n);
    }
    template<class Free>
    bool visitorMoved(Free freeArea) {
        if (!visitorCount || rebuild) return false;
        if (++visitorDelay<3) return false;
        visitorDelay=0;
        auto& e=visitors[visitorIndex];
        if (!freeArea(acnl_outdoor::Placement{0,e.x,e.z,e.width,e.height,0})) {
            if (++visitorIndex==visitorCount) visitorIndex=0;
            return false;
        }
        nearby.set(e.record);
        deferred.clear(e.record);
        e=visitors[--visitorCount];
        if (visitorIndex>=visitorCount) visitorIndex=0;
        // One walker can cover adjacent pieces. After a release, check
        // the next footprint next update. A refusal resumes normal pacing.
        if (visitorCount) visitorDelay=2;
        return true;
    }

    void waitForPlayer(unsigned n,const acnl_outdoor::Placement& area) {
        if (edgeCount==4 || n>=layoutSlots || !nearby.has(n)) return;
        edges[edgeCount++]={uint8_t(n),uint8_t(area.x),uint8_t(area.y),
                            uint8_t(area.endX()-area.x),uint8_t(area.endY()-area.y)};
        nearby.clear(n);
    }
    bool playerMoved(nav::Point player) {
        bool ready=false;
        for (unsigned j=edgeCount;j;) {
            const auto& e=edges[--j];
            if (!clearOfPlayer({0,e.x,e.z,e.width,e.height,0},player)) continue;
            nearby.set(e.record);
            deferred.clear(e.record);
            edges[j]=edges[--edgeCount];
            ready=true;
        }
        return ready;
    }
    void invalidate() { rebuild=true; lastFit=layoutSlots; repeatFit=false; }
    void refresh(const Layout& layout,int x,int z,int cx,int cz,bool singlePool32=false) {
        if (!view.update(x,z,cx,cz) && !rebuild) return;
        if (rebuild) visitorCount=visitorIndex=visitorDelay=0;
        rebuild=false;
        edgeCount=0;
        deferred={};
        nearby={};
        retained={};
        lastTop=layoutSlots;
        unsigned local=0, total=0;
        bool distantTop=false;
        for (unsigned n=0;n<layoutSlots;++n) {
            const auto& p=layout.pieces[n];
            if (!p.item) { dormant.clear(n); continue; }
            const auto& base=anchor(layout,p);
            const bool keep=view.range(base)<=keepRadius;
            if (!keep) dormant.clear(n);
            else {
                retained.set(n);
                if (singlePool32) ++total;
            }
            if (view.near(base)) {
                nearby.set(n);
                if (singlePool32) {
                    ++local;
                    if (p.support) lastTop=uint8_t(n);
                }
            } else if (singlePool32 && keep && p.support) distantTop=true;
        }
        // For a full group, admit the outer floor pieces before the final
        // attachment can consume their allocation margin. Only prefetch
        // within the retention radius when all attachments and at least
        // half the group are already near.
        if (total==32 && local>=16 && lastTop<layoutSlots && !distantTop) nearby=retained;
        else lastTop=layoutSlots;
        // A tile crossing does not clear a stationary obstacle. Keep the
        // existing bounded visitor poll until the footprint leaves range.
        for (unsigned j=visitorCount;j;) {
            const unsigned n=visitors[--j].record;
            if (nearby.has(n)) nearby.clear(n);
            else visitors[j]=visitors[--visitorCount];
        }
        if (visitorIndex>=visitorCount) visitorIndex=0;
        if (!visitorCount) visitorDelay=0;
        repeatFit=lastFit<layoutSlots;
        if (repeatFit) {
            for (unsigned w=0;w<(layoutSlots+31)/32;++w)
                if (nearby.words[w]!=fitted.words[w]) { repeatFit=false; break; }
        }
        if (groundDelay) {
            for (unsigned w=0;w<(layoutSlots+31)/32;++w) {
                blockedGround.words[w]&=dormant.words[w];
                observedClear.words[w]&=blockedGround.words[w];
            }
            if (!blockedGround.any()) groundDelay=0;
        }
    }
    // Native field pickup may clear one tile under a stored floor item.
    // Reopen only matching footprints. Admission still checks every tile.
    bool retryGround(const Layout& layout,unsigned x,unsigned z,Layout::ShapeOf shape) {
        if (x<16 || x>=96 || z<16 || z>=80) return false;
        for (unsigned w=0;w<(layoutSlots+31)/32;++w) {
            auto bits=dormant.words[w]&nearby.words[w];
            while (bits) {
                const unsigned n=w*32+ActiveSet::take(bits);
                const auto& p=layout.pieces[n];
                if (!p.item || p.support || distance(x,z,p)>2) continue;
                acnl_outdoor::Placement area{};
                const unsigned kind=shape(&p.item);
                if (kind>4 || !footprint(p.item,kind,p.x,p.z,p.rotation,-1,-1,area) ||
                    !area.covers(x,z)) continue;
                forgetGround(n);
                dormant.clear(n);
                deferred.clear(n);
                return true;
            }
        }
        return false;
    }
    // Check remote dresser reservations in slices. New requests always
    // check their own backing before they can reach the actor factory.
    bool reconcile(Layout& layout,Storage s,const ActiveSet& active,unsigned budget) {
        bool changed=false;
        for (unsigned j=0;j<budget;++j) {
            const unsigned n=audit;
            if (++audit==layoutSlots) audit=0;
            if (!layout.pieces[n].item || active.records.has(n) || backed(layout.pieces[n],s)) continue;
            layout.detach(n);
            invalidate();
            changed=true;
        }
        return changed;
    }
    bool allRetained(const ActiveSet& active) const {
        for (unsigned w=0;w<(layoutSlots+31)/32;++w)
            if (active.records.words[w]&~retained.words[w]) return false;
        return true;
    }
    // A short batch of identical nearby models can free one large
    // block later. Keep distance order within each type and beyond
    // six tiles. The low nine bits hold the original inner rank.
    unsigned restoreRank(const Record& base,bool group,const View* rear) const {
        // Avoid requesting a just-retired southern piece again. Preserve the
        // true distance order of pieces ahead, including the ends of a row.
        const unsigned priority=(rear && base.z>view.z ? *rear : view).rank(base);
        if (!group) return priority;
        if (priority>=7*64) return 0x08000000u+priority;
        return ((base.item&0xffffu)<<9)+priority;
    }
#ifdef OUTDOOR_HARDWARE32
    // Equal first choices indicate a backlog. Count them during the
    // existing pass rather than scanning the layout again.
    unsigned tied=0;
    bool moreAhead=false;
#endif
    enum class Tie { Ordinary, Plain, PlainFloor, PlainTop, East, SouthGroup };
    unsigned next(const Layout& layout,const ActiveSet& active,bool group=false,bool checkAhead=false,
                  const View* rear=nullptr,Tie tie=Tie::Ordinary
#ifdef OUTDOOR_SPARE_TRIAL
                  ,bool narrow=false
#endif
                  ) {
#ifdef OUTDOOR_SPARE_TRIAL
        // Vacancies from a blocked footprint can bring a just-retired
        // row back into the trailing camera's range on the way out.
        const bool limitRear=narrow && visitorCount && view.dz<0 && !view.dx;
#endif
#ifdef OUTDOOR_HARDWARE32
        unsigned count=0;
        bool beyond=false;
#else
        (void)checkAhead;
        (void)tie;
#endif
        unsigned best=layoutSlots, score=~0u;
        const unsigned tail=group && repeatFit ? lastFit : lastTop;
        // Iterate only eligible records. Ascending bits preserve ties.
        for (unsigned w=0;w<(layoutSlots+31)/32;++w) {
            auto bits=nearby.words[w]&~(active.records.words[w]|dormant.words[w]|deferred.words[w]);
            while (bits) {
                const unsigned n=w*32+ActiveSet::take(bits);
                const auto& p=layout.pieces[n];
                if (!p.item || (p.support && !active.records.has(p.support-1))) continue;
                const auto& base=anchor(layout,p);
#ifdef OUTDOOR_SPARE_TRIAL
                if (limitRear && int(base.z)-view.z>=int(loadRadius)) continue;
#endif
#ifdef OUTDOOR_HARDWARE32
                // Keep small end rows on the ordinary schedule when the
                // player reverses at the edge of a dense group.
                if (checkAhead && !beyond && view.forward(base)>5)
                    beyond=true;
#endif
                const unsigned cost=n==tail ? ~1u : restoreRank(base,group,rear);
                if (cost<score) {
                    best=n;
                    score=cost;
#ifdef OUTDOOR_HARDWARE32
                    count=1;
                } else if (cost==score) {
                    ++count;
#ifdef OUTDOOR_SPARE_TRIAL
                    // During a grouped fill, keep the same rank and southern
                    // row. A tabletop piece uses its support's model and row.
                    if (tie==Tie::SouthGroup) {
                        if (group && cost>=0x08000000u && best<layoutSlots && base.z>view.z) {
                            const auto& old=anchor(layout,layout.pieces[best]);
                            if (old.z==base.z && (base.item&0xffffu)<(old.item&0xffffu)) best=n;
                        }
                    }
                    // On the first northbound crossing after a jump,
                    // fill equally distant rows from the east. Keep the
                    // normal order nearby and never bypass a support.
                    else if (tie==Tie::East) {
                        if (!group && best<layoutSlots && p.x>layout.pieces[best].x &&
                            view.range(base)>=6) best=n;
                    }
                    else
#endif
                    // With an obstructed row, reserve the larger opening
                    // for a distant variant by loading an equal-ranked plain
                    // item first. Never defer the last eligible record.
                    // Southbound, leave room for the floor model on a
                    // return. On the original approach finish a loaded
                    // table first so its lamp need not wait behind a row.
                    if (tie!=Tie::Ordinary && !group && !(p.item>>16) && best<layoutSlots &&
                        (tie!=Tie::PlainFloor || !p.support) &&
                        ((layout.pieces[best].item>>16) ||
                         (tie==Tie::PlainTop && p.support && !layout.pieces[best].support)) &&
                        view.range(base)>=6)
                        best=n;
                    // Reverse only the final sibling tie on a late table.
                    // An outstanding remembered tail keeps its priority.
                    if (group && p.support && best<layoutSlots &&
                        layout.pieces[best].support==p.support && lastTop<layoutSlots &&
                        active.records.has(lastTop) && active.records.has(tail) &&
                        __builtin_popcount(active.occupied)==30) best=n;
#endif
                }
            }
        }
#ifdef OUTDOOR_HARDWARE32
        tied=count;
        moreAhead=beyond;
#endif
        if (best==layoutSlots) deferred={};
        return best;
    }
};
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
    void encode(const Layout& layout,unsigned generation=0) {
        put(0,0x05414C50); // PLA, version 5
        put(4,layout.key);
        put(8,generation ? generation : layout.generation);
        for (unsigned i=0;i<layoutSlots;++i) {
            const auto& p=layout.pieces[i];
            unsigned n=12+i*10;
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
        Layout temp{};
        if (!decodeInto(key,temp,length)) return false;
        out=temp;
        return true;
    }
    // The game uses a dedicated scratch layout to avoid large stack frames.
    bool decodeInto(uint32_t key,Layout& layout,unsigned length) const {
        const bool legacy=get(0)==0x01414C50;
        const bool shortFile=legacy || get(0)==0x02414C50;
        const bool current=get(0)==0x05414C50;
        const bool stacked=current || get(0)==0x04414C50;
        if (!shortFile && !stacked && get(0)!=0x03414C50) return false;
        if (length!=(shortFile ? priorSize : current ? sizeof(bytes) : oldSize)) return false;
        if (get(4)!=key || !get(8) || get(length-4)!=fingerprint(bytes,length-4)) return false;
        layout.key=key;
        layout.generation=get(8);
        const unsigned count=shortFile ? 3 : current ? layoutSlots : oldSlots;
        for (unsigned i=count;i<layoutSlots;++i) layout.pieces[i]={};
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
        return layout.valid();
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
static_assert(sizeof(LayoutFile)==1816,"Check file size and slot masks");

// The game has already serialized the two player sections when it asks
// for a native commit. Bind the pending layout to their stored CRC32Cs.
// Never compute a CRC over live player state, which changes during loading.
struct SaveStamp {
    uint32_t first, second;
    bool usable() const { return first || second; }
    bool operator==(SaveStamp other) const {
        return first==other.first && second==other.second;
    }
};
struct PendingLayout {
    LayoutFile data;
    SaveStamp stamp;
    uint32_t checksum;
    uint32_t digest() const {
        return fingerprint(reinterpret_cast<const uint8_t*>(this),sizeof(*this)-4);
    }
    void encode(const Layout& layout,SaveStamp target) {
        data.encode(layout,layout.generation+1);
        stamp=target;
        checksum=digest();
    }
    bool refresh(const Layout& current,SaveStamp target,Layout& scratch) {
        if (!target.usable() || stamp==target ||
            !decode(current.key,stamp,scratch) || !sameLayout(current,scratch)) return false;
        stamp=target;
        checksum=digest();
        return true;
    }
    bool decode(uint32_t key,SaveStamp expected,Layout& scratch) const {
        return expected.usable() && stamp==expected && checksum==digest() &&
               data.decodeInto(key,scratch,sizeof(data)) && scratch.generation;
    }
};
static_assert(sizeof(PendingLayout)==1828,"Pending layout wire format");
}
