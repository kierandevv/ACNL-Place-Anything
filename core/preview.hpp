#pragma once
#include "placement.hpp"
#include "stage.hpp"

namespace outdoor {
// FtrUnits::GetNum uses the footprint table, not the number of
// candidate anchors inspected by FindPlace. Shape 1 spans two cells.
inline unsigned footprintCells(uint8_t shapeByte) {
    constexpr uint8_t cells[]={1,2,4,6,9};
    const unsigned shape=shapeByte&15;
    return shape<5 ? cells[shape] : 0;
}

// Convert the game's anchor to the registry's minimum corner. Do this
// again after every turn. Even square items can have off-center anchors.
inline bool footprint(uint32_t item,uint8_t shapeByte,int ax,int az,uint8_t turn,
                      int playerX,int playerZ,acnl_outdoor::Placement& out) {
    if (turn>3 || ax<0 || az<0 || ax>65535 || az>65535) return false;
    const unsigned shape=shapeByte&15;
    if (!footprintCells(shapeByte)) return false;
    constexpr uint8_t widths[]={1,2,2,3,3};
    constexpr uint8_t heights[]={1,1,2,2,3};
    if (shape==1) {
        if (turn==2) --ax;
        if (turn==1) --az;
    } else if (shape==3) {
        if (turn!=1) --ax;
        if (turn!=0) --az;
    } else if (shape==4) {
        --ax;
        --az;
    }
    if (ax<0 || az<0) return false;
    acnl_outdoor::Placement p{item,uint16_t(ax),uint16_t(az),widths[shape],heights[shape],turn};
    if (p.endX()>65535 || p.endY()>65535 || p.covers(playerX,playerZ)) return false;
    out=p;
    return true;
}

// Active cells have the same indices as the native request records.
struct Previews {
    acnl_outdoor::Registry<previewSlots> cells;
    bool reserve(unsigned slot,acnl_outdoor::Placement piece,const acnl_outdoor::Map& map,size_t& index) {
        if(slot>=16 ||
           cells.place(piece,map,index)!=acnl_outdoor::Result::ok) return false;
        return true;
    }
};

// A native throw starts at Y=16 indoors. Lift the origin and cancel
// that displacement over the flight so the target and gravity stay intact.
inline bool liftFlight(float ground,unsigned frames,float& y,float& vy) {
    if(!(ground>=0 && ground<=248) || frames!=20 || y!=16.0f) return false;
    y+=ground;
    vy-=ground/frames;
    return true;
}
}
