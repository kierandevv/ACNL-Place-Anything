#pragma once
#include <stdint.h>
#include <stddef.h>

namespace acnl_outdoor {

// Dimensions before rotation. The minimum corner stays fixed after rotation.
struct Placement {
    uint32_t item;
    uint16_t x, y;
    uint8_t width, height, quarterTurns;

    uint32_t endX() const { return uint32_t(x) + (quarterTurns & 1 ? height : width); }
    uint32_t endY() const { return uint32_t(y) + (quarterTurns & 1 ? width : height); }
    bool covers(int tx,int ty) const {
        return tx>=x && ty>=y && uint32_t(tx)<endX() && uint32_t(ty)<endY();
    }
    int centerX() const { return int(x+endX())*16; }
    int centerZ() const { return int(y+endY())*16; }
};

struct Map {
    uint16_t width, height;
    // Query external obstacles only. Ignore the actor being moved.
    bool (*clear)(void* context, uint16_t x, uint16_t y);
    void* context;
};

enum class Result { ok, invalid, outside, occupied, blocked, full, missing };

template<size_t Capacity>
class Registry {
    static_assert(Capacity > 0, "At least one slot required");
    Placement slots_[Capacity] = {}; // width zero marks a free slot

    Result commit(size_t index, Placement p, const Map& map) {
        if (!map.clear || !p.width || !p.height || p.quarterTurns > 3)
            return Result::invalid;
        if (p.endX() > map.width || p.endY() > map.height)
            return Result::outside;
        for (size_t i = 0; i < Capacity; ++i) {
            const Placement& q = slots_[i];
            if (i != index && q.width && p.x < q.endX() && q.x < p.endX()
                && p.y < q.endY() && q.y < p.endY())
                return Result::occupied;
        }
        for (uint16_t y = p.y; y < p.endY(); ++y)
            for (uint16_t x = p.x; x < p.endX(); ++x)
                if (!map.clear(map.context, x, y))
                    return Result::blocked;
        slots_[index] = p;
        return Result::ok;
    }

public:
    const Placement* get(size_t index) const {
        return index < Capacity && slots_[index].width ? &slots_[index] : nullptr;
    }

    int slotAt(int x,int z) const {
        for (size_t i=0;i<Capacity;++i)
            if (slots_[i].width && slots_[i].covers(x,z)) return int(i);
        return -1;
    }

    Result place(Placement p, const Map& map, size_t& index, uint32_t reserved=0) {
        for (size_t i = 0; i < Capacity; ++i) {
            if (slots_[i].width || (i<32 && (reserved&(1u<<i)))) continue;
            Result result = commit(i, p, map);
            if (result == Result::ok) index = i;
            return result;
        }
        return Result::full;
    }

    Result move(size_t index, uint16_t x, uint16_t y, uint8_t turns, const Map& map) {
        if (!get(index)) return Result::missing;
        Placement p = slots_[index];
        p.x = x;
        p.y = y;
        p.quarterTurns = turns;
        return commit(index, p, map);
    }

    Result remove(size_t index) {
        if (!get(index)) return Result::missing;
        slots_[index] = Placement{};
        return Result::ok;
    }
};

} // namespace acnl_outdoor
