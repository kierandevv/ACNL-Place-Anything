#pragma once
#include "placement.hpp"

namespace outdoor {
namespace nav {
struct Point {
    float x,z;
    bool valid() const { return x>=512 && x<3072 && z>=512 && z<2560; }
    int col() const { return int(x)/32; }
    int row() const { return int(z)/32; }
    float distance2(Point b) const {
        const float dx=x-b.x,dz=z-b.z;
        return dx*dx+dz*dz;
    }
};

inline Point center(int x,int z) { return {float(x*32+16),float(z*32+16)}; }

// A villager can approach after the clearance check. Protect the landing
// during stand-up and while the player remains idle on that same cell.
inline bool keepLanding(const acnl_outdoor::Placement& tile,uint8_t action,Point player) {
    return action==125 || action==126 || action==134 || action==135 ||
           (action==6 && player.valid() && tile.covers(player.col(),player.row()));
}

// Segment vs footprint with clearance for a walking villager. An actor
// already touching the margin may leave it through the nearest face.
constexpr float margin=15.5f;
// Keep the same walking clearance for a villager just outside a target
// tile as for one approaching an already displayed piece.
inline bool touches(Point a,const acnl_outdoor::Placement& p) {
    return a.x>p.x*32-margin && a.x<p.endX()*32+margin &&
           a.z>p.y*32-margin && a.z<p.endY()*32+margin;
}

// The placement registry commits the destination immediately. For the
// duration of a native slide or turn, walkers also need the swept cells.
inline acnl_outdoor::Placement sweep(const acnl_outdoor::Placement& from,
                                     const acnl_outdoor::Placement& to) {
    const auto x=from.x<to.x ? from.x : to.x;
    const auto z=from.y<to.y ? from.y : to.y;
    const auto right=from.endX()>to.endX() ? from.endX() : to.endX();
    const auto bottom=from.endY()>to.endY() ? from.endY() : to.endY();
    if (right-x>255 || bottom-z>255) return {};
    return {from.item,x,z,uint8_t(right-x),uint8_t(bottom-z),0};
}
inline bool crosses(Point a,Point b,const acnl_outdoor::Placement& p) {
    const float l=p.x*32-margin,r=p.endX()*32+margin;
    const float t=p.y*32-margin,d=p.endY()*32+margin;
    if ((a.x<=l && b.x<=l) || (a.x>=r && b.x>=r) ||
        (a.z<=t && b.z<=t) || (a.z>=d && b.z>=d)) return false;
    if ((a.x<=l+margin && b.x<=l) || (a.x>=r-margin && b.x>=r) ||
        (a.z<=t+margin && b.z<=t) || (a.z>=d-margin && b.z>=d)) return false;
    const float dx=b.x-a.x,dz=b.z-a.z;
    const float x1=(l-a.x)*dz,x2=(r-a.x)*dz;
    const float z1=(t-a.z)*dx,z2=(d-a.z)*dx;
    return (x1<x2?x1:x2)<=(z1>z2?z1:z2) && (z1<z2?z1:z2)<=(x1>x2?x1:x2);
}

// Four-tile strips keep one bit per floor actor. A strip intersection
// only selects candidates. Keep the exact collision tests below it.
struct FloorIndex {
    uint32_t cols[20]{},rows[16]{},revision=0;

    template<size_t N>
    void refresh(uint32_t rev,const acnl_outdoor::Registry<N>& cells,uint32_t floor) {
        static_assert(N<=32,"Floor index uses one word per strip");
        if (revision==rev && rev) return;
        *this={};
        revision=rev;
        while (floor) {
            const unsigned i=__builtin_ctz(floor);
            floor&=floor-1;
            const auto p=cells.get(i);
            if (!p || p->x<16 || p->y<16 || p->endX()>96 || p->endY()>80) continue;
            const uint32_t bit=1u<<i;
            for (unsigned x=(p->x-16)/4;x<=(p->endX()-17)/4;++x) cols[x]|=bit;
            for (unsigned z=(p->y-16)/4;z<=(p->endY()-17)/4;++z) rows[z]|=bit;
        }
    }

