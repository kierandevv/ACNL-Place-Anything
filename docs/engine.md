# Engine findings

Current storage and loading behaviour is documented in [Phase 2](streaming.md). Earlier trials below describe the limits at the time of each test.

## Villager navigation

In the EUR Welcome amiibo 1.5 test town, a cushion at (38,33) blocked the character's body. The game kept requesting (1296,1072) while the character stayed at (1200.5,1072). The placement check only protected the villager's current tile. It had no effect on later walks.

The [walk update](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Npc/dNpcAction.cpp) copies the requested destination into a temporary target every update. The [movement routine](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Npc/dNpcMove.cpp) uses that target for the next step. In the European Welcome amiibo executable, the guarded call at `0x6E9E4C` first checks arrival against the original goal at `0x75D8C4`. For a blocked walk the plugin changes only the temporary X/Z and refreshes the heading with `0x60E50C`. Normal steering, walking speed, animation and collision remain in the game. Intermediate corners do not signal arrival. A blocked destination ends the walk at the closest reachable tile centre in the search window and allows the next action. After 90 updates without a unit of progress the walk can also yield.

[Navigation code](../core/navigation.hpp) runs in the offline town. Clear segments require no terrain probes. The segment check expands rotated floor footprints by 15.5 world units, based on the observed stopping distance. Tabletop objects share their support's footprint. A blocked segment triggers a four-direction breadth-first search within seven tiles each way, with a [wider search for dense layouts](navigation.md) up to 17 tiles each way. Check ground, locked spots, structures, water and elevation along candidate paths. Cache each tile check during that search and retain only turns and endpoints. Longer journeys can extend from the window edge. A sealed route can end early. The algorithm cannot create a way out of an enclosure.

The shared search and 16 cached routes fit within 5 KiB, verified at compile time in [the host test](../core/navigation_test.cpp). No heap allocations or persistent save data are added. Cached routes use actor addresses as identity keys only. Publishing or retiring an actor, starting or finishing a floor move or pickup, or resetting the room invalidates the routes. The host suite covers revision changes, rotation, edge tiles, a sealed barrier, a terrain detour, long crossings and a stall. Scripted actions outside the walking routine are out of scope for this hook.

### Controlled walking tests

R255 reproduced the obstruction. R256 checked both directions and R257 repeated the comparison with the final route cache in a muted EUR Welcome amiibo 1.5 Azahar copy. The diagnostic driver selected a walking actor, set its starting coordinates and requested a native walk toward a fixed goal. These controls are absent from the normal plugin. The trace sampled positions every four movement updates. Counts below are the first observed samples, not timings or a hardware benchmark.

| R257 case | Observation |
|---|---|
| Steering off, (1168,1072) to (1296,1072) | Still trying to move at X 1200.5 on update 333 |
| Same crossing with steering | Passed via Z 1040, arrived by update 221 |
| Reverse crossing | Reached the west side by update 225 |
| Goal at cushion centre | Stopped beside the cushion, interruptible at 41, idle at 101 |
| Clear parallel route | Direct target throughout the crossing, arrived by 149 |
| Alpine dresser, (1360,816) to (1488,816) | Passed via Z 784, arrived by 221 |
| Off-centre and diagonal | Reached (1296,1082) by 253 and (1296,1104) by 221 |
| Stream away mid-walk and return | Active count 24 to 0 to 24, all 128 records backed throughout. Resumed the direct route on unload and passed around the restored cushion on the reverse walk by 221 |

