#include "render.hpp"
#include <cassert>
#include <cmath>
using namespace outdoor;
int main() {
    const Transform flat={{0,0,-1,2480,0,1,0,112,1,0,0,1776}};
    const Transform tilt={{1,0,0,2480,0,0,-1,-469,0,1,0,-213}};
    const Transform expected={{0,0,-1,2480,-1,0,0,-469,0,1,0,-213}};
    const Transform curved=curveModel(flat,tilt);
    const Transform level={{1,0,0,2480,0,1,0,112,0,0,1,1776}};
    const Transform unchanged=curveModel(flat,level);
    for(int i=0;i<12;++i) {
        assert(curved.m[i]==expected.m[i]);
        assert(unchanged.m[i]==flat.m[i]);
    }
    assert(fixed(-469)==-46900 && fixed(NAN)==-2147483647);
}