    // Route::steer validates endpoints. The extra cell on each side
    // accounts for the walking margin, which is less than one tile.
    template<size_t N>
    static uint32_t range(const uint32_t (&strips)[N],int a,int b) {
        int lo=(a<b?a:b)-17,hi=(a>b?a:b)-15;
        uint32_t mask=0;
        for (int j=lo>0?lo/4:0;j<=hi/4 && j<int(N);++j) mask|=strips[j];
        return mask;
    }
    uint32_t segment(Point a,Point b) const {
        auto bits=range(cols,a.col(),b.col());
        return bits ? bits & range(rows,a.row(),b.row()) : 0;
    }
    uint32_t cell(int x,int z) const {
        if (x<16 || x>=96 || z<16 || z>=80) return 0;
        return cols[(x-16)/4] & rows[(z-16)/4];
    }
};

// Most walks fit the original 15 by 15 window. A 32-piece row may
// need a detour 17 cells to either side. Share one workspace across NPCs.
constexpr int nearRadius=7, radius=17, width=2*radius+1, count=width*width, origin=count/2;
struct Search {
    enum Cell : uint8_t { unknown, rejected, vacant, walkable };
    enum Direction : uint8_t { unseen, leftward, rightward, upward, downward, visited };
    struct Node {
        Cell cell:2;
        Direction parent:3;
    } nodes[count];
    uint16_t queue[count];
    int previous(int i) const {
        const int offset[]={0,-1,1,-width,width};
        return i+offset[nodes[i].parent];
    }
};
struct Route {
    uint32_t owner,revision;
    Point goal,last;
    // Town cell coordinates minus radius are in [-1, 78].
    int16_t left,top;
    static constexpr int capacity=22;
    uint16_t path[capacity];
    uint8_t steps,idle;
    bool stop,extend,truncated;
    Point at(int i) const { return center(left+i%width,top+i/width); }

    template<class Occupied>
    int search(Search& s,Point dest,int range,Occupied occupied,bool& clipped) {
        const int low=radius-range,high=radius+range;
        for (int z=low;z<=high;++z)
            for (int x=low;x<=high;++x) s.nodes[z*width+x].parent=Search::unseen;
        s.nodes[origin].parent=Search::visited;
        s.queue[0]=origin;
        int best=origin;
        float score=at(best).distance2(dest);
        clipped=false;
        for (int head=0,tail=1;head<tail;++head) {
            const int i=s.queue[head],x=i%width,z=i/width;
            const Point p=at(i);
            const float cost=p.distance2(dest);
            if (cost<score) { score=cost; best=i; }
            if (p.col()==dest.col() && p.row()==dest.row()) return i;
            if (x==low || x==high || z==low || z==high) clipped=true;
            auto visit=[&](int j,Search::Direction back) {
                auto& node=s.nodes[j];
                if (node.parent!=Search::unseen) return;
                node.parent=Search::visited;
                Point q=at(j);
                if (node.cell==Search::unknown)
                    node.cell=q.valid() && !occupied(q.col(),q.row()) ? Search::vacant : Search::rejected;
                if (node.cell==Search::rejected) return;
                node.parent=back;
                s.queue[tail++]=uint16_t(j);
            };
            if (x>low) visit(i-1,Search::rightward);
            if (x<high) visit(i+1,Search::leftward);
            if (z>low) visit(i-width,Search::downward);
            if (z<high) visit(i+width,Search::upward);
        }
        return best;
    }

