# Returning a song to pockets

In the outdoor selector, select a record, then tap **Eject** or press **L**. Check the title and tap **Remove** or press **A**. **B** cancels and returns to the list. If pockets are full, dismiss the warning and make room before trying again. **Add** or **Y** opens the game's registration picker. The eject prompt is part of the custom outdoor panel. The indoor selector remains native.

The game thread keeps the selected record ID through confirmation. It verifies the resident, player, actor and dresser reservation throughout, then checks the song bit and the first usable empty pocket again. Only an unflagged empty pocket can receive the record. If the item moves, the same update clears the library bit and any matching saved outdoor song. Playback of that song fades out. Another active track is left alone. Closing the panel discards pending input.

## Paired Azahar checks

All cases used EUR Welcome amiibo 1.5 and a separate disposable profile per route. Use the [selector setup](stereo-mix.md#selector-timing-and-stopping-a-song) with song indices 0 and 3 registered. In A and B use 2C46 and the first song. In C and D use 2CFE and the second. Start playback at update 720. All pocket indices are zero-based.

| Indoor / outdoor | Actions | Result |
|---|---|---|
| R601 / R603 | Eject at 920, confirm or acknowledge at 1120, close at 1320 | B and D returned 212B or 212E to pocket 12 at 1149. Playback stopped at 1155. A and C had full pockets and kept playing. |
| R602 / R604 | Stop at 920, eject at 1120, confirm or cancel at 1320, close at 1520 | B and D received the record at 1349 in pocket 2, the first free slot among 2, 12 and 14. A and C cancelled with no change. |
| R607 | Start with A, eject with L, hold A or B for 70 updates | Cancellation preserved playback. Holding A returned one copy. Removing the sole track at index 90 returned 2185. Filling the last pocket ten updates after confirmation preserved the new item, library and playback. |

The eight paired routes matched from 720 through 1799 on library words, record location, free count, pocket 12, pocket 15, action, selected song, playback state and live record noise. R608 repeated the four active cases after the final interface adjustments. These are focused measurements. The custom controls, tutorial, prompt artwork and opening animation still differ.

## Save and cold boot

R605 used two extra town copies with a stereo in dresser slot 1 at (40, 27) among 32 placements. Q used 2C46 playing track 0, R used 2CFE playing track 3. Open the selector at 280, eject at 460, confirm at 640 and close at 820. Save and quit via Start at 1100. Both returned the disc at 669. Generation 15 cleared the saved selection, retained the stereo and matched all 32 dresser reservations. Both building checksums and all eight player checksums per copy passed. Each same-generation pending payload matched the committed layout.

R606 started fresh processes using those copies. All 32 slots were occupied at update 350. The music stayed off, the ejected disc was in pocket 12 and the library contained only the other song. At 360 open the player, press Y at 550, touch pocket 12 at 850 and Register at 1070. The native picker closed at 1096 with the pocket empty and both songs registered. The repeat registration was in memory only. [R620](selector.md) repeated this test with automatic playback after registration.

## Repeat the comparison

Run `python tools/compare_eject.py A B C D --cold Q R` with the corresponding local Vapecord directories. For the disk check use [check_layout.py](recovery.md) with `--expect-count 32 --buildings` on Q and R.

Use 1,900 rows of 16 little-endian words per menu route. Store item, update, pocket 12, menu, selected song, playback state, source index, handle, three library words, empty count, record ID with slot in the high byte (zero if absent), pocket 15, player action and first live record cue. R605 ends at 1,340 buffered rows on quit. R606 uses 1,800 rows. Both replace pocket 15 with dresser slot 1. R606 also replaces source index with the occupied slot mask and the last field with layout record 1's saved song. Keep all raw captures and saves private.
