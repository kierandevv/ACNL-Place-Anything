#include "placement.hpp"
#include <assert.h>

using namespace acnl_outdoor;

static bool clearCell(void* context, uint16_t x, uint16_t y) {
    ++*static_cast<int*>(context);
    return x != 3 || y != 2;
}

int main() {
    static_assert(sizeof(Registry<128>) <= 1536, "Placement storage grew");
    Registry<2> r;
    int calls = 0;
    Map map{5, 4, clearCell, &calls};
    size_t a = 42, b = 42;
    Placement bench{0x12345678u, 2, 1, 2, 1, 0};
    assert(!r.get(0) && !r.get(2));
    assert(r.place({1,0,0,0,1,0}, map, a) == Result::invalid);
    assert(r.place({1,0,0,1,0,0}, map, a) == Result::invalid);
    assert(r.place({1,0,0,1,1,4}, map, a) == Result::invalid);
    assert(r.place(bench, Map{}, a) == Result::invalid);
    assert(r.place({1,65535,0,1,1,0}, map, a) == Result::outside);
    assert(a == 42 && calls == 0);
    assert(r.place(bench, map, a) == Result::ok && calls == 2);
    assert(r.slotAt(2,1)==0 && r.slotAt(3,1)==0);
    assert(r.slotAt(1,1)==-1 && r.slotAt(4,1)==-1 && r.slotAt(-1,1)==-1);
    assert(r.place({2,3,1,1,1,0}, map, b) == Result::occupied);
    assert(b == 42 && calls == 2);
    assert(r.move(a, 2, 1, 1, map) == Result::ok);
    assert(r.slotAt(3,1)==-1 && r.slotAt(2,2)==0);
    assert(r.move(a, 3, 1, 3, map) == Result::blocked && calls == 6);
    assert(r.get(a)->x == 2 && r.get(a)->quarterTurns == 1);
    assert(r.place({2,3,1,2,1,2}, map, b) == Result::ok);
    assert(r.slotAt(3,1)==1 && r.slotAt(2,1)==0);
    assert(r.move(a, 2, 1, 0, map) == Result::occupied);
    assert(r.move(a, 4, 3, 1, map) == Result::outside);
    assert(r.move(a, 4, 2, 3, map) == Result::ok);
    assert(r.get(a)->item == bench.item);
    size_t c = 42;
    assert(r.place(bench, map, c) == Result::full && c == 42);
    assert(r.remove(a) == Result::ok && !r.get(a) && r.get(b)->item == 2);
    assert(r.slotAt(4,2)==-1 && r.slotAt(3,1)==1);
    assert(r.remove(a) == Result::missing && r.remove(2) == Result::missing);
    assert(r.move(a, 0, 0, 0, map) == Result::missing);
    assert(r.place({3,0,0,1,1,0}, map, c) == Result::ok && c == a);
}
