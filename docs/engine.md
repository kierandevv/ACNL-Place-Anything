# Engine findings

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
