#include "loan.hpp"
#include <cassert>
using namespace outdoor;
int main() {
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
