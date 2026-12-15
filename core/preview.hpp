#pragma once
#include "placement.hpp"
#include "stage.hpp"

namespace outdoor {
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
