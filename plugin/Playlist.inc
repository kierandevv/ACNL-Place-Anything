// The game thread owns selection and playback. The renderer reads a copy
// of one page and never calls game functions or reads an actor pointer.
using Button=outdoor::RecordButton;
using Prompt=outdoor::RecordPrompt;
Hook recordHook;
// The UI player takes pan in s0. Button centres stay fixed even on edge taps.
void recordCue(u16 cue,Button button=Button::none) {
    if (cue>=0x4F7 && !selectorReady.load()) return;
    using Play=void (__attribute__((pcs("aapcs-vfp"))) *)(u32,float);
    reinterpret_cast<Play>(0x58CEE4)(0x1000000u+cue,outdoor::recordPan(button));
}
// Use the same regional message manager as Item::GetName. Keep the
// work buffer local to the game thread and publish only owned text.
std::string recordText(u16 id,const char* fallback,const std::string* song=nullptr,
                       bool female=false,bool* highlight=nullptr) {
    static Address init(0x3081E8),lookup(0x312610),messages(0x95EEDC);
    struct {
        u32 header[24];
        char16_t body[130];
    } work{};
    u32 managerPtr=0;
    std::string result;
    if (init.addr && lookup.addr && Process::Read32(messages.addr,managerPtr) && managerPtr) {
        const u32 buffer=init.Call<u32>(work.header,work.body,129);
        if (buffer==reinterpret_cast<u32>(work.header) &&
            work.header[1]==reinterpret_cast<u32>(work.body)) {
            lookup.Call<void>(managerPtr,buffer,(char*)"SYS_2D_UI",id);
            if (outdoor::recordMessage(work.body,129,female,song!=nullptr,highlight))
                Utils::ConvertUTF16ToUTF8(result,work.body);
        }
    }
    if (result.empty()) result=fallback;
    if (song) {
        const auto mark=result.find('\t');
        if (mark!=std::string::npos) result.replace(mark,1,*song);
    }
    return result;
}

