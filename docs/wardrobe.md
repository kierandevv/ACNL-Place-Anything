# Withdrawing furniture from a loaded table

These offline EUR Welcome amiibo 1.5 tests used isolated copies of a developed town with 32 active pieces in Azahar. They exercised the regular wardrobe interface with scripted touch drags. The initial fixtures changed test dresser entries in disposable saves and arranged the matching display records before boot. The wardrobe performed the transfers and the game wrote the saves.

See [apple baskets](baskets.md#apple-baskets) for stack transfers, splitting and overflow.

## Panels and mounted items

To take just the mounted item, use **Y** at the panel or withdraw the item's original pocket version from storage. Taking the panel out of storage removes both displays when storage closes. The attachment stays in its own dresser slot. If you dragged out the wrong piece, put it back in its original slot before closing the wardrobe.

R1948–51 used four isolated EUR Welcome amiibo 1.5 Azahar towns with Hardware32 at cap 16. New mounts were disabled. The runs used [saved mounts](wall.md#startup-flag-and-saved-inventory) from R1925 for withdrawals and R1924 for reversed drags. At update 80, the private driver swapped the existing reservations and contents of shelves 159 and 158 with visible shelves 2 and 8 respectively. The outdoor records and their runtime owners moved with the items. R1944 set up shelves too early and withdrew an unrelated item, so it is excluded.

Display a kiddie wardrobe from pocket 12 facing north at (1392,911). Use the [drag sequence below](#repeat-the-checks) with shelf 2 for the panel and 8 for the mount. At 580 drag from (155,24) or (200,67) to (135,216). For an undo, reverse it at 700. Hold still for 12 updates, travel for 30 and hold at the other end until the 54th update. Close at 820. For streaming tests move to (2736,1712) at 1060 and back near the panel at (1296,1007) at 1300.

| Trial | Result |
|---|---|
| R1948 | Withdrawing the support left only the wardrobe outside. All four attachments remained in storage. |
| R1949 | Withdrawing a dual-use clock or TV returned the original pocket ID. The wardrobe and panel stayed outside. |
| R1950–51 | Returning the panel or wall item before closing retained all three displays in eight trials. |

All transfers reached pockets at 635. The reverse drags reached storage at 755. Removal waited until 837. All surviving displays returned after travel. These runs did not request a save. The game changed other bytes in garden_plus.dat, as in separate cold starts without wardrobe input. The player inventory bytes and companion files were unchanged and the player, building and town checksum checks passed.

### Saving a withdrawal

R1952–53 repeated the two withdrawals from the R1925 saves and used Save and Quit at 1130 with confirmation at 1238. The test copies use a kiddie wardrobe supplied by the driver and placed from pocket 12. Count that extra piece when comparing inventories. It took shelf 157 at (43,27). The four withdrawn panels left the wardrobe as the only display and the clock or TV in shelf 8. The four withdrawn attachments left the wardrobe and panel displayed and shelf 8 empty. In both cases the selected item was in pocket 12. Each saved layout advanced one generation with no attachment links.

R1954–55 loaded all eight saved towns in fresh processes. The driver moved from (1296,1007) to (2096,2144) at 540 and returned at 1020. All remaining displays unloaded and returned. No withdrawn display returned. The inventory comparison covered all four residents and the layout checks included each item's storage ownership. This covers both panel widths on EUR Welcome amiibo in Azahar. Physical storage interaction is still pending.

Use `python tools/compare_mount_wardrobe.py local` with the private snapshots and traces. The 16 little-endian words are local records at (40,30) plus 256 if the flag is enabled, sample, pocket 12, input, ready actors, shelves 8 and 2, support and mount models, mount state, total records, player clip, pocket 13, shelves 158 and 159, and player action. The restart traces substitute X and Z coordinates for state and clip. The input driver and temporary dresser arrangement are absent from packaged builds.

## Table and TV

A displayed item belongs to a specific dresser slot. Taking a supporting table out of storage also ends the displays that relied on it. Their items remain in storage. Taking only the TV leaves the table and paper tiger displayed. Returning an item to its original slot **before closing storage** preserves its display. Putting it back after closing storage and saving does not recreate the display. Use pocket Display to place it again.

| Trial | Table withdrawn | TV withdrawn |
|---|---|---|
| R522 close and travel away and back | 29 displays | 31 displays |
| R523 reverse drag before closing, travel away and back | 32 | 32 |
| R524 repeat withdrawal, travel and save and quit | 29 | 31 |
| R525 cold start, put item back and travel again | 29 | 31 |

In both runs the menu opened at sample 414. Pocket 12 received the selected item at 635. All actors stayed present until menu 3D closed at 837. In R523 the reverse transfer at 755 left the displays intact. After travel all actors left the active set, then the correct records returned. The two R524 saves passed eight player checksums and the building checksum each. Only the selected dresser slot and pocket changed across the four residents. Surviving placement records were byte-identical. R525 did not save the subsequent return to storage.

### Repeat the checks

Use a generation 14 layout with a ranch table 29F0 at (40,29), a paper tiger 2BA3 at (40,29) facing turn 2, and a desktop TV 2F28 at (40,30). Use layout records 2, 3 and 8 and zero-based dresser slots 2, 163 and 8 respectively. Place kiddie wardrobe 2A44 in record and shelf 5 at (43,27). Start with pocket 12 empty. Preserve the initial garden_plus.dat and slot 0 layout together.

Face north at (1392,911). Tap A at 390. Drag from shelf 2 or 8 to pocket 12 at 580–633. For R523 reverse the drag at 700–753. For R525 use only the reverse direction at 580–633. Press B at 820. Move to (2736,1712) at 1060 and back at 1300. For R524 press Start at 1600 and confirm at 1708. Close the emulator after saving. Start R525 in a new process.

Use `python tools/compare_wardrobe.py BEFORE SAVED_GARDEN VAPECORD_DIRECTORY` and repeat with `--child` on the second profile. Pa522.bin through Pa525.bin use 1,600 rows except R524 with 1,840. Each row has 16 little-endian 32-bit words. Record active count, zero-based update, pocket 12, action, clip, menu, active record mask, dresser entries 2, 8 and 163, source and destination XY, dresser entry 5 and held buttons. Keep saves and traces local.

## Stereo transfer on removal

R526 replaced the TV with a high-end stereo (2C4C) playing registered track index 0 and added a robo stereo (2A5E) in slot and record 4 at (43,25). Withdrawing the stereo itself kept the sequence playing on the robo stereo. Withdrawing its **table** instead cleared the handle and stopped playback at sample 837. The child still had a dresser item, so its removal looked like temporary unloading.

When a wardrobe withdrawal retires the playing actor, the plugin checks both its own reservation and its support's reservation. If either is gone, it can transfer the song to a ready stereo. A candidate on a withdrawn table cannot receive it. This adds a direct record lookup for attached players during removal and candidate selection. It adds no recurring audio work, new allocation or save field.

R527 repeated both withdrawals. At menu close the native source index changed from 2 to 5. The handle stayed unchanged and playback remained in state 7. Leaving the area released the handle. Returning started playback again on the robo stereo. Both saves retained exactly one song field, on record 4. R528 restarted each town in a fresh process. State 7 returned at sample 21 after the table withdrawal and 23 after the stereo withdrawal. A second trip also restored playback. The trials were muted and do not establish speaker balance, audibility or spatial accuracy.

To repeat, use the R524 inputs with the stereo fixture for R527. In R528 return to the same spot, move away at 490 and return at 790 without opening storage. Record 1,840 and 1,100 samples respectively. Replace words 9–14 with the one-based source record (zero when absent), sequence handle, playback state, native source index and the song fields of records 4 and 8. Add `--stereo` to the checker for both runs and `--child` when taking the stereo itself.
