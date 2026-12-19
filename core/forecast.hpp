#pragma once
#include <stdint.h>

// Experimental EUR WA model-heap observations. The caller owns the heap
// lifetime. Only the free-space estimate leaves the critical section.
namespace outdoor {
namespace forecast {
struct Span {
    uint32_t start, end;
};

template<class Lock, class Observe>
bool observe(Lock& lock, Observe read) {
    if (!lock.acquire()) return false;
    struct Release {
        Lock& lock;
        ~Release() { lock.release(); }
    } release{lock};
    return read();
}

// Fixed-size copy so scoring never holds up a native allocator.
struct Snapshot {
    Span holes[32];
    unsigned count=0;

    uint32_t capacity(Span block) const {
        if (!block.start || block.start>=block.end) return 0;
        for (unsigned i=0; i<count; ++i) {
            const Span hole=holes[i];
            if (hole.start>block.end) break;
            if (hole.end==block.start) block.start=hole.start;
            else if (hole.start==block.end) block.end=hole.end;
            else if (hole.end>block.start) return 0;
        }
        const uint32_t pad=(-(block.start+16u))&4095u;
        const auto size=block.end-block.start;
        return size>16u+pad ? size-16u-pad : 0u;
    }

    bool fits(Span block, uint32_t bytes) const {
        return bytes && capacity(block)>=bytes;
    }
};

// Pass a locked reader of aligned 32-bit words. Addresses remain in
// the emulated address space even in host tests.
template<class Read>
struct Heap {
    uint32_t base, bytes;
    Read word;

    bool valid() const {
        return base && !(base&3) && bytes>=96000 && bytes<=1024*1024 &&
               base<=UINT32_MAX-bytes && word(base+28)==base &&
               word(base+32)==bytes && !word(base+0x84) && !word(base+0x94);
    }
    bool node(uint32_t n) const {
        return !(n&3) && n>=base+152 && n<=base+bytes-16;
    }
    bool block(uint32_t n, Span& out, bool used) const {
        if (!node(n)) return false;
        const auto pad=word(n+8)>>16;
        const auto size=word(n+12);
        const auto space=base+bytes-n-16;
        if ((!used && pad) || pad>space || size>space-pad || !size || ((pad+size)&3))
            return false;
        out={n,n+16+pad+size};
        return true;
    }
    bool snapshot(Snapshot& out) const {
        out.count=0;
        if (!valid()) return false;
        const auto head=base+0x78, count=word(head+8);
        if (!count || count>32) return false;
        auto prev=head;
        for (unsigned i=0; i<count; ++i) {
            const auto n=word(prev+4);
            if (!block(n,out.holes[i],false) || word(n)!=prev ||
                (i && out.holes[i-1].end>=n)) return false;
            prev=n;
        }
        if (word(prev+4)!=head || word(head)!=prev) return false;
        out.count=count;
        return true;
    }
    bool extend(Span& span) const {
        Span current;
        if (!valid() || !block(span.start,current,true) || current.end!=span.end)
            return false;
        auto nodeAt=span.start;
        for (unsigned i=0; i<96; ++i) {
            const auto next=word(nodeAt+4);
            if (next==base+0x88) {
                if (word(next)!=nodeAt) return false;
                span=current;
                return true;
            }
            Span part;
            if (!block(next,part,true) || word(next)!=nodeAt) return false;
            if (part.start==current.end) current.end=part.end;
            else if (part.end==current.start) current.start=part.start;
            else if (part.end>current.start && part.start<current.end) return false;
            nodeAt=next;
        }
        return false;
    }
};
}
}