    // Check terrain only on the selected path. Reuse both positive and
    // negative probes across alternatives and the wider fallback search.
    template<class Occupied,class Open>
    void plan(Search& s,Point start,Point dest,Occupied occupied,Open open) {
        left=start.col()-radius;
        top=start.row()-radius;
        for (auto& n:s.nodes) n={};
        // A truncated route can lead away from the goal. Reverting to
        // the small window there can send the walker back into the maze.
        int range=truncated?radius:nearRadius,length=0;
        truncated=false;
        for (;;) {
            bool clipped;
            const int best=search(s,dest,range,occupied,clipped);
            const int x=best%width,z=best/width;
            const bool edge=x==radius-range || x==radius+range ||
                            z==radius-range || z==radius+range;
            const int dx=dest.col()-left,dz=dest.row()-top;
            const bool reached=x==dx && z==dz;
            const bool inside=dx>=radius-range && dx<=radius+range &&
                              dz>=radius-range && dz<=radius+range;
            if (range==nearRadius && clipped && !reached &&
                (inside ? s.nodes[dz*width+dx].cell!=Search::rejected &&
                          !occupied(dest.col(),dest.row()) : !edge)) {
                range=radius;
                continue;
            }
            extend=edge && !reached && clipped;
            // BFS is finished. Its queue now holds the reverse path.
            length=0;
            for (int i=best;i!=origin;i=s.previous(i)) s.queue[length++]=uint16_t(i);
            bool clear=true;
            for (int k=length-1;k>=0;--k) {
                auto& node=s.nodes[s.queue[k]];
                if (node.cell==Search::walkable) continue;
                Point q=at(s.queue[k]);
                if (!open(q.col(),q.row())) {
                    node.cell=Search::rejected;
                    clear=false;
                    break;
                }
                node.cell=Search::walkable;
            }
            if (clear) break;
        }
        // Store the first turns, leaving room for an off-centre start.
        // A longer maze resumes planning at the last retained corner.
        steps=0;
        for (int i=length-1;i>=0;--i) {
            int prev=i+1<length?s.queue[i+1]:origin;
            if (i && s.queue[i-1]-s.queue[i]==s.queue[i]-prev) continue;
            path[capacity-1-steps++]=s.queue[i];
            if (steps==capacity-1 && i) { truncated=extend=true; break; }
        }
        for (int i=0;i<steps;++i) path[i]=path[capacity-steps+i];
        // A layout revision can interrupt a straight walk mid-tile.
        // Skip the centre if the first leg already has full clearance.
        const Point here=at(origin),first=steps?at(path[steps-1]):here;
        const float tolerance=16-margin;
        const bool aligned=(first.x!=here.x && start.z>=here.z-tolerance && start.z<=here.z+tolerance) ||
                           (first.z!=here.z && start.x>=here.x-tolerance && start.x<=here.x+tolerance);
        if (!aligned && start.distance2(here)>4) path[steps++]=origin;
        stop=!steps;
    }

    template<class Blocked,class Occupied,class Open>
    bool steer(Search& s,uint32_t id,uint32_t rev,Point start,Point dest,
               Blocked blocked,Occupied occupied,Open open,Point& next) {
        if (!start.valid() || !dest.valid()) return false;
        if (owner!=id || revision!=rev || goal.distance2(dest)>0.01f ||
            last.distance2(start)>64) {
            owner=id; revision=rev; goal=dest; last=start;
            steps=idle=0; stop=truncated=false;
        }
        // Restart from the edge for a long crossing. Extend a partial
        // path, but never a sealed local dead end.
        while (steps && start.distance2(at(path[steps-1]))<=4) {
            if (!--steps) stop=!extend;
        }
        if (!steps && !stop) {
            if (!blocked(start,dest)) return false;
            plan(s,start,dest,occupied,open);
        }
        if (!steps && !blocked(start,dest)) { stop=false; return false; }
        if (start.distance2(last)>1) { last=start; idle=0; }
        else if (idle<90 && ++idle==90) steps=0;
        stop=!steps;
        next=stop?start:at(path[steps-1]);
        return true;
    }
};
}
}
