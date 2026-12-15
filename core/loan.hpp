#pragma once
#include <stdint.h>

namespace outdoor {
// A piece stays in exactly one inventory location. While on display the
// dresser copy is authoritative, even if the plugin is later disabled.
constexpr uint32_t emptyItem=0x7FFE;
struct Inventory {
    uint32_t items[16];
    uint8_t appearance[16];
};
static_assert(sizeof(Inventory)==0x50,"EUR player pocket layout");
struct Storage {
    Inventory* bag;
    uint32_t* dresser;
    int available() const {
        if (bag && dresser)
            for (int n=179;n>=0;--n) if (dresser[n]==emptyItem) return n;
        return -1;
    }
};
enum class Return { ok, changed, full };
struct Loan {
    Inventory* owner=nullptr;
    uint32_t item=0;
    unsigned pocket=0, shelf=0;

    bool store(Storage s,unsigned slot,unsigned dest,uint32_t expected) {
        if (owner || !s.bag || !s.dresser || slot>=16 || dest>=180 ||
            expected==emptyItem || s.bag->items[slot]!=expected ||
            s.bag->appearance[slot] || s.dresser[dest]!=emptyItem) return false;
        owner=s.bag;
        pocket=slot;
        shelf=dest;
        item=expected;
        s.dresser[dest]=expected;
        s.bag->items[slot]=emptyItem;
        return true;
    }
    bool intact(Storage s) const {
        return owner && s.bag==owner && s.dresser && shelf<180 && pocket<16 &&
               s.dresser[shelf]==item;
    }
    Return restore(Storage s) {
        if (!intact(s))
            return Return::changed;
        unsigned i=pocket;
        if (owner->items[i]!=emptyItem || owner->appearance[i]) {
            for (i=0;i<16;++i)
                if (owner->items[i]==emptyItem && !owner->appearance[i]) break;
            if (i==16) return Return::full;
        }
        owner->items[i]=item;
        s.dresser[shelf]=emptyItem;
        owner=nullptr;
        return Return::ok;
    }
};
}
