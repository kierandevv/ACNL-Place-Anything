#pragma once
#include "placement.hpp"
#include "stage.hpp"

namespace outdoor {
// A preview borrows the item in a pocket until the village unloads.
struct Previews {
    acnl_outdoor::Registry<previewSlots> cells;
    uint8_t pockets[previewSlots]{};

    bool borrowed(unsigned slot,uint32_t item) const {
        for(unsigned i=0;i<previewSlots;++i) {
            const auto* piece=cells.get(i);
            if(piece && pockets[i]==slot && piece->item==item) return true;
        }
        return false;
    }
    bool reserve(unsigned slot,acnl_outdoor::Placement piece,const acnl_outdoor::Map& map,size_t& index) {
        if(slot>=16 || borrowed(slot,piece.item) ||
           cells.place(piece,map,index)!=acnl_outdoor::Result::ok) return false;
        pockets[index]=slot;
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
