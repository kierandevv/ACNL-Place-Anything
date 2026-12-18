# Returning a song to pockets

In the outdoor selector, select a record, then tap the eject icon or press **L**. Check the title and tap the [right-hand confirmation button](selector.md#language-and-layout) or press **A**. **B** cancels while the confirmation is open. [After you lift off Remove](selector.md#eject-confirmation-timing), B no longer cancels the transfer. If pockets are full, tap OK or press A and make room before trying again. B leaves the [warning](selector.md#warning-buttons) open. You can [scroll away](selector.md#ejecting-a-song-outside-the-visible-rows) from the selected song before tapping Eject. The **♪ +** icon or **Y** opens the game's registration picker. The eject prompt is part of the custom outdoor panel. The indoor selector remains native.

The game thread keeps the selected record ID through confirmation. It verifies the resident, player, actor and dresser reservation throughout, then checks the song bit and the first usable empty pocket again. Only an unflagged empty pocket can receive the record. If the item moves, the same update clears the library bit and any matching saved outdoor song. Playback of that song fades out. Another active track is left alone. Closing the panel discards pending input.

## Paired Azahar checks

All cases used EUR Welcome amiibo 1.5 and a separate disposable profile per route. Use the [selector setup](stereo-mix.md#selector-timing-and-stopping-a-song) with song indices 0 and 3 registered. In A and B use 2C46 and the first song. In C and D use 2CFE and the second. Start playback at update 720. All pocket indices are zero-based.

| Indoor / outdoor | Actions | Result |
|---|---|---|
| R601 / R603 | Eject at 920, confirm or acknowledge at 1120, close at 1320 | B and D returned 212B or 212E to pocket 12 at 1149. Playback stopped at 1155. A and C had full pockets and kept playing. |
| R602 / R604 | Stop at 920, eject at 1120, confirm or cancel at 1320, close at 1520 | B and D received the record at 1349 in pocket 2, the first free slot among 2, 12 and 14. A and C cancelled with no change. |
| R607 | Start with A, eject with L, hold A or B for 70 updates | Cancellation preserved playback. Holding A returned one copy. Removing the sole track at index 90 returned 2185. Filling the last pocket ten updates after confirmation preserved the new item, library and playback. |

R607 used a fixed delay that put controller confirmations five updates behind the room. [R794 and R799](selector.md#controller-and-touch-overlap) measured and corrected this. R801 repeats R607 at the new timing. Open the selector at 280, press A at 720 and L at 920. Hold A or B at 1120 for 70 updates. The expected transfer is now 1144. In D, fill the last free slot at 1130 and check the item, library and playback through 1699. Use A at 1540 to dismiss the warning. The navigation reader checks these four outdoor controls separately from the paired comparisons.

The eight paired routes matched from 720 through 1799 on library words, record location, free count, pocket 12, pocket 15, action, selected song, playback state and live record noise. R608 repeated the four active cases after the final interface adjustments. These are focused measurements. Later [selector comparisons](selector.md) cover the tutorial and opening pose. The interface artwork and control layout still differ.

## Stylus release and cancellation

Add, Eject, Remove and Cancel act when the stylus lifts over the original button. Sliding out cancels that touch. Sliding back before release restores it. Crossing from Cancel to Remove cannot return a record. Physical buttons retain their own timing. A confirmed stylus removal changes pockets 24 updates after lift. Before transfer, the game thread checks the current library and available pocket again.

R708–710 established the native release behavior. Touching the empty part of one interface can hit another button on the other screen, so the paired follow-ups use the corresponding controls for each layout. These are returning residents with the guide bit set, two songs in the library and the selector open at 280. Start the first song at 420. Use the R601 row format with 2,200 updates. These gesture runs did not save.

| Control | House / town | Inputs |
| --- | --- | --- |
| Add | R711 / R714 | Hold 212C in pocket 12. Test Add at 660, select pocket 12 at 930 and register at 1140. After a canceled Add, the tap at 930 hits Stop. |
| Cancel | R719 / R715 | Eject at 660 and test Cancel at 900. At 1200 choose the second song if the prompt closed, otherwise confirm removal. |
| Remove | R713 / R716 | Eject at 660 and test Remove at 900. After dragging away, confirm separately at 1200. |
| Eject | R721 / R717 | Test Eject at 660. At 900 confirm removal or select the second song if the touch was canceled. |

A holds for 70 updates. B taps for one. C holds for 25, slides away for 20 and returns for 25. D holds for 25 and slides away for 20 before lifting. All four press B at 1500. Profiles A and B use 2C46 and C and D use 2CFE. Standard taps last five updates.

All 16 pairs matched over 29,600 paired updates. R716 returned 212B to pocket 12 at 925 on B and 994 on A and C. D retained the song through the canceled gesture and transferred only at 1229. R714 registered 212C at 1166 in A, B and C. D kept the record and never opened the pocket picker.

Run `python tools/compare_eject.py A B C D --touch` with the private Vapecord directories. The reader compares updates 350–2199 for item, pocket contents, selected song, playback state, handle presence, three library words, free count, record location, player action and live cue. It also verifies the expected inventory independently so two failed inputs cannot pass by agreeing. The game uses menu 62 throughout the indoor flow. The outdoor picker uses menu 11.

## Save and cold boot

R605 used two extra town copies with a stereo in dresser slot 1 at (40, 27) among 32 placements. Q used 2C46 playing track 0, R used 2CFE playing track 3. Open the selector at 280, eject at 460, confirm at 640 and close at 820. Save and quit via Start at 1100. Both returned the disc at 669. Generation 15 cleared the saved selection, retained the stereo and matched all 32 dresser reservations. Both building checksums and all eight player checksums per copy passed. Each same-generation pending payload matched the committed layout.

R606 started fresh processes using those copies. All 32 slots were occupied at update 350. The music stayed off, the ejected disc was in pocket 12 and the library contained only the other song. At 360 open the player, press Y at 550, touch pocket 12 at 850 and Register at 1070. The native picker closed at 1096 with the pocket empty and both songs registered. The repeat registration was in memory only. [R620](selector.md) repeated this test with automatic playback after registration.

## Repeat the comparison

Run `python tools/compare_eject.py A B C D --cold Q R` with the corresponding local Vapecord directories. For the disk check use [check_layout.py](recovery.md) with `--expect-count 32 --buildings` on Q and R.

Use 1,900 rows of 16 little-endian words per menu route. Store item, update, pocket 12, menu, selected song, playback state, source index, handle, three library words, empty count, record ID with slot in the high byte (zero if absent), pocket 15, player action and first live record cue. R605 ends at 1,340 buffered rows on quit. R606 uses 1,800 rows. Both replace pocket 15 with dresser slot 1. R606 also replaces source index with the occupied slot mask and the last field with layout record 1's saved song. Keep all raw captures and saves private.