// The framework's default right margin is wider than the touch screen.
// Fit only when publishing a changed label, never on each rendered frame.
unsigned fitRecordText(std::string& text,unsigned limit) {
    auto width=OSD::GetTextWidth(true,text);
    if (width<=limit) return unsigned(width+0.5f);
    const auto dots=OSD::GetTextWidth(true,"...");
    while (!text.empty() && width+dots>limit) {
        auto i=text.size()-1;
        while (i && (u8(text[i])&0xC0)==0x80) --i;
        text.resize(i);
        width=OSD::GetTextWidth(true,text);
    }
    text+="...";
    return unsigned(width+dots+0.5f);
}
struct RecordCaption {
    std::string text;
    unsigned width=0;
    void set(std::string value,unsigned limit) {
        width=fitRecordText(value,limit);
        text.swap(value);
    }
    void draw(const Screen& screen,int centre,int y,Color color) const {
        screen.DrawSysfont(text,centre-int(width)/2,y,color);
    }
};
struct RecordLabels {
    RecordCaption shuffle,close,lines[4],left,right;
    unsigned count=0;
    void prepare(Prompt prompt,const std::string* song,bool female) {
        if (prompt==Prompt::none) {
            if (shuffle.text.empty()) {
                shuffle.set(recordText(116,"Shuffle"),186);
                close.set(recordText(86,"Close"),88);
            }
            return;
        }
        std::string message;
        bool accent=false;
        switch (prompt) {
        case Prompt::guide: message=recordText(429,"Tap a song to play it."); break;
        case Prompt::library: message=recordText(430,"Use + to register a record.\nEject returns it to your pockets."); break;
        case Prompt::duplicate: message=recordText(277,"This song is already registered."); break;
        case Prompt::empty: message=recordText(279,"No records in your pockets."); break;
        case Prompt::full: message=recordText(278,"Your pockets are full."); break;
        case Prompt::removal:
            message=recordText(280,"Return this song to your pockets?\n\t",song,female,&accent);
            break;
        default: return;
        }
        if (prompt==Prompt::removal) {
            left.set(recordText(281,"Cancel"),106);
            right.set(recordText(282,"Remove"),106);
        } else left.set(prompt==Prompt::guide ? recordText(78,"Next") : recordText(87,"OK"),110);
        count=0;
        std::size_t start=0;
        while (count<4 && start<message.size()) {
            const auto end=message.find('\n',start);
            auto& line=lines[count++];
            line.set(message.substr(start,end-start),274);
            // Translate the game's title colour only after measuring.
            // This keeps UTF-8 trimming separate from renderer commands.
            if (accent && song) {
                const auto at=line.text.find(*song);
                if (at!=std::string::npos) {
                    line.text.insert(at+song->size(),std::string(Color(62,64,54)));
                    line.text.insert(at,std::string(Color(12,119,151)));
                }
            }
            if (end==std::string::npos) break;
            start=end+1;
        }
    }
};
struct RecordPage {
    RecordLabels labels;
    Prompt prompt=Prompt::none;
    unsigned top=0,height=0;
    // Keep overlapping titles when the viewport moves a single row.
    unsigned first=0;
    uint8_t cached[outdoor::rowsPerPage]{};
    std::string titles[outdoor::rowsPerPage];
    std::string& title(unsigned row) { return titles[(first+row)%outdoor::rowsPerPage]; }
    const std::string& title(unsigned row) const { return titles[(first+row)%outdoor::rowsPerPage]; }
    unsigned selected=0,playing=outdoor::noSong;
    bool active=false,canReplay=false,canShuffle=false,shuffle=false,canScrollUp=false,canScrollDown=false;
};
struct MusicPanel {
    outdoor::Playlist list;
    outdoor::RecordTransition transition;
    outdoor::RecordRemoval removal;
    outdoor::RecordNavigation navigation;
    std::atomic<Button> direction{Button::none};
    std::atomic<unsigned> touchY{0};
    unsigned skip=outdoor::noSong;
    Prompt prompt=Prompt::none;
    std::atomic<Prompt> shown{Prompt::none};
    u16 scrollCue=0;
    unsigned opening=0,promptWait=0,confirmWait=0,autoplay=outdoor::noSong,fadeLeft=0;
    u32 player=0,actor=0;
    unsigned slot=0,timeout=0;
    std::atomic<bool> visible{false},entering{false};
    unsigned pickerSlide=0;
    bool preparing=false;
    void prepareSong(outdoor::Storage inv,unsigned song) {
        if (musicSource || !outdoor::registeredSong(songLibrary(inv),song)) return;
        stereoPose(actor,StereoPhase::prepare);
        preparing=true;
    }
    void finishPreparation() {
        if (preparing && musicSource!=actor && slot<previewSlots && readyActor(slot)==actor)
            stereoPose(actor,StereoPhase::idle);
        preparing=false;
    }
    std::atomic<unsigned> offset{outdoor::recordHidden};
    std::atomic<unsigned> request{0},pressed{0};
    std::atomic<Button> contact{Button::none};
    std::atomic_flag drawing=ATOMIC_FLAG_INIT;
    RecordPage page;
    bool refresh=false;
    // Menu 62 accepts new presses 16 updates after Add or Eject.
    void showDialog(Prompt next) {
        shown=Prompt::none;
        prompt=next;
        promptWait=16;
        refresh=true;
    }
    void reset() {
        finishPreparation();
        pickerSlide=0;
        offset=outdoor::recordHidden;
        entering=false;
        visible=false;
        player=actor=timeout=0;
        transition={};
        removal={};
        navigation={};
        direction=Button::none;
        skip=outdoor::noSong;
        prompt=Prompt::none;
        shown=Prompt::none;
        scrollCue=0;
        opening=promptWait=confirmWait=fadeLeft=0;
        autoplay=outdoor::noSong;
        contact=Button::none;
        request=pressed=0;
        refresh=false;
    }
} panel;

bool replacingRecord() {
    return panel.player && panel.actor==musicSource && panel.navigation.browsing &&
        panel.direction.load()==Button::none && panel.list.cursor<panel.list.count &&
        panel.list.ids[panel.list.cursor]!=currentSong;
}

