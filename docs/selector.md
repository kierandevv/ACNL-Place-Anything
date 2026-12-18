# Registering and selecting music outdoors

Tested with isolated, muted Azahar profiles on EUR Welcome amiibo 1.5. A and B used 2C46, C and D used 2CFE. B used Old 3DS emulation. Only the isolated Q and R copies saved during the second registration cycle, guide checks and shuffle pickup tests.

## First use and early taps

The two-page guide uses the same resident flag as house menu 62. Press A or tap Next, then OK. B leaves the guide open. The town panel explains its own controls in English. The flag belongs to the native resident data. The mod adds no new save field or recovery file.

R624 compared seven resident snapshots per house run in four isolated copies. The only changing byte was at resident offset 0x5725. Bit 0x04 changed from clear to set. R625 set only that bit before opening on two copies. Both skipped the guide and played the second row. The other two showed the guide. B stayed on page one and A advanced to page two. The flag changed on update 306 with the opening press at 280. Closing and reopening in the same session went straight to the songs. R650 set the flag one update too early outdoors.

The town selector waits for the standing pose and rechecks the resident and stereo before changing the bit. It consumes touches during entry so holding a tap through the opening delay cannot play a song. A tap too early on a tutorial page must be released before trying again.

| House | Town | Input under test | Indoor result |
| --- | --- | --- | --- |
| R625 | R678 | A, B, pre-set flag and repeat visit | Reopen without guide |
| R627 | R679 | Returning player taps song at 302–305 | Ignored |
| R629 | R680 | Returning player taps song at 306–309 | Accepted |
| R631 | R681 | Next at 420, OK at 456–459 | First accepted at 458 |
| R640 | R682 | OK at 560, song at 586–589 | First accepted at 588 |
| R641 | R683 | Next at 316–319 | All accepted. R639 rejected 315 |

For each four-update range use B, A, D, C in order. Press A at 280. Use (160,187) for the guide and (160,73) for song 3. For R625 and R678 set the flag at 261 on B and D, then tap song 3 at 420. A presses B and C presses A at 420. Those two tap the guide at 560 and 660. Close at 760, reopen at 980, tap the song at 1170 and close at 1480. The shorter house runs stop at 900. For the first-page timing test send OK at 560. For the last-page test use Next at 420. Test song selection at 640 after either guide button test.

Run `python tools/compare_selector.py A B C D --guide` on the private captures. Use the same 16 words as R610 with the resident flag byte in word 13. R625 has 2,100 rows, the other house runs have 900 and the town runs have 1,600. Compare the common interval starting at 260. Check item transfer, library, first-use byte, playback state, handle presence and action after entry. The game uses action 98 indoors and 196 outdoors during entry. The reach now hands off to standing at the same update. The checker compares actions throughout both opening presses, mapping house reach 98 to town reach 196. The interface artwork, wording, opening motion and sound remain separate comparisons.

All 24 pairs passed these checks. R666 then opened the stereo at 360 in each 32-piece copy from generation 16, pressed A at 510 and 660, closed at 930 and used the R623 save sequence. The bit changed at 386 and survived a fresh boot. R667 opened at 360 and tapped the other song directly at 510. Both players switched at 533 and played at 549. B at 930 returned to idle at 954. The switch was in memory only. All pockets, dressers, library words, layout files and pending files stayed identical to the pre-guide copies. Both towns passed building and player checksum checks.

Include `--cold Q R` with `--guide` to replay these two cases. Use the R606 format with the flag byte replacing the dresser item in word 13. R666 has 1,940 rows and R667 has 2,300. Older outdoor tests that assume immediate access to songs now require a resident who has already seen the guide.

## Releasing A on music players

The previous outdoor player waited for the next input poll after reaching idle. This left a single idle update between the reach and standing interaction. R668 moved the stereo handoff to the end of the game update, after the selector timer. Both visits matched the standing pose without advancing song playback or first-use input. The fallback input path uses the same check of the player, facing tile, floor actor and current tabletop target. A replaced target cancels the pending request.

