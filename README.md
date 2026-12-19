# ACNL Place Anything

## Player workflow

**Open pockets outdoors → select your furniture → choose Display.** This is the game's localized indoor placement command. The mod should enable it automatically, with no need to open VapeCord, enter an item ID, use a hotkey or select a spawn position. Face the space where the furniture should go. **Put on Ground** should still drop the item normally.

If Display says **Someone is in the way**, wait for the villager to move and try again. The item stays in your pockets. See [placement refusals](docs/navigation.md#placement-refusals).

The intended finished behavior is the same as indoors. Successful placement moves the selected piece out of pockets, retains its customization and supports interaction, movement, pickup and persistence. A failed placement must leave the item in pockets. Normal indoor and non-furniture actions must remain intact.

[CPU and frame pacing results](docs/optimisation.md#route-results) cover a fixed Azahar route with 0, 8 and 24 nearby pieces. The active limits are unchanged. [Memory tests](docs/graphics.md#memory-and-fragmentation-follow-up) fit ten Alpine Dressers in the same test area that previously fit nine. The game can still run out of contiguous memory before reaching the configured actor limit.

[Azahar density tests](docs/density.md) reached 32 active cushions in a separate experimental build. The standard build still supports up to 24 active pieces. Heavier items can reach the memory limit earlier.

[Door fade restoration](docs/streaming.md#furniture-during-the-door-fade) starts loading nearby furniture while the player steps outside.

[32-piece endurance tests](docs/endurance.md) cover memory recovery, repeated house visits, simultaneous devices and cold saves.

[Power and tabletop restoration](docs/restoration.md) applies saved states while the opening circle expands.

## 3DS hardware trial

[Developed town tests](docs/developed.md) cover custom buildings, a native actor blocking restoration and cold reloads at 32 pieces.

[Heavy furniture capacity](docs/heavy.md) describes the optional Hardware32 model pool, how it fits in town memory and when the original allocation stays active.

The optional [Hardware32 test](docs/hardware.md#experimental-32-piece-hardware-test) accepts a 32-piece override. [Stress measurements](docs/hardware32.md) cover the emulator. The regular packages keep their existing limits. [Extra model memory](docs/hardware.md#optional-extra-model-memory) is a separate opt-in for Hardware32 above 24 pieces. [Fragmentation tests](docs/hardware32.md#fragmentation-follow-up) cover heavy-item swaps and recovery in place.

[Hardware setup, rollback and test plan](docs/hardware.md). Separate European test packages are built locally with `./build.ps1 -Hardware` and `./hardware.ps1 Package`. A player confirmed startup on a European original cartridge after the two profile corrections. Save and reload, interaction coverage and sustained performance still need console verification. Use a backup and stay offline. The default Azahar build remains EUR Welcome amiibo only.

## Development status

On EUR Welcome amiibo 1.5 in Azahar, each resident can now save **up to 180 outdoor pieces** and have **up to 24 active nearby**. Each resident sees their own furniture. [Keep every resident’s layout files together](docs/recovery.md#switching-residents) when backing up the town. Every piece, including each tabletop item, needs a regular dresser slot. If your dresser already holds 52 other items, that leaves space for 128 placements. Actual nearby capacity depends on the models and available memory. Test groups included 24 ordinary cushions, 17 mixed pieces and nine Alpine Dressers. Physical 3DS performance remains unverified.

The loader prioritises nearby furniture around the player and camera and looks ahead while walking. It normally starts loading within ten tiles and unloads beyond thirteen. A crowded view can reach a limit sooner. To pick up a piece, face it and press **Y**. If memory is fragmented, leave the whole group by more than thirteen tiles, then return. A refused placement keeps the item in pockets.

**Using furniture with tools.** Face a reachable piece and tap **A**. Axes and shovels now allow the furniture interaction. Turn toward open ground to use the tool. **Y** picks up the item on top first. A front tap on a loaded dresser opens storage. See the [tabletop exceptions](docs/tabletop-audit.md#which-object-gets-a) for instruments and side approaches.

**Before upgrading**, back up the town and all matching `sdmc/Vapecord/Outdoor-*.bin` and `Outdoor-*.pending` files together. See [save recovery](docs/recovery.md) for interrupted saves and uninstall steps. Existing layouts load automatically. A normal save after changing the layout writes version 5. Older builds cannot read it. See [streaming and save compatibility](docs/streaming.md) and [memory measurements](docs/optimisation.md).

**Music boxes in the EUR WA trial.** Choose Display, then face the box and tap **A** to open it. Close it to pause and reopen it to resume. Letting the song finish closes the lid. Opening another box stops the previous song and clears its resume point. [Music box tests and limitations](docs/music-boxes.md) cover memory costs and cold boots. After reloading, the box starts closed, even if it was playing when you saved. Back up the save and layouts before testing. Pick up all music boxes before reverting to an older build.

**Trash and dialogue in the EUR WA trial.** Face the furniture and tap **A**. A bin opens the usual pocket picker. Press **B** to cancel or confirm to discard the selected items. **Disposal really removes items.** Test with expendable items and a backup. The Lovely Phone and bamboo grass use the game's own dialogue. Advance the text normally and wait for the interaction to finish before picking up the furniture with **Y**.

**Bellpoint.** Face the machine and tap **A**. Advance the greeting, choose Deposit or Withdrawal on the touch screen, enter the amount and select Confirm. Quit cancels amount entry. The game uses your actual wallet and savings.

**Console minigames.** Place the Wii U or New Nintendo 3DS on clear ground. Face it and tap **A**, then accept the prompt for Desert Island Escape or Animal Crossing Puzzle League. At the title or mode screen, press **START** and choose **End game** to return to town. Use the normal town save before closing Azahar. Plan to restart an unfinished Story stage when you resume. After beating an island target, check the CAT Machine beside town hall for pending coupons. Check your mailbox for Puzzle League gifts. In testing, the fruit-panel cushion arrived in a later save after normal Story completion. If your letter slots fill up, free a slot and check the mailbox again. On EUR Welcome amiibo 1.5 in Azahar, a full restart preserved the island score, coupon reward, Puzzle League Story progress, fruit-panel wall and floor, and Score Attack leaderboard. After completing normal Story, let Tortimer finish his replay dialogue to choose the harder difficulty. [See the test results and limits](docs/engine.md#coupon-collection-and-cold-reloads-r157r161).

**Tabletops in the EUR WA trial.** The [tabletop audit](docs/tabletop-audit.md) covers placement and pickup of all 442 eligible items on the ranch table in Azahar. Face an empty cell on a table and choose **Display** on a compatible item. Small items use one cell. Larger items such as the flat-screen TV (2×1) and Ayers Rock (2×2) need their entire footprint on the same table. Tap **A** to use the item, or press **Y** to take it back. Hold **A** and move the stick to move or turn the whole table. To rotate just the item facing you, hold **L + A**, wait for the grab, then move the Circle Pad sideways. To slide it, hold **L + A** through the grab and push the stick toward the table. To bring it back, face the empty cell in front of it and pull the stick toward yourself. A slide moves one cell. The entire item must fit on the same table without overlapping another item. Clear the top before picking up the table. Each piece uses a separate dresser slot and counts toward both limits. Keep a backup of your save and both layout files. Earlier builds cannot read layouts containing tabletop items.

The placement trial checks the complete footprint of floor pieces up to 3×3. It keeps the selected front tile under the furniture and rejects overlapping or uneven placements. New wall placements are [opt-in](docs/hardware.md#optional-wall-placement) in current standard and Hardware32 builds. Current standard and Hardware32 builds can [recover previously mounted items](docs/wall.md#recovering-saved-wall-items) with Y. See [dense panel tests](docs/panel-density.md) for model memory limits. Walk into the long side of the **common bed** to lie down and move the Circle Pad toward a clear side to get up. Pick it up from either half with Y.

**Keep entrances clear.** Display, movement and rotation check the game's structure markers and reserve the two approach tiles directly south of each player house. Leave clearance for approaching villagers. [Moving furniture](docs/navigation.md) blocks its swept area until the animation ends. Picking it up opens the lane after the shrink. Walking villagers [detour around nearby furniture](docs/engine.md#villager-navigation) when there is room. Leave space between rows and avoid enclosing an NPC. Keep other doorways clear manually. If construction blocks an old placement, its item stays in the dresser. Withdraw it there and use Display on a clear spot.

**Storage and saves.** Display puts the real item in the last available regular dresser slot. Leave that slot untouched while the piece is outside. On returning to town, the plugin checks that the slot still holds the same item before recreating the model. Press Y to return it to the [first available pocket](docs/tabletop-audit.md#what-changed-on-pickup), just as indoors. Full pockets leave the piece outside.

The layout belongs to the current town and resident. Save normally to keep placements, movement, turns and pickups across restarts. Supported switches remember on or off. One-shot animations reset. Back up the town and its matching `sdmc/Vapecord/Outdoor-*.bin` files together. If the layout cannot be loaded, check the dresser before replacing anything. Older builds cannot read the expanded layout. Before downgrading or uninstalling, collect the pieces with Y and save first.

Face a landed piece and tap **A** to interact. The fan stops and restarts. Tap again to close the bread box, reopen the pop-up book or switch the laptop screen back on. The judge's bell and globe reset after each activation. The desktop TV plays the game's scheduled broadcast outdoors. The paper tiger nods and resets for another tap. The green lamp shade dims when switched off and brightens when switched on. Its light also reaches the player. One native point light follows the nearest qualifying lamp. Light falloff and brightness remain experimental. Audible TV sound needs verification.

Tap **A** on a wardrobe to open regular storage. Close it with **B**. If you withdraw a displayed item from its reserved slot, the plugin is designed to retire its outdoor actor when normal play resumes. Use Y for routine pickup.

Tap **A** on a music player to open its bottom-screen selector. The [guide and prompts](docs/selector.md#language-and-layout) use the game’s language. The three icons below the songs are Eject, Stop or Play, and Add. On first use, tap **Next** and **OK** or press **A** on each [guide page](docs/selector.md#first-use-and-early-taps). Tap a song or release **Up** or **Down** to play the highlighted song. Use the [scrollbar](docs/selector.md#scrolling-and-shuffle) to browse without changing the selection. **Left** and **Right** jump by four rows and **A** plays the selection. With at least three songs, tap **Shuffle** or press **R** to shuffle. Tapping Shuffle again keeps the current track. After Stop, use Play to restart the highlighted track or tap another song. The selector stays open while you listen. [Slide off a song or playback button](docs/selector.md#touch-duration-and-drag-cancellation) before lifting the stylus to cancel. **X** toggles Stop and Play. **B** closes the selector. Tap the eject icon or press **L** after selecting a song, then confirm with the right button to [return the record to pockets](docs/eject.md). **B** cancels the prompt. Sliding off the confirmation button before lifting the stylus keeps the record in the library. The **♪ +** icon or **Y** inside the selector opens the game's song registration screen when a record is available. **Register** adds the selected song to the library and [plays it automatically](docs/selector.md). A duplicate stays in your pockets. Dismiss the message to choose again. Outside the selector, **Y** picks up the stereo. The saved track restarts when the stereo returns. The town theme fades down near a playing stereo and returns when you move away or stop playback. This custom selector replaces the unavailable indoor screen. Selecting a song manually ends shuffle. Only the song selection survives a restart.

Outdoor stereos share one song. Selecting the same song in the same mode keeps it on the original player. Choose a different song to start playback on the second player. [Picking up the active player](docs/selector.md#which-player-owns-the-song) stops playback after the shrink animation. Walking out of streaming range leaves the saved selection attached to the original piece. If a [track change is interrupted](docs/selector.md#streaming-and-interrupted-changes) before the replacement starts loading, the last accepted song remains selected.

Tap **A** on the conga to play individual notes.

**Seating.** Keep walking into an open side briefly to sit. Tapping **A** gives a short grip. Release the Circle Pad once seated, then push it toward a clear exit to stand. Face the seat again and press **Y** to pick it up.

- **Cushions and floor seats** — The [seven low seats](docs/seats.csv) now use their individual sitting heights. Approach the floor seat from the front.
- **Space captain’s seat** — Walk into the open side and leave the same way. When the chair faces the camera, approach from screen right and walk left. The instrument panel blocks front entry. Its [panel colour cycle and repeating sound](docs/engine.md#overlapping-seat-sounds) were checked against the house.
- **Box corner sofa** — Either open face works. The two backrests block entry.
- **Green chair** — Enter from the front or either side.
- **Pine chair, ranch chair, lab chair, massage chair and massage recliner** — Front seating worked in Azahar. Walking into the pine chair also worked. The massage seats use the game's occupied-chair update. The massage chair’s moving joint and the recliner’s footrest movement matched indoor motion in Azahar. [Buffered seat tests](docs/engine.md#buffered-seat-comparison) cover sound timing. The audible result still needs checking.

**Hold A** facing a landed piece until the prompt appears. If a piece has just reappeared, keep holding while the model loads. Releasing during this wait cancels the grab. Move the Circle Pad sideways relative to the player to turn it a quarter turn, or toward the piece to push it one tile on level ground. To pull, hold A and tilt the Circle Pad away from the piece. The player stays facing it and steps back one tile. Once the slide starts, releasing A or steering sideways will not interrupt it. Release the stick after one step to stop moving. A short tap still interacts. The player uses the furniture hold, push, pull and turn clips. On a two-tile piece, the end you grab determines the pivot. If a move is blocked, release the stick before retrying. Floor and tabletop pickup use different reaches. [Handling sounds](docs/engine.md#r260-paired-results) use the ordinary indoor floor for sliding and play the pocket rustle after the shrink. [Animation test results and remaining differences](docs/comparison.md#player-animation-audit) include the seat controls and pickup timing.

Benches and backless stools are experimental. Physical 3DS support is pending. See the [engine notes](docs/engine.md) for results and limitations.

**Stay offline for the entire session.** This experiment reassigns 64 KiB from the network heap to the module heap at startup. A further 1,808 KiB moves from the offline network budget to device memory for the stage, including 1,344 KiB of sound banks, 100 KiB of TV buffers and 352 KiB for additional furniture resources. The indoor animation bank also uses about 264 KiB of spare photo heap while in town. Use a backed-up test town for save experiments.

The combined VapeCord plugin loads the hooks automatically and provides diagnostics. Move Furniture is optional. See the [on/off tests](docs/vapecord.md#optional-move-furniture-on-azahar) before combining features. Keep other cheats off for baseline tests.

[Indoor behavior checklist](docs/parity.md) · [Progress and test matrix](docs/plan.md) · [Azahar test](docs/test.md) · [Engine findings](docs/engine.md) · [VapeCord compatibility](docs/vapecord.md) · [Placement tests](core/README.md)

## Interaction coverage

See the [storage, launcher and stereo comparisons](docs/timing.md) for measured differences and remaining limits.

[Fresh indoor and outdoor comparisons](docs/display.md) cover 97 representative groups. Face the front to open storage. A tap from the back or either side gives the short reach. Hold A to move furniture.

Furniture that behaves alike shares code. The [class list](core/families.def) covers all 56 classes in the EUR WA table. The [catalog checklist](docs/test.md#catalog-checklist) groups floor candidates into 146 test cases and keeps individual observations separate. A passing example only confirms the actions tested on that piece.

In the EUR WA trial, face an automatic washer and tap **A** to open the lid. Wait for it to finish, then tap again to close it. A restored tabletop item that missed its first update can now rejoin its table. Tapping a garden gnome no longer reports a switch action.

The desk light and outdoor sign now contribute to the nearest lamp's light on the player. Lamps saved off stay out of light selection while loading. Passive clocks keep time through the game's furniture manager. Tapping one no longer reports a pending switch. The washer now runs its lid transition during restoration so its motor stops when the lid opens. Expect a short animation on reload. If A uses a tool instead, put it away with D-pad Down. Audio checks used a muted emulator and measured sound handles.

Candle flames now respond to **A** outdoors. The snow machine and sprinkler share the same switch path. The campfire and fireplace keep burning through a tap, just as they did in the indoor test. The compass and round clock are passive. Only one nearby lamp or lit effect contributes to the player light at a time.

The [automated Azahar comparison](docs/comparison.md) covers the other 97 groups. Each representative received an A input indoors and outdoors. The [matched retest](docs/retest.csv) covers both directions for 16 switches. All six flagged dressers opened the same storage menu after placement through Display. Outdoor dressers now use the native drawer motion and sound cues.

The [54-group animation review](docs/comparison.md#motion-and-sound-review) tracks grip timing and sound requests. Instrument notes start on press. The urinal flush is temporary. **Tapping the piggy bank spends one Bell when available**, as it does indoors. The sound tests used muted Azahar profiles. The lab bench now uses the same guarded animation channels as the lab chair. Three additional one-shot interactions return to idle without saving the temporary state.

## Run the checks

With Python 3 and g++ on PATH, run `python tools/check.py` from the project root. This builds the fourteen host suites in a temporary directory, runs the Python catalog, layout and recovery tests and compares the outdoor hooks with the runtime and offline instruction checks. It needs no game files. To include local game tables and the pinned VapeCord checkout, supply the optional paths below.

~~~powershell
python tools/check.py --game local/eur.bin --catalog 'path/to/romfs/Item/Param/Item.bin' --indoor 'path/to/romfs/Item/Param/ItemIndoor.bin' --vapecord refs/Vapecord-ACNL-Plugin
~~~

The game input can be a matching update or its extracted executable. These checks complement the [Azahar tests](docs/test.md).

## Build on Windows

Use PowerShell 7, Python 3, Git for Windows and devkitPro under C:\devkitPro with devkitARM, libctru, 3gxtool and [VapeCord's CTRPF fork](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin#build-on-windows). Use a dedicated checkout under refs. The script regenerates its Makefile, src/main.cpp, src/platform/ctrpf/Plugin_Patches.cpp, localization and overlay files. It temporarily maps the project to Q to handle spaces in its path. Pass -Drive R if Q is occupied.

~~~powershell
git clone https://github.com/RedShyGuy/Vapecord-ACNL-Plugin.git refs/Vapecord-ACNL-Plugin
git -C refs/Vapecord-ACNL-Plugin checkout 31257966100051f3ae134f6dea3786f400d310d2
./build.ps1
~~~

The local output is **local/PlaceAnything.3gx**. Building leaves Azahar untouched. The plugin includes the pinned VapeCord menu. Other custom add-ons such as PWP Swapper are absent. The [upstream license](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/blob/31257966100051f3ae134f6dea3786f400d310d2/LICENSE.md) applies to VapeCord. Keep game code, save files, reference checkouts and builds out of commits.