bool drawRecords(const Screen& screen) {
    if (screen.IsTop) return false;
    const unsigned shift=panel.offset.load();
    if (shift>=outdoor::recordHidden || panel.drawing.test_and_set()) return false;
    const auto& page=panel.page;
    const auto pressed=Button(panel.pressed.load());
    const Color touch(245,205,92);
    const Color ink(62,64,54), green(30,120,100), cream(255,249,222), mint(210,242,212);
    // Clip before drawing. The system font has no partial-glyph clip.
    auto rect=[&](int x,unsigned y,int w,unsigned h,Color color) {
        y+=shift;
        if (y<240) screen.DrawRect(x,y,w,h>240-y ? 240-y : h,color);
    };
    auto label=[&](const std::string& text,int x,unsigned y,Color color) {
        if (y+shift+20<=240) screen.DrawSysfont(text,x,y+shift,color);
    };
    if (page.prompt!=Prompt::none) {
        rect(0,0,320,240,cream);
        const auto& labels=page.labels;
        // The page already has a cream fill. Draw only the four visible
        // edges, including while the panel slides across the lower screen.
        rect(12,18,296,4,mint);
        rect(12,212,296,4,mint);
        rect(12,22,4,190,mint);
        rect(304,22,4,190,mint);
        const int top=81-13*int(labels.count);
        for (unsigned i=0;i<labels.count;++i) labels.lines[i].draw(screen,160,top+26*i,ink);
        const bool cancel=pressed==Button::cancel,confirm=pressed==Button::confirm;
        if (page.prompt==Prompt::removal) {
            rect(36,158,116,42,cancel ? touch : green);
            rect(168,158,116,42,confirm ? touch : green);
            labels.left.draw(screen,94,169,cancel ? ink : Color::White);
            labels.right.draw(screen,226,169,confirm ? ink : Color::White);
        } else {
            rect(100,158,120,42,cancel ? touch : green);
            labels.left.draw(screen,160,169,cancel ? ink : Color::White);
        }
        panel.shown=page.prompt;
        panel.drawing.clear();
        return true;
    }
    panel.shown=Prompt::none;
    const Color teal(28,135,138),dark(20,88,91),muted(148,161,144);
    // The header and four-row list fill the centre, even with no songs.
    rect(0,0,320,9,cream);
    rect(0,9,48,132,cream);
    rect(272,9,48,132,cream);
    rect(0,141,320,99,cream);
    rect(48,9,224,24,!page.canShuffle ? muted : pressed==Button::random ? touch : page.shuffle ? mint : dark);
    const Color shuffleInk=page.shuffle || pressed==Button::random ? ink : Color::White;
    label("♪",57,11,shuffleInk);
    label(page.labels.shuffle.text,76,11,shuffleInk);
    rect(48,33,224,108,teal);
    for (unsigned row=0;row<outdoor::rowsPerPage;++row) {
        const int y=33+27*row;
        if (page.title(row).empty()) continue;
        const bool down=unsigned(pressed)==unsigned(Button::firstRow)+row;
        const bool selected=row==page.selected;
        if (down || selected) rect(50,y+1,220,25,down ? touch : mint);
        else rect(56,y+26,208,1,green);
        label(page.title(row),56,y+3,down || selected ? ink : Color::White);
        if (row==page.playing) label("♪",251,y+3,selected ? green : cream);
    }
    if (page.title(0).empty()) label("♪  +",143,75,Color::White);
    if (page.canScrollUp || page.canScrollDown) {
        rect(285,40,5,100,mint);
        rect(279,page.top,17,page.height,teal);
        for (int i=0;i<9;++i) {
            rect(287-i,23+i,1+i*2,1,page.canScrollUp ? dark : muted);
            rect(287-i,152-i,1+i*2,1,page.canScrollDown ? dark : muted);
        }
    }
    const int left[]={36,106,214,100},width[]={70,108,70,120};
    const Button buttons[]={Button::eject,Button::stop,Button::add,Button::close};
    for (unsigned i=0;i<4;++i) {
        const bool down=pressed==buttons[i] || (i==1 && pressed==Button::play) ||
                        (i==3 && pressed==Button::back);
        const bool disabled=i<2 && !page.canReplay;
        const int y=i==3 ? 196 : 155;
        rect(left[i]+2,y,width[i]-4,35,disabled ? muted : down ? touch : i==3 ? dark : green);
        const Color icon=down && !disabled ? ink : Color::White;
        if (i==3) label("B",left[i]+8,y+7,icon);
        const int x=left[i]+width[i]/2+(i==3 ? 7 : 0);
        if (!i) {
            for (int j=0;j<9;++j) rect(x-j,y+9+j,1+2*j,1,icon);
            rect(x-9,y+21,19,3,icon);
        } else if (i==1 && page.active) rect(x-8,y+9,16,16,icon);
        else if (i==1) {
            for (int j=0;j<9;++j) rect(x-6+2*j,y+9+j,2,17-2*j,icon);
        } else if (i==2) {
            label("♪",x-14,y+7,icon);
            rect(x+6,y+11,3,13,icon);
            rect(x+1,y+16,13,3,icon);
        } else if (y+shift+27<=240) page.labels.close.draw(screen,x,y+7+shift,icon);
    }
    panel.drawing.clear();
    return true;
}

