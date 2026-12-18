# Registering and selecting music outdoors

Tested with isolated, muted Azahar profiles on EUR Welcome amiibo 1.5. A and B used 2C46, C and D used 2CFE. B used Old 3DS emulation. Only the isolated Q and R copies saved during the second registration cycle.

## Registration

The house returns to the selector and plays the newly registered song. The old outdoor path closed to the world. The fixed path keeps the player in the standing interaction pose, validates the stereo again and schedules playback one update after the pocket transfer. Switching from a live song also needs three updates of overlap with the outgoing fade. Without that delay R613 started the reload early.

Compare house R610 and town R619 for B and D. Start with songs 0 and 3 registered. Put 212C (K.K. March) in pocket 12 at update 240. Open at 280, dismiss the house tutorial at 420 and 560. Start song 3 at 715 on D only. Choose Add at 880, touch (136,187) at 1090, Register at (262,214) at 1270 and close at 1770.

| Event | B, silent | D, already playing |
| --- | ---: | ---: |
| Pocket empties and library changes | 1296 | 1296 |
| Song 1 selected | 1297 | 1297 |
| Playing state | 1313 | 1318 |
| World action 6 | 1799 | 1799 |

All 12 comparisons matched on every update from 715 through 1799 in both pairs. These cover item, pocket, song, playback state, handle presence, three library words, free slots, returned disc, player action and live cue. A and C cancelled in town at 1090 and retained their pocket, library and previous playback. These cancellation runs were separate controls.

R610, R612 and R614 established the indoor picker rules. R616 reproduced them outside. A duplicate can be selected. Confirming keeps the record, explains the duplicate and returns to the picker on acknowledgement. A wrapped pocket stays disabled. High item bits alone do not disable an unwrapped record. Check the low 16 bits for eligibility and compare the full original item again on confirmation. R618 changed just the upper bits on A and swapped 212C for 212D on C at 1190. Neither replacement was consumed.

## Shuffle and fast paging

R609 could eject the previous song after a natural shuffle. Follow playback only when the cursor was on the outgoing song and no input or transition is pending. An open confirmation keeps its original target.

R611 started playback at 450 and shuffle at 620. Open Eject at 780 except on C. Detect the first return to the initial track after 830. C opens Eject 40 updates later. Respond 180 updates after the change. A cancels and continues shuffling. B and D return the earlier disc while the new song continues. C returns the current disc and stops.

R615 exposed a blank row consuming the next tap. Ignore blank rows before scheduling input. In R617 with all 91 songs, A and B wrapped backwards to page 19 at 420, tapped blank at 470 and valid at 476. Song 90 played at 509. C and D advanced 18 times four updates apart and played song 90 at 653. All four returned to page one and played a different song.

## Repeat after a cold start

R620 repeated [R606](eject.md) in Q and R with B at 1510. All 32 slots stayed occupied from 350 through 1799. The ejected disc transferred at 1096, the layout selection changed in memory at 1097 and the song played from 1113 through close. Both generation 15 layouts, building checksums and all eight player checksums per town passed. This checks registration after loading a save.

## Save the returned disc and restart

Run R623 first, then R622. The numbers identify the driver cases. R621 sent a single confirmation and stayed at the save prompt, leaving generation 15 intact. R623 repeated R620, pressed Start at 1710 and sent A for four updates every 100 updates starting at 1818 until the town closed. Both traces ended at 1,940 buffered rows. Q used Old 3DS emulation and R used New 3DS emulation.

After Save and quit, both generation 16 layouts differed from generation 15 only in the stereo selection among the 32 decoded placements. Q stored 1 for song 0 and R stored 4 for song 3. Pocket 12 became empty and the library was (9, 0, 0). Comparing all four residents with the pre-test copies showed no other pocket or dresser changes. Both staged payloads matched their committed slots and the save stamps were valid at quit.

Start a fresh process for R622 (2,300 rows). Both cases use the R606 trace format. Face the stereo at (1296, 911), open at 550 and close at 900. Move to (2736, 1712) at 1150 and return at 1650.

| Observation in game updates | Q, 2C46 | R, 2CFE |
| --- | ---: | ---: |
| Playing after boot | 20 | 28 |
| All 32 actors active | 34 | 34 |
| Selector opens and closes | 557 / 924 | 557 / 924 |
| Playback handle cleared | 1192 | 1192 |
| Last actor retired | 1246 | 1246 |
| Correct track playing again | 1670 | 1678 |
| All 32 actors active again | 1684 | 1684 |

All pockets, dressers, both layout slots and the pending file stayed identical across the restart. The game changed other save bytes including the first player checksum at boot. The same-generation pending file is inert. Validate its stamp against the copy taken at quit. Both towns passed the [layout audit](recovery.md) with `--expect-count 32 --buildings` before and after restarting. These tests used instrumented builds and measured playback state. Audio output remains unverified.

## Replay the checks

Run `python tools/compare_selector.py A B C D --cold Q R` with each local Vapecord directory. For A through D and R620 use the [ejection trace format](eject.md#repeat-the-comparison) with 2,100 rows except R611 (5,800), R617 (1,900) and R620 (1,800). R611 stores the change update in word 3. Word 13 holds the first layout song except R610 (pocket 15), R616 (pocket appearance) and R620 (same format as R606). Word indices start at zero.

The outdoor selector still has its own English interface. These checks do not establish matching tutorial, artwork, audible mix, other player models or physical hardware timing.
