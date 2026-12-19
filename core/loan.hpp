#pragma once
#include <stdint.h>
#include <stddef.h>

namespace outdoor {
// A piece stays in exactly one inventory location. While on display the
// dresser copy is authoritative, even if the plugin is later disabled.
constexpr uint32_t emptyItem=0x7FFE;
struct Inventory {
    uint32_t items[16];
    uint8_t appearance[16];

    unsigned freePocket() const {
        for (unsigned i=0;i<16;++i)
            if (items[i]==emptyItem && !appearance[i]) return i;
        return 16;
    }
};
static_assert(sizeof(Inventory)==0x50,"EUR player pocket layout");
// The picker returns a slot mask. Refuse it if a selected pocket changed
// while the menu was open. Only the game's own disposal routine removes items.
struct Disposal {
    Inventory before{};
    bool observed=false;

    bool confirmed(const Inventory& now,unsigned result,uint16_t mask) const {
        if (!observed || result!=1 || !mask) return false;
        for (unsigned i=0;i<16;++i) {
            if (!(mask & (1u<<i))) continue;
            if (before.items[i]==emptyItem || before.items[i]!=now.items[i] ||
                before.appearance[i]!=now.appearance[i]) return false;
        }
        return true;
    }
};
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
    bool originalFree() const {
        return owner && pocket<16 && owner->items[pocket]==emptyItem &&
               !owner->appearance[pocket];
    }
    Return checkReturn(Storage s) const {
        if (!intact(s)) return Return::changed;
        return owner->freePocket()==16 ? Return::full : Return::ok;
    }
    Return restore(Storage s,bool originalFirst=false) {
        if (!intact(s)) return Return::changed;
        // Y follows the indoor scan at transfer time. Only a batch
        // return reserves the original slots before filling gaps.
        const unsigned i=originalFirst && originalFree() ? pocket : owner->freePocket();
        if (i==16) return Return::full;
        owner->items[i]=item;
        s.dresser[shelf]=emptyItem;
        owner=nullptr;
        return Return::ok;
    }
};

// Restore original pockets before assigning fallback slots. A player may
// have filled an earlier piece's pocket while several pieces were outside.
template<size_t N>
bool returnAll(Storage s,Loan (&loans)[N]) {
    for (auto& loan:loans)
        if (loan.intact(s) && loan.originalFree()) loan.restore(s,true);
    bool complete=true;
    for (auto& loan:loans)
        if (loan.owner && loan.restore(s)!=Return::ok) complete=false;
    return complete;
}
}
