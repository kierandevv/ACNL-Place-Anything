#include "pocket.hpp"
#include <cassert>
#include <initializer_list>

int main() {
    using namespace outdoor;
    for (unsigned kind=0;kind<=85;++kind) {
        for (unsigned flags=0;flags<256;++flags) {
            assert(!ignoresFloorPress(kind,true,flags));
            assert(ignoresFloorPress(kind,false,flags)==(kind==1 && (flags&4)!=0));
        }
        const bool active=kind==3 || kind==4 || kind==7 || kind==10 ||
                          kind==41 || kind==61 || kind==63;
        assert(wallSwitch(kind,0)==active);
        for (auto flag : {16u,32u,48u})
            assert(wallSwitch(kind,flag)==(active || kind==1));
    }
    for (unsigned id=0x29df;id<=0x30cb;++id) {
        const auto item=0x12340000u|id;
        assert(panelModel(item,0x2fe3)==item+(id==0x3057 || id==0x305a || id==0x3067));
        assert(panelModel(item,0x2f3c)==item+(id==0x3064));
        assert(panelModel(item,0)==item);
        assert(panelModel(item,0x29f0)==item);
        assert(dualPanel(id)==(id==0x3064 ? 0x2f3c :
            id==0x3057 || id==0x305a || id==0x3067 ? 0x2fe3 : 0));
    }
    for (unsigned kind=0;kind<16;++kind) for (unsigned shape=0;shape<16;++shape) {
        const auto mount=wallMount(kind,shape);
        const bool allowed=(kind==4 || kind==5) && shape<2;
        assert(bool(mount.panel)==allowed);
        if (!allowed) continue;
        assert(mount.vertical+(kind==4 ? 80 : 48)==(shape ? 32 : 36));
        assert(mount.forward+16==(shape ? 6 : 3));
        for (unsigned r=0;r<4;++r) {
            assert(mount.fits(shape ? 0x2f3c : 0x2fe3,r,r));
            assert(!mount.fits(shape ? 0x2fe3 : 0x2f3c,r,r));
            assert(!mount.fits(mount.panel,r,(r+2)%4));
        }
    }
    for (unsigned i=0;i<65536;++i)
        assert(heavyTool(i)==((i>=0x334c && i<=0x334f) || (i>=0x3358 && i<=0x335b)));
    for (unsigned kind : {23u,24u,39u}) {
        assert(surfaceUse(kind,true,45,true)==SurfaceUse::quiet);
        assert(surfaceUse(kind,true,2,true)==SurfaceUse::lower);
        assert(surfaceUse(kind,false,2,true)==SurfaceUse::upper);
        assert(surfaceUse(kind,false,38,false)==SurfaceUse::quiet);
    }
    for (unsigned kind : {2u,7u}) {
        assert(surfaceUse(kind,true,53,true)==SurfaceUse::lower);
        assert(surfaceUse(kind,false,53,true)==SurfaceUse::quiet);
        assert(surfaceUse(kind,true,45,false)==SurfaceUse::strikeLower);
        assert(surfaceUse(kind,true,45,true)==SurfaceUse::upper);
        assert(surfaceUse(kind,true,79,false)==SurfaceUse::lower);
        assert(surfaceUse(kind,true,79,true)==SurfaceUse::upper);
    }
    for (unsigned kind=0;kind<256;++kind) {
        assert(supportMenu(kind)==(chest(kind) || (kind>=38 && kind<=40)));
        assert(chest(kind)==(kind==23 || kind==24 || kind==25 || kind==26));
        for (unsigned shape=0;shape<16;++shape) {
            assert(frontChair(kind,shape)==((shape<=1 && (kind==16 || kind==19 || kind==20)) ||
                                           (!shape && (kind==15 || kind==17 || kind==18))));
        }
    }
    for (unsigned state=0;state<256;++state) {
        assert(drawerTarget(state,true)==(state==1 ? 2 : -1));
        assert(drawerTarget(state,false)==(state==2 || state==3 ? 0 : -1));
    }
    // The room table encodes default seats as zero or 16. Only single
    // floor seats and stools in this catalog have a smaller height.
    for (int height=-1;height<=17;++height) {
        const bool valid=height>=0 && height<=16;
        const bool regular=height==0 || height==16;
        assert(seatHeightAllowed(19,0,height)==valid);
        assert(seatHeightAllowed(20,0,height)==valid);
        assert(seatHeightAllowed(19,1,height)==regular);
        assert(seatHeightAllowed(20,1,height)==regular);
        assert(seatHeightAllowed(18,0,height)==regular);
        assert(!seatHeightAllowed(20,2,height));
        assert(!seatHeightAllowed(1,0,height));
    }
    assert(!specialExit(true,true,0x2E51));
    assert(specialExit(true,false,0x2E51));
    assert(specialExit(true,true,0x2E50));
    assert(!specialExit(false,true,0x2E50));
    const Target stool{40,40,2};
    assert(seatFacing(20,stool,40,41)==0);
    assert(seatFacing(20,stool,41,40)==1);
    assert(seatFacing(20,stool,40,39)==2);
    assert(seatFacing(20,stool,39,40)==3);
    assert(seatFacing(20,stool,39,39)>3);
    assert(seatFacing(16,stool,41,40)==2);
    for (int i=0;i<4;++i) {
        auto chair=front(40,40,i<<14);
        for (unsigned r=0;r<4;++r) {
            assert(drawerApproach(r,i<<14)==(r==chair.rotation));
            assert(interactionSide(0,r,i<<14) && interactionSide(4,r,i<<14));
            assert(interactionSide(8,r,i<<14)==(r==chair.rotation));
            assert(interactionSide(12,r,i<<14)==(r==chair.rotation));
        }
        Retreat step{};
        assert(!step.start(40,40,41,41) && !step.start(40,40,40,40));
        assert(step.start(chair.x,chair.z,40,40));
        assert(step.x==40 && step.z==40 && chair.x+step.dx==40 && chair.z+step.dz==40);
        assert(approach(chair.rotation)==i<<14);
        SeatEntry entry;
        for (unsigned r=0;r<4;++r) {
            chair.rotation=r;
            const bool corner=entry.resolve(15,0,chair,40,40);
            assert(corner==(r==unsigned((i+2)&3) || r==unsigned((i+1)&3)));
            if (corner) {
                assert(entry.angle==i<<14 && entry.side==0);
            }
            assert(!entry.resolve(15,0,chair,chair.x+1,chair.z+1));
            assert(!entry.resolve(15,0,chair,chair.x,chair.z));
            assert(entry.resolve(19,0,chair,40,40)==(r!=unsigned(i)));
            if (r==unsigned(i)) continue;
            assert(entry.angle==i<<14);
            const unsigned turn=entry.side==0 ? 2 : entry.side==1 ? 1 : 3;
            assert(((i+turn)&3)==r);
            assert(entry.resolve(17,0,chair,40,40)==(turn==2));
            assert(!entry.resolve(18,0,chair,40,40));
            assert(entry.resolve(19,1,chair,40,40)==(turn==2));
        }
    }
    assert(seatContact(0,31,0,31,0x8000));
    assert(seatContact(-31,0,-31,0,0x4000));
    assert(seatContact(31,0,31,0,0xC000));
    assert(seatContact(0,-31,0,-31,0));
    assert(!seatContact(0,31,0,32,0x8000));
    assert(!seatContact(0,38,0,38,0x8000));
    assert(!seatContact(0,31,0,31,0));
    assert(seatContact(10,31,10,31,0x8000));
    assert(!seatContact(14,31,14,31,0x8000));
    SeatContact contact;
    for (int n=0;n<10;++n) assert(!contact.update(7,2,0));
    assert(!contact.update(8,2,0) && !contact.update(8,3,0));
    for (int n=0;n<20;++n) assert(!contact.update(7,2,(n&1)*0x4000));
    for (int n=0;n<10;++n) assert(!contact.update(7,2,0));
    assert(contact.update(7,2,0) && !contact.update(7,2,0));
    assert(!sittingAction(120) && sittingAction(123) && sittingAction(126) && !sittingAction(128));
    for (unsigned action : {121u,123u,124u,174u,124u,127u,124u,174u,124u,125u,126u})
        assert(sittingAction(action));
    assert(!sittingAction(6) && !sittingAction(173) && !sittingAction(175));
    for (unsigned dir=1;dir<=4;++dir) {
        Hold blocked{};
        for (unsigned n=0;n<grabFrames;++n) blocked.update(true,dir);
        const auto attempt=blocked.update(true,dir);
        blocked.reject(dir);
        for (unsigned n=0;n<50;++n) assert(blocked.update(true,dir)==Gesture::wait);
        assert(blocked.update(true,0)==Gesture::wait);
        assert(blocked.update(true,dir)==attempt);
        blocked.reject(dir);
        assert(blocked.update(false,dir)==Gesture::cancel);
    }
    GripWait startup{};
    assert(startup.poll(true,false)==GripGate::wait);
    assert(startup.poll(true,true)==GripGate::ready);
    assert(startup.poll(false,true)==GripGate::cancel);
    startup={};
    for (int n=0;n<90;++n) assert(startup.poll(true,false)==GripGate::wait);
    assert(startup.poll(true,false)==GripGate::cancel);
    Hold tap{};
    assert(tap.update(true,2)==Gesture::wait && tap.update(false,0)==Gesture::tap);
    assert(tap.update(false,0)==Gesture::wait);
    for(unsigned duration=1;duration<18;++duration) {
        Hold release{};
        for (unsigned i=0;i<duration;++i) assert(release.update(true,1)==Gesture::wait);
        assert(release.update(false,1)==(duration<8 ? Gesture::tap : Gesture::cancel));
    }
    assert(reachTail(1,false)==1 && reachTail(1,true)==0);
    assert(reachTail(16,false)==2 && reachTail(16,true)==0);
    assert(reachTail(18,false)==0);
    for (unsigned duration=2;duration<=24;++duration) {
        Hold reached{};
        for (unsigned tick=1;tick<duration;++tick) reached.update(true,0,true);
        assert(reached.update(false,0,true)==(duration<18 ? Gesture::tap : Gesture::cancel));
        assert(reached.update(false,0,true)==Gesture::wait);
    }
    for(unsigned dir=0;dir<=4;++dir) {
        Hold hold{};
        for(int n=0;n<17;++n) assert(hold.update(true,dir)==Gesture::wait);
        assert(hold.update(true,0)==Gesture::grab);
        const Gesture expected[]={Gesture::cancel,Gesture::push,Gesture::turnLeft,Gesture::pull,Gesture::turnRight};
        assert(hold.update(dir!=0,dir)==expected[dir]);
        assert(hold.update(true,dir)==Gesture::wait);
        assert(hold.update(false,dir)==Gesture::wait);
    }
    Choice display{1,0,1,22,0,0,0,2};
    Choice wall{1,0,1,49,0,0,42,2};
    Choice quit{1,0,1,11,0,0,41,1};
    Choice other{0,0,1,22,0,0,0,2};
    remap(display); remap(wall); remap(quit); remap(other);
    assert(display.label==22 && display.action==42);
    assert(wall.label==15 && wall.action==0);
    assert(quit.label==11 && quit.action==41 && other.action==0);
    // First near-cell search in BsFtrMgr::FindPlace, indexed by yaw.
    const int expected[][2]={{0,1},{1,1},{1,1},{1,0},{1,0},{1,-1},{1,-1},{0,-1},
        {0,-1},{-1,-1},{-1,-1},{-1,0},{-1,0},{-1,1},{-1,1},{0,1}};
    for (unsigned n=0;n<16;++n) {
        unsigned probes=0;
        const auto search=pickupNear(40,40,1296.f,1296.f,n<<12,
            [&](int x,int z,unsigned step,float distance) {
                const auto direction=(n+(step==2 ? 2 : step==3 ? 14 : 0))%16;
                const int dx=step==1 ? 0 : expected[direction][0];
                const int dz=step==1 ? 0 : expected[direction][1];
                assert(step==probes++ && x==40+dx && z==40+dz);
                assert(distance==float(1024*(dx*dx+dz*dz)));
                return -1;
            });
        assert(probes==4 && search==-1);
        auto t=front(40,40,n<<12);
        auto end=front(40,40,(n<<12)|0xFFF);
        assert(t.x==40+expected[n][0] && t.z==40+expected[n][1]);
        assert(t.x==end.x && t.z==end.z && t.rotation==end.rotation);
        assert(t.x>=39 && t.x<=41 && t.z>=39 && t.z<=41);
        assert((t.x!=40 || t.z!=40) && t.rotation<4);
        auto opposite=front(40,40,((n+8)%16)<<12);
        assert(t.x+opposite.x==80 && t.z+opposite.z==80);
        assert((t.rotation+2)%4==opposite.rotation);
    }
    int tx,tz;
    assert(pickupAcross(40,40,front(40,40,0x8000),1296,1296,tx,tz));
    assert(tx==40 && tz==38);
    assert(pickupAcross(40,40,front(40,40,0x4000),1281,1280,tx,tz));
    assert(tx==42 && tz==40);
    assert(pickupAcross(40,40,front(40,40,0x4000),1280,1280,tx,tz));
    assert(!pickupAcross(40,40,front(40,40,0x6000),1296,1296,tx,tz));
    assert(pickupRange(48*48,false) && !pickupRange(48*48+1,false));
    assert(pickupRange(49*49,true) && !pickupRange(50*50,true));
    assert(pickupRange(36*36+31*31,false) && !pickupRange(37*37+31*31,false));
    // One tile left and right, with or without something directly ahead.
    for (int direct=-2;direct<=0;++direct) {
        auto result=pickupNear(40,40,1296,1295,0x8000,[&](int x,int z,unsigned,float) {
            if (z!=39) return -1;
            return x==40 ? direct : x==39 ? 1 : 2;
        });
        assert(result==(direct==-1 ? 1 : direct));
    }
    assert(front(40,40,0).z==41 && front(40,40,0x4000).x==41);
    assert(front(40,40,0x8000).z==39 && front(40,40,0xC000).x==39);
}
