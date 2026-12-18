// The game thread owns selection and playback. The renderer reads a copy
// of one page and never calls game functions or reads an actor pointer.
using Button=outdoor::RecordButton;
Hook recordHook;
struct RecordPage {
    std::string header, title[outdoor::rowsPerPage];
    unsigned selected=0,playing=outdoor::noSong;
    bool canRegister=false,active=false,canReplay=false;
};
struct MusicPanel {
    outdoor::Playlist list;
    outdoor::RecordTransition transition;
    u32 player=0,actor=0;
    unsigned slot=0,timeout=0;
    std::atomic<bool> visible{false};
    std::atomic<unsigned> request{0},pressed{0};
    std::atomic_flag drawing=ATOMIC_FLAG_INIT;
    RecordPage page;
    bool refresh=false;
    void reset() {
        visible=false;
        player=actor=timeout=0;
        transition={};
        request=pressed=0;
        refresh=false;
    }
} panel;

bool drawRecords(const Screen& screen) {
    if (screen.IsTop || !panel.visible || panel.drawing.test_and_set()) return false;
    const auto& page=panel.page;
    const auto pressed=Button(panel.pressed.load());
    const Color touch(245,205,92);
    const Color ink(62,64,54), green(30,120,100), cream(255,249,222), mint(210,242,212);
    screen.DrawRect(0,0,320,240,cream);
    screen.DrawRect(0,0,320,35,green);
    screen.DrawSysfont("<",18,8,Color::White);
    screen.DrawSysfont(page.header,57,8,Color::White);
    screen.DrawSysfont(">",291,8,Color::White);
    for (unsigned row=0;row<outdoor::rowsPerPage;++row) {
        const int y=36+30*row;
        if (page.title[row].empty()) continue;
        const bool selected=row==page.selected;
        screen.DrawRect(6,y,308,28,unsigned(pressed)==unsigned(Button::firstRow)+row ? touch : selected ? mint : Color::White);
        screen.DrawRect(8,y,4,28,selected ? green : cream);
        screen.DrawSysfont(page.title[row],21,y+4,ink);
        if (row==page.playing) screen.DrawSysfont("♪",282,y+4,green);
    }
    if (page.title[0].empty()) screen.DrawSysfont("No registered songs",68,99,ink);
    const char* labels[]={"Register","Shuffle",page.active ? "Stop" : "Play","Back"};
    const char* keys[]={"Y","R","X","B"};
    for (unsigned i=0;i<4;++i) {
        const int x=i*80;
        const bool down=(i==2 && (pressed==Button::stop || pressed==Button::play)) ||
                        (i==3 && pressed==Button::back);
        screen.DrawRect(x+2,193,76,46,((i==0 && !page.canRegister) || (i==2 && !page.canReplay)) ? Color(167,166,151) :
                        down ? Color(22,82,70) : green);
        screen.DrawSysfont(keys[i],x+34,195,cream);
        screen.DrawSysfont(labels[i],x+7,215,Color::White);
    }
    panel.drawing.clear();
    return true;
}

bool upperModifier=false;
bool recordInput(u32 reader,u32 status) {
    const bool ok=reinterpret_cast<bool(*)(u32,u32)>(0x35287C)(reader,status);
    if (!status) return ok;
    static bool touching=false,drain=false;
    auto touch=reinterpret_cast<u8*>(status+4);
    auto pad=reinterpret_cast<outdoor::PadSample*>(status-0x14);
    upperModifier=(pad->held&512)!=0;
    const bool down=ok && *touch;
    if (panel.visible) {
        Button key=outdoor::recordKey(pad->pressed);
        if (down && !touching)
            key=outdoor::recordTouch(*reinterpret_cast<u16*>(status),*reinterpret_cast<u16*>(status+2));
        touching=down;
        if (key!=Button::none) panel.request=unsigned(key);
        drain=true;
    } else if (!drain) return ok;
    else if (!down && !pad->held) drain=touching=false;
    // Consume the selection press and release, including touch. A held
    // confirmation must never select something in the underlying map.
    // Four words only. The word at status - 4 is the touch reader pointer.
    pad->consume();
    *touch=0;
    return ok;
}