bool upperModifier=false;
bool recordInput(u32 reader,u32 status) {
    // VapeCord rewrites the lock lookup and creation code on a menu toggle.
    // Azahar may keep executing the old translation, including during unlock.
    // Observe both directions even when no furniture is currently loaded.
    static bool lastBypass=false;
    if (lastBypass!=bypassing) {
        lastBypass=bypassing;
        if (System::IsCitra()) svcInvalidateEntireInstructionCache();
    }
    if (cancelManager) finishStereoCancel();
    beginScriptedDialogue();
    const bool ok=reinterpret_cast<bool(*)(u32,u32)>(0x35287C)(reader,status);
    if (!status) return ok;
    static bool touching=false,drain=false;
    static Button origin=Button::none;
    auto touch=reinterpret_cast<u8*>(status+4);
    auto pad=reinterpret_cast<outdoor::PadSample*>(status-0x14);
    upperModifier=(pad->held&512)!=0;
    const bool down=ok && *touch;
    if (panel.visible) {
        const auto prompt=panel.shown.load();
        Button key=prompt==Prompt::none ? outdoor::recordKey(pad->pressed) :
                                        outdoor::promptKey(prompt,pad->pressed);
        auto direction=prompt==Prompt::none ? outdoor::recordKey(pad->held&192) : Button::none;
        if (outdoor::recordDirection(key)) key=Button::none;
        if (down) {
            const auto x=*reinterpret_cast<u16*>(status),y=*reinterpret_cast<u16*>(status+2);
            const auto hit=prompt==Prompt::none ? outdoor::recordTouch(x,y) : outdoor::promptTouch(prompt,x,y);
            panel.contact=hit==Button::none ? Button::outside : hit;
            if (!touching) origin=hit;
            direction=Button::none;
            if (prompt==Prompt::none && origin==Button::track) {
                panel.touchY=y;
                direction=origin;
            } else if (origin==Button::earlier || origin==Button::later) {
                if (hit==origin) direction=hit;
            } else if (!touching) key=hit;
        } else if (touching) panel.contact=Button::none;
        panel.direction=direction;
        touching=down;
        if (key!=Button::none) panel.request=unsigned(key);
        drain=true;
    } else if (panel.entering) {
        origin=Button::none;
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
            page.first=0;
            page.cached[0]=0;
            auto& title=page.title(0);
            title=Item(outdoor::firstSong+panel.removal.song).GetName();
            if (title.empty() || title=="???") title=Utils::Format("♪ %u",panel.removal.song+1);
        }
        const auto id=reinterpret_cast<const u8*>(reinterpret_cast<u32>(inv.bag)-0x6BD0+0x55A6);
        page.labels.prepare(page.prompt,page.prompt==Prompt::removal ? &page.title(0) : nullptr,id[20]==1);
        panel.refresh=false;
        panel.drawing.clear();
        panel.offset=0;
        panel.visible=true;
        return;
    }
    page.labels.prepare(Prompt::none,nullptr,false);
    const auto& list=panel.list;
    page.first=list.start();
    page.canScrollUp=list.start()!=0;
    page.canScrollDown=list.start()<list.limit();
    page.top=list.thumbTop();
    page.height=list.thumbHeight();
    page.canShuffle=list.canShuffle();
    page.shuffle=panel.transition.pausedShuffle || (shuffling() && musicSource);
    page.selected=panel.transition.selected || panel.navigation.browsing ?
        list.cursor-list.start() : outdoor::noSong;
    page.playing=outdoor::noSong;
    page.active=musicSource!=0;
    page.canReplay=page.active || panel.transition.selected;
    for (unsigned row=0;row<outdoor::rowsPerPage;++row) {
        auto& text=page.title(row);
        const unsigned n=list.start()+row;
        auto& cached=page.cached[n%outdoor::rowsPerPage];
        if (n>=list.count) { text.clear(); cached=0; continue; }
        const unsigned id=list.ids[n];
        if (currentSong==id) page.playing=row;
        if (cached==id+1) continue;
        cached=id+1;
        text=Item(outdoor::firstSong+id).GetName();
        if (text.empty() || text=="???") text=Utils::Format("♪ %u",id+1);
        fitRecordText(text,191);
    }
    panel.refresh=false;
    panel.drawing.clear();
    panel.offset=outdoor::recordEntry(panel.opening);
    panel.visible=!panel.opening;
}

