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

The actor table contains 40 size words at 0x846E3C. The largest is 2,936 bytes, rounded to 2,944. The expected village work pool is 111,872 bytes. This is shared capacity. It excludes models, textures, animation, sound and other heaps. Four free slots after a test placement is a provisional guard, not a measured safe limit.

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
