#include "loan.hpp"
#include <cassert>
using namespace outdoor;
// A mount and its support can each encounter full pockets. An empty
// word with a nonzero appearance is still unavailable for a return.
static void mountFallback() {
    constexpr uint32_t tv=0x12343064, panel=0x2f3c;
    for (unsigned slot=0;slot<16;++slot) {
        if (slot==12 || slot==13) continue;
        Inventory inv{};
        for (unsigned i=0;i<16;++i) inv.items[i]=100+i;
        uint32_t shelves[180]{};
        shelves[158]=shelves[159]=emptyItem;
        Storage s{&inv,shelves};
        Loan upper,base;
        inv.items[12]=panel;
        inv.items[13]=tv;
        assert(base.store(s,12,159,panel) && upper.store(s,13,158,tv));
        inv.items[12]=112;
        inv.items[13]=113;
        assert(upper.restore(s)==Return::full);
        inv.items[slot]=emptyItem;
        inv.appearance[slot]=1;
        assert(upper.restore(s)==Return::full && upper.intact(s) && base.intact(s));
        inv.appearance[slot]=0;
        assert(upper.restore(s)==Return::ok && inv.items[slot]==tv);
        assert(base.restore(s)==Return::full && base.intact(s));
        inv.items[12]=emptyItem;
        assert(base.restore(s)==Return::ok && inv.items[12]==panel);
        assert(inv.items[13]==113 && inv.items[slot]==tv);
        assert(shelves[158]==emptyItem && shelves[159]==emptyItem);
    }
}

static void indoorPickupOrder() {
    constexpr uint32_t item=0x12342d31;
    for (unsigned mask=0;mask<65536;++mask) {
        Inventory bag{};
        uint32_t shelves[180]{};
        Storage s{&bag,shelves};
        Loan loan;
        bag.items[12]=item;
        shelves[179]=emptyItem;
        assert(loan.store(s,12,179,item));
        assert(loan.checkReturn(s)==Return::ok);
        unsigned first=16;
        // Pockets may change during the animation.
        for (unsigned i=0;i<16;++i) {
            bag.items[i]=(mask&(1u<<i)) ? emptyItem : 100+i;
            if (first==16 && bag.items[i]==emptyItem) first=i;
        }
        assert(loan.restore(s)==(mask ? Return::ok : Return::full));
        assert(shelves[179]==(mask ? emptyItem : item));
        for (unsigned i=0;i<16;++i) {
            const auto prior=(mask&(1u<<i)) ? emptyItem : 100+i;
            assert(bag.items[i]==(i==first ? item : prior));
        }
    }
}

int main() {
    indoorPickupOrder();
    mountFallback();
    Inventory bag{};
    bag.items[0]=0x2BC7;
    bag.items[1]=emptyItem;
    bag.items[15]=0x12342D42;
    Disposal picker;
    picker.before=bag;
    assert(!picker.confirmed(bag,1,1));
    picker.observed=true;
    assert(!picker.confirmed(bag,0,1));
    assert(!picker.confirmed(bag,2,1));
    assert(!picker.confirmed(bag,1,0));
    assert(!picker.confirmed(bag,1,3));
    assert(picker.confirmed(bag,1,0x8001));
    bag.items[15]=0x2D42;
    assert(!picker.confirmed(bag,1,0x8001));
    assert(picker.confirmed(bag,1,1));
    bag.appearance[0]=1;
    assert(!picker.confirmed(bag,1,1));

    Inventory inv{},other{};
    uint32_t shelves[180]={};
    Storage s{&inv,shelves};
    Loan a,b;
    constexpr uint32_t item=0x12342F28;
    inv.items[14]=item;
    assert(s.available()==-1 && !a.store(s,14,179,item));
    shelves[179]=shelves[178]=emptyItem;
    assert(s.available()==179);
    inv.appearance[14]=1;
    assert(!a.store(s,14,179,item));
    inv.appearance[14]=0;
    assert(!a.store(s,14,179,item+1) && !a.store(s,16,179,item));
    assert(a.store(s,14,179,item) && inv.items[14]==emptyItem);
    assert(s.available()==178 && shelves[179]==item);
    assert(a.checkReturn(s)==Return::ok);
    assert(inv.items[14]==emptyItem && a.intact(s));
    // A dresser withdrawal during the pickup motion must not grant a copy.
    shelves[179]=emptyItem;
    assert(a.restore(s)==Return::changed && inv.items[14]==emptyItem);
    shelves[179]=item;
    assert(a.restore({&other,shelves})==Return::changed);
    assert(a.restore(s)==Return::ok && inv.items[14]==item);
    assert(shelves[179]==emptyItem && a.restore(s)==Return::changed);
    inv.items[13]=item;
    assert(a.store(s,14,179,item) && b.store(s,13,178,item));
    inv.items[14]=123;
    inv.items[13]=124;
    assert(a.checkReturn(s)==Return::full && a.intact(s));
    assert(a.restore(s)==Return::full && shelves[179]==item);
    inv.items[4]=emptyItem;
    assert(a.restore(s)==Return::ok && inv.items[4]==item && inv.items[14]==123);
    assert(b.intact(s) && !a.intact(s));
    shelves[178]=emptyItem;
    assert(!b.intact(s));
    shelves[178]=125;
    assert(b.restore(s)==Return::changed && shelves[178]==125);
    assert(inv.items[13]==124);

    // Three placements, then the player fills one original pocket.
    // Cover every combination of available pockets on room change.
    for (unsigned mask=0;mask<65536;++mask) {
        Loan group[3]{};
        for (unsigned i=0;i<16;++i) inv.items[i]=100+i;
        for (unsigned i=0;i<3;++i) {
            shelves[i]=emptyItem;
            assert(group[i].store(s,i,i,100+i));
        }
        unsigned space=0;
        for (unsigned i=0;i<16;++i) {
            const bool free=mask&(1u<<i);
            inv.items[i]=free ? emptyItem : 200+i;
            if (free) ++space;
        }
        assert(returnAll(s,group)==(space>=3));
        for (unsigned i=0;i<16;++i)
            if (!(mask&(1u<<i))) assert(inv.items[i]==200+i);
        for (unsigned i=0;i<3;++i) {
            if (mask&(1u<<i)) assert(inv.items[i]==100+i);
            unsigned copies=shelves[i]==100+i;
            for (auto value:inv.items) copies+=value==100+i;
            assert(copies==1);
        }
    }
}
