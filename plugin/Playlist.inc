// The game thread owns selection and playback. The renderer reads a copy
// of one page and never calls game functions or reads an actor pointer.
using Button=outdoor::RecordButton;
using Prompt=outdoor::RecordPrompt;
Hook recordHook;
struct RecordPage {
    Prompt prompt=Prompt::none;
    std::string header, title[outdoor::rowsPerPage];
    unsigned selected=0,playing=outdoor::noSong;
    bool canRegister=false,active=false,canReplay=false,multiplePages=false;
};
struct MusicPanel {
    outdoor::Playlist list;
    outdoor::RecordTransition transition;
    outdoor::RecordRemoval removal;
    Prompt prompt=Prompt::none;
    std::atomic<Prompt> shown{Prompt::none};
    unsigned opening=0,guideWait=0,confirmWait=0,autoplay=outdoor::noSong;
    u32 player=0,actor=0;
    unsigned slot=0,timeout=0;
    std::atomic<bool> visible{false},entering{false};
    std::atomic<unsigned> request{0},pressed{0};
    std::atomic<Button> contact{Button::none};
    std::atomic_flag drawing=ATOMIC_FLAG_INIT;
    RecordPage page;
    bool refresh=false;
    void reset() {
        entering=false;
        visible=false;
        player=actor=timeout=0;
        transition={};
        removal={};
        prompt=Prompt::none;
        shown=Prompt::none;
        opening=guideWait=confirmWait=0;
        autoplay=outdoor::noSong;
        contact=Button::none;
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
    if (page.prompt!=Prompt::none) {
        screen.DrawSysfont("Music player",106,8,Color::White);
        if (page.prompt!=Prompt::removal) {
            if (page.prompt==Prompt::guide) {
                screen.DrawSysfont("Tap a song to play it.",88,64,ink);
                screen.DrawSysfont("Choose Stop to end playback",65,92,ink);
                screen.DrawSysfont("or Shuffle to mix up the order.",57,116,ink);
            } else if (page.prompt==Prompt::library) {
                screen.DrawSysfont("Choose Add to register a record",57,64,ink);
                screen.DrawSysfont("from your pockets. Choose Eject",53,92,ink);
                screen.DrawSysfont("to take a record back.",86,116,ink);
            } else if (page.prompt==Prompt::empty)
                screen.DrawSysfont("No records in your pockets.",45,94,ink);
            else if (page.prompt==Prompt::duplicate)
                screen.DrawSysfont("This song is already registered.",28,94,ink);
            else screen.DrawSysfont("Your pockets are full.",66,94,ink);
            screen.DrawRect(100,158,120,42,green);
            if (page.prompt==Prompt::guide) screen.DrawSysfont("Next",138,169,Color::White);
            else screen.DrawSysfont("OK",146,169,Color::White);
        } else {
            screen.DrawSysfont("Return this song to pockets?",35,64,ink);
            screen.DrawRect(12,97,296,34,mint);
            screen.DrawSysfont(page.title[0],24,104,ink);
            screen.DrawRect(36,158,116,42,pressed==Button::cancel ? touch : green);
            screen.DrawRect(168,158,116,42,pressed==Button::confirm ? touch : green);
            screen.DrawSysfont("Cancel",62,169,pressed==Button::cancel ? ink : Color::White);
            screen.DrawSysfont("Remove",194,169,pressed==Button::confirm ? ink : Color::White);
        }
        panel.shown=page.prompt;
        panel.drawing.clear();
        return true;
    }
    panel.shown=Prompt::none;
    if (page.multiplePages) screen.DrawSysfont("<",18,8,Color::White);
    screen.DrawSysfont(page.header,57,8,Color::White);
    if (page.multiplePages) screen.DrawSysfont(">",291,8,Color::White);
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
    const char* labels[]={"Add","Shuffle","Eject",page.active ? "Stop" : "Play","Back"};
    const char* keys[]={"Y","R","L","X","B"};
    const int inset[]={19,10,15,17,16};
    for (unsigned i=0;i<5;++i) {
        const int x=i*64;
        const bool down=(i==0 && pressed==Button::add) || (i==2 && pressed==Button::eject) ||
                        (i==3 && (pressed==Button::stop || pressed==Button::play)) ||
                        (i==4 && (pressed==Button::back || pressed==Button::close));
        const bool disabled=(i==0 && !page.canRegister) || (i==1 && page.title[0].empty()) ||
                            ((i==2 || i==3) && !page.canReplay);
        screen.DrawRect(x+2,193,60,46,disabled ? Color(167,166,151) :
                        down ? Color(22,82,70) : green);
        screen.DrawSysfont(keys[i],x+27,195,cream);
        screen.DrawSysfont(labels[i],x+inset[i],215,Color::White);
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
        const auto prompt=panel.shown.load();
        Button key=prompt==Prompt::none ? outdoor::recordKey(pad->pressed) :
                                        outdoor::promptKey(prompt,pad->pressed);
        if (down) {
            const auto x=*reinterpret_cast<u16*>(status),y=*reinterpret_cast<u16*>(status+2);
            const auto hit=prompt==Prompt::none ? outdoor::recordTouch(x,y) : outdoor::promptTouch(prompt,x,y);
            panel.contact=hit==Button::none ? Button::outside : hit;
            if (!touching) key=hit;
        } else if (touching) panel.contact=Button::none;
        touching=down;
        if (key!=Button::none) panel.request=unsigned(key);
        drain=true;
    } else if (panel.entering) {
        // Do not turn a touch held through entry into a new row press.
        touching=down;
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
    page.prompt=panel.prompt;
    if (panel.prompt!=Prompt::none) {
        if (panel.prompt==Prompt::removal) {
            auto& title=page.title[0];
            title=Item(outdoor::firstSong+panel.removal.song).GetName();
            if (title.empty() || title=="???") title=Utils::Format("Track %u",panel.removal.song+1);
        }
        panel.refresh=false;
        panel.drawing.clear();
        panel.visible=true;
        return;
    }
    const auto& list=panel.list;
    page.multiplePages=list.pages()>1;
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
    panel.entering=true;
    // The first row becomes interactive 26 updates after A. The
    // standing action has already taken six by this point.
    panel.opening=20;
    panel.player=player;
    panel.actor=actor;
    panel.slot=slot;
    panel.list.open(songLibrary(inv),currentSong);
    panel.transition.selected=musicSource!=0;
    panel.refresh=true;
}

void registerRecord(outdoor::Storage inv) {
    panel.shown=Prompt::none;
    if (!songChoice.begin(*inv.bag,songLibrary(inv))) {
        panel.prompt=Prompt::empty;
        panel.refresh=true;
        return;
    }
    selectingSong=reinterpret_cast<bool(*)(u16,u8,u32)>(gameSite(0x6D2DA0))(songChoice.disabled,11,61);
    if (!selectingSong) { event=Busy; return; }
    panel.visible=false;
    panel.request=0;
    chestPlayer=panel.player;
    event=ChooseSong;
}

void updateRecordPrompt(outdoor::Storage inv,Button input) {
    using outdoor::Return;
    bool released=false;
    if (panel.prompt==Prompt::removal && !panel.confirmWait) {
        const auto previous=panel.transition.highlight();
        input=panel.transition.onRelease(input,panel.contact.load(),
            input==Button::confirm || input==Button::cancel,released);
        if (previous!=panel.transition.highlight())
            panel.pressed=unsigned(panel.transition.highlight());
    }
    if (input==Button::cancel) {
        if (outdoor::guidePage(panel.prompt)) {
            panel.prompt=panel.prompt==Prompt::guide ? Prompt::library : Prompt::none;
            panel.guideWait=panel.prompt==Prompt::library ? 38 : 28;
            panel.refresh=true;
            return;
        }
        if (panel.prompt==Prompt::duplicate) {
            panel.prompt=Prompt::none;
            panel.refresh=true;
            registerRecord(inv);
            return;
        }
        panel.removal={};
    } else if (panel.prompt==Prompt::removal && panel.confirmWait) {
        if (--panel.confirmWait) return;
        const unsigned song=panel.removal.song;
        auto library=songLibrary(inv);
        const auto result=panel.removal.confirm(*inv.bag,library);
        if (result==Return::full) {
            panel.prompt=Prompt::full;
            panel.pressed=0;
            panel.refresh=true;
            return;
        }
        if (result==Return::ok) {
            if (currentSong==song && musicSource) {
                stopStereo(musicSource,6);
                shuffleResident=0;
            }
            // A saved source may be outside the streaming radius.
            for (auto& record:layout.pieces) if (record.song==song+1) {
                record.song=0;
                dirty=true;
            }
        } else event=Changed;
        panel.list.open(library,currentSong);
        panel.transition.selected=musicSource!=0;
    } else {
        if (panel.prompt==Prompt::removal && input==Button::confirm) {
            panel.pressed=unsigned(Button::confirm);
            panel.confirmWait=released ? 23 : 28;
        }
        return;
    }
    panel.confirmWait=0;
    panel.prompt=Prompt::none;
    panel.pressed=0;
    panel.refresh=true;
}

void stopSelectedRecord() {
    stopStereo(musicSource,6);
    shuffleResident=0;
    for (auto& record:layout.pieces) record.song=0;
    dirty=true;
}

// The room menu automatically plays a newly registered song. Leave one
// update between the pocket transfer and the new playback request.
void finishRegistration(u32 player) {
    const auto inv=storage();
    const u8 result=*reinterpret_cast<const u8*>(0x94FD3B);
    const u8 pocket=*reinterpret_cast<const u8*>(0x94FD35);
    if (panel.player!=player || !inv.bag || !layout.key || resident(inv)!=layout.key ||
        panel.slot>=previewSlots || readyActor(panel.slot)!=panel.actor ||
        !loans[panel.slot].intact(inv)) {
        panel.reset();
        reinterpret_cast<void(*)(bool)>(0x5C616C)(false);
        return;
    }
    auto library=songLibrary(inv);
    const auto song=songChoice.selection(*inv.bag,pocket,result);
    if (outdoor::registeredSong(library,song)) {
        panel.prompt=Prompt::duplicate;
    } else if (songChoice.confirm(*inv.bag,library,pocket,result)) {
        if (musicSource) stopSelectedRecord();
        panel.autoplay=song;
        panel.list.open(library,panel.autoplay);
        panel.transition.selected=true;
        event=Registered;
    } else if (result==1) event=Invalid;
    panel.refresh=true;
}

void playFromPanel(unsigned song,bool shuffle) {
    playStereo(panel.slot,panel.actor,song+1,true,shuffle);
    // Our selector runs immediately before the room player's update.
    // The house starts a fresh load after that update.
    if (musicSource==panel.actor && currentSong==song && musicActive() &&
        *reinterpret_cast<const u8*>(musicInstance+0x19)==1 && matches(musicInstance+0x20,15))
        *reinterpret_cast<u32*>(musicInstance+0x20)=16;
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
        if (panel.opening) {
            if (--panel.opening) return;
            // Same first-use bit as house menu 62. The resident and
            // stereo reservation have been checked again above.
            auto& flags=*reinterpret_cast<u8*>(reinterpret_cast<u32>(inv.bag)-0x6BD0+0x5725);
            panel.prompt=outdoor::openGuide(flags);
            if (panel.prompt==Prompt::guide) panel.guideWait=12;
        }
        if (panel.autoplay!=outdoor::noSong) {
            playFromPanel(panel.autoplay,false);
            panel.autoplay=outdoor::noSong;
        }
        if (panel.refresh) publishRecords(inv);
        if (panel.entering && panel.visible) panel.entering=false;
        auto input=Button(panel.request.exchange(0));
        if (panel.guideWait && --panel.guideWait) return;
        if (panel.prompt!=Prompt::none) {
            updateRecordPrompt(inv,input);
            return;
        }
        if (input==Button::confirm || input==Button::cancel) return;
        // Tapping unused space must not lock out a subsequent valid row.
        if (input>=Button::firstRow && panel.list.rowSong(input)==outdoor::noSong)
            input=Button::none;
        const auto previous=panel.transition.highlight();
        const auto key=panel.transition.poll(input,musicSource!=0,panel.contact.load());
        if (previous!=panel.transition.highlight())
            panel.pressed=unsigned(panel.transition.highlight());
        bool change=false;
        if (key==Button::none) {
            if (!musicSource || !panel.transition.fadingRow()) return;
            const auto next=panel.list.rowSong(panel.transition.pending);
            if (next==currentSong || !outdoor::registeredSong(songLibrary(inv),next)) return;
            change=true;
        }
        auto library=songLibrary(inv);
        if (key==Button::eject) {
            if (!panel.transition.selected || panel.list.cursor>=panel.list.count) return;
            const auto result=panel.removal.begin(*inv.bag,library,panel.list.ids[panel.list.cursor]);
            if (result==outdoor::Return::changed) { event=Changed; return; }
            panel.shown=Prompt::none;
            panel.prompt=result==outdoor::Return::full ? Prompt::full : Prompt::removal;
            panel.refresh=true;
            return;
        }
        if (key==Button::add) {
            registerRecord(inv);
            return;
        }
        if (change || key==Button::stop) {
            if (musicSource) {
                stopSelectedRecord();
                if (!change) event=MusicOff;
            }
        } else if (key!=Button::back) {
            const unsigned song=panel.list.choose(key,currentSong,u32(svcGetSystemTick()>>10));
            if (song==outdoor::noSong) { panel.refresh=true; return; }
            panel.transition.selected=true;
            if (!outdoor::registeredSong(library,song)) { event=Changed; }
            else if (!musicSource || currentSong!=song || shuffling()!=(key==Button::random)) {
                playFromPanel(song,key==Button::random);
            }
        }
        // The room selector stays open while listening and after Stop.
        // Retain the cursor so Play can restart the highlighted song.
        if (key!=Button::back) { panel.refresh=true; return; }
        if (musicSource) recordResume=9;
    }
    panel.reset();
    reinterpret_cast<void(*)(bool)>(0x5C616C)(false);
}