void publishRecords(outdoor::Storage inv) {
    if (panel.drawing.test_and_set()) return;
    auto& page=panel.page;
    const auto& list=panel.list;
    page.header=Utils::Format(shuffling() && musicSource ? "Shuffle   %u / %u" : "Music player   %u / %u",list.start()/5+1,list.pages());
    page.selected=list.cursor-list.start();
    page.playing=outdoor::noSong;
    page.active=musicSource!=0;
    page.canReplay=page.active || panel.transition.selected;
    page.canRegister=songChoice.begin(*inv.bag,songLibrary(inv));
    for (unsigned row=0;row<outdoor::rowsPerPage;++row) {
        auto& text=page.title[row];
        const unsigned n=list.start()+row;
        if (n>=list.count) { text.clear(); continue; }
        const unsigned id=list.ids[n];
        if (currentSong==id) page.playing=row;
        text=Item(outdoor::firstSong+id).GetName();
        if (text.empty() || text=="???") text=Utils::Format("Track %u",id+1);
    }
    panel.refresh=false;
    panel.drawing.clear();
    panel.visible=true;
}

void stereoAction(u32 player,unsigned slot,u32 actor) {
    auto inv=storage();
    if (!inv.bag || !layout.key || resident(inv)!=layout.key || panel.player || chestPlayer ||
        !menuIdle() || !reinterpret_cast<u32(*)(u32,bool)>(0x5C43E0)(1,true)) {
        event=Busy;
        return;
    }
    panel.player=player;
    panel.actor=actor;
    panel.slot=slot;
    panel.list.open(songLibrary(inv),currentSong);
    panel.transition.selected=musicSource!=0;
    panel.refresh=true;
}

void updateRecords() {
    if (!panel.player) return;
    const u32 player=panel.player,actor=panel.actor;
    const unsigned slot=panel.slot;
    if (!inTown() || player!=reinterpret_cast<u32(*)(u32,u32)>(0x5C2EE4)(4,0)) {
        panel.reset();
        return;
    }
    if (*reinterpret_cast<const u8*>(player+0x1A9)!=15) {
        if (panel.visible || ++panel.timeout>15) panel.reset();
        return;
    }
    auto inv=storage();
    const bool valid=inv.bag && resident(inv)==layout.key && readyActor(slot)==actor &&
                     loans[slot].intact(inv) && menuIdle();
    if (valid) {
        if (panel.refresh) publishRecords(inv);
        const auto input=Button(panel.request.exchange(0));
        const auto key=panel.transition.poll(input,musicSource!=0);
        if (input!=Button::none || key!=Button::none)
            panel.pressed=unsigned(panel.transition.pending);
        bool change=false;
        if (key==Button::none) {
            if (!musicSource || !panel.transition.fadingRow()) return;
            const auto next=panel.list.rowSong(panel.transition.pending);
            if (next==currentSong || !outdoor::registeredSong(songLibrary(inv),next)) return;
            change=true;
        }
        auto library=songLibrary(inv);
        if (key==Button::add) {
            if (!songChoice.begin(*inv.bag,library)) { event=NoRecords; return; }
            panel.reset();
            chestPlayer=player;
            selectingSong=reinterpret_cast<bool(*)(u16,u8,u32)>(gameSite(0x6D2DA0))(songChoice.disabled,11,61);
            event=selectingSong ? ChooseSong : Busy;
            return;
        }
        if (change || key==Button::stop) {
            if (musicSource) {
                stopStereo(musicSource,6);
                shuffleResident=0;
                for (auto& record:layout.pieces) record.song=0;
                dirty=true;
                if (!change) event=MusicOff;
            }
        } else if (key!=Button::back) {
            const unsigned song=panel.list.choose(key,currentSong,u32(svcGetSystemTick()>>10));
            if (song==outdoor::noSong) { panel.refresh=true; return; }
            panel.transition.selected=true;
            if (!outdoor::registeredSong(library,song)) { event=Changed; }
            else if (musicSource!=actor || currentSong!=song || shuffling()!=(key==Button::random)) {
                playStereo(slot,actor,song+1,true,key==Button::random);
                // Our selector runs immediately before the room player's
                // update. The house starts a new load after that update.
                if (musicSource==actor && currentSong==song && musicActive() &&
                    *reinterpret_cast<const u8*>(musicInstance+0x19)==1 &&
                    matches(musicInstance+0x20,15))
                    *reinterpret_cast<u32*>(musicInstance+0x20)=16;
            }
        }
        // The room selector stays open while listening and after Stop.
        // Retain the cursor so Play can restart the highlighted song.
        if (key!=Button::back) { panel.refresh=true; return; }
    }
    panel.reset();
    reinterpret_cast<void(*)(bool)>(0x5C616C)(false);
}