bool enterStanding(u32 player,bool continuing,bool preservePose) {
    if (!continuing) return reinterpret_cast<u32(*)(u32,bool)>(0x5C43E0)(1,true);
    // Repeat the non-action checks from the native standing request.
    // The caller has verified ownership, clip, timer and the live target.
    auto flags=reinterpret_cast<volatile u8*>(0xAADAD4);
    if ((*flags&0x18) || (*reinterpret_cast<const u8*>(0xAAEF14)&0x20) ||
        (*reinterpret_cast<const u8*>(player+0x177)&4) ||
        (*reinterpret_cast<const u8*>(player+0x17B)&4) ||
        reinterpret_cast<bool(*)()>(0x52B8F0)()) return false;
    // Standing consumes bit 0 to keep the running pose after a quiet
    // note or in front of a drawer. Never leave our bit behind if the transition is refused.
    const bool keep=preservePose && !(*flags&1);
    if (keep) *flags|=1;
    const bool entered=reinterpret_cast<u32(*)(u32,u32,u32,u32)>(0x6543BC)(player,15,0,1);
    if (keep && (*flags&1)) *flags&=~1;
    return entered;
}

void stereoAction(u32 player,unsigned slot,u32 actor,bool continuing) {
    auto inv=storage();
    if (!inv.bag || !layout.key || resident(inv)!=layout.key || panel.player || chestPlayer ||
        !menuIdle() || !enterStanding(player,continuing,selectorReach==player)) {
        event=Busy;
        return;
    }
    if (!continuing && selectorReach==player) drawerClip(player,159,false,false);
    selectorReach=0;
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

// The native pocket picker owns input immediately. Its first rows arrive
// after the list has left the screen. Only the cached page slides out.
void slideToPicker() {
    if (panel.pickerSlide) panel.offset=outdoor::recordExit(--panel.pickerSlide);
}

void registerRecord(outdoor::Storage inv) {
    panel.shown=Prompt::none;
    if (!songChoice.begin(*inv.bag,songLibrary(inv))) {
        panel.showDialog(Prompt::empty);
        return;
    }
    selectingSong=reinterpret_cast<bool(*)(u16,u8,u32)>(gameSite(0x6D2DA0))(songChoice.disabled,11,61);
    if (!selectingSong) { event=Busy; return; }
    panel.pickerSlide=panel.page.prompt==Prompt::none ? 19 : 0;
    if (!panel.pickerSlide) panel.offset=outdoor::recordHidden;
    panel.visible=false;
    panel.request=0;
    chestPlayer=panel.player;
    event=ChooseSong;
}

void updateRecordPrompt(outdoor::Storage inv,Button input) {
    using outdoor::Return;
    bool released=false;
    if ((panel.prompt==Prompt::removal || outdoor::recordWarning(panel.prompt)) && !panel.confirmWait) {
        const auto previous=panel.transition.highlight();
        const bool wasHeld=panel.transition.touch!=Button::none;
        input=panel.transition.onRelease(input,panel.contact.load(),
            input==Button::confirm || input==Button::cancel,released);
        if (!wasHeld && panel.transition.touch!=Button::none)
            recordCue(0x398,panel.prompt==Prompt::removal ? panel.transition.touch : Button::none);
        if (previous!=panel.transition.highlight())
            panel.pressed=unsigned(panel.transition.highlight());
    }
    // Once Remove is released the room finishes the transfer even
    // if B is pressed during the countdown. Revalidate at transfer.
    if (input==Button::cancel && !panel.confirmWait) {
        recordCue(panel.prompt==Prompt::removal ? 0x392 : panel.prompt==Prompt::library ? 0x38F : 0x38E);
        if (outdoor::guidePage(panel.prompt)) {
            panel.prompt=panel.prompt==Prompt::guide ? Prompt::library : Prompt::none;
            panel.promptWait=panel.prompt==Prompt::library ? 38 : 28;
            panel.refresh=true;
            return;
        }
        if (panel.prompt==Prompt::duplicate) {
            panel.prompt=Prompt::none;
            panel.refresh=true;
            registerRecord(inv);
            return;
        }
        // Count from the button press or stylus release. Canceling
        // removal takes longer than dismissing a warning.
        panel.promptWait=panel.prompt==Prompt::removal ? 31 : 23;
        panel.removal={};
    } else if (panel.prompt==Prompt::removal && panel.confirmWait) {
        if (--panel.confirmWait) return;
        const unsigned song=panel.removal.song;
        auto library=songLibrary(inv);
        const auto result=panel.removal.confirm(*inv.bag,library);
        if (result==Return::full) {
            panel.showDialog(Prompt::full);
            panel.pressed=0;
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
        // The transfer runs 23 updates after release. The song list
        // accepts its first new tap at 35, leaving 12 updates to drain.
        panel.promptWait=12;
        panel.list.afterRemoval(library,currentSong);
        panel.transition.selected=musicSource!=0;
        panel.transition.pausedShuffle=false;
    } else {
        if (panel.prompt==Prompt::removal && input==Button::confirm) {
            panel.pressed=unsigned(Button::confirm);
            recordCue(0x38F);
            panel.confirmWait=23;
        }
        return;
    }
    panel.confirmWait=0;
    panel.prompt=Prompt::none;
    panel.pressed=0;
    panel.refresh=true;
}

// A replacement can still be interrupted by streaming or scene teardown.
// Keep the saved song and shuffle owner until playStereo accepts the new
// track. Only an explicit Stop clears the selection during this fade.
void fadeSelectedRecord(bool clearSelection=false) {
    stopStereo(musicSource,6);
    if (!clearSelection) return;
    panel.transition.pausedShuffle=shuffling();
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
    panel.pickerSlide=0;
    auto library=songLibrary(inv);
    const auto song=songChoice.selection(*inv.bag,pocket,result);
    if (outdoor::registeredSong(library,song)) {
        // The picker is still finishing on this update. The room
        // accepts acknowledgement 11 updates after that handoff.
        panel.prompt=Prompt::duplicate;
        panel.promptWait=11;
    } else if (songChoice.confirm(*inv.bag,library,pocket,result)) {
        if (musicSource) fadeSelectedRecord();
        panel.prepareSong(inv,song);
        panel.autoplay=song;
        panel.list.open(library,panel.autoplay);
        panel.transition.selected=true;
        event=Registered;
    } else if (result==1) event=Invalid;
    // Both cancellation and a successful registration have 17 updates
    // left after the picker hands back control. Duplicate warnings and
    // rejected transfers have their own paths.
    if (panel.prompt==Prompt::none && (result!=1 || panel.autoplay!=outdoor::noSong)) {
        panel.entering=true;
        panel.opening=17;
    }
    panel.refresh=true;
}

void playFromPanel(unsigned song,bool shuffle,bool touchShuffle=false) {
    playStereo(panel.slot,panel.actor,song+1,true,shuffle,touchShuffle,panel.fadeLeft);
    panel.fadeLeft=0;
    panel.finishPreparation();
    if (musicSource==panel.actor) panel.transition.pausedShuffle=false;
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
        // The new record starts loading on the first update after
        // transfer, while the list is still returning from the picker.
        if (panel.autoplay!=outdoor::noSong) {
            playFromPanel(panel.autoplay,false);
            panel.autoplay=outdoor::noSong;
        }
        if (panel.scrollCue) {
            recordCue(panel.scrollCue,Button::earlier);
            panel.scrollCue=0;
        }
        if (panel.opening) {
            if (--panel.opening) {
                if (panel.opening==18) recordCue(0x4F7);
                // Prepare the returning player's list while input is still
                // drained. Leave first-use prompts and their flag untouched.
                const auto offset=outdoor::recordEntry(panel.opening);
                if (offset<outdoor::recordHidden &&
                    (*reinterpret_cast<const u8*>(reinterpret_cast<u32>(inv.bag)-0x6BD0+0x5725)&4)) {
                    if (panel.refresh) publishRecords(inv);
                    else panel.offset=offset;
                }
                return;
            }
            if (!panel.refresh) panel.visible=true;
            // Same first-use bit as house menu 62. The resident and
            // stereo reservation have been checked again above.
            auto& flags=*reinterpret_cast<u8*>(reinterpret_cast<u32>(inv.bag)-0x6BD0+0x5725);
            panel.prompt=outdoor::openGuide(flags);
            if (panel.prompt==Prompt::guide) panel.promptWait=12;
        }
        if (panel.refresh) publishRecords(inv);
        if (panel.entering && panel.visible) panel.entering=false;
        auto input=Button(panel.request.exchange(0));
        if (panel.promptWait && --panel.promptWait) {
            if ((panel.prompt==Prompt::guide && panel.promptWait==9) ||
                (panel.prompt==Prompt::library && panel.promptWait==14) ||
                (panel.prompt==Prompt::removal && panel.promptWait==9))
                recordCue(0x3C0);
            if (outdoor::recordWarning(panel.prompt) && panel.promptWait==9) recordCue(0x3C1);
            return;
        }
        if (panel.prompt!=Prompt::none) {
            updateRecordPrompt(inv,input);
            return;
        }
        if (input==Button::confirm || input==Button::cancel) return;
        // A held D-pad selection owns its release poll, even if B is pressed.
        if (input==Button::back && panel.navigation.browsing) input=Button::none;
        if (input==Button::none && !panel.transition.remaining && panel.transition.inputWait<=1 &&
            panel.transition.touch==Button::none) {
            auto& list=panel.list;
            const auto before=list.start(),cursor=list.cursor;
            const bool browsing=panel.navigation.browsing;
            const bool commit=panel.navigation.update(list,panel.direction.load(),panel.touchY.load(),
                                                       panel.transition.selected);
            if (panel.navigation.browsing && (cursor!=list.cursor || (!browsing && !panel.transition.selected)))
                recordCue(0x4FA);
            else if (before!=list.start() && !panel.navigation.dragging)
                panel.scrollCue=before<list.start() ? 0x3AA : 0x3A8;
            if (before!=list.start() || cursor!=list.cursor || browsing!=panel.navigation.browsing)
                panel.refresh=true;
            if (commit && list.cursor<list.count) {
                const unsigned song=list.ids[list.cursor];
                if (song!=currentSong && outdoor::registeredSong(songLibrary(inv),song)) {
                    // Retarget an existing fade without restarting the live handle.
                    panel.fadeLeft=musicSource==actor && reloadWait && musicActive() &&
                        *reinterpret_cast<const u8*>(musicInstance+0x19)==8 ? reloadWait : 0;
                    if (musicSource) stopStereo(musicSource,6,false,panel.fadeLeft!=0);
                    panel.prepareSong(inv,song);
                    panel.autoplay=song;
                    panel.transition.selected=true;
                }
            }
        } else panel.navigation={};
        // The house requires three songs and keeps the current track
        // on a second Shuffle tap while shuffle is already playing.
        if (input==Button::random && (!panel.list.canShuffle() || panel.transition.pausedShuffle ||
                                      (musicSource && shuffling())))
            input=Button::none;
        // Tapping the highlighted song does not reserve the next input.
        // Play still restarts a stopped song. An explicit row selection
        // during shuffle can switch playback back to sequential mode.
        if (input>=Button::firstRow && (panel.list.rowSong(input)==outdoor::noSong ||
            (panel.transition.selected && !panel.transition.pausedShuffle && panel.list.selectedRow(input) &&
             (!musicSource || !shuffling()))))
            input=Button::none;
        const auto previous=panel.transition.highlight();
        const bool touchShuffle=panel.transition.pending==Button::random;
        const auto held=panel.transition.touch;
        const auto contact=panel.contact.load();
        const bool lift=held!=Button::none && panel.transition.inside && contact==Button::none;
        const auto key=panel.transition.poll(input,musicSource!=0,contact);
        // Match press and lift separately. A cancelled drag has no release sound.
        const auto pressed=panel.transition.touch;
        if (held==Button::none && pressed!=Button::none &&
            (pressed!=Button::eject || panel.transition.selected))
            recordCue(pressed>=Button::firstRow ? 0x4F9 : pressed==Button::close ? 0x398 : 0x4FD,pressed);
        if (panel.transition.pending==Button::back && previous!=Button::back)
            recordCue(0x392);
        else if (lift) {
            if (held>=Button::firstRow) recordCue(0x4FA);
            else if (held==Button::stop) recordCue(musicSource ? 0x4FF : 0x4FE);
            else if (held==Button::random) recordCue(0x4FC);
            else if (held==Button::add) recordCue(0x500,held);
            else if (held==Button::eject && panel.transition.selected) recordCue(0x501,held);
        }
        // The room prepares a selected row or replay one poll before
        // loading. Touch Shuffle already has a separate one-poll bind.
        if (panel.transition.remaining==1 && !musicSource) {
            const auto pending=panel.transition.pending;
            if (pending==Button::play && !panel.transition.pausedShuffle && panel.list.cursor<panel.list.count)
                panel.prepareSong(inv,panel.list.ids[panel.list.cursor]);
            else if (pending>=Button::firstRow)
                panel.prepareSong(inv,panel.list.rowSong(pending));
        }
        if (panel.transition.pending==Button::back)
            panel.offset=outdoor::recordExit(panel.transition.remaining);
        if (previous!=panel.transition.highlight())
            panel.pressed=unsigned(panel.transition.highlight());
        bool change=false;
        if (key==Button::none) {
            if (!musicSource || !panel.transition.fadingRow()) return;
            if (panel.transition.pending==Button::random) {
                if (panel.list.count<2) return;
                panel.skip=currentSong;
            } else {
                const auto next=panel.list.rowSong(panel.transition.pending);
                // Leaving shuffle fades even when selecting the current track.
                if ((next==currentSong && !shuffling()) || !outdoor::registeredSong(songLibrary(inv),next)) return;
            }
            change=true;
        }
        auto library=songLibrary(inv);
        if (key==Button::eject) {
            if (!panel.transition.selected || panel.list.cursor>=panel.list.count) return;
            const auto result=panel.removal.begin(*inv.bag,library,panel.list.ids[panel.list.cursor]);
            if (result==outdoor::Return::changed) { event=Changed; return; }
            panel.showDialog(result==outdoor::Return::full ? Prompt::full : Prompt::removal);
            return;
        }
        if (key==Button::add) {
            registerRecord(inv);
            return;
        }
        if (change || key==Button::stop) {
            if (musicSource) {
                fadeSelectedRecord(!change);
                if (!change && renderDiagnostics) event=MusicOff;
            }
        } else if (key!=Button::back) {
            const auto skip=panel.skip==outdoor::noSong ? currentSong : panel.skip;
            panel.skip=outdoor::noSong;
            const bool resume=key==Button::play && panel.transition.pausedShuffle && panel.list.canShuffle();
            const auto choice=resume ? Button::random : key;
            const unsigned song=panel.list.choose(choice,skip,u32(svcGetSystemTick()>>10));
            if (song==outdoor::noSong) { panel.finishPreparation(); panel.refresh=true; return; }
            panel.transition.selected=true;
            if (!outdoor::registeredSong(library,song)) { panel.finishPreparation(); event=Changed; }
            else if (!musicSource || currentSong!=song || shuffling()!=(choice==Button::random)) {
                playFromPanel(song,choice==Button::random,touchShuffle || resume);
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
