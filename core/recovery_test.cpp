#include "layout.hpp"
#include <cassert>

using namespace outdoor;

static bool load(Layout& current,unsigned slot,const LayoutFile& data,unsigned length) {
    Layout candidate{};
    return data.decode(current.key,candidate,length) && considerLayout(current,slot,candidate);
}

int main() {
    Layout older{17,7,{}};
    older.pieces[0]={0x12342F28,65,68,0,13,179,112,2,0,0};
    Layout newer=older;
    newer.generation++;
    newer.pieces[0].x++;
    newer.pieces[23]={0x2A5E,32,31,3,15,162,112,0,91,0};
    // A native save can change the pocket checksum without changing
    // the layout. Refresh the stamp only for the same committed data.
    {
        PendingLayout pending{};
        const SaveStamp first{12,34}, second{12,56};
        Layout scratch{};
        auto source=older;
        --source.generation;
        pending.encode(source,first);
        const auto prior=pending;
        assert(!pending.refresh(older,{},scratch));
        assert(!pending.refresh(older,first,scratch));
        assert(!pending.refresh(newer,second,scratch));
        auto changed=older;
        changed.pieces[0].power=1;
        assert(!pending.refresh(changed,second,scratch));
        changed=older;
        ++changed.key;
        assert(!pending.refresh(changed,second,scratch));
        assert(pending.checksum==prior.checksum && pending.stamp==first);
        pending.checksum^=1;
        assert(!pending.refresh(older,second,scratch));
        pending=prior;
        assert(pending.refresh(older,second,scratch));
        assert(!pending.decode(older.key,first,scratch));
        assert(pending.decode(older.key,second,scratch) && sameLayout(older,scratch));
        for (unsigned i=0;i<sizeof(pending.data);++i)
            assert(pending.data.bytes[i]==prior.data.bytes[i]);
        // A torn trailer never becomes an accepted hybrid stamp.
        for (unsigned n=0;n<=12;++n) {
            auto interrupted=prior;
            const auto bytes=reinterpret_cast<const uint8_t*>(&pending);
            for (unsigned i=sizeof(pending.data);i<sizeof(pending.data)+n;++i)
                reinterpret_cast<uint8_t*>(&interrupted)[i]=bytes[i];
            assert(interrupted.decode(older.key,second,scratch)==(n==12));
        }
    }
    // The older floor-only file must survive a torn first tabletop save.
    newer.pieces[2]={0x29E4,66,68,2,14,163,112,0,0,0};
    newer.pieces[0].support=3;
    LayoutFile a{},b{};
    a.encode(older);
    b.encode(newer);
    for (int order=0;order<2;++order) {
        for (unsigned n=0;n<=sizeof(b);++n) {
            Layout picked{17,0,{}};
            if (!order) assert(load(picked,1,a,sizeof(a)));
            const bool complete=n==sizeof(b);
            assert(load(picked,0,b,n)==complete);
            if (order) assert(load(picked,1,a,sizeof(a)));
            assert(sameLayout(picked,complete ? newer : older));
        }
    }
    Layout picked=older;
    assert(!load(picked,1,b,sizeof(b)));
    for (auto& byte:b.bytes) {
        byte^=128;
        assert(!load(picked,0,b,sizeof(b)));
        byte^=128;
        assert(sameLayout(picked,older));
    }
    auto wrong=newer;
    wrong.key++;
    assert(!considerLayout(picked,0,wrong));
    wrong=newer;
    wrong.pieces[23].shelf=179;
    assert(!considerLayout(picked,0,wrong));
    assert(sameLayout(picked,older));
    assert(load(picked,0,b,sizeof(b)));
    assert(sameLayout(picked,newer));
}