The driver can request another walk after an idle transition. Only the first arrival or release is scored. [Manual follow-up](test.md#villagers-and-furniture) covers unscripted schedules, moving obstructions and physical hardware.

## Furniture handling audio

R258 compared a native house fan with a village cushion on a copy of the EUR Welcome amiibo town in Azahar. The house turn wrapper calls the audio object's method at slot 0x30 after the state 3 transition. The outdoor code entered state 3 directly and skipped that call. Slide states 4 and 5 already dispatch a sound through the actor. On the test path the village selected soil and the house selected floor. Starting another slide sound on top would double the event.

The disappearing model and the rustle belong to different sources. In the house the furniture handle started 0x01000951 on entry to state 6. The player later started 0x01000557. Outdoors the player cue was missing. The indoor action in ModuleIndoor checks animation frame 20 for clip 37 and 22 for clip 166. The field adapter arms a single player cue after a successful pocket transfer and checks the player, action, clip and frame before dispatch. No change to inventory layout or audio heap size.

### Sound verification

The R259 diagnostic build recorded archive setup calls at EUR WA 0x4C0730. It also read the four player handles and both furniture handles, checking the live sound ID at +0xB0. This caught two errors that a push-only test missed. Pull has its own material lookup at 0x571554, separate from push at 0x57171C. The first rustle request was one update early because the field callback sees the counter after the player update. Both sites now retain the native material resolver for untracked objects. The outdoor choice is the ordinary house floor used in this comparison, independent of the town surface.

| Action | Native cue | Outdoor trigger |
|---|---|---|
| Grab, hold, release | No dedicated request in the fan trace | No extra sound |
| Turn | 0x010007DA | Once on a successful state 3 transition |
| Push or pull | 0x010007D8 | Native state 4 or 5 material lookup |
| Blocked push | 0x01000396 | Reject the movement once per direction |
| Independent tabletop slide | 0x010007D8 | Dispatch from the child on successful movement |
| Shrink | 0x01000951 | Existing state 6 on the furniture |
| Pocket | 0x01000557 | Player sound function at 0x68D724 |

The tabletop controls extend the native movement system. A slide on a table uses the same cue as a floor slide. The ordinary grip comparison ran through actions 98 and 99 without any additional grab or release sound request. Keep switch and instrument sounds tied to the interaction that triggers them. No test recorder, forced input or replacement sound assets are included in the normal build.

### R260 paired results

Muted Azahar, European Welcome amiibo 1.5, disposable town. The numbers are archive request ticks in this run. A live handle was present on the expected source at the following sample for each successful movement and pickup cue.

| Item and scene | Turn | Push | Pull | Shrink → pocket | First player handle frame |
|---|---|---|---|---|---|
| Paper tiger 2BA3 inside | 2011 | 2265 | 2179 | 2324 → 2344 | 21 |
| Paper tiger 2BA3 outside | 6165 | 6249 | 6337 | 6400 → 6420 | 21 |
| Cushion 2D42 outside | 3415 | 3499 | 3673 | 3796 → 3816 | 21 |
| Desktop TV 2F28 on ranch table inside | — | — | — | 2869 → 2888 | 23 |
| Desktop TV 2F28 on ranch table outside | 4809 | 4889 | 5051 | 5109 → 5128 | 23 |

The first TV shrink handle appeared on frame 4 in both scenes. The blocked paper tiger push indoors (2093), blocked cushion push outside (3585) and invalid tabletop push (4971) produced one system error each. No slide accompanied those errors. A refused pickup with full pockets produced neither successful pickup cue. Clearing a test pocket allowed the cushion pickup. The tests used a single Y press per attempt.

These tests establish dispatch, cue identity and pickup timing for the sampled actions. Hardware audibility, final volume, stereo balance and other flooring materials require separate listening checks. [Repeat the tests](test.md#handling-sounds).

## Evidence and limits

**S1, source.** [ACNL decompilation cee95bb](https://github.com/RedShyGuy/acnl-decomp/tree/cee95bb59b3a96955e5037a191bf8f6a3c5cb728) targets USA 1.5. See [BsFtrMgr](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr.cpp), [placement menu](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsMenuItem.cpp#L2668-L2688) and [chair stubs](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Ac/dAcFtrChair.cpp). The indoor path finds a place, requests an actor and clears the inventory slot. Reusing the last step prematurely could lose an item. The prototype skips it.

**E1, static ARM analysis.** Capstone 5.0.9 on the locally installed EUR WA update. Run tools/verify.py against the raw uncompressed .code or the local readable update container. SHA-256 of .code is b8093e0e6f13c6b37e7c42f6daf50b4d385e63e12e3c6ef1fb3a0de9684a59cc. The version string is Ver. 1.5. The separate cartridge dump failed this match. No game bytes are needed in the repository.

| Meaning inferred from S1 and E1 | EUR virtual address | Evidence |
|---|---|---|
| Stage byte | 0x95733A | 0x2F73AC loads byte at base + 2 |
| Capacity table | 0x88919C | 0x5B6528 indexes words by stage. Village 38, first home 48 |
| Furniture singleton | 0x94F320 | 0x68FFCC loads base, then reads +4. Initialization stores at +4 at 0x690624 |
| Work pool | 0x98AF24 | 0x690270 loads pool for 0x693BAC. Size, count and buffer are consecutive words |
| Furniture pointer table | 0x9C7A14 | 0x4E9718 returns base. 0x745214 counts nonzero pointers and subtracts from capped capacity |
| Manager update | 0x693838 | Walks flying item range +0x410 to +0x4A0. Matches USA Calc structure |
| Furniture factory | 0x68FFC4 | Reads placement type +8, checks stage and capacity, selects process via item field +0x11 and calls 0x57B50C |
| Inventory call site | 0x1A01AC | Direct branch with link to factory. USA factory is 0x690F8C. No global region delta assumed |

The actor table contains 40 size words at 0x846E3C. The largest is 2,936 bytes, rounded to 2,944. At the table limit of 38 the work pool would occupy 111,872 bytes. The table specifies a limit, and does not allocate memory. See the village experiment below for the revised budget.

## Inventory integration

The previous lab build produced no visible chair when the tester pressed A. There was no trace establishing whether the callback, manager update or factory ran. The new build removes that menu and deferred request. It hooks the normal single-player inventory path automatically.

In [BsMenuItem](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsMenuItem.cpp), BuildChoices picks the labels, State_SelectWait maps secondary action 42 to PutDown with a flag, and Action_PutDown selects throwing or displaying. E1 confirms the following EUR sites.

| Site | Function in the prototype |
|---|---|
| 0x19C07C | Call the original two-choice predicate. For eligible single-cell furniture in the offline village, ask the game to build both rows. |
| 0x19C490 | Copy a 32-byte choice before SetItem. For that outdoor menu only, pair label 22 (Display) with secondary action 42, and replace label 49 with 15 (Put on Ground) using action 0. Preserve Cancel. |
| 0x19EE88 | Observe the native action 42 conversion and flag at menu offset 0x1E9C. This site is checked, not overwritten. |
| 0x19ADE0 | Intercept PutDown. Pass normal actions through. For the secondary outdoor choice re-read slot +0xCC through the item window +0x1EC0 and check item identity before requesting an actor. |
| 0x8166C4 | Return to the native main inventory state with the member function pair at 0x84A3DC. |

The preview follows the game's 16 near offsets and faces the piece back toward the player. It keeps the selected item word and uses ground layer zero. It bypasses the indoor inventory-clear step. The game thread sends result codes to a plugin callback for HUD and SD logging. Slot counts are sampled at placement only. The prototype has no retries after calling the factory.

**Unknowns.** A returned pointer can precede initialization. The game may require a field entry or indoor module to render or interact. Map item clearance cannot establish walkability, and map writes by the game itself have not been ruled out. The experiment limits exposure to a single actor request per boot. Confirm the menu and native dispatch on Azahar before expanding coverage.

## Village startup experiment

**R1, tester observation.** The first pocket build showed Display and reached the pool guard for a paper tiger (2BA3) and common bed (2C81). Both log lines had 0/0 slots and a zero block size. That version did not distinguish missing pointers from read failures. It never called the actor factory on those attempts. The bed reaching this guard also means the shape filter alone cannot guarantee a one-cell footprint. Keep testing to known small items.

**S2, stage definitions.** The [village list](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/stage/stage_Data.cpp#L2187-L2203) omits the furniture manager. Both [outdoor campground lists](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/stage/stage_Data.cpp#L2282-L2305) include it between the outdoor view manager and structure manager. Their module lists request Ftr. A missing initialization path explains R1, subject to a new runtime test.

**EUR changes.** Call sites are checked before hooking. The plugin leaves the original stage table intact.

* At 0x6A4944 the module loader receives a copy of village info with the campground's Ftr module list. This requests loading. It does not prove the module loaded.
* At 0x5B4778 the offline village build runs four synchronous commands. Preserve the player command, run the outdoor view manager, run the campground's process 238 with zero argument, then run all 14 remaining village entries. The native stage owns initialization and teardown. The test rejects a changed process layout.
* At 0x690268 the manager requests two blocks only in the extended village. The nominal 38-entry pointer table is unchanged. The plugin permits a single request with an empty table. Two work blocks take 5,888 bytes. Two model banks request 192,000 bytes and the common heap requests 35,840 bytes. Graphics banks, module code, TV resources, allocator overhead and other allocations are additional. Actual free memory and frame time remain unknown.
* At 0x68FA38 the initial furniture scan gets a null field in the extended village. This avoids interpreting dropped objects as furnishings. Other field users and indoor initialization keep their normal lookup.

The test reached manager setup. See R2 for the subsequent crash. Use only the offline emulator. Stage loading runs before any placement request, so a failure at the town loading screen is relevant even if pockets never open.

## Desktop TV crash and module loading

**R2, Azahar EUR WA 1.5.** Display available logged item 2F28 and setup 0F. That mask only established that four hooks ran. The loader log showed ModuleFtr unloading after player selection. Outdoor, Village, RealVillage, Winter, EventNpc, FsInsAward and Kappei loaded without a subsequent ModuleFtr load. The crash stack included the return address 0x690074 from the actor factory. The manager and buffer values on the menu line were sampled before placement and cannot diagnose this crash.

**E2, static reconstruction.** The update's static.crs assigns the literal at 0x7F2008 to ModuleFtr segment 1 offset 0x7CCC plus 8. The constructor for process 201 at 0x7F1FA0 reads this literal at 0x7F1FC4. The observed table address 0x7B1C70 equals the unresolved stub 0x7B1C68 plus 8. The game read the method at offset 8 from that table. The word at 0x7B1C78 is 0xE1A04000, exactly the invalid PC and R3 reported after BLX R3 at 0x5206A0. Use the matching updated static.crs for this comparison. The original cartridge has different relocations.

**Previous experiment, superseded.** The module request alone did not establish linkage. Before extending village processes and again before calling the factory, check that the TV import has the expected relocated alignment and a readable plausible method. This is one sentinel for the entire module. It cannot guarantee that all furniture dependencies resolve. If it fails, skip the preview and keep the item.

Heap pressure is a hypothesis. The default DLL heap is 0x1B8000 bytes. ModuleFtr's file size is 0x48000. At the village loader call 0x6A4C84 only the Ftr file request may use the stage heap. Require a 4096-byte aligned allocation request and a largest allocatable block of at least the file size plus 1 MiB. The latter is a provisional margin. Keep the native loader for file reads, relocation and release. Check stage memory lifetime, graphics memory, transition behavior and repeated loads before any hardware trial.

## Native module memory experiment

**R3, EUR WA Azahar.** Both the desktop TV and fan reported setup 41, route 2 and TV 007B1C70. The guard skipped creation. The largest aligned block in DLLHeap was 0x400A8, which is 32,600 bytes short of the 0x48000 file. StageHeap had 0xD37534 bytes available, but the link remained unresolved. The log did not identify the exact loader failure. At 0x34BC84 the loader calculates its mapping relative to the normal memory block beginning at 0x08000000. This is a reason to keep the file in the native heap.

**Current test.** The EUR WA emulator plugin uses the pre-start callback and checks both heap pointers are still null. The startup code at 0x100048 loads the DLL size in units of 0x8000. The NetHeap literal is at 0x1000BC. The plugin first verifies the smaller network setting, then adjusts the module setting. It restores the network setting if the module instruction stays unchanged. All changes are in process memory. The previous stage-buffer redirect is removed.

| Reservation | Original | Experiment |
|---|---|---|
| DLLHeap | 0x1B8000 | 0x1C8000 |
| NetHeap | 0x215800 | 0x205800 |
| NoDevice root | 0x3CD800 | 0x3CD800 |

The revised split applies throughout the process, including the title screen. It does not guarantee that every module will link or that background network services have enough memory. The guard remains enabled. Test offline only. Validate menu startup, room transitions, free blocks and normal play before considering a hardware port. Host tests in core/module_test.cpp check arithmetic, the failed-write path, pre-existing heap pointers, repeat attempts and the previous invalid TV reference.

## Shadow and collision without a visible TV

**R4, EUR WA Azahar.** ModuleFtr loaded in the village at 0x00C73000. The pocket log recorded setup 0F, route 3, TV 00C9DCD4 and method 006E423C. The factory returned a pointer for 2F28. The tester could move, saw a shadow and reported collision, but the TV itself was invisible. The 0/2 count is sampled before the factory call. These observations establish neither successful model submission nor a working TV interaction.

**R5 render experiment.** The base furniture draw method calls the position helper at 0x57510C before testing visibility. The normal ground model path sets scale at 0x56EE04 and then adds the node to the scene. A separate shadow call at 0x575154 follows. A shadow therefore does not prove the model rendered. The matrix update at 0x570578 supplies a 3 by 4 matrix with translation at indices 3, 7 and 11. The plugin tracks only the returned preview actor, checks its item word and clears the reference on module transitions.

For the flat-ground test the plugin compares the native target tile height with the player's height at placement. If those agree within four units and the model is between 4 and 128 units below the ground, only the matrix copy sent to the model is raised. After 30 scale submissions the preview uses unit scale if all three components are between zero and 0.01. Neither adjustment changes the actor position, collision or saved map. R6 removes both adjustments.

### R6 — Outdoor world curvature

The R5 desktop TV trace reached 77 matrix updates and 76 scale and draw calls. All three scale factors were 1.0. Ground, player and model Y were 112. Neither correction ran. In a second run on a copy of the town, the TV appeared in scene 0's model array with both meshes enabled. Its local and world matrices still placed the pivot at (2480, 112, 1776). A nearby character's world matrix placed it around (2476, -469, -213). The two models were using different coordinate systems.

The village renders on a curve. Furniture takes the ordinary flat path at 0x750A98 because the village lacks the auto-camp flag. The alternate path calls the camera-relative matrix builder at 0x750AC8. See [dWorldCurve.h](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Other/dWorldCurve.h) for the reference declarations. The EUR WA 1.5 function at 0x52D988 calls 0x52D8E0 to get the projected position and ground tilt. The shadow is submitted separately and physics uses the flat field coordinates, explaining the visible shadow and solid obstacle.

At 0x570578 the plugin now passes the flat pivot to 0x52D988 with zero yaw. It multiplies the returned 3 by 3 basis by the original basis and uses the returned translation exactly once. This preserves the model's orientation and follows the camera on each matrix update. Only the tracked actor and matching item during village setup 0F qualify. No global stage change, extra model, per-frame allocation or physics edit is needed. Other revisions need their own verified addresses. The host regression covers a turned object on tilted ground and an unchanged flat frame.

**Observed result, Azahar 2127.1, EUR WA 1.5.** On a copy of the same town, Display on desktop TV 2F28 produced a visible casing and stand on the snow. The model remained visible after walking and reopening pockets. This run used a different tile. The pivot (2480, 112, 1808) became (2480, -415.18, -258.14) in scene space. The three samples recorded 8, 31 and 77 matrix updates. A second request correctly hit the one-preview limit. TV power, other furniture, transitions and hardware remain unverified.

### R7 — Display versus default spawn

R6 sent type 0, the default used for existing furnishings. The reference [BsFtrMgr::CheckPlace](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr.cpp) selects type 1 for normal Display. R7 sends type 1 at byte 8 of each request. The game handles the effect. The EUR actor starts its scale at zero at 0x571C40 and calls ThrowItem at 0x571D50. This does not establish that player movement, sound or timing matches the indoor action.

The native throw uses a fixed starting height of 16 even when village ground is at 112. At 0x571D50 the plugin identifies the preview by its actor and item, finds the first empty flight record and calls the original function. In the matching new record only, it adds player ground height to the origin and subtracts that height divided by 20 from vertical velocity. After 20 steps those changes cancel. Gravity, horizontal speed and the landing point stay native. The plugin checks the manager, item, launch height, timer and executable profile. Each record is 48 bytes starting at manager + 0x410. No extra flying actors are allocated by the plugin.

R6 also set a global attempted flag and reserved the second block as headroom. This explains why selecting another piece failed while the first stayed in pockets. R7 uses both allocated blocks, with separate stable factory arguments, actor references, tile reservations and render logs. A refused factory call releases its reservation. A module transition clears tracking. The budget remains two 2,944-byte work blocks and two model banks. Using both can raise actual resource use. No real hardware measurements yet.

**Ownership remains provisional.** Matching a slot and item word prevents a simple repeat from the same pocket. Moving the item to another pocket can bypass this check. Avoid rearranging or dropping test items. The native indoor inventory clear and icon refresh follow creation in BsMenuItem::PlaceFurniture. Outside, actor creation can fail after the factory returns and room changes discard previews. Removing the inventory copy now would risk losing it. See the [pickup and recovery requirements](plan.md).

**First R7 test.** The tester confirmed the placement animation. The green leaf and then the TV were visible. TV interaction, pickup, grabbing and rotation did not work. Flight stayed at 0 despite visible animation. The revised hook also checks for a throw during the factory call, before the actor pointer is available, by matching the pending item and the target address at actor + 0x794. This first run did not confirm the launch height adjustment.

### Facing and target tile

Facing north with the TV immediately south, a pine chair request reported a blocked tile at 1/2 occupancy. VapeCord GetRotation reads player + 0x2C (X rotation). EUR indoor FindPlaceOfPlayer at 0x691264 looks up the local player with 0x5C2EE4(4, 0), reads yaw at +0x2E and takes position from +0x14. The updated plugin uses those same fields and the ToUnit routine at 0x316FAC. The top four yaw bits index the indoor near-tile offsets. The plugin uses only the first candidate and rejects a blocked tile. It does not search behind the player. The host test checks both ends of all sixteen sectors.

**R7 retest on Azahar 2127.1.** After the yaw fix, desktop TV 2F28 at yaw 0x7BCC went from player tile (77,55) to (77,54), one tile north. Green lamp 2A28 at yaw 0x30A8 went from (78,53) to (79,53), one tile east. Both showed flight 2 and were visible together. The second actor was 2,944 bytes after the first. The third request, 2BA3, stopped at 2/2. The lamp looked lit. Switching it on or off remains unverified.

### Player actions outdoors

In the [reference player code](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Ac/dAcPlayerAction.cpp), TryStartPickUp searches for furniture in a private room. TryStartPressAction handles outdoor actions separately, and TryStartMoveFtr checks the indoor flag. SearchFtrAtUnit also checks distance, tile, layer, reachability and, for directional furniture, which side the player approaches. A solid actor alone cannot satisfy these checks.

The [player action declarations](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Ac/dAcPlayer.h) place pickup, movement, turn and high switch handlers in ModuleIndoor. The village loads ModuleFtr for models. Before dispatching any action, verify that its handler exists in the current scene and that it will not write indoor room data. Preserve ordinary village input when no tracked piece is in range. For a borrowed preview, test removal without an inventory grant first.

In the copied EUR WA test town, the Azahar loader log recorded ModuleIndoor unloading before ModuleFtr loaded in the village. The pre-placement DLL heap sample was 0x70A8 bytes free in the largest aligned block. The earlier ModuleIndoor mapping spanned 0x81000 bytes. Budget and import checks are needed before attempting to load that module alongside village resources.

### R8 — Y pickup, slot reuse and temporary ownership

The outdoor branch of TryStartPickUp calls RequestPickUpAt at EUR 0x677D5C. Only a tracked piece on the adjacent facing tile of the local offline player is intercepted. Check-only queries do not change state. Other requests go to the original 0x66055C. The plugin checks registration in the actor table, matching item, process state and at least 30 matrix updates. It asks Process::StopSelf at 0x51FBA4 to retire the actor, as FtrPreview::Hide does at 0x69160C. The game owns finalization. Placement rejects inconsistent active counts during cleanup. Pickup is immediate and has no dedicated pickup animation.

The player pointer from 0x2FBAC8 has pockets at +0x6BD0 and 180 regular dresser entries at +0x92F0. Each entry holds the full 32-bit item. Display requires a default appearance and an unchanged pocket. After a nonzero factory return, the plugin rechecks both slots, moves the word to the last empty dresser entry and calls UpdateIcon at 0x26DBFC. A failed transfer requests actor cleanup. A factory return does not confirm that asynchronous loading succeeded. If loading fails later, the item is recoverable from the dresser.

Y checks owner and dresser contents before returning the piece, preferring the original pocket. Full pockets reject pickup. A hook at 0x691228 in manager finalization attempts to return the remaining items before module teardown. Full pockets or a changed player leave them in storage. There is no separate save file and no address retained across stage loads. Do not use external inventory edits. Saving while objects are out, interrupted transitions, dresser access from outside and multiplayer remain unverified.

**Azahar 2127.1, copied EUR WA town.** The first Y test stopped TV 2F28 and pine chair 2BC7 reused the same block and tile (65,68). With transfer enabled, the TV icon disappeared after the landing animation. After Y, the same pocket again identified desktop TV. A second Display emptied it again. Entering the house restored the TV and its ordinary indoor Display and Quit menu. This run used a local touch-to-button test adapter. The distributed source contains no test controls.

### R9 — native A interactions and allocation measurements

In the EUR WA outdoor player action path, intercept the call at 0x67BA58. Delegate to 0x68988C for unrelated input. A and Y share the same facing, player, registration, item, process and landing checks. A check-only query must never toggle an item. The actual press resolves virtual method +0x98 from a recognized relocated ModuleFtr table and checks the implementation before dispatch. The actor stores its state at +0x834. Unknown tables and methods receive no calls from the plugin.

| Test item | Table and method relative to ModuleFtr | Azahar observation |
|---|---|---|
| Desktop TV | 0x2ACD4 and 0x1C954 | A changed 0 to 1. A screen change alone does not establish working scheduled broadcasts or sound. |
| Green lamp | 0x2B764 and 0x1E434 | A changed 1 to 0 and back to 1. The shade appeared bright in both states. Outdoor light emission needs investigation. |
| Fan | 0x26E08 and 0x684C | Switch2 has a third state. Its update at +0x69F4 reduces the speed and returns to state 0. Ignore additional presses during spin-down. |

With two slots reserved, the green lamp alone gave a largest aligned stage block of 0x3B5A4 bytes and a mean model update interval of 33,424 microseconds. Adding the fan gave 0x3B5A4 and 33,425 microseconds. The timer spans 59 intervals on the emulated system clock. It measures model updates, not host rendering cost. A sample of zero means unavailable. The stage heap has already reserved the banks by placement time. Each extra slot needs a 2,944-byte work block and a model bank configured for 96,000 bytes plus graphics resources. The largest block is not total free memory or a VRAM measurement.

**Three-slot trial, copied town in Azahar 2127.1.** The fan, pine chair and desktop TV rendered together. Fan state went from 1 to 2, settled at 0 and restarted at 1. Its oscillation stopped and resumed. TV state changed from 0 to 1 and back to 0. A fourth Display left the green lamp in pockets. Y returned the TV, then the lamp occupied the same tile and actor block while the other two pieces remained visible. The largest sampled block fell by 102,400 bytes to 0x225A4. The TV and replacement lamp each averaged 33,424 microseconds between model updates. Keep the limit at three pending more memory and transition tests. No hardware conclusion follows from this test.

### R10 — pine chair experiment

The outdoor A hook can request PlayerStartFtrChairSitdownPrepare (EUR 0x5C4E40) with front entry, furniture mode and the seat yaw. That wrapper checks the local player pose and swimming flag and calls 0x67E948 for action 121. Use the game action for the animation and stand-up checks. Restrict this first test to pine chair 2BC7 and direct front access.

The game adds the reach at 0x94DF14 along the forward axis and then takes seven units off for outdoor furniture. The reference position is calculated from the tile center and this displacement. The first attempt logged reach 31 and seat height zero from 0x768CE4. SetChairDistAt uses the default height 16 when no seat height is available. The test now allows this fallback on the pine chair.

The first completed sit landed facing the chair back. EndFtrChairSitdown adds 0x8000 to the input yaw on front entry. Pass the approach yaw, opposite the direction the furniture faces, and calculate the reference point toward the player. Host tests check both the final center and yaw in all four directions.

**Azahar result.** Placed the chair east of the player. A from the west produced a seated player facing west, then westward stick input stood the player up. Walking east into the front of the chair seated the player again without another A request. After standing again, Y returned the chair to the original pocket and the menu identified it as pine chair. Put on Ground dropped an ordinary leaf and normal pickup removed it. Check other directions, heights and side entry separately.

**Build isolation.** An incremental build reused the local test object because copying a source file preserves its modification time. The normal script now refreshes the overlay timestamp and checks ELF symbols before packaging. Verify that the outdoor entry point exists and test input handlers are absent. The regular plugin was rebuilt and its installed hash verified separately from the emulator test build.

### R11 — testing turn input

AcPlayer::UpdateInput at 0x68CF20 populates the latest stamp at +0x90C. The held A bit is 0x40 at +0x91B and relative direction is at +0x91C. Limit input capture to an A request targeting a registered and landed object. A release before eight further input updates is a tap. A longer hold selects a gesture and consumes at most one direction before release.

The actor's state selector at 0x570420 dispatches state 3 to 0x571044 and 0x56FD70. The native update approaches the target yaw at +0x608, writes yaw at +0x2E and returns to state 2. The first trial is limited to a single occupied cell. The native player MOVE_FTR handlers are in ModuleIndoor and remain unavailable in town.

The native indoor move check asks for a supported room at 0x4E0750. The outdoor trial validates a single cardinal step using map occupancy, locked spots, other tracked pieces, ground validity and matching height at five points. State 4 takes a target vector at +0x5FC and movement yaw at +0x608. Its start at 0x5715FC registers the displacement and its update at 0x570EF8 commits the final actor position. The initial trial disabled pulling until the retreat could be checked.

The initial push trial rejected ordinary ground. The routine labeled IsValidGroundPosition is used by TryStartGoSwim and requires surface category 2. For land, reject nonzero height-offset categories using 0x6C82C0 and compare terrain heights using 0x6C57C0. This check alone does not account for moving villagers or an entire building footprint.

**EUR WA Azahar.** With the pine chair south of the player, four successive side gestures turned the same chair through all four orientations. A tap then seated the player and the stick stood them up. In a separate trial, the chair started at (65,68). Three southward pushes moved it through Z coordinates 2192, 2224, 2256 and 2288 with a quarter turn after the first push. The next attempt at the cliff found ground height 32 against the chair height of 112 and stopped. Y successfully returned the chair at (65,71). The native furniture moves. Player grab and pull animations remain unimplemented.

**Pull and input regression.** A turn temporarily takes the actor out of idle. Ending input capture at that point allowed the stick to move the player sideways. The corrected hook consumes the turn until release. For a pull it checks space behind the player and lets normal walking move them clear. Require 28 to under 48 world units along the retreat axis from the center of the vacated tile, within 14 units of the centerline. Recheck the destination, cancel on early release or after 30 updates, and use the same one-tile slide. The player turns away to walk, so face the furniture again afterward.

In the copied town the desktop TV turned twice without sideways player movement. A changed 0 to 1. The TV slid from Z 2192 to 2224, then returned to 2192 after the northward retreat. The screen stayed dark apart from a change in brightness. A changed 1 to 0 and Y returned the item. Display now uses the same surface and height checks as slides. A changed dresser item blocks additional placements.

### TV playback investigation

A changed the desktop TV switch and its material, but no picture appeared. The copied town had no active TV manager instance at 0x95C3F8. The loaded flag, screen texture, animation and sampled image were all zero. In the house the active instance matched the furniture manager plus 0x4A0, the loaded flag was set and a receptor texture and pending program were present.

In the EUR build, FtrTvMgr::Load at 0x342EEC checks sound heaps 2 and 3 via 0x582FEC before loading even the picture. The village stage flags are 0x26. The sound heap creation branch at 0x611968 checks **all** bits of 0x200016, so the village skips that path. Changing the switch alone cannot start a program. A native sound pair requires two 0x20000-byte banks. The TV loader also requests two 0xC800-byte audio heaps and 0x6800 bytes for the receptor and program heaps. The measured largest remaining stage block cannot hold all of this.

### R12 scheduled broadcasts on EUR WA Azahar

The offline village requests the native sound extension from the existing network heap only when the usual stage condition declined it, the extension is absent, the revised DLL split is active and the largest aligned block is at least 0x180000. Keep the original branch result. The extension takes 384 KiB. Redirect only the two 50 KiB TV audio allocations at 0x343084 and 0x3430BC while that same extension is active, the parent is the stage heap and at least 0x110000 bytes remain before each request. This costs 484 KiB per village visit even without a placed TV. Stage teardown still belongs to the game. This memory arrangement is emulator-only. Device audio memory requirements and multiplayer remain untested.

In an isolated copy of the town, Friday shortly after midnight, program 0x0C played outdoors. The animated picture changed across frames. A turned off the picture and cleared the audio flag. Entering the house returned the desktop TV to its pocket. The largest aligned network block went from 0x1638B8 outdoors to 0x1DC8B8 indoors and back to 0x1638B8 on exit. The indoor extension used a different address. After a second Display and two turns, A played the program again and Y returned the playing TV to pockets. The audio flag cleared. No listening test was performed. These measurements cover one round trip. The temporary touch controls and per-second diagnostic logging are excluded from the normal build.

### R13 returning several pieces

A green lamp stayed outside when all 16 pockets were full and still accepted a switch request. After freeing only the last pocket, Y returned it there. The menu identified the green lamp and the 100 Bells occupying its original pocket were untouched.

On room exit an earlier piece with a blocked pocket could take the original pocket of a later one. Return all pieces with available original pockets first, then use remaining free slots. Keep unmatched items in the dresser. The host test checks every 16-slot occupancy combination with three distinct pieces, verifies existing items stay unchanged and counts each piece across pockets and dresser.

In the isolated emulator a test fixture filled unused dresser slots in memory, leaving two available. Paper tiger and desktop TV occupied both slots. Display on the pine chair reported **No empty dresser slot** and left the chair untouched. After 100 Bells occupied the tiger's pocket, house entry produced the bottom row 20AC, 2BC7, 2A28, 2C7B, 2F28, 2BA3. The TV retained its original slot, the tiger took the last pocket and the dresser had free space again. The indoor menu identified the paper tiger and its native Display still placed it on the floor. The fixture is excluded from normal builds.

### R14 paper tiger

For item 2BA3 the relocated table is ModuleFtr + 0x2709C and the state method is +0x6D18. A short tap requests state 1 from idle. The native update checks for animation completion and asks for state 0. The request at EUR 0x4E7A14 normally requires room flag 8, absent in town. This left the first experiment without a confirmed second activation.

Route the completion request directly to the validated actor method only for a tracked, active paper tiger in the offline village with both sentinel arguments. Leave other requests on the game's original path. The game still decides when the animation finishes. The isolated build logged two transitions from 0 to 1, each followed by a successful reset to 0. The head moved, Y returned the item and the desktop TV occupied the same tile afterward.

### Catalog baseline and broadcast transition

The local Item.bin contains 1,773 consecutive kind-5 entries in 29DF through 30CB. For this revision, start at item 2000 with 30-byte records. The EUR helpers at 0x748374 and 0x7481CC require a class from 1 through 0x55 at byte 17 and identify wall mounting from high nibble 4 or 5 at byte 25. R14 accepted shape 0 or 1 from the low nibble of byte 23 after that filter. R15 accepts only shape 0. Offsets here are decimal. These filters say nothing about model cost or whether an actor requires an indoor service. See tools/catalog.py for the hash and tools/test_catalog.py for synthetic cases.

After picking up the paper tiger, the desktop TV played program 0x0C on the same tile. Around 00:57 Friday it changed to 0x13 without input. The image changed from an animated cat to a presenter. The image samples continued changing, the audio flags changed from 0100 to 0101 and the largest aligned network block remained 0x1638B8.

At 01:00 the presenter gave way to program 0x06. The animation address changed and the largest network block was still 0x1638B8.

### R15 footprint correction

The search in BsFtrMgr::FindPlace checks one anchor for either shape 0 or shape 1. That is not the collision footprint. EUR FtrUnits at 0x4E8C84 obtains the shape from 0x3054E0. GetNum at 0x74541C reads byte +16 of the record selected from 0x952A08. The five counts are 1, 2, 4, 6 and 9. For shape 1, the second tile lies east, north, west or south of the anchor for rotations 0 through 3. The common bed 2C81 uses shape 1. Only shape 0 fits the current reservation, rotation and slide paths. This moves 388 entries out of the original 1,514 candidates. The executable verifier checks the five counts and host tests cover all 256 shape bytes.

**Azahar checks.** The common bed produced Large furniture pending with no slot used. A green chair 2A24 south of the player seated them facing north. A ranch chair 29EF east of the player seated them facing west. Both logged height 0 and reach 31, accepted a stick exit and returned via Y. The temporary test pockets existed only in the isolated emulator session, which closed without saving.

### Footprints and model centers

The registry uses the minimum corner. The game passes an anchor tile that may be anywhere in the rectangle. Convert the anchor again for each orientation before checking coverage. EUR GetCenter at 0x7452F0 averages the tile centers. On level ground the horizontal coordinates equal the sum of the minimum and exclusive maximum tile indices times 16 on each axis.

The optional host comparison passed all 20 layouts against the local executable, including the six-cell shape with a shifted anchor. A two-cell piece can move its center by half a tile on each axis during a quarter turn around its anchor. The current single-cell turn changes yaw only. Confirm how the native routine handles that displacement, terrain height and the area crossed during the turn before enabling it outdoors.

### R16 common bed trial

Allow shape 1 only for 2C81. Convert its anchor to a rectangle, check the player, map bounds, water and elevation across both tiles, then check occupancy, locked tiles and other placements. Keep the native anchor for the factory. Target either tile for pickup. Restrict slides and turns to single-cell records. The bed uses the game's own collision entry. A gives a hint to walk into its long side.

With the player facing south, the pillow at (65,68) and the foot at (64,68) gave a measured center of (2080,112,2192), matching the predicted midpoint. Y returned it from the pillow. On a second Display a push was blocked. Walking south into the long side laid the player down with their head at the pillow. Northward movement got them up beside the foot. Displaying a desktop TV at (64,68) failed and kept the TV. Y at that tile returned the bed. The same TV then occupied the freed tile, moved south one tile and came back after a pull. A bed request at (65,68) failed with the TV on only the second tile. The bed stayed in pockets. The final hint and explicit movement restriction were added after this run.

### R16 save and reload on a disposable town

The desktop TV started in pocket 14, with no other TV in regular storage. Display emptied that pocket. Save and continue removed the actor and put the TV back in pocket 14. After a second Display, Save and quit completed. Reloading through the title screen showed the original pocket labeled desktop TV and the outdoor space clear. The isolated test adapter supplied Start through VapeCord's controller check. Saving used the game's own menu. The normal build excludes the adapter.

The two files differed. Both passed all eight player checksums. Across all four residents the 80 pocket bytes and 720 regular dresser bytes per resident were unchanged. The last dresser slot was empty again. This demonstrates recovery for a single item with space available. It also confirms the R16 unload logic removed temporary placements on both save paths. A persistence implementation needs to remember placement separately and reconcile it with the actual saved inventory before creating any actor. Never create a new copy based only on a stale record.

### R17 outdoor storage and the save crash

Display reserves the actual item in the resident's regular dresser. Scene teardown discards actor handles. Returning to the village recreates eligible pieces without replaying the placement throw. The plugin checks each recorded slot against the full item word. A missing record cannot create an inventory item. Identical replacements in the same slot cannot be distinguished, so leave reserved slots alone.

The first R17 build intercepted the virtual save step at 0x608FF4. Saving crashed on the game thread with PC and R1 equal to 0xE3500000, the ARM instruction for comparing R0 to zero. The isolated town reproduced this with TV audio off. The game had committed the dresser changes before the plugin could write its layout. Avoid intercepting that short dispatch stub. The corrected EUR WA 1.5 build hooks the direct call at 0x60908C in Step_MinimumWait after commit, writes changed records and calls the original Next at 0x81C180.

The two 46-byte files alternate by generation. Each contains a version, a town and resident key, a generation, three ten-byte records and a checksum. A record stores the item word, tile, rotation, original pocket, dresser slot and height. Writes are synchronous and read back. A valid older file can survive an interrupted write. The town and layout are separate writes, so an interruption can still leave newer dresser contents than the layout. Check the dresser first. Preserve both files with the matching town backup.

On an isolated EUR WA 1.5 town, generation 1 contained a desktop TV at (65,69) with rotation 3. Display placed a pine chair at (65,68). Save and continue wrote generation 2 and restored both actors at the same coordinates. Y returned the chair to pocket 11. Save and quit wrote generation 3 with only the TV, cleared dresser slot 178 and left the existing chair in slot 3 alone. All eight player checksums passed. The test adapter supplied inputs and logged state. The normal build excludes it.

A cold boot selected generation 3 over generation 2. Only the TV was restored. Entering the house (room 3) cleared the actor. On exit the game created a new TV actor at the same map coordinates, with matrix updates and no placement throw. This checks actor state through logs. Screen appearance and interaction after restoration still need a visual play test.

### R18 class dispatch and layout upgrade

Use the local 30-byte item record's class at decimal offset 17 and low shape nibble at 23. The one-cell gate includes 123 potential front seats (16, 19 and 20), 74 regular storage candidates (23–26) and 14 stereos (38–40). Forty class-35 beds use the tested two-cell geometry. These are test counts. They do not measure working items. Reject wall mounting before interpreting shape.

Version 2 retains 46 bytes and the previous generation scheme. The low two bits of the old rotation byte hold orientation. Bits 2–3 store 0 for the actor default, 1 for off and 2 for on. Version 1 accepts only unmodified rotations. Reapply persistent state to ready actors through validated methods. Skip the paper tiger and other transient events. A fan's coast-down requests off. Back up both generations before downgrading because the old build cannot read version 2.

### R19 service trials

The general VapeCord menu helper begins a talk pose. The first isolated kiddie wardrobe trial reached menu 3D and closed on B, but further actions failed. A raw request alone allowed Y afterward without a confirmed open menu. The next build pairs the standing talk pose with BsMenuMgr::OpenChest, waits for BsMenuMgr::IsIdle and requests rest only if the same resident is still in action 15. Check dresser ownership after closing the menu to avoid treating a drag as a withdrawal.

The combined trial held menu 3D for multiple updates with action 15. B dismissed it. Y then returned the kiddie wardrobe (2A44) to pockets. This confirms the open and close paths. A successful item transfer needs a separate check. The exotic chair (29E3) accepted a seating request and Y returned it after a stick exit. The fan (2C7B) went from 1 to 2, saved and continued, then accepted a transition from 0 to 1 after restoration.

### Native music

The [reference furniture manager](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr.cpp) gates the room music service on stage kind. The native audio selection screens belong to ModuleIndoor. Requesting those screens without that module would be unsafe.

Start the native room music service on demand when the sound extension exists and the largest aligned stage block is at least 24 KiB. The player object takes 1,944 bytes and the rhythm manager another 452 bytes before their dependencies. Use the actor table index as the sound source. Extend the music checks in Calc and EndFinalize only for the matching service instance. The game updates volume, tracking and playback. Let it destroy the service during furniture manager teardown.

In the muted test profile the robo stereo (2A5E) cycled two registered tracks at indices 0 and 3. Both reached state 7 with different live handles, volume scale 1 and distance gain 1. A third tap stopped playback. Starting again then picking up with Y also cleared the handle and object. Save and continue subsequently returned to town with no music instance. The test library was a fixture in a copied save. This does not verify speaker output or record registration.

### R20 wider placements and saved music

Check the facing tile first. For larger rectangles, search nearby anchors that still contain that tile and exclude the player. Check every covered cell and its terrain before reserving the rectangle. A failed search leaves the item in pockets. For a translation the origin and the entire stored footprint move by the same vector. Quarter turns that would need a new pivot require separate testing.

In the 46-byte version 2 layout each record stores rotation in bits 0–1 and power in bits 2–3 of byte 6. A one-based song selection shares the high nibbles of bytes 6 and 7. The low nibble of byte 7 is the pocket. Zero means silent. Only one source may have a song, and restoration requires a registered track on a stereo. This saves the selection, not the playback cursor.

### R21–R25 device memory and sound loading

The conga returned note numbers but the sound handle was null. In the test adapter StartSound returned 5 (missing sequence). Loading GROUP_HOUSE_EXT into the old network-backed heap failed with request state 4. The [archive loader](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/lib/nw/src/nw/snd/internal/snd_SoundArchiveLoader.cpp) requires device memory for wave data. Native playback needs both the bank and the sequence.

| EUR WA allocation | Stock | Device audio trial |
|---|---:|---:|
| Device memory | 0x31B8000 | 0x3324000 |
| Stage heap within device memory | 0xEB8000 | 0x1024000 |
| Non-device root | 0x3CD800 | 0x261800 |
| Module heap within root | 0x1B8000 | 0x1C8000 |
| Network heap within root | 0x215800 | 0x99800 |

The nested budgets balance. Startup transfers 0x16C000 between the root and device pools, with 0x10000 more inside the root for ModuleFtr. Check both device limits and both app-memory calculations before the first write. Reject late startup or mismatched words. The host test injects a failure at each write and verifies restoration. The stage now owns a 0x150000 extension and both original 0xC800 TV buffers. The old TV allocator hooks are gone. This remains emulator-only. Offline play is essential.

The first device-backed run loaded group 6 into heap 4 and loaded the conga sequence. The sound engine reported success twice and returned live handles for notes 8 and 4. A robo stereo was playing registered song 3. Entering the house destroyed the village player and used a different indoor instance. Leaving created a fresh village player with song 3, a new sound handle and distance gain responding to movement. The largest observed free network block was 0x708B8. This is a snapshot, not a worst-case bound.

The group has the conga bank but lacks sequences 626, 627 and 629. These total 45,152 bytes and belong to group 5. Requesting every dependency of a representative sound failed for two sequences. The next trial narrows the worker load flag to sequence only for those three IDs on the exact outdoor heap during setup. Other loads retain their original flags. Verify archive membership locally with the read-only command below.

~~~powershell
python tools/sound.py 'path/to/romfs/Sound/GardenSound.bcsar'
~~~

The sequence-only worker trial completed all three requests with state 3. The conga produced two further successful starts. Loading the shared sequences does not prove that every sound bank is available. In particular, the full dependency query for the fan remained false. Check its active sound object while running before marking the fan audible. Save and continue restored song 3. With the stereo and TV reloaded, the sampled stage block was 0x1F5A4 and the average update interval was about 33 ms.

### R26 and R27 movement

The ranch bed's anchor was (65,68). Its actor reported (2096,2192) in map space, while its model center was (2080,2192). The original single-tile guard rejected the difference. A slide now accepts either the exact center or the cell center at the recorded anchor. The native occupied count at actor +0x684 was two for the ranch bed and four for the exotic bed. Compare it with the reserved area before movement.

A south push moved the ranch bed model to (2080,2224). A pull targeted the vacated row and Y returned the item after the player faced it again. The four-cell exotic bed accepted four successive quarter turns and returned to pockets. A TV blocked placement when it occupied one of the four required cells. The rotated bed returned at (2112,2192) after a house visit. Save and quit then wrote generation 7 with all three pieces. A turn now validates the rectangle enclosing both footprints, including corner cells outside both endpoints. An unverified terrain sample, another piece or the player in that rectangle blocks the operation.

In the controller-free trial, the ranch bed originally covered (65,68) and (64,68). One turn shifted its model center from (2080,2192) to (2096,2208). A south push would have occupied the TV tile (65,70) and failed. A further turn placed the center at (2112,2192). The next turn would have crossed the player at (65,67) and failed without moving the model.

Using generated touch drags in menu 3D, the pine chair went from dresser index 3 to empty pocket 11. Swapping it with dresser index 4 put item 2C92 into that pocket. Reversing both drags restored all 16 pocket entries and all ten visible storage entries to their opening values. B closed storage and Y returned the wardrobe. The adapter and test inventory remain local.

### R27 cold boot and ownership check

After Save and quit, a clean boot selected generation 7 and restored the moved TV at (65,70), the robo stereo at (66,67) playing track 3 and the ranch bed at (65,68) with orientation 0. The bed center after reload was (2112,2192), matching the last successful turn. Picking it up and saving again left two records in generation 8.

For the reserved-slot test a disposable town had one empty dresser slot, index 9. A kiddie wardrobe from pocket 10 took that slot. A opened the wardrobe's regular storage, then a touch drag moved the wardrobe itself back into pocket 10. B closed the menu. The plugin removed the actor and left the TV and stereo running. Save and quit wrote generation 9 with only those two pieces. All eight player checksums passed. The wardrobe was present once in pocket 10, absent from the dresser, and index 9 held the empty marker.

### R28 song registration

The pocket selection process is available without ModuleIndoor. EUR WA 0x6D2DA0 takes a disabled-slot mask, menu 11 and the label for the confirmation button. Use the localized Register label. Exclude empty slots, wrapped items and non-records. See [registration](selector.md) for duplicate handling and the distinction between flags and wrapping. The native menu returns its result at 0x94FD3B and the selected pocket at 0x94FD35. After it closes, require the same local resident, standing talk pose and exact original item. Only a confirmed choice can set the corresponding library bit and remove one record. Cancellation must preserve every pocket. The 91 valid IDs run from 212B through 2185. The library spans three words at resident offset 0x8F9C.

In the original test before duplicate handling changed, the isolated resident started with an empty library and held 212B in pockets 10 and 12, and 212E in 13. Menu 11 enabled only those three slots. B cancelled with no change. Registering from pocket 12 left pocket 10 intact. The next menu masked the duplicate and enabled only pocket 13. Tapping the duplicate left no selection. Confirming 13 added track 3. Both songs reached the native playing state. After Save and quit the three library words were 9, 0 and 0. Pocket 10 retained 212B, pockets 12 and 13 were empty and all eight player checksums passed.

### R29 seating, sound handles and the larger sizes

The bench uses the contact tile. The exotic bench entered seated action 124 at (2096,2192) on the east half and (2064,2192) on the west half. Both returned to standing and Y recovered the bench. After a quarter turn, the polka-dot stool accepted an approach from its original side. The traces showed action 124 followed by standing action 6. The isolated process subsequently exited while idle. No exception was found in the emulator log or application crash events. Repeat that run before treating it as a stability pass.

Two zodiac rat activations each logged a transition from 0 to 1 on the same actor. Reuse the reset path only for tracked actors with the trigger vtable and method. No transient animation writes a power setting. The fan created loop handle 0x0100082A, cleared it while turning off with 0x0100082B and restarted it on the next tap. These are cue IDs. The furniture appearance cue 0x01000950 also had a live handle. This confirms sound creation, not the final mix at the speakers.

The sandbox occupied six cells. It reported actor position (2048,2208) for a model center of (2064,2208) when facing north. The anchor and center checks refused movement. The nine-cell giant teddy bear turned, moved from Z 2224 to 2256, accepted a pull and returned to pockets with Y.

## R30 — Distance streaming and layout migration

Keep three 2,944-byte native work blocks. The resident now has 24 independent placement records. A live actor refers to a record by index. Never interpret an actor index as a saved index. Every 12 accepted input updates, outside of menus and grabs, retire at most one ready actor beyond 11 tiles or request one nearby stored actor within eight. Measure the larger of absolute X and Z differences between the player and the anchor. Unloading never modifies pockets, the dresser or saved state. An active stereo stops before retirement and retains its saved selection. A new approach has to pass the normal storage, cell, terrain and actor-registration checks again.

Each new or moved anchor must have fewer than three other records within 19 tiles. This conservative limit prevents four overlapping working sets. An occupied spot can stay stored. Walking beyond 11 tiles and returning retries a terrain refusal. The player standing on a stored spot delays only that actor. The plugin checks inactive reservations against the dresser too. Other game systems can still move through or edit inactive terrain.

Version 3 occupies 256 bytes. It retains the 12-byte header, increases the 10-byte record count from three to 24 and puts the FNV-1a checksum at byte 252. Versions 1 and 2 must be exactly 46 bytes and retain the old checksum position. Load without rewriting. A normal dirty save writes the next generation and reads it back. Older builds cannot interpret a version 3 file. Back up the town and sidecars together.

In muted EUR WA Azahar, the sandbox at (65,69) survived Save and Continue. Walking north unloaded it. A fan at (59,46) reused the same native block. Walking back unloaded the fan and restored the sandbox. A polka-dot stool at (59,68) and zodiac rat at (62,68) filled the two free blocks. Save and Quit wrote generation 6 with four separate reservations. The read-only checker confirmed the full item words and eight player checksums. Cold boot restored three local models. Going north restored only the fan, with a live loop handle for cue 0x0100082A.

Three additional south and north round trips restored the same three local items and the distant fan. At the sampled model callbacks the largest free stage block remained 0x1F5A4. The audio object addresses advanced during the run. This short test does not establish long-term audio pool reuse. It also does not measure device performance or exclude fragmentation.

## R31–32 — Rebuilding rotated six-cell pieces

A sandbox at anchor (65,69), turn 2, had model center (2096,2208) and actor position (2112,2208). A native quarter turn to 3 kept that actor position and moved the model center to (2112,2224). Reusing the old anchor after a house visit instead created an actor at (2080,2208), one whole tile west. The preliminary R29 observation did not establish the direction of the offset.

For a 3×2 piece the corner pivot in tile units is the anchor plus (0,1), (1,1), (1,0) or (0,0) in rotation order. Subtract the new offset from the invariant pivot before testing the swept footprint, player, stored pieces, density and ground. Update both the request and saved anchor only after the game accepts the turn. Host tests follow the pivot through four turns in either direction. The restore queue also advances past items blocked by the player. Inactive dresser reservations are checked before reusing an empty slot.

The corrected turn from 2 to 3 moved the saved anchor from (65,69) to (66,69). The actor remained at (2112,2208) and the model center at (2112,2224) on both sides of a house visit. The reverse turn restored orientation 2. A push moved the anchor to (65,70), a pull brought it back and Y recovered the sandbox. On the same run the rotated polka-dot stool entered action 124, returned to 6 and accepted Y after idling. Save and Quit produced generation 7 with just the fan and zodiac rat, including the distant reservation. The sandbox and stool were back in their original pockets. All eight player checksums passed. This repeat did not reproduce the R29 exit.

A read-only run of the C++ decoder imported the backed-up version 1 TV and fan layout and encoded and decoded version 3 in memory. Both item words, anchors, rotations, heights, pockets and shelf indices matched. The regular save was never written during this check. A fresh emulator migration from this exact pair still needs verification.

## R33 — Active furniture capacity trial

The test build requests six native blocks of 2,944 bytes each, 17,664 bytes total. This adds 8,832 bytes to the previous fixed pool. It does not include the variable cost of models, sound objects, effects or animation. The native town table still has 38 entries. An extra actor beyond the first three requires at least 96 KiB in the largest aligned stage block before its request. This threshold is provisional and cannot guarantee that every model fits. When refused, a newly selected piece stays in pockets and a saved piece stays in its dresser slot.

A pull checks hidden reservations at both the player's retreat and the translated footprint before starting movement. Save readback checks the identity, generation and all nine fields of every record, including the last one. The previous check could accept a different valid layout with the same generation.

The first six-slot trial failed before input with PC zero and LR 0x004A632C. The graphics path at 0x264D70 requests a 0xF000 heap and later tries to allocate through its allocator. An extra 16 KiB still failed. The 2,944-byte work block is only one part of the cost. The manager uses the same capacity for a loop at 0x69030C that creates one 96,000-byte bank per slot. Three additional banks and work blocks require 296,832 bytes before overhead. The revised build budgets 0x4C000 extra bytes and verifies the bank size at 0x690588. The offline device transfer is now 0x1B8000. The total root budget remains unchanged.

On the first successful run, aligned stage space sampled at 0x215A4, DLL space at 0x70A8 and network space at 0x248B8. A bench and running fan occupied slots four and five. The giant teddy bear replaced the sandbox. Save and Quit wrote generation 8 containing the giant teddy bear, bench, stool, rat and fan. All five reservations and eight player checksums matched.

The startup guard now checks all eight memory changes before enabling hooks. Host tests simulate failed writes and partially changed words at each site. The layout tests try every prefix length of a 256-byte generation in both read orders and flip one bit in each byte. Only a complete valid newer generation replaces the previous one. These are simulated interruptions. They do not cover a power loss between the game save and the separate layout write.

The sixth piece was a sandbox at (59,62). Generation 9 stored all six item words at dresser slots 174 through 179 using one-based numbering. The read-only audit confirmed all eight player checksums. A cold boot and a house visit each rebuilt all six actors, with the same coordinates and orientations. The fan again held a live handle for cue 0x0100082A. The largest sampled stage block after returning was 0x215A4. This is an emulator result for one town and one mix of furniture.

## R34 — Alternate two-cell placement

A two-cell bench was refused when its default second tile was blocked, even if the opposite side was clear. The anchor search stopped after the first candidate for both one-cell and two-cell pieces. Stop early only for a single cell. Both possible two-cell rectangles must still cover the tile in front, clear the player and pass all normal terrain and reservation checks. The host test rejects the first rectangle and checks the other in each cardinal direction.

On the copied town, facing south at (61,67) aimed at (61,68). The western tile (60,68) was blocked. After clearing the eastern tile, Display placed the exotic bench on (61,68) and (62,68), storing anchor (62,68), rotation 2. The player sat at world X 1968 on the western seat in action 124 and returned to standing action 6. The zodiac rat then filled slot six at (63,68). Save and Continue wrote generation 10. All six dresser items, coordinates and rotations matched on readback. The player returned to the same area with six actors. Walking east to tile X 76 retired four actors. Returning to X 65 restored those four with the other two still live.

On a later return from the east the two pieces at X 59 remained unloaded at player X 68. They were nine tiles away, outside the load radius. Returning to X 65 restored the group of six again. The automated walk encountered obstructions and stopped early, so this does not count as a completed long-duration stress run.

## R35–38 — Native animation loading and lamp trial

The EUR WA animation parameter table uses bank 0 for pickup (37) and furniture hold (159). Pull, push, left and right turns, raised switch and higher pickups are in bank 1. In the village the missing entries initially resolved to clip 12, the idle fallback. The outdoor furniture CRO is separate from this animation data. Invoking the indoor player action table in the village would still require ModuleIndoor.

The original resource lookup at 0x611E84 calls the stage animation loader at 0x6E49C8. Keep that result, and in the offline village request bank 1 through 0x6E5070. The first experiment issued one request but let the scene finish before registration. The corrected path waits for both results. In the isolated profile the loaded bank mask changed from 1 to 3. All sampled turn and switch entries had distinct addresses. The game unloaded bank 1 during teardown and loaded its normal 0x203 combination in the house.

This trial uses 0x42000 bytes from the game's photo heap, with at least 0x80000 free before the first request. Its largest block went from 0x8B5F8 to 0x495F8 outdoors and back to 0x8B5F8 on entering the house. The stage itself had insufficient space for this bank. The camera and screenshot feature still needs testing under load. Keep this build offline and emulator-only.

StartAnimation at 0x677D88 uses a floating-point sound frame and returns to pose 4. Use action 196 for playback only. The floor pickup entry in ModuleIndoor is clip 37. The reservation remains intact until the sixth update and is checked again before transfer. The sound request uses the game's furniture disappearance cue. No invented record or temporary dropped leaf is placed on the map.

The village light trial enables the optional fixed point light at the light manager's single file check. Existing light files take priority. The standard renderer transforms position through the camera curve and owns attenuation and scene submission. The closest supported switched lamp provides the position, 24 world units above the actor. This height and one-source limit are approximations. The green lamp prototype reached attenuation 100, went to zero when turned off and moved one tile with its actor. The draw counter stopped on pickup. These measurements confirm the light path, not perceived brightness or exact indoor shading.

## R39–41 — Outdoor music controls and transitions

A on a ready stereo requests the game's standing interaction pose. A bottom-screen panel reads the resident's 91 library bits, resolves titles through the game and shows five rows per page. The game thread validates the player, resident, actor and stored item again before acting. Registration delegates to the regular pocket picker. The outdoor selector uses its own layout and English control labels. The indoor screen depends on the indoor scene.

The first input trial cleared a fifth word adjacent to the pad sample, damaging the touch reader pointer. Limit consumption to the four pad words and the touch flag, and drain the selection until release. The rerun had no unmapped reads. In the isolated EUR test, touch selected K.K. Swing and D-pad plus A selected K.K. Chorale. B returned to play with music running. X stopped the player. Closing the panel and using Y returned the stereo.

R selects a different registered track when possible and enables the game's fade timer at manager offset 0x860. Wait for completion and unloading before submitting another song. A natural transition from K.K. Swing to K.K. Chorale changed the playback handle while the registration picker was open. Cancelling left the library unchanged. Tapping pocket 12 and the lower-right Register button added K.K. March. Its title appeared between the two existing songs. A touch started it with shuffle disabled and Y cleared the handle and object. The test profile stayed muted and this run did not save. These results establish playback state, not audible quality. Only the selected song is serialized.

## R42 — Visible lamp switching

The earlier point light could change illumination on the character while the shade itself stayed bright. The village fails the scene check at 0x5700DC. That skips the transition at 0x57014C but leaves the material tick at 0x5701E8 running. For a matching lamp with initialized materials, pass its own light mode to 0x6A93C0. Do this for off as well as on. Leave room classification, the indoor light manager and existing stage light files alone. Guard both the native call site and the method entry.

The copied EUR town had six actors. The green lamp material target changed from 1 to 0. The outdoor photos show a bright shade when on and visible darker checkers when off, as in the indoor pair. The lamp turned in both directions and moved from (65,68) to (65,69) and back. The observed player clips included 159, 164, 165, 162, 160, 168 and 37. A second boot with the class and material checks reproduced the shade change. After a house visit the switched-off lamp returned dark. One tap lit it again. The photo heap recovered to 0x8B5F8 inside. The outdoor light still uses one warm source. Multiple lamps, night scenes and exact brightness remain open.

## R43 — Pickup ownership and restore messages

The native animation action 196 covers several clips. Advancing the transfer on the number of callbacks alone could accept a different clip. Read the current clip at player + 0x8CA and the animation frame at +0x153C. Accept only clip 37 during frames 6 through 12, allow two updates for startup, abandon a stalled request and revalidate ownership and space at transfer. The frame window is provisional. The pickup bend uses the native clip. Indoor disappearance particles and precise hand timing remain unverified.

The six-actor return photo also showed six stacked success messages. Announce the first successful restore per scene. Later successes are quiet and failures remain eligible for individual messages.

In a separate uninterrupted shuffle test after the lamp house visit, the player went from K.K. Swing to K.K. Chorale and back to K.K. Swing. All three starts reached playback state 7 with distinct handles. No UnmappedAccess or exception report appeared in that emulator log.

On the final isolated EUR WA run, the teddy was present on frames 2 and 4 of clip 37 and gone on frame 6. Its slot accepted the robo stereo through Display. K.K. Chorale reached state 7. Entering the house created a different music instance. Leaving restored all six actors with one restore notice and restarted the selected song with a new handle. The stereo was present through frame 4 of pickup and gone on frame 6. Playback state, object and handle returned to zero. The test used a temporary inventory and ended without saving. This run did not repeat the cold save and reload tests.

## R44 — Multiple outdoor stereos

This early outdoor-only result is historical. [Indoor comparisons](selector.md#which-player-owns-the-song) supersede the pickup and same-song behavior below. Only wardrobe withdrawal can transfer a playing sequence. [Shuffle and restart tests](selector.md#shuffle-pickup-and-a-second-player) cover the current pickup rules.

Keep a single native player per scene and a single nonzero song in the resident layout. On pickup or loss of the backing item, check the remaining active slots for a ready music player with an intact dresser reservation. The first eligible slot takes over. Resolve its index in the native actor table independently from its saved record. Move the one-based song and the session shuffle owner, then update the source at manager + 0x850 before retiring the old actor. The selection moves with it. If none is available, stop as before. Distance unloading keeps its original saved owner. Selecting the same track and playback mode at another stereo can also change the source while keeping the sequence running.

The muted EUR WA test temporarily supplied all 91 library entries and two adjacent robo stereos. Previous page from K.K. Chorale showed K.K. Birthday alone on page 19. Touching row three left playback idle and the panel open. Tapping the first row started index 90. Pickup changed the native source from 0 to 1 and the two saved song fields from (91,0) to (0,91). The handle stayed 31DE4230 in state 7. The house visit recreated the remaining stereo at native index 0 and it restarted K.K. Birthday. Displaying another stereo and selecting the same song changed the source to 5 while retaining the new handle. A second pickup during Hypno K.K. in shuffle mode moved playback back to 0 with the same handle.

With the panel still open, shuffle advanced from song 75 to 38 on the remaining player. The layout changed to (0,39), the original browsing page stayed open and the song marker updated. X stopped the player. Starting K.K. Chorale and picking up the final stereo returned the native index to -1, both saved song fields to zero and cleared the handle and sound object. The host test also moved all 91 songs through all 24 record positions with encoding and decoding after each transfer. This checks layout compatibility. No save was written from the temporary full-library fixture.

## R45–48 — Chair approaches and the lab chair fault

The English item names confirm that class 17 contains the lab chair, massage chair and massage recliner. Class 18 contains the space captain's seat. All four have shape zero and report height zero. Class 15 is a box corner sofa and needs a separate approach rule.

The [player action implementation](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Ac/dAcPlayerAction.cpp) distinguishes front, left and right entry. For side entry the direction of travel differs from the final facing. Subtract the approach distance along the travel axis and the seven-unit sit offset along the final facing axis. Restrict side requests to single-cell class 19. Keep the stool and bench rules separate. The host checks exercise each rotation and approach.

The first lab chair landed and produced model matrices. During the chair update the guest read through a null model binding at 0x4EEF88 and jumped to zero with LR 0x4EEFD4. The stack led through 0x5725D4 to the chair idle request at 0x18D000. The callback passed all five bits even when the controller at actor + 0x2C8 had no binding at +0x14. Restrict the request to bound channels for tracked outdoor furniture. The native actor, clip table and indoor request remain in place. The failing test ran against a disposable copy and was stopped without saving.

After the guard, the lab chair reached seated action 124 at (2096,2192), returned to standing action 6 and went back into pockets. The massage chair passed the same sequence. The space captain's seat reached 124, but repeated exit attempts left the player seated. The trace included action 127 (sit failure). An isolated restart discarded the test. Disable A seating on class 18 until entry and exit both work. This limit does not disable the ordinary pocket Display command.

## R49 — Chair regression results

On a fresh boot the massage recliner reached action 124, the player stood and Y returned the piece. The captain's seat displayed normally, refused A with Seat unavailable and returned to pockets with Y. The green chair faced west at rotation 3 and east at rotation 1. From the north, both side entries reached action 124 at (2096,2192). The two photos show the player facing west and east respectively. Both exits returned to action 6. At rotation 0 the same approach from behind was refused. Y recovered the chair. No unmapped access or guest exception appeared in the final emulator log.

The initial seat tests cover seating only. Massage motion and sound, seats approached with tools, occupied seats, the corner sofa and blocked exits need further work. The standard installation contains no temporary inventory or automated input.

## R50 — Space captain’s seat

On EUR WA 1.5 the stick handler calls the front exit check at 0x66B160. The chair class test at 0x4E4BC4 recognizes classes 11 and 18. A match returns 3 before the tile check. The stick handler starts standing on 0 and handles an obstruction on 2. On 3 it remains seated. This explains why a clear exit still failed. The earlier action 127 sample alone could not identify the cause.

Intercept only that front test. Keep its original result for untracked furniture, indoor scenes and every item except 2E51. A tracked outdoor captain’s seat continues to the game's standard clearance check at 0x4E4C24. Direction, collision, animation and position remain under game control.

The paired test kept the original result for the first 18 checks, then applied the change on the same seated actor. The initial forward attempt stayed at action 124. The next attempt passed through 125 and 126 to 6. The player moved from (2096,2192) to (2096,2161). This diagnostic delay exists only in the isolated test harness.

After a house visit the captain's seat returned at the same location. A new sit, forward exit and Y pickup succeeded on the recreated actor. The test town ran offline without saving.

## R51–52 — Two entrances on the box corner sofa

The box corner sofa (2DA0, class 15) uses a single tile. Accept approaches on the two open faces at rotation and rotation plus one, modulo four. Use the approach face for the final facing so the player looks out of the sofa. Preserve the standard front entry clip. The host checks cover every combination of four rotations and four approaches along with diagonal and same-cell rejection.

On a fresh test boot without the captain's seat diagnostic delay, A sat on the captain's seat and a single forward attempt stood up. Y collected it. The sofa then accepted the north approach at rotations 2 and 1, centered at (2096,2192) both times. Rotations 3 and 0 rejected it. Forward exit worked. Two sideways attempts at rotation 1 produced action 127 and two unmapped reads at 0x768D84. The right exit probe calls 0x768D5C at 0x4E4D60. The item exists but its room parameter does not. The function reads byte 4 through the null pointer. Use the missing-item default for that call when the argument belongs to tracked outdoor furniture and the parameter is absent. Keep the remaining native checks, including the final side clearance test at 0x4E4EB4.

## R53–54 — Correcting the seat lookup

Suppressing the null read stopped the memory error but the game still rejected a clear side. During a seated exit, the native grid at 0x9C7AD4 returned the same actor for the sofa at (65,68) and empty ground at (66,68). That actor was in native slot zero. The stand-up code therefore saw an obstruction.

Use the existing footprint registry for the seated player's tile and neighboring floor tiles during action 124. Preserve untracked native actors. Skip the correction on other layers, outside the offline village, away from a tracked seat or outside that neighborhood. The mod does not edit the native grid. Pocket interaction and seat probes share the same tile lookup. Host tests include adjacent reservations and empty cells after rotation and removal.

In the diagnostic build the player left the sofa to the east, from (2096,2192) to (2128,2192). After rotation, entry from the west allowed a south exit to (2096,2224). Moving the sofa to (64,68) put the zodiac rat at (63,68) beside it. A west exit produced action 127 and left the player seated. The north exit returned control. After pickup of the rat, the captain’s seat at (63,68) accepted A and the front exit while the sofa occupied slot zero. No unmapped access or guest exception appeared in this run.

With the final neighborhood limit, the box corner sofa again accepted A and the east exit reached (2128,2192). Y returned the sofa. On the same boot the captain’s seat accepted Display, A, a front exit and Y pickup. The final log showed no unmapped access or guest exception. Tests used the isolated EUR WA 1.5 town without saving. Hardware, other executable profiles and comprehensive blocked-exit combinations are still pending.

## R55–56 — Structure tiles and house access

The EUR village [structure lookup](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsStrcMgr.cpp) first checks field attributes. The test house at (65,65) had empty ground entries and no locks under its walls. Its structure index extended across the usable row at Z 68, while the live structure actor lookup missed the walls. The native field predicate at 0x2FCA74 marked the walls but left a gap at the doorway.

Use that predicate on every footprint cell. Read the 56 regular SvStrc records at garden + 0x4BE88. For a player house (low ID byte 0 through 3), protect the anchor and the next two tiles south. In the copied town these include the doorway at (65,66) and the exit at (65,67). The player can still retreat onto the approach while pulling furniture away from the building. Only the destination of the furniture needs the additional house rule. This is a conservative rule based on one EUR town. It does not identify every other building's entrance.

Before the change the two-tile exotic table (29E4) rotated and pulled from (65,68) onto the exit. With the change, the same pull returned Cannot move here and preserved the anchor. The player entered and left the house with six actors restored. Pushing the table to (65,69) and pulling it back to (65,68) both worked. Host tests cover the four house IDs, the last structure slot, empty records, a two-cell overlap and refusal without losing the earlier reservation.

## R57 — NPC positions and two televisions

The game's [IsNpcAt](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsNpcMgrThumb.cpp) converts actor positions to unit coordinates. Scan the active vector at BsNpcMgr + 0xEB54 once per candidate rectangle and use the native conversion at 0x316FAC. Check the whole swept rectangle on turns, and both the retreat and destination when starting a pull. Recheck the destination when committing the slide. The placement check retains no actor pointers. During restoration, a villager on a saved tile postpones the spawn. A blocked static tile leaves the record stored until a later approach. Movement after the acceptance check remains a separate risk.

The muted test adapter compared the footprint check against the native Thumb function at 0x11782C. The first 62 samples yielded 744 tile comparisons, including 372 occupied results and no disagreement. Samples can revisit a tile. A separate test displayed two desktop TVs at (63,68) and (65,68). Both showed the same program. Switching the first off left the second on. After entering and leaving the house their power states still differed. Switching the first back on synchronized the pictures again. Picking up that playing TV left the other showing the program. Speaker output was not tested.

## R58 — Recovery at an occupied tile

The isolated harness moved a copied bench record over the doorstep in memory and simulated an NPC covering one cell of the nine-cell teddy for five attempts. The bench stayed backed in the dresser. Four other pieces loaded before the teddy. On the next clear attempt the teddy loaded too. No placement had to be rewritten. All six backing records stayed intact, with the layout's dirty flag clear. The harness never saved these changes.

Display on a green lamp in pocket 11 was refused at (65,66) and (65,65). The same pocket placed it at (65,68) after the teddy was collected. Across the two NPC diagnostic runs, 119 samples produced 1,428 live comparisons, including 715 occupied results, with zero disagreements. The timed obstruction was simulated separately. The final run logged no guest exception or unmapped access. These runs exercised EUR WA 1.5 in Azahar only.

## R59–R61 — Table height and attachment

EUR WA uses the high half of Item.bin byte 25 for mounting. Native CheckPlace accepts classes 2 and 3 above a class 1 support. The trial limits the upper layer to one cell per item and checks the native table predicate at 0x75123C, actor readiness, coverage, matching ground level and an empty upper cell. The catalog contains 421 single-cell candidates and 21 larger candidates in these classes. These counts describe metadata, not successful interaction tests.

In the first probe the layer-one actor linked to the table but its Y was zero. The lookup at 0x535110 returned null in town. The stage resource decision at 0x610F98 now requests ItemIndoor.bin for the offline village. The game loads and frees it. The exotic table's fourth parameter byte was 24. The next probe showed the paper tiger at Y 136 above ground Y 112. The largest sampled stage block fell from 0x205A4 to 0x185A4. Keep the existing 0x18000 check for later actors. This leaves little headroom.

Native attachment moves the rendered model even when the original actor position stays unchanged. On an accepted slide or quarter turn the plugin transforms each child's logical tile and yaw for interaction and restoration. The floor registry owns collision. Both layers share the six actor slots. Restore a table first and retire its children first. Withdrawing the support from storage removes the dependent displays and leaves their items in storage.

Layout v4 uses the high X bit for an upper item. Its height byte holds the one-based table record number. Decoding recovers ground height from that record even if the table occurs later in the file. Reject duplicate top cells, missing tables and nested links. Files remain 256 bytes and floor-only writes use v3. A valid file still needs a live eligible table under the saved cell before a child can spawn.

## R62 — Targeting and reuse

The TV attached to native table index 2 in a town where the first actor was a bench. After an A press, a turn, a house visit and another turn, the TV still showed the broadcast. A switched it off and Y returned the TV. A paper tiger reused the spot and accepted two triggers. The adjacent TV and tiger then occupied separate slots.

Two faults showed up during reuse. The generic actor deletion left index 4 in the table even after the TV was gone. The adapter now checks the child's parent at +0x60C and clears only the matching native index in the four entries at +0x61C. Also, the table position could report the opposite end of its two cells. For example, X was 2128, the saved anchor was 2096 and the rendered center was 2112. The movement check accepts the far end only with a matching rendered center.

The next test restored a tiger from an earlier layout slot than its support. With the TV alongside, a push and pull from the far half moved both objects. The TV responded to A after the push. Picking up the tiger changed the table links from [4, 5] to [empty, 5]. Turning the table kept the TV on the far half. Y facing the bare half refused to remove the table.

## R63 — Tabletop interactions

The exotic table accepted the ukulele through Display. Two taps each returned a native instrument handle. Trying to display the exotic lamp on the same cell was refused. After Y returned the ukulele, the same pocket placed the lamp. Photographs show its shade changing, and the actor logged 1 → 0 → 1. Light selection uses the carried tile because the original actor coordinates can lag the table.

After lamp pickup, the phonograph in that cell opened the resident's two registered songs. K.K. Chorale reached playback state 7 at full gain. Entering the house cleared the sequence. Returning to town started track 0 again with a new handle. Touching K.K. Swing switched to track 3. Picking up the playing phonograph cleared the handle and gain. The emulator was muted. These tests establish playback requests and state, leaving audible output and spatial mixing unverified.

The empty exotic table also exposed a shared method that reported an activation without a visible effect. Skip that switch for class 1 non-light tables. The movement check now samples XZ beyond the startup diagnostic window. Capacity checks count each upper record at the same anchor used for streaming.

## R64 — Four occupied cells

The muted EUR WA lab encoded a temporary layout with four items pointing to a ranch table in a later record. It decoded the bytes in memory and compared the result before starting normal restoration. The table acquired four separate links, numbered 1 through 4, and every object reached Y 136. With the player in place, four A taps separated by quarter turns reached the paper tiger, desktop TV, zodiac rat and exotic lamp in order. Each tap matched the visible object. After the fourth turn the TV and lamp were both off.

The harness then simulated moving the table from the dresser to an empty pocket in RAM. All five actors retired. The log showed zero remaining slots and no guest exception or unmapped access. This tested reconciliation after a storage change. It did not exercise the wardrobe UI or a cold boot. The household and inventory fixtures were never saved.

After a blocked first attempt, Display placed the recovered ranch table on a clear footprint. A on its bare surface produced no switch event. Display placed a paper tiger on the newly created table. A activated it and consecutive Y pickups returned the tiger and table in order, leaving zero active actors. The normal build passed the test-symbol check. Host verification covered 12 C++ suites, 14 Python tests, 31 hook guards and 1,773 catalog records.

## R65–R66 — Wider footprints and the first turn probe

The upper layer uses the same anchor conventions as the floor. A two-cell item rotates about an end. A four-cell item fills a 2×2 support and always uses the minimum corner. Check every cell against one table and every other saved item on it, including items waiting for an actor. The shape comes from the game's catalog, so v4 needs no additional fields.

In a separate copy of the EUR WA town, Display placed a ranch table and a flat-screen TV from pockets. Switching it on worked. A direct turn request changed yaw from 0x8000 to 0xC000 but left the picture facing away. The attached renderer at 0x751A60 composes its parent's transform with translation at +0x610 and relative yaw at +0x60E. The actor yaw alone does not orient this model. Save and quit wrote generation 11 with table (65,68) turn 2 and TV (66,68) turn 3, power 2. All eight player checksums and six dresser reservations matched.

## R67 — Independent turns and a fresh process

After exiting Azahar, a new process loaded generation 11 without inventory seeding. It restored the TV lengthwise on the right side, relative yaw 0x4000 and local offset (−16,24,0). A separate turn took the offset to (0,24,16) and relative yaw to zero. The ranch table stayed at 0x8000. Two ordinary table turns then brought the powered broadcast into view. After returning the table to its original orientation, Y on the other end returned the TV.

The adapter follows the native actor turn angle. It applies the same angular displacement to the attachment and interpolates the horizontal offset between the old and new cell centers in the table's local axes. It preserves the native height. A successful request updates the saved logical target. A refused request restores the previous yaw target.

Ayers Rock occupied all four cells on the same table. A separate quarter turn left it centered. Pushing the table moved both records to (65,69). Save and quit wrote generation 12, with turn 2 on the table and turn 3 on the rock. The read-only checker found all six dresser entries and eight valid player checksums. The isolated profile used OpenGL with VSync off after unusually slow Vulkan startup. The user's main profile was unchanged.

## R68 — Contact cell and repeated turns

The next process restored generation 12 at (65,69). The rock's center was (2112,136,2240) over the ranch table at (2112,112,2240). The angles were 0xC000 and 0x8000 respectively. Y returned only the rock. The same spot then accepted the flat-screen TV.

A fixed end pivot allowed only two of the four orientations on a square table. The turn now searches for a valid anchor that keeps the contacted cell occupied. No candidate may cross an edge or a neighboring item. From one standing position, four L + A turns cycled the TV through 0xC000, 0, 0x4000 and 0x8000. The table stayed at 0x8000. Two reverse turns left the powered screen facing the camera. Generation 13 stored TV turn 0, table turn 2 and separate dresser slots.

A third clean boot loaded generation 13 with the TV facing the camera at Y 136, its program running, and the table facing away at Y 112. A switched the TV off and Y returned it. All three generations passed the dresser and checksum audit. Tests used the EUR WA 1.5 Azahar build with local input and trace instrumentation. No test code or game files ship with the plugin.

A two-cell hi-fi stereo then played the first registered song. It retained playback state 7, the same sequence handle and full gain through an independent quarter turn. Pickup released the handle and returned gain to zero. The emulator was muted. This checks playback state only.

The single-cell desktop TV stayed on its original cell through two independent turns. It faced the camera with the broadcast running, while the table remained at yaw 0x8000. This covers one example of every supported upper footprint, with two tested models in the two-cell group. Other models still need individual tests.

## R69 — Independent tabletop slides

Hold L with A and direct the Circle Pad away from or toward the player. The movement uses the two tiles on the same line as the player and the contacted table cell. A push needs a top item on the near cell. A pull needs a clear near cell and a top item directly behind it. Moving a wide item checks both cells at the destination against the same support and every other saved upper footprint, including unloaded neighbors. No valid destination means no change to the table, actor, loan or layout.

Translate one tile in map space, then transform the displacement into the table's local coordinates. The existing attachment interpolates over twelve local input updates while the player uses the push or pull motion. The adapter leaves yaw and height unchanged. This timing is an approximation. Turning still uses the native turn angle. Neither operation allocates another actor.

The powered flat-screen TV moved from the near edge of a ranch table to the far edge and back. The local Z offset changed from +16 to −16 and back while the table remained at (65,69), yaw 0x8000. Another pull was refused at the near edge. Pushing again and saving wrote generation 14 with TV (65,70), turn 0, power 2. The read-only audit matched six dresser slots and eight player checksums.

## R70–R71 — Recovery and one-shot actions

A fresh Azahar process restored the TV at local offset (0,24,−16) with the program running. Temporary in-memory changes then freed actor slots. The judge's bell on the near edge blocked both a push and a pull against the TV. Y returned the bell. The TV then pulled forward and switched off. With full pockets, Y left the TV in place and A switched it back on.

The bell (class 3) shares the class 4 trigger vtable and method. The previous class test excluded it. Accept either metadata class only with the existing runtime method checks. Two taps on the bell each reached state 1 and produced a sound request. The actor returned to idle without recording power. A hamster cage pulled to the near edge responded to both switch requests. The emulator was muted and these interaction fixtures were not saved.

## R72 — Opening and closing furniture

The pop-up book and bread box have four native states. States 1 and 3 are resting poses. Taps request 2 from 1, or 0 from 3. The actor finishes the transition itself. Ignore additional taps during states 0 and 2. Store the destination pose in the existing two power bits and restore a resting state directly. These bits record the pose index, since different pieces can reverse the meaning of open and closed.

The EUR WA method and state byte differ. The book uses ModuleFtr offsets 0x2B210 and 0x1DB54, with the state at actor +0x834. The box uses 0x2B4B0 and 0x1E0AC with state at +0x83C. Verify both addresses, the four-state limit and the actual store instruction before calling either handler. A fresh Display and a stationary restore can start in different poses, so sample the first resting pose after Display.

In Azahar, both items went from state 3 through 0 to 1 and back through 2 to 3. The book closed and reopened. The box opened and closed. After another tap on each, entering the house and returning rebuilt both at state 1 with different actor addresses. Turning the table then brought the globe into reach. A triggered its sound request and the globe returned to idle. These interaction checks used an unsaved copy, separate from the cold boot of the moved TV.

## R73–R74 — Visible switches

In the isolated candle probe the native state changed from 1 to 0, and the game issued a sound request. The flame was still visible several seconds later. The normal build omits the probe's candle handler. The next test needs to identify how the indoor flame effect is removed. A state change on its own is insufficient.

The laptop's two-state switch uses ModuleFtr vtable +0x268D0 and method +0x6198. Verify the compare and state write before calling it. A switched the screen from a visible desktop to black and back. The TV with VCR in the adjacent cell continued showing the scheduled broadcast independently.

## R75 — TV with VCR and metronome

The TV with VCR uses the four-state sequence at vtable +0x25E48, method +0x49FC and state byte +0x8DC. The first tap stopped the picture and the second restored the broadcast while the adjacent laptop stayed lit. The metronome uses vtable +0x2830C, method +0xCEFC and byte +0x836. Its running state 4 stops through 0 and 1 to rest at 2. Starting uses 3 and settles at 4. The adapter accepts a tap only at 2 or 4 and records the destination, leaving the intermediate updates to the native actor. The test reached 2 after a stop with a quick repeat and returned to 4 after the next tap. Audible timing and a cold boot of these interaction states remain unverified.

## R76–R77 — Grouped tests and late attachment

EUR WA has 56 furniture classes across 1,773 IDs. The plugin and catalog now use one class list. The compiler turns the class IDs into dispatch choices. The host tool alone needs the descriptive text. The normal plugin contains no test inventory or catalog file reader.

Four temporary tabletop actors at a time were exchanged in an isolated, unsaved Azahar session. On the first replacement all four had a valid parent and a first model matrix, yet the table reported four vacant links. The models stayed visible but never got the 30 updates required for interaction. The next group could not be tested.

For a stationary upper actor still starting up, check registration, the table predicate, the saved support and the native parent index before filling an empty child link. Existing links are left alone. A full list or mismatched parent blocks the repair. Keep the 30-update check. In the repeat run the table held four links, the actors reached at least 88 updates by the last startup sample and turning worked again.

The garden gnome shared a native switch function with working lamps. Two taps previously reported success and marked the layout dirty without changing its appearance. With the decoration check, the same taps produced no switch event and left generation 14 clean. [R452](wide.md#static-decorations) later restored the native transient change while retaining the guard against saved power changes.

## R78–R79 — Appliance switch and light check

The EUR WA class 10 table contains ten IDs. The automatic washer initially reported a pending interaction. Its four-state switch uses the same transitions as the boxes, with a different native table. Require the linked module, table +0x2883C, method +0xDBE8, state count 4 and a matching store at actor +0x834. From resting pose 3 request 0 and wait for 1. From 1 request 2 and wait for 3. Ignore taps while the transition is running. The existing layout field records the destination. No new save format is needed.

In a muted, unsaved test town the automatic washer lid visibly opened and closed. The washer dryer, amazing machine, hologram machine, shop sign and monitor also reached 1 then 3. These were temporary actors. Test normal Display, sound, house return, pickup and save separately.

The desk light uses bit 0x10 in byte 27, whereas the modern lamp uses 0x20. Keep both as switch candidates. Also retain non-table decorations with nonzero bytes 8–9 for further testing. The filter is a heuristic. The desk light changed from 1 to 0 and back to 1, but the floor test pictures did not demonstrate illumination. Compare it on a tabletop indoors and outside before marking it complete.

## R80 — Clock timing, lights and sound

The local [clock display source](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr_ClockDisplay.cpp) describes the six digits and blink timer. In an isolated EUR WA run, the village manager advanced these digits across a minute boundary. The 30-frame blink and 60-frame phase counters wrapped. Leave these updates to the game. Clock classes 57–60 returned method 0x572D44 at the switch slot on the tested examples. Skip switch dispatch only for clocks with that method. Hold and movement remain separate.

The cabin clock requested cue 0x01000860 and the classic clock requested 0x01000862. Both showed short-lived handles. The alarm and round clocks also produced short-lived handles for 0x01000860 in R81. The space console used 0x01000946 with a live handle. These are observations from the actor audio object, not a recording. Tick loudness, positional mixing and hourly chimes remain unverified.

Bit 0x10 in byte 27 marks two floor candidates and a wall sign. The desk light and outdoor sign shared the lamp method and material flag. Including them in nearest-light selection let both reach full falloff and fade to zero. Wall placement remains blocked. The desk light produced cues 0x01000879 and 0x0100095F. The player brightened when it lit.

Rebuilding a saved-off lamp exposed a brief full light while the actor was starting. A separate washer test twice reproduced a live 0x01000841 motor handle on a restored open lid. Opening the lid by hand cleared the handle. Both problems survived a layout encode and decode in memory.

## R81 — Restoring power and audio

During a saved-off lamp's startup, use the off shade and exclude that lamp from nearest-light selection. Never turn off a neighboring lamp to hide a pending actor. The 30-update interaction gate is unchanged. In R80 each of the desk light, outdoor sign and green lamp emitted light during a saved-off rebuild. In R81 none of 105 samples from those three saved-off rebuilds had the point light enabled. Samples have gaps and cannot establish frame-perfect parity.

For a class 10 actor whose current pose differs from the saved one, enter the same transition as a tap. Other pose families retain their existing restore rules. When the actor is already transitioning, wait up to 120 ready samples for a resting pose. Discard invalid states and avoid replaying a transition that has reached the target. The retry counter replaces the old pending flag in each slot. The save format, actor limit and sound allocation are unchanged.

The washer test used the same item, tile and initial power as R80. After the layout round trip the lid visibly opened, settled at pose 1 and cleared the motor handle. Closing and restoring gave pose 3 with a live motor handle. The cue ID alone remained 0x01000841 even when the motor handle was zero.

**Save and restart.** A separate copy of the town used a temporary automatic washer in place of the table. The normal save menu committed generation 15 with one record at (65,68), power 1 and dresser slot 179. All eight player checksums passed. On a full Azahar restart the generation 14 test setup was skipped. The washer opened, both audio handles were zero and the layout stayed clean. Entering the house cleared the actor. Leaving restored a new actor in pose 1 with both handles clear. With a tool equipped, two taps did not switch the washer. After putting it away with D-pad Down, tapping closed and reopened the washer. Compare tool priority with indoor input before changing it. The original six-piece test profile was restored after archiving the trial.

A brief startup sound may still precede the restore transition. The test verifies the settled motor state. It does not establish silent loading or a match to the indoor mix.

## R82–R83 — Candle, water and snow

The candle reproduced the earlier defect in a muted EUR WA trial. After a tap the native state at +0x834 and material target at +0x7A3 both read zero. The off cue was 0x01000874. The flame stayed visible. The village skips the material transition at 0x5700DC, which the mod had only supplied for lamps.

Class 61 uses the relocated table at +0x27DDC and method at +0xA3A0. Require both, plus the existing instruction, state count and byte-store checks. The game controls the separate effect channels. For an initialized material, pass the actor's target to the same material update as a lamp. Only bit 0x20 enables point light selection for this class. Never infer a light from the presence of a sound or a particle.

The candle went dark after a tap, remained off across an in-memory layout rebuild and relit with cue 0x01000873. The festive candle and birthday cake lost their flames. The oil lamp had a visible flame but did not request the village point light. The snow machine stopped spraying. Its loop 0x01000936 and the sprinkler loop 0x0100086C cleared and returned with new handles. The garden faucet cleared loop 0x010009B9 and requested 0x010009B8 on restart. Audible mixing remains unverified.

Campfire 2C19 and fireplace 2C44 used a different class. Both changed state but the photographs still showed fire and the same loop handles remained live. Exclude these two from generic power changes pending an indoor check. This does not establish whether either should switch indoors.

## R84 — Lighting work per frame

At spawn, classify the item as a lamp, a lit effect, an unlit effect or unrelated. Six slots use six bytes of static classification data. Reusing a slot replaces the classification before publishing the new actor. Unrelated items skip the lighting scan's registration and parameter checks. For other items, verify registration, item identity, initialization and the expected native table before touching the material. No additional model slots, sound banks or per-frame allocations are required. The village keeps one nearest point light. Hardware frame time and peak memory still require measurement.

In a separate copy of the EUR town the lab staged a ranch table, candle, festive candle, oil lamp, birthday cake and garden faucet. The four tabletop records used the four cells of the table and the faucet was on the ground. Tapping the candle off left all five effects off. The normal save menu wrote generation 15. The layout checker found six matching dresser slots and verified all eight player checksums.

After a full emulator restart the setup for generation 14 no longer ran. All four attachments came back, five switches settled off, the point light was disabled and the faucet loop had cleared. Tapping the candle lit the flame and player while the four other effects stayed off. The normal build omits the fixture and test controls. This run covered restoration and use of an existing table. It did not exercise each item's initial placement from pockets or prove there are no transient effects on load.

## R85 — Reuse and switch guards

A mismatched effect table or method cannot fall through to the generic switch. Tapping the fireplace and campfire produced the pending message for the correct item. The layout remained clean. In the same actor slot, a candle switched off and returned dark after an in-memory rebuild. The green lamp then switched off and on. The space heater, kitchen sink and snow machine all stayed out of point light selection. The space heater and snow machine cleared their loop handles and returned with different handles. The sink cleared 0x01000871 and requested 0x0100086F when reopened. No hardware test or listening test has been performed.

## R86 — Indoor controls for fires, candle and passive items

The R85 fire exceptions assumed that a switch must extinguish a flame. The indoor comparison disproved that assumption. In the isolated EUR WA house, use pockets → Display and put the player directly in front of the item. The first fireplace check from X 256 missed the interaction. Repeat with the player at (272,431), facing the piece at (272,400). Step sideways after each tap for an unobstructed picture. Compare the native state byte, sound handle and cue before and after. These samples came from the game running in Azahar. REA's Windows adapter declined the raw ARM target, so the conclusions rely on the runtime comparison.

| Indoor item | Effect of centered taps |
| --- | --- |
| Campfire 2C19 | State changed 1 → 0 → 1. Visible flame and loop handle for 0x010007E6 persisted. |
| Fireplace 2C44 | Same transitions. Visible flame and loop handle for 0x010007E8 persisted. |
| Candle 2C7C | State 0 extinguished the flame with 0x01000874. State 1 relit it with 0x01000873. The indoor room brightened as well. |
| Compass 2C11 | Two taps left the state at 0 with no new sound or action observed. |
| Round clock 2C51 | Two taps left the state at 1. Seconds cue 0x01000860 continued with brief handles. |

Remove the two fire exceptions. A continuing handle alone cannot establish what the player hears. Indoor whole-room lighting and the outdoor player light also differ. The test did not measure clock-hand accuracy, compass orientation, exact clip timing or the audio mix.

## R87 — Repeat the centered tests outside

The outdoor fireplace and campfire each changed from 1 to 0 to 1. The state 0 photographs still showed fire. Each actor retained its own sound handle across both taps, with the same cue IDs observed in the house. Retesting a green lamp and snow machine in that slot still gave separate off and on states. This removes the two R85 item exceptions without changing the model or audio allocations.

## R88 — Compass and clock taps

The compass uses the same switch method as a lamp but a different actor table. Only skip the tap for the compass family with its linked table at +0x2663C and method at +0x1E434. Movement and pickup are separate. Two outdoor taps each on the compass and round clock left the saved power untouched and generation 14 clean. The clock continued returning short-lived handles for 0x01000860. The muted test confirms sound requests only.

## R89–R101 — Paired fixture tests

See the [paired report](comparison.md) for scope, counts and rerun instructions. These revisions used separate copied profiles. The ordinary plugin has no fixture queue, input injection or comparison log.

**Lab bench 2B41.** The first outdoor attempt jumped to zero with LR 0x4EEFD4. The return chain included 0x5725D8 and 0x630A04. The class 36 idle request at 0x630A00 used all five channel bits. Like the earlier chair callback, it passes animation 0, mode 1, zero and speed 1.0. Both sites now share the bound-channel filter for tracked outdoor actors. The offline and runtime checks cover the call, class check, mask and speed literal. The bench reached ready and completed the longer idle run and a separate tap run.

**One-shot effects.** In R89–R91, items 2C8D, 2EA0 and 309B requested cues indoors but did not transition outdoors. Classes 51 and 5 now use the momentary path with exact table and method pairs. For class 51 the first reset attempt returned to idle too early. Its five-argument reset route also fires when the room tile check fails. The guard now asks the game's clip completion routine at 0x570320 before accepting this reset. Other actors and rooms retain the original call. The three cases each accepted two taps in R99, completed at idle and left saved power zero. In R100 the original 48-update sample matched the indoor cue and end state for all three. The Ultra Machine was still animating at that sample and had returned to idle by the longer check. This does not verify the rendered effect or audible mix.

## Matched switch sampling (R102-R103)

Both disposable EUR WA profiles used the same actor for the forward and reverse taps. The outdoor profile restored at (65,68) or (65,69) for shape 4. The house used tile (8,12) or (8,11) for deeper shapes. Ordinary A input normalized each pose. Classes 8, 9, 10 and 42 ran from 1 to 3 and back. Other selected classes ran from 0 to 1 and back. All 64 taps reached their target and [matched across scenes](retest.csv) on cue ID and handle presence. The normalizer did not write state bytes. The local run used separate Sweep and Reverse logs. The reusable matched sampler stops if it cannot reach the required start. No change to production switch logic was indicated.

## Native storage and drawer motion (R104-R109)

The original room fixture was next to the entrance. R104 and R105 changed rotations and sampled actual menu IDs. A common outdoor result was menu 3D with a closed drawer and no new sound. Two sideways town fixtures timed out. Indoors the resident shifted away from the test tile during the last rotation. Those tests cannot establish a rule for side access. R106 used normal pocket placement farther into the house and confirmed all six [front interactions](comparison.md#storage-through-display). R107 repeated actor creation there. The first two actors opened and later attempts on the same tile sometimes started open or failed to engage. A missing menu in this fixture needs confirmation through Display.

R108 introduced the four-state dresser path. The native storage service still owns the menu and inventory. After a successful open, the plugin only requests motion if the registered slot, actor, linked module, table at module offset 0x24478 and method at 0x1164 agree. The method must have a four-state check and write to actor offset 0x834. From closed (1) request opening (2). The game settles at open (3). When the menu becomes idle, request closing (0) on the same live actor and let the game return to closed. The method supplies the sound. No duplicate sound request, extra model, new hook or persistent power value is needed. Room exit clears the pending actor. A failed check leaves storage usable.

The first automated check retired the actor while it was still closing. R109 extends the observation to 200 updates after the tap. A second pocket test on 29F6 opened and closed twice before pickup. Indoors most of these items used player actions 149 and 150. Outside the player still uses the existing standing action 15. Matching drawer states and sound requests do not establish matching hand motion, timing or audible mix.

## Player motion and instrument timing (R112-R120)

The prior action column hid brief player movements. The new lab trace reads the animation at player +0x5E2 at frame start. Player +0x8CA belongs to the current action and cannot identify the clip across different actions. The house used action 98 and grip clip 159 for ordinary furniture taps. The town uses the existing guarded animation call with clip 159. No indoor action table is installed in town. The touch starts when A goes down. Release still distinguishes taps from dragging, so moving a lamp does not switch its power.

Both instrument representatives (2AB7 and 2BEE) used a separate voice handle at audio +0xA4. The original town note first appeared at update 8. The house note appeared at update 2. R116 moved the single note to press, with the release path suppressing replay. Both repeated town trials showed the handle at update 2 and idle at update 9. Voice lifetime varied. The former lamp tap used raised clip 168 well past the indoor return to idle. The tested floor decorations now use a seven-update grip.

The men's toilet (2C3C, class 62) shares the class 61 table and method. It can start in a temporary flush. From idle the native two-state method at ModuleFtr +0xA3A0 requested cue 1000875 at update 8. The actor returned to idle on its own. This is a momentary request. The tests checked zero saved power. Class 61 retains its persistent switch.

R118 exposed a menu regression. A standing interaction requested while clip 159 was ending could fail. R120 defers the request while the same player is in the grip clip, for at most eight updates. It checks the floor actor, facing cell and target again at idle. All six music players reached standing action 15 and all seven storage controls reached menu 3D. The selector in town is still the plugin panel. Native indoor music menu 62 requires a separate comparison of its controls.

## Piggy bank and the remaining fixtures (R121-R129)

The indoor reference for 2CA3 used three taps on the same actor. Each spent one Bell and advanced the resident statistic by one. The counter is separate from the savings account. The first outdoor probe reached the coin cue but left both values unchanged, so it was discarded. The implementation validates the active loan, resident, table +0x26B74 and state method +0x6590 before requesting the actor response. Only a successful paid response calls the game's pocket debit and statistic routines. The EUR profile verifies all five additional entry points. This interaction requires no new save field.

R126 and R128 showed the same three one-Bell steps and cue 10008A3. In R129 the test driver simulated an empty result from the available-funds check after two paid taps. The third tap advanced neither counter and produced no new handle. The old cue ID remained visible, an example of why cue ID alone does not prove playback. A genuinely empty wallet and a wallet containing only bags still merit checks. All runs used unsaved copies.

R127 repeated the seat cases from the front after a short approach. The blue bench, ladybug chair, balance beam and elegant bench reached the seated action and returned to idle. The cushion did not. The indoor stationary actors did not provide a reliable seated reference. Their grip traces are preserved for investigation. No chair logic was changed in this pass.

## Short taps and held inputs (R130)

One-poll A inputs still reached the stereo standing action, opened and dismissed storage, toggled the test lamp, started an instrument voice, produced the piggy-bank cue and flushed the urinal. A fourteen-poll hold left the lamp and piggy bank unchanged. The instrument sounded once on press. These holds showed an idle sample at update 9 before the longer grip at update 10. Check the visible transition against a house before changing the grab threshold. Both disposable layouts remained at generation 14 with all six placements and eight valid player checksums.

## Low seat investigation (R131-R132)

The indoor reference used Pockets, Display, then continuous movement toward the seat. A tap alone produced a grip and was a poor seating test. The cushion (2D42) and ladybug chair (2D88) both reached action 124 with clip 174 at X 272, Z 304. The cushion used cue 100099A on entry and 100099B on exit. Y returned the cushion after facing it.

The height filter admitted only 0 and 16. The cushion's native height is 9. Allowing the action alone restored entry, sound and exit in R132, but the game still computed chair distance 16 at player +0x8C8. Its lower-layer lookup looked at the ground item. The mod does not store the outdoor actor there. A reference to the live furniture item is needed at the height calculation.

## Low-seat height correction (R133-R135)

At EUR WA 0x682D60 the lower-layer item lookup for SetChairDistAt now returns the tracked item descriptor for a ready low seat. Other queries retain their original result. The game reads the signed height from byte 3 of the five-byte room record and computes the model offset itself. Neither the map nor player animation data needs to be rewritten. This adds one call-site hook with no new resource allocation or per-frame scan. The existing chair and stool entry rules still determine the approach.

R133 confirmed that the cushion reached distance 9 and offset -7. Several later inputs went to action 15 and were discarded. R135 repeated the test from a fresh boot. All eleven actors reached action 124 and clips 171, 174 and 175 were observed in sequence before idle. The round pillow reached distance 2 and offset -14. The four controls retained distance 16 and offset 0. See [the recorded samples](seats.csv).

R134 used the pocket route separately. The cushion, round pillow, floor seat, zen cushion, donut cushion and fruit panel cushion each completed Display, sit, stand and Y pickup. The cushion and round pillow were also checked visually. R136 completed the same pocket workflow with the round cushion, blue bench, balance beam, elegant bench and ladybug chair. After a conversation interrupted placement, the elegant bench and ladybug chair were tested on clear ground farther east. This completes the pocket workflow for all eleven samples. Both copied profiles were closed without saving and retained the six original placements and eight valid player checksums.

## Special furniture reference (R137-R139)

The indoor Lovely Phone (2CA1) enters standing action 15 and plays 10008A0, 10008A2 and 10008A1. The game runs the fortune script. For this actor the primary state is at +0x838 and the dialogue state is at +0x839. The word at +0x834 is a countdown. Earlier traces interpreted that countdown as the switch state.

The outdoor trash can opened native multi-select menu 2A but the initial actor-only trial stayed in action 15 after B. Its indoor transition request at 0x4E7508 depends on room state. The next trial opened the native picker directly. Cancellation preserved both seeded test items. Confirmation with mask 4000 removed only slot 14, leaving slot 15 intact. The phone reached the same opening dialogue as the house but needed an explicit hand-off at the end of the script.

## Native disposal and fortune dialogue (R140-R141)

For classes 75 and 76, the game opens its own multi-select picker through 0x20E9C8. Its button handler writes the result at 0x94FD3B and the selected pocket mask at 0x94FD44. Only result 1 and a nonempty mask can reach the game's disposal routine at 0x20E8DC. The mod must have observed menu 2A for this operation and revalidated the same player, displayed actor, resident, loan and selected pocket contents, including appearance flags. A missing or changed selection cancels the whole request. The plugin never clears individual pocket slots. Only one service can own the standing pose. Leaving the room drops the pending request.

R140 confirmed two-item selection with a pine chair and cushion in slots 14 and 15 of the disposable profile. Cancellation left both present. Confirmation removed both with mask C000 and cue 100080B on the trash bin. Reopening and cancelling did not reuse the previous result. The lid returned to idle and Y recovered the bin. In R141, all eight catalog entries in these two classes opened menu 2A and returned to idle on B. These were cancellation tests. They did not discard items on every model.

The phone and bamboo grass use the same native dialogue actor. Signal 4 starts the script. The town also requests primary phase 1 because the indoor dispatch checks for a house. The call ends only when the secondary state reaches 5 and the countdown expires. Signal 14 and primary phase 3 then end the call. Never infer completion just because there is no inventory menu. The Lovely Phone completed two calls and returned to idle with the expected closing cue. Bamboo grass displayed the native wish text and requested 1000948. Both returned to pockets with Y.

## Native scripted furniture (R142–R145)

The instruction manual (83), both Bellpoints (56) and Gossip Stone (84) share the standing pose and native signal 4. Each has its own script state byte at actor offsets 0x848, 0x834 and 0x840 respectively. Wait while the byte is 1, then send signal 14 and release the pose. This allows the player to read at their own pace. No text, tips or banking logic are implemented by the plugin.

R142 and R143 exposed an indefinite wait on the Gossip Stone. Its script at ModuleFtr + 0x1127C clears actor + 0x841 and requests phase 1 through 0x4E7A14. The indoor dispatcher skips that transition in town. The actor's animation update at module offset 0x165DC therefore never marked the clip complete. The existing animation hook now forwards this precise request to the active stone's own validated phase method. The game sets the completion byte. Other actors and indoor calls retain the original path.

R144 returned to idle on all eight scripted and trash trials. In R145, Display correctly refused the tile at the house entrance without consuming the stone. On clear ground the stone offered a secret, gave a catalog search tip and returned to idle. Y restored the original pocket. The Bellpoint showed the welcome and touch-control prompts, closed on cancellation and returned to pockets. No money was transferred. The manual also displayed its own prompt and could be dismissed and recovered in R142.

R146 checks the stone's phase method before entering the standing pose and again at the animation request. All eight [follow-up cases](services.csv) returned to idle with this check enabled. The test uses the same animation hook as the existing trigger resets.

## Bellpoint transactions (R149)

On the offline EUR WA town copy, place 2CA4 from pockets, face the machine, press A and advance the greeting. Choose Deposit on the lower screen, enter 123 and confirm. Menu 37 opened with 63,658 Bells available. The wallet changed to 63,535 and the account from 0 to 123. After returning to idle, reopen the machine and select Withdrawal. The keypad showed a balance of 123. Withdrawing 123 restored 63,658 in the wallet and 0 in the bank. Both operations closed with cue 1000961. Y returned the machine to the same pocket and the player entered the house normally.

The game owns the keypad, validation and transfer. No second balance update is needed in the mod. The lab read both counters independently of the menu text. No save was made. This test does not cover loan payments, coupon exchange or persistence.

The in-store Bellpoint 2ECA refused Withdrawal on an empty account. Quitting after entering 1 on the deposit keypad preserved both balances. Confirming the same deposit on a new visit produced 63,657 and 1. Withdrawing the Bell restored both original amounts. Each operation returned to idle.

## Console references (R148–R153)

The indoor Wii U (2F92) used cue 1000996 and launched Desert Island Escape in room 9D. The New Nintendo 3DS (3015) used 100098C and launched Puzzle League in room 9E. START and End game returned to the original house and idle action 6 in both trials. The first outdoor test displayed only a description. Passing the consoles' own phase changes through the animation hook restored the cues and fixed the handheld repeating its greeting.

The room query is dispatched by the dialogue object at actor + 0x12C. Its query 62 with argument 0 returned 0 in the house and 1 outdoors. An early lab probe copied too few method entries and crashed at the next call through offset 0x20. Never use the short probe for gameplay.

## Console dialogue and animation (R154–R155)

The offline town service checks the resident, stored copy, actor and ModuleFtr methods. It temporarily gives only the selected console a copy of its dialogue table. The copy uses 64 bytes including the header. The original handler runs first. At query 62 the original table is restored immediately, then the service checks for argument 0, result 1, answer 1 and a still-valid town interaction before returning the house answer. The common service exit and room teardown also detach the table. No global room identity changes. The native dialogue owns the choice and scene transition.

The existing animation hook handles phase 0 then 1 for the Wii U while its script byte at 0x8DC is 2. For the handheld, the script byte at 0x840 progresses from 3 to 4, requesting phases 0 and 2 respectively. Keep the player in the interaction through both stages. The handheld uses the seven-update grip from the indoor trace and the Wii U uses six. R154 launched Desert Island Escape from town and returned to the same coordinates with the Wii U still present.

R155 exercised both games through Pockets → Display → A on separate EUR WA copies. The player stood at X 2096, Z 2193 facing a console at X 2096, Z 2224. Each game reached the same room and title or mode screen as indoors. START → End game returned to town with action 6 at the original position and the console still occupying the same tile. Each console could be used again, declined and picked up with Y. The seeded pocket row returned to its original six IDs. The runs stopped before playing a round or saving. Cue observations are from muted runs.

R156 tapped and cancelled all eight handheld models in town. Each requested a native opening and closing cue and returned to idle. The [per-model results](services.csv) include both cue pairs. Only 3015 was used to launch Puzzle League. After the Wii U round trip in R155, a cancelled Bellpoint deposit also left the original wallet and account balances unchanged.

## First completed island and save checks (R157)

Two isolated profiles started with the same generation 14 layout and six placements. Each received one console in the empty pocket at index 12. The game placed it at (90, 68) through Display. The input driver reads both screens and sends controller and touch input. It does not write minigame progress or rewards.

The team escaped Beginner Island 1 with Butch, Queenie and Rory. Results showed 36,370 points against a target of 37,000, with 24% explored. Save and quit wrote generation 15 with seven matching dresser reservations. The first resident changed 70 minigame bytes. The other three retained their data. The score appeared at file offset 0x503D8.

The Desert Island Escape block starts at 0x5033C and contains a four-byte checksum followed by 0x28F0 bytes. The game uses MSB-first CRC with polynomial 0x04C11DB7, initial value zero and a final complement. Player inventory CRC32C is a separate check. The field groups in the local decompilation's SvMinigameData store four residents side by side within each field. The read-only checker reconstructs each resident independently. Changed bytes alone cannot prove that a reward arrived.

A fresh Azahar process loaded the placed Wii U from generation 15. The Beginner 1 selection screen retained the clear mark, 36,370 score, same companions and 24% exploration. No direct mail change appeared in this first save. Treat the clear mark, score target and mailed items as separate results.

To repeat the data checks, preserve the earlier garden_plus.dat outside the test profile. After the game finishes saving, run both commands on copies.

~~~powershell
python tools/check_minigames.py before.dat after.dat --player 1
python tools/check_layout.py after.dat path/to/sdmc/Vapecord --player 1
~~~

The first command expects a changed island record for only the named resident and valid checksums in both files. The second checks reservations in the matching layout. Verify the in-game leaderboard or unlocked menu separately after a cold start.

## Puzzle League checkpoint (R157)

Puzzle League uses the adjacent block at 0x52C30 with a 0x7F0-byte payload and its own MSB-first checksum. After two Story stages the game had written ten changed payload bytes while the player was still in room 9E. The island records and ordinary inventories were unchanged. The on-disk layout was still generation 14, as expected before a town save. A minigame checkpoint is not sufficient evidence that a new outdoor placement was saved. Use `python tools/check_minigames.py before.dat after.dat --game puzzle` for a dedicated Puzzle League run.

The opening Story stages unlocked Score Attack and Time Attack. An unlock is distinct from a gift. The [Puzzle League prize table](https://nookipedia.com/wiki/Animal_Crossing_Puzzle_League) lists 10,000 points in Score Attack for the Flower Fairy dress. The [island prize table](https://nookipedia.com/wiki/Desert_Island_Escape) ties the Desert Island map to meeting the target on every beginner island. These are test criteria, not results.

## Coupon collection and cold reloads (R157–R161)

The second escape on Beginner 1 scored 40,720 with 48% exploration. The game displayed a CAT Machine notification. After Save and quit the first score field at 0x503D8 held 40,720. The wallet was still 14 and the pending amount at 0x8DDC was 2. A cold start and Receive Coupons showed the two-coupon Desert Island Escape bonus. Collecting it raised the wallet to 16. After saving and restarting again, the machine still showed 16 and reported no coupons to collect. The census total also rose from 14 to 16. No second grant was made by the plugin.

For a controlled test without other earnings or spending, use `python tools/check_minigames.py target.dat claimed.dat --game claim`. Both files must have valid inventory and minigame checksums. This compares the combined amount in the five pending counters with the wallet change and requires both minigame records to remain intact. Only the actual CAT screen identifies the source of the bonus. A capped wallet or any unrelated change needs a different comparison.

Puzzle League Story progressed through Tortimer and Graham. Score Attack on Easy ended at 3,270 points. After leaving the minigame and choosing Save and quit, the Puzzle League payload differed by 19 bytes from the starting copy. The Easy score appeared at 0x52C9C. All island records were identical. The layout was generation 15 with seven matching reservations. After a fresh boot the placed handheld opened the game with Score Attack and Time Attack available, the Easy leaderboard showed 3,270, and Continue restored Kevin in stage 3. The minigame can checkpoint independently of the outdoor layout. Use a normal town save before quitting Azahar.

## Story retry and score retention (R161–R165)

After continuing the earlier save, story stages 3, 4 and 5 advanced two 32-bit markers at 0x52C34 and 0x52C38 together. A timeout on stage 5 returned to a retry prompt. The previous checkpoint remained intact. The successful retry advanced both markers from 4 to 5. The Easy score remained 3,270. For this controlled first-resident test, compare two checkpoints with `python tools/check_minigames.py earlier.dat later.dat --game story`. Through stage 6 the check requires both markers to advance together and a nonzero first Easy entry to stay the same. The ending has a separate rule below. Use `--game puzzle` for a general play session where these assumptions do not apply.

Add `--mail` to compare attached item counts after validating the shared storage CRC32C. It reports the selected resident's ten mailbox slots separately from the shared pool of 80 letters. A pool entry alone does not establish a recipient or delivery. A reordered mailbox will not count as a new attachment. The checker outputs item IDs and quantities only.

After quitting Azahar partway through stage 6, a cold launch offered Continue and restored the Isabelle campaign. The first two completed campaign boards were reset. Record the last completed stage as the checkpoint. Avoid promising resume at the exact board, particularly after an interrupted game. A repeated stage 6 loss did not roll back either stage marker or the Easy score. No mail increase was found in the earlier stage 2 save or in the island coupon collection comparison.

## Puzzle League mail and full pockets

A copy with five completed Story stages had no fruit-panel prizes in the mailbox at the first checkpoint. After resuming stage 6, the next town save had two new Nintendo letters. Both Story markers were still 5. The letters explicitly named Puzzle League and offered the fruit-panel floor (248F) and fruit-panel wall (23E7). This places delivery before a stage 6 victory in this run. The precise unlock condition and delivery time are separate questions.

With all ten carried letter slots full, the second letter stayed in the mailbox. On the disposable copy, we took the first present, opened it, cleared the empty letter and equipped a shovel to free another pocket. Reopening the mailbox moved the second letter into the available slot. Taking and opening its present put the second prize in pockets. Save and quit retained both items, the original minigame payloads and all seven outdoor reservations. After closing and reopening Azahar, both names appeared again in pockets. A second Save and quit passed the same check with no extra copy in pockets or new attachments in the mailbox or shared letter pool.

For this controlled test, run `python tools/check_minigames.py delivered.dat opened.dat --game gifts`. Use the town save with both letters still in the mailbox as the first file. The check expects one of each prize to leave the mailbox, no matching attachment on carried letters and a gain of exactly one of each unwrapped item in pockets. It also validates both minigame blocks, resident checksums and shared storage. This check covers these two prizes only. Use the in-game letter text to confirm their source.

## Normal Story ending and replay

The outdoor handheld completed all seven stages of normal Story in EUR Welcome amiibo 1.5 on Azahar. The test controller matched fruit using the displayed board. Prioritising combinations of four or more and chains helped with Cornimer. After the Isabelle victory the two markers read (6, 6). After Cornimer the game returned to the mode screen and they read (0, 7). Only these two payload bytes changed at that checkpoint. Checking for two matching counters would have rejected a valid ending.

Run `python tools/check_minigames.py stage6.dat ending.dat --game story --mail` on the first normal run with the existing Easy score. The checker accepts the first marker resetting only when the second reaches 7. Both the immediate ending checkpoint and subsequent town save passed. No new attachment appeared in that comparison. The wall and floor were already in the mailbox.

After Save and quit and a full emulator restart, we walked back to the same outdoor console. Story, Score Attack, Time Attack, Garbage Attack and Candy Mode were available. The Easy board still showed 3,270. In Story, Tortimer offered a new panel type and the choice between **Bring it on!** and **Let's play normally.** Let this dialogue play to verify the unlock. Skipping it took the test directly to the amiibo prompt. This verifies the harder option survived the restart. Completing that difficulty remains a separate test.

### Story completion prize

The save made after reopening the outdoor handheld and checking the replay prompt contained one new Nintendo letter. Its text confirmed Story completion and identified a fruit-panel cushion (30A2). The stage 6 checkpoint and the first town save after the ending had no such attachment. The later save still had (0, 7) and 3,270. Use `python tools/check_minigames.py stage6.dat later.dat --game story --mail` to see the checkpoint and mailbox increase together. Check the mailbox again after a restart before diagnosing a missing reward. These observations do not establish a required wait or a need to replay the game.

A second cold boot confirmed the completion letter on screen. We read it and left the cushion attached with the carried letter slots full. After saving again the mailbox held exactly one 30A2, the Puzzle League payload was byte-for-byte unchanged and all seven outdoor reservations passed validation.

### R1848 Score Attack

In an isolated EUR Welcome amiibo 1.5 Azahar town, launch Puzzle League from the restored outdoor New Nintendo 3DS (3015). Easy runs scored 8,866, 1,690 and 16,941. The results screen and saved leaderboard agreed on 16,941, 8,866, 3,270, 1,690 and 0. Read five little-endian scores at 0x52C9C with stride 8. The intervening words can change.

Run `python tools/check_minigames.py before.dat after.dat --game score --mail` with the save just before the winning run. It checks a new first place, the four retained scores, Story markers and island records. Inspect the reported mail changes separately. The minigame checkpoint and first Save and quit had no new attachment. After a cold boot and another Save and quit without replaying, the mailbox gained one Flower Fairy dress (26EC). The shared pool had no increase. This does not establish a minimum score or delay.

Story stayed at (0, 7). Both town saves passed `check_layout.py` at generation 15 with seven reservations including the tabletop item and handheld. All eight player checksums passed.

### R1848 Story replay

From the saved outdoor handheld, choose Story and answer Tortimer with **Bring it on!**. Tap Play without an amiibo. The extra peach panels were visible in the opening match. A test driver that treated them as immovable missed legal swaps. Include them when comparing play or retry counts.

The first three preliminary rounds left the Puzzle League block unchanged. After the match with Tortimer the two words at 0x52C34 changed from (0, 7) to (1, 7). After Queenie they read (2, 7) and Kiki appeared. Run `python tools/check_minigames.py previous.dat next.dat --game replay` on adjacent intermediate checkpoints. The normal first-clear check expects both words to advance together. Replay keeps the prior clear at 7. The checker verifies all five Easy scores and island records. It does not infer difficulty from those two words or accept a final reset as proof of victory.

The Queenie checkpoint matched the on-disk town byte for byte before exiting the emulator. Generation 15 retained seven reservations and all eight player checksums. After a full restart, open the restored handheld, select Story and accept the Continue prompt. Kiki returned with two completed opponents. Her board still included peach panels.

After defeating Kiki, the game showed a CAT Machine reward prompt and advanced to Cyrus. At (3, 7) the household still had 14 coupons and zero pending. Quit Game during the next stage and use Save and quit in town. The Puzzle League payload stayed identical and the wallet still held 14, with one coupon now pending. Check the town save before treating a missing pending coupon at the match checkpoint as lost.

R1849 used the same save after a cold boot. At town hall, Receive Coupons identified a Puzzle League bonus of one. The wallet rose from 14 to 15. A second request showed no coupons. After Save and quit, `python tools/check_minigames.py pending.dat claimed.dat --game claim` verified one credit, zero pending and unchanged minigame progress. Generation 15 retained all seven placements. After another cold boot the CAT Machine showed 15 and still offered no coupons.

For a single-source comparison, add `--bonus puzzle` to `--game claim`. The bonus was in the last of five pending fields at 0x8DE4 for player one. The earlier Desert Island Escape award used 0x8DDC and passed `--bonus island`. These checks reject mixed sources. Omit the bonus option to test a combined payout. After the coupon test, Continue resumed Cyrus with the extra panels. Clearing his match advanced (3, 7) to (4, 7) without changing the Easy scores, island records or seven reservations.

### R1849 Stage five and declining a retry

The harder replay reached (5, 7). After the three preliminary boards, Isabelle won the opponent match. During retries the save still matched the entire archived stage-five file. Choose No at Play again, then Start and Quit Game from the mode screen. The outdoor furniture returned. Save and quit in town retained the exact Puzzle League payload, island records and 16,941 top score.

The stage-five checkpoint had 15 coupons and none pending. The town save had 15 and one pending in the Puzzle League field. After restarting, the CAT Machine named Puzzle League and offered one. Collecting and saving raised the balance to 16 with zero pending. Both saves passed the seven-placement check at generation 15. The additional award occurred during the run covering stages four and five and Isabelle retries. The observations do not isolate the triggering action.

## Player and actor animation audit (EUR WA 1.5)

A desktop TV (2F28) placed from pockets in the resident's house provided the first reference. Each update recorded the player's action, actual model clip, action frame, map position and yaw. A separate model callback recorded the actor state and world pivot. These are different clocks. Action 196 alone cannot identify a pose, and seeing a switch change state cannot establish that the player used the right clip.

| Input | House reference |
|---|---|
| Tap A | Action 98, clip 159 on updates 2 through 7. No raised switch clip 168. |
| Push | Hold 159, action 102 with 162 for the wind-up, action 103 with 163 for travel. Furniture state 4. |
| Pull | Hold 159, action 100 with 160 for the wind-up, action 101 with 161 for travel. Furniture state 5. |
| Y on floor TV | Action 67, clip 37, actor state 6 from update 1 through 7. |

Both directions spent six updates in the opening action and 25 in travel. The player kept yaw 8000. The map position stayed fixed during travel and changed by 32 units at the handoff to action 99. The TV pivot moved over frames 3–23. The old outdoor pull deliberately let the player walk backward, which changed facing and let go of the grip. The earlier notes on walking describe the superseded implementation.

### Locked travel, turn and pickup

For the player, use the loaded human bank and non-cancellable animation action 196. Keep the reach active while A is held by maintaining the action countdown at +0x5C0 only while the current clip is 159. Lock the stick through the last update of the move, including when A is released early. Use the facing yaw for both directions. Passing the displacement yaw into state 5 made the TV slide away before snapping back. At the final step update the player's current and previous XZ together. Updating only the current position let collision rewind the player into the piece. Check the retreat tile before committing the pull.

In the house, left input produced clip 165, right input 164. Each action 104 lasted 24 updates even though state 3 ended at frame 15. Both clips had previously been assigned by name and played only for their default length. The indoor desk TV on a ranch table used clip 166 with the shrink on frames 4–10. Floor pickup used clip 37. State 6 owns the disappearance sound, particle request, uniform scale reduction and destruction. Its update at 0x571A18 decreases scale at actor +0x2EC by one seventh. The matrix pivot remains unchanged. A scale observation therefore requires reading the actor scale separately. Keep streaming eviction and failed placement cleanup on the immediate retirement path.

### Azahar movement regression

On the isolated town copy, the desktop TV moved north from Z 1712 to 1680 and back. The player stayed at X 2736, moved from Z 1750 to 1718 and back and kept yaw 8000. Changing the stick to left during the push and right during the pull never started a walk during travel. Early release during the reach produced no slide. A blocked retreat kept both positions. Holding through two turns produced two clip 165 turns in one direction and two clip 164 turns in the other, with one grip sample between them. A short tap still switched the screen. The grip threshold follows the 18-update reach in the house. Releasing after the tap window but before the grab cancels the input.

The tabletop test exposed a separate failure. Clearing the parent link at the start of pickup left the flat-screen TV drawn after ownership returned. The parent must keep updating the child until state 6 destroys it. The plugin now keeps the link through the shrink and clears a stale slot after removal. A flat-screen TV (2D31) and desktop TV (2F28) used the same spot in succession. Both reached scales 0.857, 0.714, 0.571, 0.428, 0.285, 0.142 and zero at frames 4–10. On the floor, state 6 appeared on frames 2–8 outdoors and 1–7 inside. R193 below removes that delay. The audio and particle requests come from the native actor. Sound and particle appearance still need separate comparison.

### Storage references

Tapping a dresser indoors can produce more than a menu and a drawer animation. Sample the player after the grip as well. In the isolated tests the native menu was 3D. Some reused indoor fixtures started open and never played the opening. Only a closed fixture with a confirmed open and close counts for these timings.

| Class | Open | Wait | Close | First idle after cancellation on update 89 |
|---|---|---|---|---|
| 23 | 179 | 180 | 179 in reverse | 98 |
| 24 | 181 | 182 | 181 in reverse | 104 |
| 25 | 183 | 184 | 183 in reverse | 99 |
| 26 | 159 | 159 | 159 | 109 |

The normal outdoor storage service keeps ownership of the player and inventory. EUR WA AcPlayer::PlayAnim at 0x68D62C is the target of the call at 0x6823F8. Both are checked before enabling the plugin. The presentation path must never invoke the indoor-only action handlers.

All seven previously sampled dresser cases reached menu 3D and returned to idle. The first retest showed one idle sample on update 8 between the grip and the opening. Maintaining the grip pose through the standing action handoff removed it. The opening, waiting and closing clip transitions then matched the house. The class 26 control kept 159 until update 109. During a failed test a resident holding a shovel used action 75 instead. That run is excluded.

## Player position after sliding (R191–R192)

The earlier check of actor XZ and facing missed a second displacement in the rendered player. When the slide ended the plugin moved current and previous XZ by one tile, but the animation still contributed its own local translation. The resident could appear a tile ahead of the collision position and stay offset during idle.

The EUR WA indoor end handlers at ModuleIndoor +0x518C8 and +0x51910 both write the destination and then call the import at +0x3B7C. This resolves to 0x1AC034, which clears the human model's local root translation. The outdoor path now does this once at the same handoff. The wind-up and travel use the facing of the selected tile. Independent tabletop movement holds the player in place and uses a stationary grip during travel. It does not apply the floor step.

In an isolated Azahar town, log actor position (+0x14), previous position (+0x20), map position (+0x424) and model base (+0x460). Compare the final travel sample with the very next update, before any test repositioning. Values below are absolute Z changes in game units for a north-facing desktop TV. One tile is 32 units.

| Input | Map before fix | Map after fix | Model base before fix | Model base after fix |
|---|---:|---:|---:|---:|
| Push | 31.8 | 0.0 | 32.4 | 1.3 |
| Pull | 31.8 | 0.0 | 32.1 | 0.8 |

R192 recorded 12 completed floor steps with both directions of travel on all four headings. At the handoff, actor XZ advanced 32 units and the map position stayed within 0.4 units of the new actor position. A TV on a ranch table slid away and back without changing player XZ. This is an emulator regression check for the recorded cases. Other footprints and physical hardware still need testing.


### Walk-up seating and pickup onset (R193–194)

A short press on a seat now plays the grip. The native walk-up can seat the player on a cushion, but the space captain’s seat stopped a northbound player 31 units from its center through 55 polls. The walking fallback checks local action 13, forward stick, no buttons, stationary XZ, cardinal alignment and a ready seat at the collision face. It reuses the approach and height checks and calls the existing sit request. The game owns entry and exit. No additional hook or model bank is required.

In R194 a tap on 2E51 returned from 159 to idle. Walking north then reached clip 171 at tick 1927 and seated clip 174 at 1952, centered at (2736,1712). The resident stood up toward the south and Y returned the chair. Repeat with side, corner, blocked and non-cardinal approaches before signing off the full seat catalog.

The EUR WA StartAnimation path writes action 196 at 0x64CCDC and resets its frame counter before returning. Check the action, requested clip, resident and actor at that point for floor pickups. The earlier service-only check missed frame zero. The captain’s seat and desktop TV now shrink over updates 1–7. On the TV the recorded scale in thousandths was 857, 714, 571, 428, 285, 142, 0 in both rooms. The visible player clip still reads 12 on update 1 and 37 on update 2. At that stage the tabletop cue waited for frame 3 of requested clip 166. See the later [frame-aligned comparison](table-pickup.md) for clips 166 and 167 and the current transfer and shrink timing. A full-pocket Y request left the tabletop TV in place.

### Player pose comparison (EUR WA, R194–196)

A clip can play in the right state and still stop at the wrong pose. In R194 the resident's hands spread from 8 to 20 units apart during both desktop TV turns and stayed there. Indoors they returned to 8. R195 reverses the same clip halfway through the 24-update action. The check requires action 196 and matching requested and displayed turn IDs. Input remains locked, with one rotation of the furniture. A reverse request only changes the player pose.

The measurement build reads five bone positions through the same routine used by the game at 0x6541C8. At each input poll it records the tick, room, then XYZ for the base, left hand, right hand, left foot and right foot, in hundredths of a unit. The normal plugin contains no bone sampler. For a north-facing TV, align the first travel or turn action frame 1 in each scene. The outdoor displayed clip field can lag the request one update. Never align by searching for the smallest error.

Use `python tools/compare_pose.py house.log town.log HOUSE_TICK TOWN_TICK FRAMES` with 25 updates for travel or 24 for turning. The comparison takes the largest absolute difference among ten pairwise distances on each update. It detects changes in limb spacing even across scenes with different cameras. It cannot detect a rigid displacement of the whole player, so also check model position against the actor, map and furniture pivot. Quantization, walking approach and the previous pose affect the results.

R196 uses the EUR WA indoor blend durations. The four slide literals at ModuleIndoor +0x52180, +0x52284, +0x53858 and +0x5390C import 3.0 from 0x844FF8. The turn literal at +0x53110 imports 8.0 from 0x844FF0. Action 196 defaults to 6.0. Keep the lock and apply the appropriate duration before the first model update. Only movement clips get the override. The [per-update comparison](movement.csv) uses a desktop TV 31 units from the player, with R194 indoors and R194 / R196 outdoors.

| Motion | House start | Old town start | New town start | Old peak | New peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| Push | 3911 | 6974 | 2020 | 0.752 | 0.119 |
| Pull | 3675 | 7036 | 2080 | 1.723 | 0.095 |
| Left input | 4631 | 7086 | 2132 | 12.020 | 0.424 |
| Right input | 4687 | 7152 | 2202 | 12.020 | 0.422 |

Both steps changed player Z by 32 units. The model base changed by 0.8 units across each handoff. Floor TV pickup shrank on updates 1–7 and tabletop TV pickup on updates 4–10. R196 also confirmed grip followed by walking entry on an exotic bench at (2000,2192). These are measured differences on the EUR WA emulator. They do not establish identical motion for every item or approach.

### Two-cell turns and off-centre movement (R197–198)

On the exotic table (29E4), face north at the eastern end and turn left. The house requested clip 165 and actor yaw C000. Town requested the same clip but yaw 4000. The table swung through the player. The collision reservation used the original western anchor, so after streaming, the table reappeared one tile away on both axes.

The actor can change pivot to the other end before a turn. Use the live actor position at +0x14, validate it against the current footprint and model centre, and calculate the next saved anchor relative to that pivot. For a far-end pivot subtract the new orientation's one-cell axis from the pivot cell. Reserve the new footprint and swept cells before starting the action. Left input subtracts a quarter turn. Right adds one. Tabletop turns share the corrected input direction. No save format change is required.

| North-facing approach | House centre change X, Z | Town centre change X, Z | Final yaw |
| --- | --- | --- | --- |
| East end, left input | +16, −16 | +16, −16 | C000 |
| Same end, right input after outdoor stream reload | −16, +16 | −16, +16 | 0000 |
| West end, left input | Blocked | Blocked | 0000 |
| West end, right input | −16, −16 | −16, −16 | 4000 |

Across all three accepted turns, the relative model XZ sampled to tenths of a unit, actor yaw and state matched on all 24 updates starting with state 3. The first outdoor turn ended at (2768,1696). Moving away and returning restored that centre. This test covers streaming within a session. Cold save/reload of a far-end turn still needs testing.

A separate northward push and pull started 10 units east of the western cell centre and 31 units south of it. Both scenes retained the lateral offset and returned the table and player to their starting positions. Across 25 travel samples the largest [pose distance differences](#player-pose-comparison-eur-wa-r194196) were 0.195 for push and 0.424 for pull, rounded up. Compare house R196 ticks 2459 and 2491 against town R198 ticks 3294 and 3354.

### Walking contact and seated position (R199–200)

The indoor exotic bench keeps the player's lateral position. Starting at (272,342) or (282,342) and walking north, the resident stopped at Z 335 and sat at Z 308, four units south of the bench centre. Earlier outdoor trials centred the first resident on the cell and put the second seven units forward.

The decompilation's GetSitdownOffset and EUR WA 0x6E51EC select 7 outdoors and 4 indoors. At the stage-kind test at 0x6E5218, retain the existing indoor result only while the offline resident is using a tracked seat identified by SetChairDistAt. The original stage query still handles other scenes and untracked furniture. The hook has runtime and offline instruction checks, including the reference to the 4.0 constant. The native animation continues to calculate the seat height, interpolate motion and choose the exit.

For walking entry, the game counts ten contact updates at 0x18CE60. Reading previous XZ alone let the fallback count part of the walk as contact. Keep the last input position and yaw and restart the count on movement, release or a change of direction. Check for a furniture actor once after a sustained stop. Use the resident's real contact position for fallback entry. This avoids a lookup every frame of normal walking.

The [approach log](seat-approaches.csv) separates R199 (initial offset fix) from R200 (stationary timing). Direction is the direction of travel. A dash means there was no seated transition. Each attempt starts 38 units from the contact cell along the approach axis. The test holds the stick for 27 polls, releases and requests an exit. Side exits start with 176 or 177, then use 175. The timing column counts updates from the first logged stick input to the first entry clip.

- Exotic bench 29E2 reached clip 171 after 16 updates in the house and in R200, followed by 174 after another 25 updates. Both bench cells worked outdoors. Offsetting X by ten preserved that difference on the seat. The peak pose difference during entry was below 0.016 units on both paired approaches. Exit peaks were 0.013 and 0.186 units over 26 samples. Compare house entry ticks 3656 / 3766 and exits 3693 / 3803 against town 1910 / 2020 and 1947 / 2055. The off-centre exit began after two fewer seated updates outdoors.
- In R199 the green chair 2A24 accepted the front and both sides and rejected the back. The box corner sofa 2DA0 accepted two adjacent faces and rejected the other two. The cushion 2D42 accepted all four headings. R200 repeated both green chair sides, both open sofa faces and two cushion directions after changing the timing. The cushion used the native centred position.
- The space captain’s seat 2E51 accepted both a centred and a ten-unit offset approach outdoors, with clip 171 after 17 updates. The house sample facing west produced a grip on A and did not sit after prolonged walking. The side-entry reference in R203–205 below supersedes this early front-only test.

### Blocked moves with large furniture (R201)

A blocked slide cleared the grab immediately after wind-up. With A still held, the same stick input could move the player or turn them away. In R199 the blocked pull on the giant teddy bear changed yaw from 8000 to C4C0. The next sideways gesture walked past the bear.

On refusal, stop the drag and resume the grip while A is held. Ignore repeated requests in that direction until the player releases or changes the stick. A rejected turn follows the same retry rule. Releasing A cancels the grip. This uses one direction field and no additional hook.

On the level patch facing north at X 2746, Z 1775, the nine-cell giant teddy bear 3039 refused the push and pull. The player kept yaw 8000 and the same XZ through both. Each attempt returned to clip 159. Left then right turned the bear without a step. The four-cell exotic bed 29DF moved north one tile, blocked the retreat and accepted both turns. At the successful push handoff the player's model base changed by 0.8 units and the map stayed within 0.2 units of the new player position. Both tests used a lateral offset of ten units from the approached tile.

### Six-cell pivot selection

With the sandbox 2F48 centred at (2736,1728), the live pivot changed from (2720,1728) at placement to (2752,1728) after approaching its other half. The old guard recognised just the first point and rejected all subsequent turns on that side. The two-cell and six-cell paths now share the same quarter-turn calculation. Accept a second pivot only if the last rendered centre agrees with the reserved footprint. Use the orientation to find the half-tile offset along the long axis. When the pivot is reversed, the original pivot rotates one whole tile around the new pivot. Convert the result back to the saved anchor and validate the swept cells as before.

Host tests cover four successive turns in each direction starting from every six-cell orientation, with both pivot choices. They reject a stale rendered centre. No new allocation or save record is needed.

In R202 the sandbox turned from yaw 0 to C000 and its centre moved to (2752,1712). Streaming it out and back restored the same centre. The first stick attempt on return walked east without starting a grip. The trace does not establish why it missed. On a repeat after waiting for the grip target, the reverse turn returned the centre to (2736,1728). Check input during streaming separately.

A push at X 2746 moved player Z from 1775 to 1743. The pull from that position was refused and the player stayed put. A new run repeated the push and pulled from the adjacent cell at X 2768. The player stepped back to Z 1775. Model base changes across the handoffs were 0.8 and 1.1 units. The map stayed within 0.3 units of the new player position. These larger-piece trials were outdoors only.

### Grabbing during a restore (R203–204)

The game could show the ranch table while the grab hook still returned control to normal walking. In the copied EUR WA town, leave the loaded area, return to (2096,2287) facing north and hold L + A with a turn input. The actor was registered but had received only 20 or 22 model updates in two missed attempts. The previous guard required 30. The tabletop TV also needs its own attachment and startup time. A fresh pocket throw still requires the full initialisation window.

A restored, registered floor actor in state 2 can start a reach after its first matrix. Movement and interaction still require full readiness. During the reach, keep the streaming service running so the child can attach. Cancel on release during the wait, loss of the target, replacement of the player action or timeout. No direction is replayed from an earlier input. The wait counts at most 90 updates and needs no new model or heap allocation.

Five repeated returns with the same table recorded 18, 34, 41, 51 and 71 floor matrices at the press. A sustained L + A turn stayed at (2096,2287) and used hold 159 and turn 165 on every pass. These are single-session streaming trials. They do not prove readiness before any model appears or on every cold boot.

### Independent tabletop rotation (R204)

The flat-screen TV 2D31 moved diagonally across the tabletop in a straight line, one update behind the actor yaw. At the halfway yaw the model centre should follow a quarter circle of radius 16. The attachment now synchronises just before model construction at EUR WA 0x5704B4. The relative yaw and local translation advance together. The twelve-step quarter turn uses a small table of sine samples with linear interpolation. A single-cell piece only needs the yaw change. Slide timing stays on the input update.

With the TV on the ranch table, L + A and left moved yaw from 0 to C000 and centre XZ from (2112,2256) to (2096,2240). At yaw E002 the recorded centre was (2100.6,2251.3), compared with (2105.3,2249.3) before the change. The table remained at (2112,2240), yaw 8000. The first visible displacement now coincides with the first yaw step. These measurements describe the outdoor independent-turn control.


R203 house input L + A turned the entire ranch table with the TV attached. Outdoors L + A intentionally selects the TV alone. Compare the TV centre relative to its starting point from the first state-3 update of the rotating actor (table indoors, TV outdoors). The [24 recorded XZ samples](tabletop-turn.csv) matched to tenths of a unit throughout the left turn. This checks the TV path. It does not make the two controls equivalent. A alone remains the outdoor control for turning the loaded table.

R204 also repeated the sandbox repro. Releasing after five polls at 12 model updates cancelled without moving. Pressing at 24 updates and holding through readiness completed the reverse turn. Rejections into an occupied tile still retained the grip.

### Space captain’s seat (R203–205)

A front approach hit the control panel indoors. With the seat facing south, walking west from its east side triggered clip 173, followed by 174. Exiting to the east used 177 then 175. The previous outdoor fallback forced a front sit after a sustained stop. Class 18 now relies on native side entry. The existing outdoor escape check remains in place to avoid trapping a seated player.

R205 confirmed the front refusal and the complete side sequence. After a left turn to C000 the open approach moved to the south. Walking north triggered the same entry, and moving south stood the player up. Y returned the rotated seat. R199 and R200 front-entry rows are historical observations and no longer describe the controls.

The final R205 build also repeated the TV test with the restored table. A turned the loaded table left and back. L + A then turned the TV alone left and back. Both left turns matched the 24 house XZ samples in the [tabletop trace](tabletop-turn.csv). The independent control leaves the table fixed by design.

### Special seating comparison

R203 house and R205 town, offline EUR WA 1.5 on Azahar. The columns below report the peak difference in pairwise bone distances in game units, rounded to three decimals. Use the indicated ticks in the [pose comparison](#player-pose-comparison-eur-wa-r194196) for 25 entry samples and 26 exit samples (41 for the captain’s seat). Idle duration varies with the time of the exit input.

| Seat | House entry / exit | Town entry / exit | Entry peak | Exit peak |
| --- | --- | --- | ---: | ---: |
| Captain’s seat 2E51 | 2837 / 2875 | 1974 / 2013 | 0.878 | 0.079 |
| Massage chair 2C71 | 3698 / 3735 | 2634 / 2671 | 0.015 | 0.013 |
| Massage recliner 2F8D | 4300 / 4337 | 3118 / 3153 | 0.015 | 0.185 |
| Lab chair 2B42 | 4900 / 4937 | 3596 / 3633 | 0.015 | 0.013 |

All three class 17 models used 171, 174 and 175 from the front in both scenes. The tested approach from the east did not seat the resident on those models. This comparison does not measure massage effects, sound, or haptic feedback. The captain’s seat entry still has the largest measured difference.

### Powered tabletop cold reload (R206)

On an isolated EUR Welcome amiibo 1.5 Azahar profile, face north from (2096, 2287). Turn the flat-screen TV (2D31) left with L + A on the western half of the ranch table (29F0). Use Save and quit, wait for confirmation, close the emulator and start a new process.

Generation 16 retained seven placements and passed all eight player checksums. The TV in dresser slot 176 changed from (65, 70), turn 0 to (65, 69), turn 3. Its power stayed at 2 and its support still referred to slot 179. The table retained (65, 69), turn 2. After boot the TV centre was (2096, 136, 2240) at yaw C000. L + A right returned it to (2112, 136, 2256) at yaw 0000 with a live picture. The table stayed at (2112, 112, 2240), yaw 8000. Both turns passed through (2100.6, 2251.3) in XZ at turn frame 9. R210 repeated the independent left turn after streaming back from the seating tests on a second profile. It reached the same sideways endpoint and left the table fixed. This covers a fully restored pair. Test input during restoration separately.

### Captain’s seat approach controls (R206–208)

A player entering 2E51 from the east reaches clip 173 at the same XZ offset in both scenes. The preceding walk changes the blend. From 31 units away, the 25-update peak bone-distance difference was 0.016 (R206 house 3667, town 3971). From 38 it was 0.878 (3823 and 4132). The magic lamp at X +64 in the house pushed the resident to +33 on the first walk update. The town resident reached +37.2. Clip 13 ran for 11 and 12 updates respectively.

A desktop TV at +64 in town pushed the player to +33 **before** walking. The resulting 10-update walk increased the peak difference to 1.670 (R207 tick 4120). With clear space and a 35-unit town approach the walk took 11 updates and the peak fell to 0.016 (R208 tick 3273 versus R206 house tick 3823). Preserve native collision. Forcing an earlier transition on every outdoor approach would perturb the matched cases. These comparisons isolate entry pose, not the exit or the seat's own effects.

### Occupied chair updates

R206 captured the sit cue in both scenes. Only the house continued with motor and captain’s seat cues. EUR WA 1.5 skips two independent operations in the village.

* During controlled seated action 124, the house calls 0x4E71F4 at 0x67C6A8. R207 also calls it at the village check 0x67C71C when the local player's tile contains the same ready seat. Keep the original village result for the stick and credits logic. The native routine handles classes 17 and 18. This recovered the continuous motor on 2C71.
* R208 showed the occupied flag at actor +0x308 on 2F8D but no skeletal or material controller. R209 enables the native chair setup at 0x18D108 only for tracked or currently spawning offline actors. The game checks the class at 0x18D118 and binds the model at 0x18D150. The recliner now has both controllers. The material constructor at 0x4EC038 stores its model at +0x18 and clears +0x14. The other two constructors use +0x14. R210 checks each corresponding field before allowing the idle reset.

No new model slots or sound banks are reserved. The native controllers use the existing model bank. Verify memory headroom with six animated actors on hardware.

### Seat sound timing

In the same muted Azahar profile, compare the house (R206) with the town (R210) using [the cue reader](../tools/seat_cues.py). On the massage recliner, pressing A while seated did not restart the effect. Standing early skipped the ending in both scenes. The second trial stayed seated through the ending. Both trials matched all observed cue starts by action, clip and frame.

| Recliner cue | Clip | First live frame in both | First inactive frame indoors | First inactive frame outdoors |
| --- | ---: | ---: | ---: | ---: |
| Sit 01000845 | 171 | 16 | 19 | 20 |
| Start 0100099C | 174 | 8 | 18 | 25 |
| Motor 0100099D | 174 | 71 | 99 | 122 |
| End 0100099E | 174 | 246 | 257 | 265 |
| Stand 01000846 | 175 | 1 | 5 | 7 |

R209 showed the same recliner release frames in a second town profile. A handle is sampled once per model update. These counts cannot establish actual duration in seconds. The diagnostic writer logs multiple models indoors and usually one at the outdoor test site. Confirm with an audio capture and a low-overhead timer before changing sound duration.

The lab chair 2B42 (R209 house) and massage chair 2C71 (R206 house) both matched R210 town. Sit cue 01000957 began at clip 171 frame 16. The separate effects 0100084B and 0100084C started at clip 174 frame 3 and the handles cleared at clip 175 frame 2. Both seats returned to pockets. In the two shorter captain’s seat trials the house and town both triggered 0100090C at 173/16, 0100090E at 174/13 and 177/2, then 0100090D at 177/16. R209 had missed the second 0100090E in the first trial. A longer sit (R209 house and R210 town, fourth captain trial) triggered 0100090E at seated frames 13, 37, 61, 85, 109 and 133 in both scenes.

| R210 town pose check | House entry / exit | Town entry / exit | Peak entry / exit difference |
| --- | --- | --- | --- |
| Recliner, early exit | 2624 / 2803 | 1906 / 2085 | 0.015 / 0.013 |
| Recliner, full cycle | 3002 / 3317 | 2160 / 2475 | 0.015 / 0.013 |
| Lab chair | 5470 / 5649 | 2824 / 3005 | 0.015 / 0.160 |
| Massage chair | 2100 / 2281 | 3346 / 3527 | 0.015 / 0.013 |
| Captain, 31 units | 3667 / 3723 | 3871 / 3929 | 0.016 / 0.215 |
| Captain, 38 units | 3823 / 3877 | 4030 / 4083 | 0.878 / 0.085 |
| Captain, matched walk | 3823 / 3877 | 4183 / 4237 | 0.016 / 0.016 |

Use 24 entry samples starting at frame 1, then 26 exit samples or 41 for the captain. House samples are R206 except for the lab chair. These are peak differences between pairwise bone distances in game units. They do not measure the chair mesh.

### Buffered seat comparison

R211 replaced per-model text writes with an in-memory trace and guest ticks. The apparent difference in recliner motor duration in R210 disappeared. At this sampling rate 0100099C stayed live for 55 samples (1.98 s) and 0100099D for 166 samples (5.90 s) in **both** scenes. The ending handle lasted 56 samples in the house and 57 in town.

R212 and R213 suspended test input file polling and player log writes during action 124. The automation requested exit at seated frame 275 in both profiles. The [optional recorder](test.md#buffered-seat-comparison) buffers at most 400 records of 488 bytes and flushes after standing. The normal plugin excludes the recorder and test controls.

| Trial | Peak player pose error | Peak joint translation component error | Peak joint rotation component error |
| --- | ---: | ---: | ---: |
| Massage recliner 2F8D | 0.001935 | 0 | 0.000103 |
| Massage chair 2C71 | 0.001935 | 0.001396 | 0 |
| Lab chair 2B42 | 0.001935 | 0 | 0.000184 |
| Captain’s seat 2E51, contact start | 0.001753 | Material only | Material only |
| Captain’s seat 2E51, matched walk | 0.001753 | Material only | Material only |

The comparison covers 329 updates per front approach and 344 per side approach, including state changes at frame zero. The sampled furniture animation frame matched throughout. Each front seat had two skeletal joints. The massage chair's moving joint travelled 10.64 game units from its starting point and the recliner’s footrest rotated about 45 degrees in both scenes. The captain’s seat uses material animation. See the [panel comparison](#captains-seat-panel) below.

The pose metric uses the largest absolute difference between matching distances among the player's base, hands and feet. Translation and pose use game units. Rotation uses dimensionless matrix entries. For each seated update subtract the entry matrix for that joint and project the change onto the initial root axes to remove the village curve. This measures motion, not absolute alignment. Samples use floating point rather than the earlier hundredth-unit coordinates. Matching the walk and seated duration removed the large residual blend differences. The test does not justify forcing the player into a fixed entry pose.

R212 observed the recliner start and motor handles at frames 8 and 71 for 56 and 176 samples respectively, with guest lifetimes of 1,872 and 5,883 ms in both scenes. The motor handle remained live at frame 246. Neither trace showed a new ending handle then. The earlier slower runs did. The lab and massage chair effects started on frame 3 and remained live for about 9,317 ms. The captain's loop did not acquire a new handle on every cycle, even across two house runs. A handle is evidence of the sound engine state. R212 sampled one slot. [The second slot explains the missing starts](#overlapping-seat-sounds). Avoid injecting a duplicate ending or forcing loop restarts. Actual audio output remains unverified.

The normal build now skips the diagnostic heap walk and three synchronous Curve log writes per loaded actor unless `Vapecord/TraceFurniture.flag` exists at startup. It retains the first 30 matrix updates for readiness and updates XZ continuously for movement. This change does not alter the live actor limit, the sound bank budget or the save format.

R214 repeated the five outdoor trials with Curve diagnostics disabled. The measured errors against R213 house matched the table above. The recliner motor lasted 5,882.96 ms in each scene. The event log recorded four seat placements, two independent turns of the restored tabletop TV and zero Curve samples. All eight player checksums and seven placement records passed in each isolated profile.

### Overlapping seat sounds

R215, EUR Welcome amiibo 1.5, isolated Azahar profiles. The apparent gaps in R212 came from the recorder. The game's sound query at 0x2C5450 checks two handles at offsets 0x4C and 0x50. Each live handle identifies its sound at +0xB0. Reading the cached cue at +0x54 with the first handle alone hid simultaneous sounds.

* Recliner 2F8D started 0100099C at seated frame 8 and 0100099D at 71. At frame 246 the first slot was still running the motor while the second started 0100099E in both rooms.
* Captain’s seat 2E51 started 0100090E on frame 13 and every 24 frames through 253. All eleven starts appeared in each of two approaches per scene. The split between slots and the time each handle remained active varied. Both scenes also produced a trigger on exit action 126 frame zero in these trials.
* For the massage and lab chairs, the seated references are 0100084C and 0100084B respectively at frame 3. The reader checks action 124 separately from the entry and exit sounds.

Keep native sound scheduling. Adding a manual restart would risk double playback. The test records sound engine activity. It cannot measure the output mix, attenuation or speaker quality.

R216 writes an eight-byte header (`SAT2`, then a little-endian frame count) before each batch of up to 400 samples of 496 bytes. The extra two words hold the second cue and handle. The reader follows each active combination across slots, including replacements between consecutive samples. This instrumentation is confined to the [diagnostic build](test.md#buffered-seat-comparison).

### Captain’s seat panel

The captain’s seat uses material animation, so matching the player’s joints cannot verify its panel. On the second east approach in R216, request top-screen captures every four seated updates from 48 through 72. Follow the square below the left edge of the console as the camera moves. The table gives RGB samples from that square, with frame labels referring to the capture request. The test did not measure display latency.

| Requested update | House | Town | Appearance |
| ---: | --- | --- | --- |
| 48 | 255, 68, 24 | 255, 89, 41 | Red |
| 52 | 255, 68, 24 | 255, 89, 41 | Red |
| 56 | 255, 186, 255 | 255, 210, 255 | Pink |
| 60 | 255, 194, 255 | 255, 214, 255 | Pink |
| 64 | 255, 182, 255 | 255, 214, 255 | Pink |
| 68 | 24, 28, 41 | 32, 32, 41 | Dark |
| 72 | 255, 68, 24 | 255, 89, 41 | Red |

The colour cycle matched at these points under different scene lighting. The first captain trial and first recliner trial ran without screenshots to isolate the sound measurements.

### R216 verification

All five paired trials passed `--check-cues` with the versioned recorder. The first recliner ending remained live for 2,130.26 ms in the house and 2,130.20 ms in town. The two captain approaches per scene included all eleven seated loop triggers each. The massage chair started its effect at frame 3. These were muted tests.

Front views of the massage chair show the seated player moving with the effect in both scenes. A separate side view after turning the recliner east identifies the rotating joint as the **footrest**. It was down near update 5, extended near 78 and returning near 271 in both scenes. The backrest stayed upright. The automation still tried to leave south after rotation, which did not dismount in either scene. This last visual check ended seated and was excluded from the five complete comparisons. Retest a forward exit after rotation with orientation-aware controls.

### R217 rotated recliner

Repeat the R216 check using the seat’s forward direction for exit. Turn right from the southern tile before each trial, walk in from 31 units in front and request a forward exit on seated update 275. These are the peak differences across the four 329-sample comparisons.

| Facing | Player pose | Footrest rotation component |
| --- | ---: | ---: |
| East | 0.001779 | 0.000075 |
| North | 0.002162 | 0.000103 |
| West | 0.001743 | 0.000075 |
| South | 0.001940 | 0.000103 |

All four pairs matched the animation phase and sound starts, including the overlapping ending. Both profiles returned to action 6 after each exit. Y removed the recliner after the fourth turn. The earlier failed southward exit while facing east came from the test controls. No runtime override was needed.

## Furniture coverage R218–R223

These EUR Welcome amiibo 1.5 tests used isolated, muted Azahar profiles. Temporary pocket fixtures were discarded without saving. The normal plugin contains neither test controls nor the wall experiment.

### Beds and obstacles

In the house and town the ranch bed (29EA) used entry clip 185 for 48 updates, rest 187 and exit 194 for 36 in all four orientations. The largest measured pose differences were 0.016 on entry and 0.130 on exit. Rest duration differed by up to two updates. With a desktop TV blocking the opposite side, the player tried to leave, played 188 for 16 updates and 192 for 35, then rested again in both scenes. The clear side allowed exit.

The exotic bed (29DF) used 190 and 191 for the two rolls between halves in the house and town. In a separate outdoor test, pick up and redisplay the bed between approaches from south, east, north and west. All four entries reached rest and all four exits returned to idle action 6 with the same 48 and 36 update entry and exit lengths. With the bed facing west, a TV beside the eastern half blocked the east exit. Moving the TV to the western half blocked the west exit. In each case the player stayed on the bed, rolled back and left on the clear side.

The 3×3 giant teddy (3039) stayed in its pocket with no new reservation in three outdoor trials. A tree at (80,52) or a building marker at (84,51) blocked a deeper cell behind an empty front tile. The cliff trial faced south from (80,71) towards (80,72).

### Table reuse

Before the fix the fifth placement on a table stalled with no model updates. Changing the order moved the failure from the white katana to other items. After four pickups all four child indices at actor offset `0x61C` were vacant but the live count at `0x62C` was four. EUR code at `0x577030` and `0x577040` initializes these fields together. The attachment path reads the count at `0x575A14`.

Recount the four indices after unlinking or repairing a missing link. This handles an index already cleared by the game and keeps siblings intact. There is no extra actor allocation or layout format change. The host regression reuses one slot 32 times alongside three siblings.

On one 2×2 table (29F0), all 20 two-cell candidates followed by Ayers Rock (2E71) reached ready state, turned independently and returned to pocket 12 with a zero count after each pickup. Five more paper tiger cycles beside a desktop TV alternated the count between two and one. The TV remained linked and could then be picked up. These checks cover attachment and pickup. They do not measure individual sound, power or reload behavior.

### Catalog and wall placement

The diagnostic recorded four bytes per ID from 29DF through 30CB in order, without a header. Start with a zeroed record. Store the result of `eligible` in byte 0 and its output shape in byte 1. Copy bytes 17 and 25 of the item parameter returned by EUR `0x53589C` to bytes 2 and 3. The 7,092-byte capture matched all 1,773 records, including 119 wall refusals (event 13, shape zero) and 1,654 floor candidates (event 4). This tests the filter without spawning each actor.

The host suite exercised 6,616 floor orientations with a simulated wall beyond the front tile, rejected 10,296 individually blocked cells and checked table turns and layout round trips for 442 upper items. Host serialization does not exercise the in-game save path.

The indoor wall check at `0x69278C` calls `0x5CDC1C`. Both outdoor scans returned zero across all 5,120 tiles per scan. In a disposable build, allowing the exotic wall shelf (29E9) beside an exhibit partition (2CD4) produced an actor with a model and no parent. The shelf was invisible even after moving the player aside. Y returned the shelf and then the partition separately. Keep wall placement disabled until a visible mount, clearance, movement, pickup and restoration can be verified.

## Warming hands and releasing a switch

The paired R403 test found three switches that changed state correctly but never warmed the player's hands outside. The two ModuleFtr callbacks at +0x1E294 and +0x1E334 select the tiki torch (2B36), campfire (2C19) and bonfire (2C1A). The fireplace (2C44) is a negative control. On a successful manual switch the plugin calls the guarded EUR player routine at 0x5C1BE0. Replaying a saved state skips the call.

R404 and R405 showed why checking the animation number alone is insufficient. Action 197 reported clips 608 and 609 while the player stood in the idle pose. The action also ended early. R406 loaded the shared campsite animation bank 9 alongside furniture bank 1, using the native asynchronous loader and the same 0x80000 entry check. Bank 9 adds a 29,211-byte source file. The older 0x42000 allocation measurement applies only to bank 1. Compare the raised hands visually as well as the clip sequence. Skip the action if either clip resolves to idle or is missing.

R407–R412 compared short taps and holds on the tiki torch and fireplace. The previous eight-poll cutoff discarded a 14-poll switch. Count the intercepted press as the first poll. Allow a switch through 17 polls and keep a two-poll minimum reach. At 18 polls release without switching. Warming takes over immediately while the normal reach at 17 needs a longer ending. Apply the revised threshold to the Switch family only. Menu services keep their separate timing.

In R412 both models matched indoor player clip and actor state changes at 1–8, 14–20, 24, 30 and 50 polls. Each 800-update trial uses two presses of successive listed lengths. This boundary check does not cover every direction of a drag or every model.

## One-shot reaction and off-centre reach

R415 compared all 84 floor models in classes 3 and 4. Both scenes entered the same actor states on the same updates. Some effects run through the second tap. For example 2DA2 stayed busy from update 7 until 308. Do not restart it unconditionally. The reader checks for a real activation and compares the entire sequence with the indoor reference.

Only 2B22 skipped its player reaction. ModuleFtr +0x6E5C passes the interaction point at actor +0x2E0 to the player routine at 0x5C1480. Its indoor approach runs in action 98. The outdoor reach uses action 196. When the tracked actor accepts the trigger, check the current local player's reach and clip bank before starting clip 619 in the existing action. Use the native direction calculation and animation arguments. With a five-poll tap both scenes switched to 619 at update 8 and returned to idle at 93. R416 tested 18 press lengths with the first straight-ahead prototype.

R417 and R418 checked facing. Starting six units left of centre put the player 2.716 units left after six indoor updates, while the outdoor player stayed at six. As a result the outdoor yaw changed by 2048 instead of 1024. R419 held the button for 17 polls and found that the remaining offset approached zero in twelve updates. The second press also turns toward the cardinal facing before the reaction starts.

R420 matched lateral movement but the outdoor action rounded the facing angle back to its previous target. R421 aimed it at the cardinal direction and the turn finished early. R422 applies the small approach step after the player update, while the tracked local player still owns the reach. The adjustment only runs on a floor 2B22 within eight units of the centre line. It leaves the forward coordinate alone. With two five-poll taps at offsets −6, −4, −2, 0 and +1, all five yaw and clip traces matched. The largest position error was below 0.002 game units. Wider positive offsets were obstructed in the reference room and remain unverified.

[Trigger results](triggers.csv) use R415 with R422 replacing 2B22, 2BA3, 2B3D and 2BA9. The reference house had an existing 2BA3 at (176, 304). R415 selected that actor after pickup. R422 excluded it from the actor search and followed the test piece at (272, 400). All 84 pairs matched player clips, actor states and cached cue changes and returned to pockets. The active handle counts differed on 28 pairs, by up to five updates. Use the [receiver protocol](receivers.md#reproduction) with `--group triggers` and sample +0x834. These results cover repeat taps and include no waveform comparisons.

R423 repeated all 18 press lengths on the centred 2B22 and checked 17 and 20 polls at each of the five R422 offsets. All player clip and trigger state edges matched. Across the five longer approach pairs the sampled facing angles matched and the peak lateral discrepancy stayed below 0.003 units. Measure yaw at player +0x2E and X/Z at +0x14 and +0x1C. Compare relative to the placement pivot, from the first tap through update 378. Ignore the sound columns when repurposed for motion. The four disposable profiles retained their original pockets, storage and 32-piece layout files.

## Equipped tools and furniture priority

An older cold washer test and a dresser run both had unexplained missed taps with a tool equipped. R1159 reproduced the washer miss on the judge's bell too. Indoor D-pad right left the tool in the pocket. In town the game equipped it. With a net or fishing rod A already reached furniture. With a shovel A ran actions 73 and 75, preparing a scoop and missing. Y worked with all three tools.

The outdoor button handler normally tests structures at 67BA58 hex. The left-arm flag at player +370 hex bypasses this branch. Add a fallback at 67BB9C hex, immediately before native tool use at 66A1D8 hex. Only an axe or shovel on that arm and a registered, reachable outdoor actor may use the existing furniture press path there. Both probes and actual requests use the same checks. An unrelated action still goes to the game. Guard the arm load, branch and destination in both runtime and offline verification. There is no extra per-frame loop.

R1161 compared the automatic washer 2C40 and judge's bell 2B22 with the regular net, rod, shovel, axe, watering can, slingshot and toy hammer. Both furniture pieces accepted taps and pickup. R1162 faced the opposite direction for a control with the same actor behind the player. All 14 free actions matched the direct native path in player action, clip, direction and furniture state. These controls ran in town only. They do not test every tool action involving a tree, hole, water or nearby villager.

### Reproducing the tool checks

Use `python tools/compare_tools.py A B C D U V Y Z` with disposable trace directories. R1161 and R1163 use A/C and B/D for the washer and bell with room first. R1164 uses U/Y and V/Z for the variant list. R1162 uses U/Y and V/Z with the fallback bypassed on U and V. Each trial clears pockets in the test process only. Do not save.

Run 1,120 updates per trial. Display the item from pocket 12 at X 240 Z 399 or X 1296 Z 1007 facing north. Put one tool in pocket 1 at 265 and press right at 285. Face the item at 425, or face away in R1162. Press A at 455 for five polls. Repeat the tool list with Y in place of A except in R1162. Press down at 650. Approach again at 788, tap at 820 and collect at 990 if the item remains. Each row records item, update, pocket 12, action, clip, yaw, tool, pocket tool count, pocket furniture count, actor, trial, actor state, readiness, requested clip, arm flags and buttons. Compare interaction windows after setting the facing. Equipping and stowing have their own turning animations outdoors.

R1163 repeated all 28 facing comparisons with the implementation restricted to axe and shovel families. R1164 repeated the 28 comparisons with the rental, silver and gold variants plus a regular shovel control. All passed. In the two runs the button, clip, yaw, actor state, ownership and pickup checks cover the furniture interaction windows. A tool in town left the pockets at 286 and returned at 651. The corresponding indoor tool stayed in its pocket. There was no saved equipment change. R1162 also passed all 14 control comparisons. This does not establish visual hand placement around the equipped tool.

### Hand poses with equipped tools

R1445 and R1446 repeated the R1163 and R1164 fixtures with hand joints. Even with matching clip IDs, the equipped arm could miss the indoor pose by 14.9852 units during contact or 14.8885 during pickup. A short blend alone left the right hand holding the net. Changing the arm animation alone still drew the net across the player.

For a confirmed furniture action 196 and its requested clip, clear the equipment overlay through PlayerModel::PlayToolAnim with the empty item. Repeat when the bell reaction replaces the reach. Pass a false tool visibility argument to PlayerModel::Draw for that player and clip only. Leave the actual equipment, scale and outdoor flags alone. Normal animation changes restore the tool pose. The new draw sites are 68C4FC and 68C524 on EUR Welcome amiibo 1.5. Both require startup opcode checks.

R1451 and R1452 passed 56 room/town pairs on Azahar. Alongside each Pa trace, record Arms with item, global update, tool, buttons, clip, player XYZ, two actor cues and both hand XYZ positions. Compare lateral offsets and distance between hands so the town's curvature does not skew the result. Peak differences in game units were

| Window (inclusive) | Maximum |
| --- | ---: |
| Equipped contact 459–461 | 0.000184 |
| Bell reaction 462–479 | 0.000252 |
| Equipped pickup 464–481 | 0.000470 |
| After stowing 824–849 | 0.000252 |
| Later pickup 998–1016 | 0.000559 |

These windows exclude the transition from and back to the outdoor equipped idle. The game keeps the indoor tool in pockets. All measured cue starts matched. Actor cue lifetimes differed by up to 15 updates.

R1453 used four town profiles in order of washer A, bell A, washer Y and bell Y. Run 1,320 updates per tool in R1162 order. Face away at 625 and use the tool at 655, stow at 850, then approach at 988 and 1163 for A at 1020 and Y at 1190 if still present. All 28 free actions matched R1162 over 225 updates each for action, clip, yaw, tool, tool count, requested clip, arm flags and buttons. Each finished with one tool and one furniture item in pockets and no remaining actor.

### Continuous movement with tools

R1455 and R1456 exposed two separate differences. Even with empty hands, town advanced both turns one update ahead of the room. When equipped, reversing the reach at the midpoint also restarted the tool overlay. The player's clip, yaw and the actor's turn still agreed. R1458 cleared the overlay alone and left a peak hand difference of 13.18 units. R1459 aligned the outward reach on the next update and reversed at 11 remaining with no additional blend. This keeps the existing 24-update lock, clip entry, furniture motion and sound timing.

Use the first 1,600 updates of R1456 U and V as north-facing indoor bell and washer references. Later indoor trials changed camera direction and the same stick pulses no longer requested the same movements. Keep those trials out of the comparison. For R1460 C and D use the regular tool list and for R1461 Y and Z use the variant list. Repeat the pocket fixture, hold A at 455–1249 and pulse up, down, left and right for nine updates each starting at 480, 680, 880 and 1080. Approach at 1310, pick up at 1340 and stow at 1470. Use the same Arms rows. In Pa rows replace columns 10–13 (zero based) with actor X, Z, yaw and readiness. Verify both player and actor coordinates after translating by 1056 and 608, and compare the hand paths for 48 updates from each movement clip.

R1460 and R1461 passed 28 equipped sequences (112 moves) on the bell and washer. The player maintained action 196 with the equipment overlay clear. Player and actor X/Z matched to 0.001 throughout the grab. The largest measured hand differences including the return blend were 0.067812 for push, 0.067783 for pull and 0.059403 for either turn. These are small residuals, not exact equality. The slide cues started at 487 and 687, turn cues at 881 and 1081 and pickup at 1341. All 28 recovered the item and stowed the tool. The comparator checks cue onset, not the final sound mix.

R1462 added a flat-screen TV on a ranch table with a net equipped outdoors. Display 29F0 and 2D31 at 0 and 260, equip at 550 and approach at 675. Hold L+A on A/C or A on B/D from 705 through 1169, pulse left and right at 730 and 950 for nine updates, then Y at 1260 and 1420. Replace Pa columns 7 and 8 with support actor and yaw. L+A turns the support indoors and only the TV outdoors. Compare the moving actor against indoor support yaw. A alone turns the loaded support in both scenes. Both player clips and yaw matched throughout. Peak hand differences were 0.057373 over each 48-update turn window and below 0.000564 during settled pickups 166 and 37. The first four pickup updates and return to equipped idle differ and are outside these pickup measurements. R1463 repeated the four profiles with counts across all pockets in columns 2, 6 and 13. Each recovered one TV at 1264 and one table at 1421. The net stayed in pockets indoors and returned at 1531 in town.

### Grip cycle and foot timing

Matching player coordinates and clip numbers missed a frozen hold and early footsteps. R1464–1466 compared hands and feet on rectangular pieces. The indoor hold kept moving after the initial reach. The outdoor player stayed at the last frame. R1467 recorded the body frame controller. The indoor reach reaches 18, waits one update and cycles. Windup and step both start at zero, including after a turn. Action 196 advanced on entry. During a pull the resulting difference peaked at 3.585 game units in the measured foot paths.

R1468 tried a negative start frame and the controller still advanced. R1469 restarted playback on the second update and still missed ten frame-zero samples. R1470 resumed speed alone and worsened turn contact. R1471–1472 compared the transition durations. The selected implementation holds frame zero for one update with a slow initial blend (32), then uses the movement blend. Returning to a looping hold takes four updates from a slide and two from a turn. The initial grab uses a one-update transition. The player stays in the existing action. No new per-piece storage, per-frame joint reads or draw hooks are needed for this change.

R1473 and R1474 repeated the R1460 and R1461 sequence. Run `tools/compare_tools.py` with the eight folders above. Frames contains 64 bytes from the body evaluator at offset 30 hex per update. Word 2 is the current frame as a float. Feet repeats the Arms format with the Lfoot3 and Rfoot3 indices following the hands. Use the first room trial for each item to keep the same camera. All 28 town sequences matched the room body frame over updates 456–1250 (22,260 comparisons), maintained the grip and retained movement and pickup cue starts. From 459 through 1250 hand differences peaked at 0.024421 and foot separation at 0.003452. Lateral foot offsets still differed by up to 0.429932 near the midpoint of a turn. Keep the lateral measurement separate from the separation between feet. Neither demonstrates sole contact with slopes.

### Releasing A during movement

R1488 released A during a push, pull or turn. The player went directly to idle outdoors. Indoors the player passed through one frame of clip 159. A separate action 15 interrupted the first outdoor turn series, so the repeat moved two tiles south. R1489 restored the frame but still used a seven-update countdown while A was down on the last turn update. Releasing after exactly 25 updates then held the player for six extra updates. Use the short countdown for every completed movement and let the existing A check renew the grip.

R1490 and R1491 use the movement traces above. Display the bell for slides or the washer for turns, facing north from X 240 Z 367 indoors or X 1296 Z 1071 outdoors. Equip a net in town. Start A at 455 and pulse the stick for one update at 480. Repeat every 150 updates, alternating push/pull or left/right. Release A 1–32 updates after the stick pulse as scheduled in `compare_tools.py`. For each pair require the movement clip at +2, the return to grip at +33 for slides or +26 for turns, and idle at the later of two updates after release or one update after the return. Check frames, player and furniture yaw, button input and actor position. Collect at 5340 and stow at 5470. All 128 comparisons passed, including recovery of the displayed piece and stow of the net. R1492 repeated six continuous grabs through 24 successful movements. All frame, grip, position and cue checks passed.

### Bracing against an obstruction

R1478, R1479, R1481 and R1482 measured the refusal on the bell and washer. With 25 updates of stick input, the outdoor player returned to 159 at 738 while the indoor player stayed on the last frame of 160 or 162 until 757. With an early release the outdoor player could go straight to idle. R1480 placed the obstacle on the indoor exit route and did not establish a blocked pull. R1483 mixed D-pad input with consecutive room tests and rotated the indoor camera. Move the room test north and equip only in town.

Keep the existing clearance decision and single refusal sound. On refusal, extend the wind-up while A and the same direction stay down. Verify the actor and the player's action and clip each update. Return through the looping grip on release, even for a one-update grip. Accepted moves still start at the six-update boundary.

Use the R1473 trace format and four consecutive 1,600-update trials. In the house face north at X 240 Z 335, outdoors X 1296 Z 1007. First display 2A4B one tile beyond the intended target for a push or behind the player for a pull. Display the bell (push) or washer (pull) at 260. Equip the net outdoors, grab at 705 and tilt at 730. End the trial with Y at 1340 and stow at 1470. Durations below count from the first stick update.

| Run | Room/town push | Room/town pull | Stick duration / remaining A duration |
| --- | --- | --- | --- |
| R1484 | A/C | B/D | 14/14, 8/8, 7/520, 32/520 |
| R1485 | U/Y | V/Z | 25/520, 9/520, 4/9, 5/5 |

All 16 paired attempts matched indoor body frames through release, including the 7-update minimum refusal. The actor stayed in place and each trial recovered its target. R1484 used a trial implementation. R1485 additionally checks registration before retaining the wind-up. R1486 repeated six successful movement sequences after the refusal fix. All 24 moves retained the player and actor paths, body frames and cue starts. R1487 switched directly from the obstruction to a 12-update sideways input after 25, 9, 7 and 32 updates. All eight cases returned to grip for one update and turned on the next update, matching the indoor clip, body frame and furniture yaw through release. A villager interrupting the contact still needs a separate check.

### Judge's bell decay

R1452 had one 19-update outdoor cue handle against 34 indoors with shovel 335A. Both actors changed state at the same time. No recording exists for that particular strike. Keep this as an unexplained observation.

R1454 recorded 24 strikes per profile at 32,728 Hz stereo. Repeat the same fixture with 335A in pocket 1. Press right at 285 on U and Y only. The tool leaves the pocket only on Y in town. Face north at 425 and every 150 updates for 24 approaches, then tap A for five updates starting 30 updates after each approach. Stow at 4055, approach at 4130 and pick up at 4180.

Run `python tools/compare_bell.py local` with the four Arms and Pa traces plus a1454U/V/Y/Z PCM files. The test locates attacks by high-frequency energy and aligns each to the first room strike. Measure the partial near 1,987 Hz in 5,000-sample Hann windows. Fixture-specific thresholds distinguish the late ring from the residual background. Across the four profiles the median attack levels ranged from 2700.7 to 2701.8 and the median levels around 0.7 seconds ranged from 551.4 to 552.8. All 96 strikes had a detectable tail and faded by the final window. All started cue 01000805 six updates after A and retained it for 33–35 updates. No change to native playback. This measures one partial in a mixed recording and does not rule out voice contention elsewhere.

## In-game L+R photographs and player animation banks

Hardware32 on EUR Welcome amiibo 1.5, four isolated Azahar profiles with 32 saved displays. These tests use the game's photo command and the JPEGs it writes to DCIM. They do not use emulator screenshots.

- R1407 held L+R for five updates four times on A and B. Neither profile produced a new file. The bank mask was 203 hex and all 32 slots were occupied.
- R1408 on A/B held both for 45 updates, then held each shoulder alone for 12 updates before adding the other for 33. R1409 repeated on C/D with extra bank requests disabled as a control. Begin each press at 420, 720 and 1020. Open pockets at 1320. Each profile produced three JPEGs and reached clip 26.
- R1410 used the normal bank requests in all four profiles. Alternate four village visits with three house visits. For each visit record 700 updates after loading. In town move to X 1328 and Z 912 at 100. Hold both buttons at 280–324 and 480–524. All profiles produced 14 more JPEGs. Across these three runs all 68 files decoded at 400×240. The files are private. A visual spot check of A's first image showed the player, lit scenery and outdoor furniture.

| Scene | Bank mask | Turn entries 164 and 165 | Largest photo heap block | Tracked slots |
|---|---|---|---|---:|
| Village control | 1 | Same fallback address | 0x8B588 | 32 |
| Village with both extra banks | 0x203 | Distinct | 0x42588 | 32 |
| House | 0x203 | Distinct | 0x8B588 | 0 |

R1410 checks the settled interval from 200 to 699. On all 12 returns the largest block recovered to the same size for that scene. The village difference is 0x49000 bytes. This covers the sampled updates and single-screen JPEGs. Shorter allocations between samples, physical SD timing, stereoscopic captures and the photo booth remain unverified.

Run `python tools/compare_camera.py A B C D` with Pillow installed and each letter replaced by the corresponding private Vapecord trace directory. DCIM is a sibling directory. The profiles started with file numbers through 15. Each row holds 16 little-endian words for profile, update, button mask, bank mask, player clip, active slot mask, largest photo and stage blocks, player X/Z, action, photo heap, the two turn entries, progress flags and room. R1407 sampled the wrong clip offsets and is excluded from the address comparison.

### Short L+R presses

R1411 held both buttons for 1, 3, 5, 6, 8, 10, 12, 16, 20 and 30 updates from update 360 at intervals of 240. Each profile saved seven images. R1412 and R1413 repeated ten fixed holds per profile and exchanged the durations. A and C used six updates first, B and D used five first. A/B loaded both extra animation banks. C/D kept only bank 0. The five-update holds produced 0 images in 40 attempts and the six-update holds produced 40 in 40. Both conditions behaved alike, so no change to the game's input handling was needed.

These three runs used 2,900 samples each. The checker uses original trace and JPEG modification times to assign files 33–49 to the three runs. Preserve timestamps when copying these private captures. It checks that all 68 additional photos decode and that the heap and bank readings match the cold trials.

## R1687–88 — Building approaches

EUR Welcome amiibo 1.5 on isolated Azahar. In build a2a15af leave the two centre tiles south of entrances clear. The placement predicate allowed both on the nine villager houses (IDs 08 through 10 hex), town hall 50 and station 54. The player house 00 correctly blocked both. These probes test placement eligibility, not a claim that a door was irreversibly blocked.

Read the regular structure list. For each anchor sample five columns centred on X and rows Z through Z+4 before approaching. Start 48 world units south of the centre facing north, walk and press A. R1687 A, V and Y entered rooms 3, 38 and 2 respectively. Walk south out of each room. All three returned through action 72 and settled 48 units south of centre within 0.1 units on both axes. R1687 B, C, D, U and R1688 A, B, C, D, U reached action 15 in front of the villager houses. They did not change rooms. Exclude R1687 Z and R1688 V, Y, Z from Re-Tail evidence. The player position reverted to the player house before A. Repeat with a grounded approach and verify the room ID.

The 16 trace words are building ID, sample, room, input, clip, anchor X and Z, wall mask, permitted cell mask, house access mask, indoor count, player XYZ float bits, yaw and action. Read the centre bit (4) at samples 26 and 27 for the two entrance cells. R1687 has 2,400 samples per profile and R1688 has 960.

## R1691–93 · Protected entrances

Reserve the centre column from anchor Z through Z+2 for player and villager homes, town halls, stations and Re-Tail. The rule uses the low byte of each structure ID. Variant IDs are covered by host tests. Only the buildings below were exercised in game.

On disposable EUR WA profiles, use the earlier building section of the same town to clear the custom project at (84,53) and run during opening hours. R1690 C entered Re-Tail room 43. R1691 and R1692 each recorded eight 1,200-sample traces. Try a stool from pocket 12 facing north on each of the three rows south of the anchor. Press A at sample 140 of each 400-sample block and Y at 320 after placement. Both protected rows kept the stool and spawned no actor in all 31 aligned attempts across home 00, villager IDs 08 through 10 hex and buildings 50, 54 and 58 hex. Exclude R1691 D's first attempt because the player moved off target. Row three cleared the entrance rule in all 16 trials. Thirteen placed and returned to pockets. R1691 D and U and R1692 B did not place.

R1693 used the R1687 mask format for 840 samples. Home, town hall, station and Re-Tail entered rooms 3, 38, 2 and 43 and returned within 0.1 units of the centre line 48 units south. Four villager doors reached action 15 without entering. Replay the checks with `python tools/compare_entrances.py local` against the private traces. Restore the original disposable saves after testing.

## R1695–98 · Villagers and public buildings

On isolated evening boots, approach from the centre and wait 180 samples after repositioning before walking north. R1695 A and Y entered villager homes 08 and 0E (rooms 27 and 33), then exited with action 72 and settled 48 units south of centre. Six other doors stopped at dialogue. This covers two visits without assuming occupancy from the time of day.

For R1696–98 exchange building IDs in private copies and recompute the building checksum. Exclude the first unchanged-town run. R1696 D/U/V confirmed stations 55–57 in room 2. Y/Z entered modern police and café rooms 48 and 50 with both front cells eligible for placement. Protect the two centre cells for 4C–4E. R1697 D/U/V/Y/Z verified both blocked cells, rooms 48/49/50 and exits at +48 including classic police.

Exclude R1696/97 A–C from town hall measurements because the player reverted to the house before A. R1698 began 96 or 128 units south and walked north for 27 samples before A. All eight entered room 38. Renovated halls 51–53 exited at +80 twice each. Classic 50 exited at +48 twice. Row Z+3 was still eligible for all eight, so extend protection through that row for renovated halls only. Host tests cover all low-byte IDs. See R1700 below for the in-game retest. Run `python tools/compare_entrances.py local` for all 24 measured round trips. This uses private traces and does not require a personal save.

## R1700 · Renovated hall placement

On EUR Welcome amiibo 1.5, repeat the R1698 building choices at X 71, Z 54. Use the R1691 pocket inputs in three 400-sample blocks per profile, targeting rows 56, 57 and 58. All eight refused the stool at 56 and kept it in pockets. At 57 all six renovated hall trials refused it, while both classic controls displayed it. All eight displayed it at 58. All ten successful placements emptied the test pocket and returned the stool on Y. No actor remained at the end of any block. The combined entrance checker now expects 45 aligned refusals, 23 display and pickup cycles and 24 room returns. These trials cover one town layout.

## R1701 and R1705 · Visiting merchants

VapeCord's `Town_Buildings` has two event entries after the 56 regular entries. In EUR WA these are at garden offsets 4BF68 and 4BF6C. Scan the 58 entries together. Reserve the two centre tiles immediately south of Katrina's tent 5E and Redd's tent 60, plus the anchor itself. Both use the same +48 world-unit return point as the player house. The third row remains available.

Boot eight copies of the town with clock offsets one day apart, starting around noon. Take the first occupied event entry and use the R1698 northward approach with A at 182. Log the event ID and coordinates in the same columns as R1693. Record the second event entry in word 4. Ignore empty event slots. R1701 produced one Katrina visit and two Redd visits. All three allowed placement on both centre tiles despite successful returns. R1705 produced two Katrina and three Redd visits. All five blocked both cells, entered rooms 54 or 53 respectively and settled within 0.1 units of the expected point. Redd's dialogue delayed the exit to sample 774. The event rotation varied across runs. Recheck both types using `python tools/compare_entrances.py local`. These are native events on one plaza layout. See [changing entrances](ground-restore.md#changing-entrances) for simulated conflicts under displayed furniture.

## R1710–16 · Wheeled furniture

Display the lawn mower (2B32). Stand at the handles facing the mower, hold A until the player grips it and move the stick forward and back. Each successful move along its axis starts the motor and rolls the wheels. The opposite end also works indoors. A side slide uses the floor scrape. Turning changes the rolling axis. A short tap does not start the motor.

### Cause and implementation

The initial comparison only tapped the mower. During pushes and pulls the game's class 43 callback uses the indoor movement record to decide whether the actor rolls. Its lookup at EUR WA 7450E0 has no matching record in town. The movement animation still advances but the sound falls through to the ordinary floor cue. R1710 confirmed that fallback for both mower and stroller. R1711 confirmed stationary outdoor wheels.

Reuse the existing floor sound hooks at 571554 and 57171C. Check ownership, live grip, floor layer, wheeled vtable relative to the TV and class 43 before reading actor and target heading. Reverse the travel direction for pulls. Along the wheel axis use the native furniture audio dispatcher 5719D4, then start from the first frame at +1 via 572550 or from the last frame at −1 via 5740B8. Suppress the ordinary scrape when the native sound dispatcher accepts the call. No additional hooks, audio banks, per-frame polling or saved fields. The line marker belongs to a separate class.

### Evidence

Muted private EUR WA Azahar comparisons used pocket slot 12, Display, a held grip from sample 320 and directional input from 347 for 12 updates every 150. R1712 covered the four mower approaches. R1713 covered the clackercart (2B3B) and tricycle (2CEC). R1714 compared turned mower and stroller (2B38) side slides. R1715 recorded motor and sideways controls. R1716 repeated travel after two turns. The tricycle has a roller cue and no skeletal controller in either scene.

Run `python tools/compare_wheels.py local` with the private Pa and Mow traces and the four R1715 PCM extracts. The checker compares player clips and facing, movement states, actor yaw and relative X/Z, wheel frame and speed, and native sound starts. In 84 paired movements including turns and 22 mower starts these agreed within 0.0001 world units for translation and exactly for the sampled animation fields and cue onsets. Some sound handles released at different updates. The mod uses its own player action state during the grip. The test compares clips, not raw action IDs.

The motor cue was 01000876. Compare four 450 ms outdoor excerpts to four indoor moves using first differences on each stereo channel. Minimum correlation across the 16 matches was 0.498. Maximum against the indoor sideways control was 0.076. The original video dumps ended when the lab processes stopped. Only complete audio windows well before the end were used. This confirms an audible motor in the recorded mix. Exact volume, sound tails and 3DS speaker output remain unverified.

## R1717–19 · Sticker tape liner

The English EUR item name for 2ED4 is sticker tape liner. The previous class label was line marker. Its single tap comparison did not test the roller. R1717 recorded only a scrape and a stationary roller outdoors on all four sides. In the house the roller axis is a quarter turn from the mower axis. Feeding forward rolls the clip at +1 with cue 010008A8. Reverse movement runs the same clip at −1 with the ordinary scrape. Moving across the roller leaves the clip stationary.

R1718 repeated all four directions after adding class 44 to the shared wheeled movement path. R1719 repeated the turn, pull, push and turn sequence with the liner and a mower control. Opposite starting positions turned the model in opposite directions. In both cases the pull reversed the roller and the push fed tape. The combined R1712–16 and R1718–19 checker covers 116 pairs including 24 liner movements. This compares clip frames, rates and sound starts. The only waveform comparison in this suite is the mower.

## R1720–22 · Special movement sounds

The EUR WA push and pull code calls the furniture method at vtable offset F8 before falling back to a material sound. Among 45 matching ModuleFtr tables inspected, 36 pointed to the no-op. The custom wheeled path depended on an indoor grip record. Other methods can select a movement cue directly from the model or its item ID. A test of the first sound handle alone missed the floating UFO cue while another effect occupied that handle.

R1720 compared four moves from opposite sides of office cabinet 2F58 and asteroid 2B07. Both produced their native movement cues in each scene. R1721 then tested 44 models using pockets on eight disposable profiles. Include all 23 class 55 models, the office cabinet, seven floating pieces, twelve large pieces and a mower control. The full item and cue lists are in `tools/compare_special_moves.py`.

- Use eleven blocks of 600 samples per profile. Approach facing north at X 240 Z 399 in the house or X 1296 Z 1039 outside. Display at 120, reset the approach at 285 and hold A from 320 through 464. Push at 347, pull at 412, use twelve polls per direction and request pickup at 520.
- Record item, continuous sample, action, clip, player yaw, matching pocket count, three sound cues, actor, actor X and Z, actor yaw, motion state, vtable and held buttons as sixteen little-endian words.
- Indoor clip 28 interrupted pickup of 3030 and 3033. The following 3034 and 3035 could not display on the occupied cells. R1722 ran those four items first on separate launches. The checker requires the original interruption, checks the original town trials independently and selects the repeats for paired comparisons.
- In all 44 successful pairs, one item left pockets at 138 and returned at 521. All 88 movement cues started at 354 or 419. The player clips, facing, actor yaw and movement phases agreed during the grab. Relative actor positions agreed within 0.0001 on each horizontal axis. An ongoing effect may occupy another handle, so compare the count of the expected cue across all three rather than the handle index.

Run `python tools/compare_special_moves.py local --report local/special-movement.csv` against the original private captures. This check covers one direction of approach and one push and pull per model. It does not measure speaker output, sound tails or interaction while customized.

### Release, pickup and sound duration

Rechecking the same R1721–22 traces through sample 599 found matching inputs, player clips, facing, actor yaw and motion states across all 44 pairs. Each actor kept its identity from 300 through 527 and disappeared at 528. Relative X and Z still agreed through the last actor sample. This comparison covers visible animation state in the trace. The outdoor action ID differs from the indoor ID during grip and pickup.

Five models carried other cues during the movement window. For 2B10, 3038, 3036, 303B and 3030, the other cue IDs and counts matched at each sample from 300 through 519 regardless of handle slot. On 3030, 10009D6 changed to 10009D7 at 369 and 10009D8 at 435, returning to 10009D6 one update after each change.

[Movement handle durations](special-movement.csv) count consecutive samples with the expected cue across any of the three slots. Of 88 moves, 79 matched exactly and eight differed by one update. The push on 3037 lasted 19 updates indoors and 22 outdoors. This is the first candidate for a paired recording with elapsed time. A handle count alone cannot distinguish a playback difference from a difference in game update rate.

The [R2460–67 recordings](sound-banks.md#large-furniture-slides) confirmed silent large slides despite valid handles and verified the bank fix. [R2472–73](sound-banks.md#rollers-and-floating-furniture) compared the remaining roller and floating cues, including the different tape liner sounds on reversal.

## R1723–24 · Mower motor decay

Some unrecorded R1716 outdoor handles lasted only 28 updates. The new recordings check whether that shorter lifetime coincides with missing sound. In two muted EUR WA profiles indoors and two outside, use opposite grips on a mower. R1723 alternates four quick moves, another push and pull, two turns and two more moves. R1724 repeats R1716 with a longer gap between each move. Use the original 32,728 Hz stereo PCM. Recording changes emulator load. The R1716 minimum did not recur.

Run `python tools/compare_motor.py local` on the original captures. Match the same R1715 D motor attack throughout each file. Check count, spacing and handle starts independently. Align each excerpt once at the attack. Take the sample-wise median of the indoor first differences to reduce unrelated sounds. Compare each outdoor channel with its corresponding reference across 0–400, 400–800, 800–1100 and 1100–1200 ms from the alignment point. The alignment point is inside the motor sound. These windows do not measure its absolute length.

| Run | Outdoor plays | Handle lifetime across both scenes | Projected gain at 800–1100 ms | Projected gain at 1100–1200 ms |
|---|---:|---:|---:|---:|
| R1723 | 16 | 37–39 updates | 0.938–1.124 | 0.713–1.211 |
| R1724 | 10 | 36–38 updates | 0.883–1.091 | 0.800–1.346 |

The right channel of R1724 D at tick 1104 had a weak final-window correlation (0.061). Normalized correlation includes unrelated background energy. Keep that warning. To distinguish timing from mix changes, require the unshifted waveform to beat every circular shift and the projected gain to stay between 0.65 and 1.35 in each channel. All 26 outdoor plays met those checks in all four windows. This is evidence against a consistent early cutoff in these captures. It does not resolve the shorter unrecorded handles, prove equal loudness or verify the final sample. No mixer changes were made.

## R1725–27 · Elapsed motor time

Record the high and low halves of svcGetSystemTick in words 5 and 8 of the movement trace. Convert differences at 268,123,480 ticks per second. R1725 repeated R1716 with the mower in eight isolated profiles. Across 40 starts the handle stayed present for 36–38 updates and 1.270–1.327 seconds.

R1726 and R1727 recorded audio with the same moves. Test-only code delayed the emulated main thread twelve updates into each motor sound. R1726 used 0, 160, 310, 350 and 390 ms. R1727 used 355, 360, 365, 370 and 375 ms. No delay or sound adjustment was added to the mod. Use `python tools/compare_motor.py local` to check the actual tick gaps, cue lifetimes, recorded attack spacing and late audio windows. As in R1723, the closed emulator left an incomplete last video container block. Only complete stereo windows were used.

- The two delayed runs contained 40 motor attacks including 20 outdoors. Every recorded interval between attacks agreed with the emulated clock within 10 ms. Five outdoor lifetimes of 28 updates measured 1.287–1.304 seconds. The short count alone does not establish a cutoff. There was no clock trace for the original R1716 observation.
- For R1724 D update 1104 the last 100 ms of the measured window includes another sound. The R1715 C sideways control contains no motor cue or detected attack. Subtract the indoor median from the town mix and match the residual against that independent control. At sample 3329123 both background channels correlate above 0.998. Subtract the control at unity gain. The weaker channel's correlation with the motor improves from 0.061 to 0.990. The raw warning stays visible.
- In the delayed trials, compare against the median of the earlier indoor recordings. Three outdoor final windows needed the same background check. Minimum isolated correlations were 0.990, 0.997 and 0.984. The control must match the residual in both channels and contain no strong positive motor correlation. A coincident negative correlation can mask the original sound.
- Six indoor final windows did not pass the direct comparison and are reported separately. R1726 A and B at 504 and 1104, and R1727 B at 504 and 1254, need cleaner indoor controls. This does not verify physical speakers or sample-perfect decay.

## R1732–33 · Isolated mower decay

Use the [private solo filter](stereo-mix.md#isolated-phonograph-release) for cue 01000876. Repeat R1726 as R1732 and R1727 as R1733. A and B are indoors. C and D are outdoors. A and C face north, B and D south. Run `python tools/compare_motor.py local` with the earlier captures too. The program checks motor onset spacing against emulated time and compares both channels to the first indoor play from the first nonzero sample. It measures relative waveform error separately before 1.1 seconds, at 1.1–1.2, at 1.2–1.4 and after 1.4.

All 40 isolated sounds lasted 61,365 stereo frames at 32,728 Hz (1.875 s), including the quiet decay after the handle disappeared. This includes outdoor handles lasting 26 and 28 updates. All 20 indoor controls matched sample for sample, including repeats of the six previously ambiguous cases. The original mixed recordings remain ambiguous.

Fourteen outdoor sounds matched exactly. In both C runs the three northward pushes at 354, 954 and 1254 differed. The largest absolute difference was 95 signed 16-bit units and the largest relative error in any measured window was 2.81%. A short handle did not truncate the motor in these tests. Keep the native sound lifetime. The directional level difference merits its own position comparison. No filter or artificial delay is part of the normal plugin.

## R1741–48 · Listener motion while moving furniture

R1741 captured the collision origin, mower position, relative sound position, source gain and mixer parameters. On the northward push the mower moved 32 units before the collision origin changed in **both** scenes. In town the projected depth climbed from 28.46 to 46.81. Gain dropped from 1 to 0.97651. The house used an intermediate listening position. Both actors stayed at the same height on the test floor.

R1742 read the local forward displacement in the player model's root transform, the same transform cleared by the end of the move at 0x1AC034. The previous sample's displacement accounted for the difference in projected depth. The forward step had a different curve from the backward step. The player stays at the starting tile for collision until the last frame.

R1743 and R1744 tested the correction. During floor travel only, project the current root Z along the grip direction once per player update. Use the signed distance already in the animation. Stop at handoff and ignore invalid distances beyond one tile. Do this after the landing check so NPC navigation still uses the actual player position. Leave independent tabletop slides stationary. This uses the existing listener with no new per-item allocation or extra work per sound.

R1745 and R1746 repeat the check with the integrated code. Use R1732 timing for five starts per profile. A and B are indoors, C and D outdoors. R1745 uses the original north and south approaches. For R1746, face west during Display from X 271 (town 1327) and approach from 31 units east or west. Rotate twice between the second and third moves. The 16 trace words hold item, update, player axis, player height, actor height, tick high, two cues, tick low, actor axis, projected axis, sound height, distance gain, source gain, mixer gain and pan. Record Z and projected depth for R1745, X and lateral projection for R1746. Run `python tools/compare_motor.py local` with the earlier private captures.

In R1745 all ten indoor/outdoor pairs matched sample for sample, including the three northward pushes. R1746 had three east/west pairs over the comparison limits (peak 50 or RMS 2 in signed 16-bit units). AC and BD at 354 and BD at 954 had relative clock divergences of 45.10, 83.11 and 10.11 ms. Each largest divergence occurred six updates into travel after a trace write. The worst peak was 124 and RMS was 7.14. This run includes deliberate main-thread sleeps as well. The comparison reports those exceptions and checks the exact set.

R1747 removed artificial sleeps and buffered all 1480 rows until the end. R1748 repeated that control indoors on all four profiles. The enlarged buffer crossed a plugin size warning threshold in these two private labs only. Neither the normal nor Hardware32 build includes it.

| Five east/west moves per profile | Paired moves | Max absolute difference | Max RMS difference |
| --- | ---: | ---: | ---: |
| R1747 house vs town | 10 | 38 | 1.149 |
| R1748 house vs house | 10 | 38 | 1.203 |

Every R1747 pair had equal mixer gain and the largest absolute pan difference was 0.00001163. All 20 buffered pairs passed the same peak and RMS limits. This puts the remaining east/west variation within the observed indoor repeat range. The traces do not establish sample identity for lateral motion or eliminate timing sensitivity under stalls. Check sustained movement and real speaker balance on hardware.

## Visiting camper entrances

A campsite changes from C6 to 5F when a camper visits. The game maps the camper structure to room 37. In the active state, reserve the anchor and two centre cells south of it. This uses the existing entrance scan with no extra allocation. The third row remains available subject to ordinary terrain and placement rules. When the site is empty the field walls still protect its footprint.

Run `python tools/compare_entrances.py local --campsites` with the private EUR WA 1.5 traces. Use a 32-piece Hardware32 profile in muted Azahar with stock buildings. The test driver reads the two placement masks in words 8 and 9 as in R1705. It uses word 4 for the slot 55 structure in R1902–03 and the active layout mask thereafter.

- **R1902–03.** Add C6 at (42,31) in slot 55 of a disposable town, increment the count and update the building checksum. Vary the clock by days across twelve boots. R1903 U/V tried 5F directly and the game reverted both to C6. Only R1902 A generated a visiting camper. Approach from 96 units south, walk north at 155 and press A at 182. Both centre tiles were eligible for furniture. The player returned from room 37 to X 1360, Z 1056, directly between them.
- **R1904–05.** Reuse the R1902 A town with the same day offset. Place its active site at (42,31), (43,29), (40,29) and (45,29) on copies A–D. First suppress furniture restoration in the driver, then repeat with the existing saved layouts. All eight visits blocked both centre tiles, kept the third available, entered room 37 and returned to idle. Across 1,000 updates per pair the room, input, player action, height, Z and heading matched. Maximum X difference was below 0.023 world units. B/C/D each had a saved cushion on the second centre tile. None appeared while the camper was present.
- **R1906.** Advance the same source town one day and start 128 units south. A/C had active campers and completed two more visits. B/D had empty campsites and restored the previously excluded cushions at (43,31) and (45,31). All other active mask bits matched the settled R1905 layouts.

All 24 boots retained pocket and dresser contents against their respective fixture. Building and town checksums passed without logged exceptions or unmapped accesses. These are winter visits on copies of one map. See the summer comparison below.

### Summer camper visits and tabletop recovery

Run `python tools/compare_entrances.py local --campsites` for both seasons. R1907–10 used private EUR Welcome amiibo 1.5 Azahar copies with the Hardware32 configuration and stock buildings. Each completed run loaded ModuleSummer. The normal plugin needed no further change.

- **R1907.** Add the empty campsite at (42,31) as in R1902 and use eight consecutive June dates. A and Z generated campers. The other six stayed empty. For each replay verify the source building count against occupied regular slots. A had 51 and Z had 50 after a villager house disappeared. An initial attempt assumed 51 in both, stopped during setup and was excluded. Check all layout reservations against the chosen resident before combining fixtures. U was excluded from the replays because one reservation did not match Z.
- **R1908–09.** Replay A in A–D on 15 June 2027 at the four winter positions. Replay Z on 22 June in V at (43,29), Y at (41,27) and Z at (41,28). Record the in-game date in word 10 instead of the dwell counter. Compare restoration disabled against enabled for each. Room 37 began at 231 and the player returned at 357 in all seven pairs. The winter approach entered at 190 and returned at 316. Both seasons landed 48 world units south of the anchor centre. In each summer pair the input, actions, rooms, heading, Y and Z matched across 1,000 updates. Maximum X difference was 0.093 units rounded up. Both centre cells stayed protected. Row three remained usable. No exit cushion, overlapping table or child appeared during the visit.
- **R1910.** Advance each source town one day. Stand 128 units south of the anchor centre. All seven sites were empty. The four cushions in B/C/D/V returned. In Y and Z the table at (40,29) and both children returned. Word 7 stores the attachment count in bits 8–15 and the count linked to the correct table actor in bits 16–23. Both counts reached two at update 11 and stayed there through 999. From 180 onward the only changes in the settled masks were the expected recovered pieces.

All 29 completed boots retained pocket and dresser contents against their source towns. Building and town checksums passed with no logged unmapped accesses or exceptions. These tests cover the same map with two visitor dates and different arrangements. Additional independent towns and physical 3DS timing remain open.