R674 and R675 varied the duration instead of assuming a five-update tap. The first three durations held the reach too long outside. Releasing after 9–17 updates never opened the selector because stereos shared the shorter service cutoff. Music players now accept release through 17 updates. The release ends the reach with a minimum of two updates including the press. The eighteenth update enters a grab. A release there must leave the player free without opening the player menu.

R676 (house) and R677 (town) used 2C46 in A and B and 2CFE in C and D. The active animation comes from player offset 0x5E2. The earlier 0x8CA field belongs to the action and cannot identify the current rendered clip across scenes. Start at (240,367) indoors and (1296,1007) in town, facing north. Set the guide bit at 261 for these returning players. At 280 and every 170 updates thereafter press A for one more update, starting at one and ending at 18. Press B at age 90. Check 150 updates per trial.

All 72 pairs matched clip, facing and relative X and Z across 10,800 paired updates. Clip 159 began at age 2. Standing began at age 3 for the first two durations and one update after the press duration for 3–17. Idle resumed at 114. The 18-update release skipped the selector, returned to idle at 20 and restored clip 12 at 21. The house uses actions 98 and 99 for reach and hold. Town uses 196 for both. Compare their timing and clip separately. The standing and idle actions are the same in both scenes.

The duration reader runs under `--guide`. Each capture contains 3,460 rows of 16 little-endian words. Record item, update, clip, menu, X and Z as float bits, yaw, remaining action time, three library words, empty count, record with slot, guide byte, player action and pocket 12. The outdoor panel has no native menu ID. The reader checks the native menu window indoors and the player action in both scenes.

## All 26 music players on the floor

R684 used the same placement sequence for every item and opened the real selector in both scenes. Display from pocket 12, then set only the guide bit at 261 to test a returning player. Press A at 280 for one update, B at 335, A at 400 for 17 updates, tap (160,73) at 460 and close with B at 560. Return to the starting position at 620 and press Y at 630. The same two registered songs were available throughout.

All 26 models reached standing at 283 and 418. Song 3 played by 493. Each stereo returned to pocket 12 at 631. Playback stopped by the end of every trial. Across updates 270–779 the two scenes matched on player clip, relative position, yaw, track, playback state, handle presence, library, guide byte and pocket 12. The outdoor clip player uses action 196 in place of indoor actions 98 for reach and 67 for pickup. The checker compares both sides of each action transition. This covers 13,260 paired updates. It does not compare audio waveforms, tabletop placement, the earlier placement animation or physical hardware.

The `--guide` check reads Pa684.bin from B and D indoors and A and C outdoors. Each file has 13 trials of 780 updates with the update counter restarting at zero for each model. Use the duration format with word 7 replaced by selected song, word 11 by playback state and word 12 by the playback handle. The checker rejects missing, duplicate and unexpected models.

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

## Tabletop music players

The EUR WA catalog allows seven one-cell music players and six two-cell players on a table. R685 and R686 tested each on 29F0. Both sets repeat 2C46 as a control. Use A and B for the single-cell items and C and D for the wider ones. As with the floor sweep, B and D are indoors. Each of the seven trials per file lasts 1,160 updates. Use the R684 fields and reset the counter between items.

Place the table at (240,368) indoors or (1296,976) outside. At 260 start Display again. For the near edge stand 31 units south facing north. For the far edge stand 63 units north facing south, one column east for a wide model. Return to the original south approach at 520. Tap A at 540, B at 595, hold A for 17 updates at 660, touch song 3 at 720 and press B at 820. At 890 pick up the stereo. At 1008 clear the returned item from pocket 12 in the test copy only, then pick up the table at 1020.

All 28 pairs matched clip, relative position, yaw, song, playback state, handle presence and pocket transfer from 530 through 1159. From the near edge, standing interaction began at 543 and 678. Playback started by 753. From the far edge A reached toward the table without opening the selector in either scene. Y reached across it. Clip 166 on the near edge and 167 on the far edge both returned the stereo at 894. Clip 37 returned the empty table at 1021.

