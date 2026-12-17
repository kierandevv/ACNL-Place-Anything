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

// Segment vs footprint with clearance for a walking villager. An actor
// already touching the margin may leave it through the nearest face.
constexpr float margin=15.5f;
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

constexpr int width=15, count=width*width, origin=count/2;
struct Search {
    enum Cell : uint8_t { unknown, rejected, vacant, walkable };
    uint8_t parent[count],queue[count];
    Cell cell[count];
};
struct Route {
    uint32_t owner,revision;
    Point goal,last;
    int left,top;
    uint8_t path[count],steps,idle;
    bool stop;
    Point at(int i) const { return center(left+i%width,top+i/width); }

    // Search only on an obstructed walk. Cache the reverse path, including
    // the closest reachable stop if the destination itself is occupied.
    template<class Occupied>
    int search(Search& s,Point dest,Occupied occupied) {
        for (auto& p:s.parent) p=255;
        s.parent[origin]=origin;
        s.queue[0]=origin;
        int best=origin;
        float score=at(best).distance2(dest);
        for (int head=0,tail=1;head<tail;++head) {
            const int i=s.queue[head],x=i%width,z=i/width;
            const Point p=at(i);
            const float cost=p.distance2(dest);
            if (cost<score) { score=cost; best=i; }
            if (p.col()==dest.col() && p.row()==dest.row()) break;
            const int adj[]={x?i-1:-1,x<width-1?i+1:-1,z?i-width:-1,z<width-1?i+width:-1};
            for (int j:adj) {
                if (j<0 || s.parent[j]!=255) continue;
                s.parent[j]=254;
                Point q=at(j);
                if (s.cell[j]==Search::unknown)
                    s.cell[j]=q.valid() && !occupied(q.col(),q.row()) ? Search::vacant : Search::rejected;
                if (s.cell[j]==Search::rejected) continue;
                s.parent[j]=uint8_t(i);
                s.queue[tail++]=uint8_t(j);
            }
        }
        return best;
    }

    // Check terrain only on the selected path. Keep rejected tiles closed
    // for the next search and reuse positive probes across alternatives.
    template<class Occupied,class Open>
    void plan(Search& s,Point start,Point dest,Occupied occupied,Open open) {
        left=start.col()-width/2;
        top=start.row()-width/2;
        for (auto& c:s.cell) c=Search::unknown;
        for (;;) {
            const int best=search(s,dest,occupied);
            steps=0;
            for (int i=best;i!=origin;i=s.parent[i]) path[steps++]=uint8_t(i);
            bool clear=true;
            for (int k=steps-1;k>=0;--k) {
                const int i=path[k];
                if (s.cell[i]==Search::walkable) continue;
                Point q=at(i);
                if (!open(q.col(),q.row())) {
                    s.cell[i]=Search::rejected;
                    clear=false;
                    break;
                }
                s.cell[i]=Search::walkable;
            }
            if (clear) break;
        }
        // Collinear runs need only one target. Avoid slowing the walk at
        // every tile boundary, but always steer through the corner centres.
        int kept=0;
        for (int i=0;i<steps;++i) {
            int prev=i+1<steps?path[i+1]:origin;
            if (!i || path[i-1]-path[i]!=path[i]-prev) path[kept++]=path[i];
        }
        steps=uint8_t(kept);
        if (start.distance2(at(origin))>4) path[steps++]=origin;
        stop=!steps;
    }

    template<class Blocked,class Occupied,class Open>
    bool steer(Search& s,uint32_t id,uint32_t rev,Point start,Point dest,
               Blocked blocked,Occupied occupied,Open open,Point& next) {
        if (!start.valid() || !dest.valid()) return false;
        if (owner!=id || revision!=rev || goal.distance2(dest)>0.01f ||
            last.distance2(start)>64) {
            owner=id; revision=rev; goal=dest; last=start;
            steps=idle=0; stop=false;
        }
        // Restart from the edge for a long crossing. Only extend a path
        // that reached the search boundary, never a sealed local dead end.
        while (steps && start.distance2(at(path[steps-1]))<=4) {
            const int i=path[--steps];
            if (!steps) stop=i/width!=0 && i/width!=width-1 && i%width!=0 && i%width!=width-1;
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
