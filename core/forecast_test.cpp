#include "forecast.hpp"
#include <cassert>
using namespace outdoor::forecast;

struct Lock {
    bool busy=false, held=false;
    unsigned releases=0;
    bool acquire() { return !busy && (held=true); }
    void release() { assert(held); held=false; ++releases; }
};

int main() {
    Lock lock;
    lock.busy=true;
    assert(!observe(lock, []{assert(false); return true;}));
    assert(!lock.releases);
    lock.busy=false;
    assert(!observe(lock, [&]{assert(lock.held); return false;}));
    assert(!lock.held && lock.releases==1);

    constexpr uint32_t h=4096, size=128*1024;
    static uint32_t words[size/4];
    auto read=[&](uint32_t address) {
        assert(lock.held && address>=h && address<h+size && !(address&3));
        return words[(address-h)/4];
    };
    Heap<decltype(read)> heap{h,size,read};
    words[28/4]=h;
    words[32/4]=size;
    auto list=[](unsigned anchor,unsigned a,unsigned b) {
        words[anchor/4]=h+b;
        words[anchor/4+1]=h+a;
        words[anchor/4+2]=2;
        words[a/4]=h+anchor;
        words[a/4+1]=h+b;
        words[b/4]=h+a;
        words[b/4+1]=h+anchor;
    };
    list(0x78,152,70000);
    words[152/4+3]=59832;
    words[70000/4+3]=40000;
    Snapshot holes;
    auto take=[&]{return observe(lock,[&]{return heap.snapshot(holes);});};
    assert(take() && holes.count==2);
    // Left and right coalescing, then 16-byte header and 4 KiB alignment.
    assert(holes.capacity({h+60000,h+70000})==110016-4096);
    assert(holes.capacity({h+60000,h+69996})==69996-4096);
    assert(holes.capacity({h+60004,h+70000})==110016-61440);
    assert(!holes.capacity({h+59996,h+70000}));
    assert(!holes.capacity({h+60000,h+70004}));
    assert(!holes.capacity({h+60000,h+60000}));
    assert(!holes.capacity({h+60004,h+61440}));
    assert(!holes.fits({0,0},0));
    assert(holes.fits({h+60000,h+70000},96000));
    assert(!holes.fits({h+60000,h+69996},96000));
    assert(!holes.fits({h+59996,h+70000},96000));
    words[70000/4+3]=UINT32_MAX;
    assert(!take() && !holes.count);
    words[70000/4+3]=40000;
    words[0x80/4]=33;
    assert(!take());
    words[0x80/4]=2;
    words[152/4+1]=0xfffffffc;
    assert(!take());
    list(0x88,60000,64000);
    words[60000/4+3]=3984;
    words[64000/4+3]=5984;
    Span used{h+60000,h+64000};
    assert(observe(lock,[&]{return heap.extend(used);}));
    assert(used.end==h+70000);
    used.end=h+64000;
    words[64000/4+1]=h+60000;
    assert(!observe(lock,[&]{return heap.extend(used);}));
    assert(!lock.held && used.end==h+64000);
}