## Which player owns the song

R687 and R688 found two differences hidden by direct manager tests. Selecting the current song in the same mode moved playback to the other stereo outdoors. Picking up the playing unit also passed the song to another loaded stereo. R689 reproduced the pickup difference with two identical phonographs. The house kept the same source on a repeated selection and stopped when that source was picked up.

The outdoor selector now leaves a repeat selection alone. Selecting a different song starts it on the player being used. A successful pickup lets the active stereo finish shrinking and stops playback. It skips the search for a replacement. [Wardrobe withdrawal](wardrobe.md#stereo-transfer-on-removal) retains its separate recovery behavior. Distance streaming keeps the selection with the original placement.

R690 and R693 use two players on 29F0. R691 and R694 use two floor players. Place 2C46 on the left and either 2CFE or 2C4F on the right, 32 units apart on the table and 64 on the floor. Press A at 800, tap the first song at 880 and close at 990. At 1100 open the second player, tap the same song at 1200, change to song 3 at 1400 and close at 1590. Pick up the right player at 1690 and the left at 1900. R692 and R695 skip the second menu and pick up the left player first, with 2CFE or another 2C46 on the right.

Run `python tools/compare_selector.py A B C D --table` for both tabletop sweeps and the paired sources. The paired runs use 2,240 rows per scene with R684 words 8–10 replaced by active source item, native source index and the first live record cue. Compare indices and handles for continuity within one scene. The indices themselves differ between scenes. These tests were muted and did not save.

Across 12 paired runs the source item, track, sequence state, handle presence and pocket transfers matched from 790 through 2239. The same-song tap kept the original handle. The change selected the second player at 1423. Picking up the active unit started the fade at 1698 on the floor or 1701 on the table. The sequence stopped six updates later. The other unit stayed silent.

The first mechanical loop cue remains position-sensitive during release. R690–692 used the floor and table coordinates above. Outdoors it remained attached four updates longer during a song change and six longer after pickup of a record player. R693–695 repeated the inputs with the indoor listener at (240,367) when detaching the source. The left placement was (208,336), (176,336) or (240,336) respectively. All six control pairs then matched the cue for the entire comparison. This agrees with the [fixed indoor reference used during detachment](stereo-mix.md#selector-timing-and-stopping-a-song). The reader reports off-reference release differences and rejects differences during steady playback or at the reference position. Audible differences have not been measured.

## Shuffle, pickup and a second player

R696 used two private generation 16 town copies. Both started with 32 active placements, songs 0 and 3 registered, the guide dismissed and pocket 12 empty. On Q, 2C46 at (40,27) was playing song 0 and 2CFE at (43,27) was silent. R swapped the models and played song 3 at (40,27). The second stereo was installed in place of the existing record 5 in the fixture and the corresponding dresser reservation was updated before boot. The game performed the saves.

Open the left player at 360, press R at 510 and B at 730. Press Y at 930 facing 2C46, the active player on Q and the silent one on R. Travel away at 1220 and return at 1640. Start Save and quit at 2180 and confirm from 2288 every 100 updates.

| Observation | Q, active pickup | R, silent pickup |
| --- | --- | --- |
| Song playing at 527 | 3 | 0 |
| Pocket 12 at 931 | 2C46 | 2C46 |
| Playback after pickup | Fading at 938, stopped at 944 | Original handle and source unchanged |
| Return from distance | Silent | Song 0 resumed with shuffle |
| Generation 17 | No song | Record 1 retained song 0 |
| Cold boot | Silent | Song 0 resumed without shuffle |

Both copies dropped from 32 to 31 active slots. Only the picked-up stereo moved from its dresser reservation to the empty pocket. All other pocket and dresser bytes for all four residents, the three library words and all unrelated placements matched. Both generation 17 recovery payloads matched the committed layout and native save stamps. The building and all eight player checksums passed on each copy.

R697 started fresh processes. Leave the area at 780 and return at 1200. Open the remaining stereo at 1600, shuffle at 1770 and close at 1940. Travel away again at 2120 and return at 2570. Each stereo retained its newly selected song and shuffle setting through the in-session return. No second save was made. These checks measure the native player and placement data. They do not establish audio quality.

Use `--cold Q R` to check the traces. R696 ends at 2,420 buffered rows, R697 at 3,080. Use R606 fields with the library's first word at index 8, dresser slots 1 and 5, layout song 5, native source index, shuffle flag, player action and layout song 1 at indices 9–15. Layout songs use 0 for silence and store the track number plus one. Use `--expect-count 31 --buildings` with the [layout audit](recovery.md) after the save.

### Retrying with full pockets

R698 started with the saved 31 pieces and full pockets. Shuffle the remaining stereo at 510 and press Y at 930. Both towns entered action 41 at 931. B at 1100 returned to idle at 1112. The record, source index and playing handle stayed unchanged. Use Display from pocket 12 on the empty tile at 1800. The slot emptied at 1938 and all 32 actors became active. Return to the playing stereo and press Y at 2250. Pocket 12 received 2CFE at 2251, the fade began at 2258 and the player was silent at 2264. Travel away at 2480 and return at 2770. All 31 actors returned without restarting music. Use 3,080 rows in the R697 format. This retry did not save.

## Touch duration and drag cancellation

R699 exposed a one-update difference with four-update taps. R700 swept touch lengths on the phonograph. Indoor playback waited for release and outdoor playback used a fixed delay based on earlier five-update tests. R701 also found that dragging off a row could start it outdoors. R702 and R703 corrected both behaviors.

Pressing a song row, Play, Stop or Back now highlights it. Lifting outside the original target cancels. Returning before release restores the selection. A touch that began on a blank row cannot select a song. An automatic shuffle transition cannot move the cursor during a pending touch. The physical button shortcuts keep their existing timing. See [Add, Eject, Remove and Cancel](eject.md#stylus-release-and-cancellation) for the record transfer controls. Paging and Shuffle still use separate input paths.

R706 opened the stereo at 280 after setting the guide bit at 261. Starting at 400, tap alternating song rows every 300 updates. Tap Stop 150 updates after each song press. Use the same duration for both touches, in order 1, 2, 3, 4, 5, 6, 10, 15, 25, 45, 70 and 110. Close at 4000 with a one-update or 45-update touch. The initial load starts 12 updates after release, later ones 18 after release and Stop begins fading six updates after release.

R707 dragged between rows, out to blank space and from blank space to a song. None started playback. A normal touch at 1100 started song 0. From 1340 drag off the second row and back, then release at 1400. Song 3 was selected at 1418. Dragging off Stop kept it playing. Release Stop at 1900 and Play at 2140. The fade began at 1906 and reload at 2147. Drag off Back at 2860. The menu remained open until a valid release at 3180 returned the player to idle at 3204.

Run `python tools/compare_selector.py A B C D --touch` on the local captures. Both runs contain 4,280 rows per profile. B and D are indoors at the reference position. Use the R610 format with words 8–13 replaced by relative X, depth, distance gain, calculated volume, volume before the position update and pan. Compare from update 360 through the end. Check music selection, playback state, handle presence, player action and live record cue throughout. Compare distance gain, pre-update volume and pan within 0.0001 while the record cue is live. See [sound results](stereo-mix.md#record-sound-after-closing-the-selector).

## Replay the checks

Run `python tools/compare_selector.py A B C D --cold Q R` with each local Vapecord directory. For A through D and R620 use the [ejection trace format](eject.md#repeat-the-comparison) with 2,100 rows except R611 (5,800), R617 (1,900) and R620 (1,800). R611 stores the change update in word 3. Word 13 holds the first layout song except R610 (pocket 15), R616 (pocket appearance) and R620 (same format as R606). Word indices start at zero.

The outdoor selector still has its own English interface. These checks do not establish matching artwork, audible mix or physical hardware timing.
