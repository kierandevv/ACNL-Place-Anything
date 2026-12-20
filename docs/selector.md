# Registering and selecting music outdoors

Tested with isolated, muted Azahar profiles on EUR Welcome amiibo 1.5. A and B used 2C46, C and D used 2CFE. B used Old 3DS emulation. Only the isolated Q and R copies saved during the second registration cycle, guide checks and shuffle pickup tests.

## Audible track changes

Run `python tools/check_stereo_output.py <capture-root> --ffmpeg <ffmpeg-path>` with NumPy and the private rapid-switch recordings. Each of the twelve paired input schedules passed the navigation check and three song comparisons (0 → 2 → 0). The search aligns the first half-second starting 170 ms into each indoor excerpt, then checks the next half-second at the same offset. The weakest second-half channel correlation across 36 excerpts was 0.9122. Estimated channel gains ranged from 0.9861 to 1.0143 relative to indoors.

These captures include the surrounding mix. They verify the songs in the sampled windows only. The selector's short button and prompt sounds need separate checks. R5860 and R5867 found missing outdoor cues even when the requested song played correctly.

## Selector sound effects

R5860 and R5867 recorded the game's sound IDs in paired house and town sessions. Music was present outdoors but the selector was silent. A direct request for the ordinary close sound worked in town. Direct requests for 04F7 and 04FA only worked in the house.

The selector uses sequence file 597, common bank 1457 and, for 04F7, 04F8 and 04FC, house bank 1458. Keep wave indices 15–18 at their original indices. Check the command and packed archive hashes before publishing the addresses. Clear the readiness flag at disposal and stage changes. Ordinary UI cues remain available independently. No samples or game commands are distributed.

The added bank and waves cost 12,800 device bytes. Moving eight additional command files (775–782) into CPU memory frees 14,400 device bytes before registration overhead. Together with file 597 this adds 16,512 CPU buffer bytes per plugin, independent of furniture count. The stage and model reservations are unchanged. Verify physical headroom separately.

| Action | Native IDs in hex |
| --- | --- |
| Open, press a row, select a song | 04F7, 04F9, 04FA |
| Press a control, play, stop, shuffle | 04FD, 04FE, 04FF, 04FC |
| Add, eject | 0500, 0501 |
| Scroll up or down | 03A8, 03AA |
| Touch a dialog button, close or cancel | 0398, 0392 |
| Guide and warning prompts, advance and confirm | 03C0, 03C1, 038E, 038F |

Compare input, onset groups and isolated stereo attacks with `python tools/check_selector_cues.py <capture-root> --ffmpeg <ffmpeg-path>`. The diagnostic volume filter leaves the menu cues audible in the recording and excludes music and environmental sounds. Short repeats may share a contiguous run of sound IDs. Count active-poll differences separately from onsets. Split recorded bursts at 60 ms of silence and compare the first 2,500 samples or the shorter available attack in each channel.

R5888, R5895 and the R5909 repeat produced 70 paired bursts. They exposed a stereo bug. A matching waveform could still have the wrong left and right levels. The relative channel gains ranged from 0.3737 to 1.8131. The wrapper with only a sound ID left the game's floating-point pan argument unspecified. Keep the two channels separate when checking the fix.

The verified EUR entry at 0058CEE4 takes the sound ID in r0 and normalized pan in s0. R5916 and R5923 supplied pan explicitly. Of 70 paired attacks, 67 matched channel gains to five decimal places. The remaining differences were the two scroll arrows and the Cancel press. R5930 changed the actual tap positions. The house kept the same mix, with arrow pan 127/160, Cancel press −60/160 and centered dismissal. Add and Eject use ±90/160. Row taps and Play stay centered. The outdoor selector now supplies those fixed values directly instead of using the stylus position.

R5944 and R5951 repeated all eight pairs with fixed anchors. The 70 stereo attacks matched in both channels (minimum correlation and gain range all 1.0000 at four decimals). Controls included disabled taps, cancelled drags, first use, held navigation, repeated Shuffle, removal by touch and the registration picker handoff. The confirmation press used +60/160 and the release returned to centre. All sixteen private saves were restored. R5881 U and R5895 V did not reach the selector and are excluded.

The trace still differed on 56 cue-active polls across the eight pairs. This measures when a sound ID was read. It does not prove identical decay, overlapping audio or speaker output. Recheck full mixes and physical hardware. Neither the isolated filter nor the pan trace is in the playable builds.

### Full mix and registration checks

The same checker also compares the entire non-silent interval of each paired burst. Of 70 isolated bursts, 59 matched sample for sample through the end. Eleven varied in duration or content after the attack. Four were repeated navigation ticks in R5944 AU, three were overlapping controls and prompts in R5944 DZ, and four were guide or removal sequences in R5951 CY and DZ. See the [isolated ending checks](#selector-drawing-and-overlapping-sounds) below.

R5958 AU, CY and DZ and R6014 BV kept the full game mix. Required the same inputs and selector onset groups as R5944. R5958 V entered Wisp dialogue instead of the stereo, as did R5895 V in the earlier set. Preserve that event and repeat the route separately. Each recording used a private save copy. No test changed the live town.

For each isolated burst find one offset in the matching full mix. Limit opening to 60–89 seconds because Play can match the same attack later. Then use chronological windows based on the previous match and the spacing in the reference. Compare both channels at that offset. With direct correlation at least 0.5 and gain within 15%, 33/38 indoor and 26/38 outdoor attacks stood out above the mix. To check for quiet clicks under music, take the second sample difference in both recordings at the same offset. Require at least 0.65 correlation in each channel, gain within 10%, and a margin above 0.1 over the best of six nearby offsets (±45, ±91, ±200 samples). These thresholds were chosen while inspecting these captures. All 76 attacks passed, with minimum correlation 0.7045 and highest control 0.6222. This identifies transient sounds in these recordings. It does not establish equal perceived loudness or exact mixing elsewhere.

The transfer check follows pocket 0 and the first library word on every update from 301 through 1299. It also checks the free slot index during the full bag trial.

| Pair | Operation | Result |
| --- | --- | --- |
| R5972 AU | Eject twice into full pockets | Both warnings sounded at 563 and 833. A dismissed one and touch dismissed the other. The bag stayed full. |
| R5986 BV | Register duplicate 212B | The picker confirmed at 706, the warning sounded at 728 and A dismissed it at 941. Pocket and library stayed unchanged. |
| R6000 CY | Register new 2136 | Pocket 0 emptied and the library changed from 007F to 087F at 726. Song 027C appeared at 743 on both traces. |
| R5972 DZ | Start with no selected song | Down selected the first row. Four navigation sounds matched at 431, 606, 766 and 921. |

For both picker confirmations tap pocket 0 at (35, 103) on update 600 and Register at (265, 220) on 700. The earlier A-only input in R5972 BV and CY did not confirm a record. R5986 Y missed opening and was excluded. These are in-session transfers. Save and reload have separate checks.

### Selector drawing and overlapping sounds

Run `python tools/check_selector_overlap.py <capture-root> --ffmpeg <ffmpeg-path>` with NumPy. R6028, R6035 and R6049 split the audio by cue ID, leaving the player, screen and scheduling logic in place. R6035 Z missed opening, so repeat the DZ isolation in R6049. Require each isolated indoor and outdoor clip to be identical in both channels. Take a single row click from R5944 for the repeated navigation trials. Subtract each complete reference in sequence from the first remaining nonzero stereo sample using 32-bit arithmetic. Reject a missing cue, truncated clip or any nonzero residual. Do not rescale or trim a reference.

All eleven overlaps in the original recordings were exact sums of the same clips. Playback spacing differed by up to 132 ms. The largest delays appeared during the removal question and its buttons despite matching game update numbers. This warranted measuring the time spent drawing the selector.

Run `python tools/check_selector_draw.py <capture-root> --ffmpeg <ffmpeg-path>`. R6042 and R6056 used the same two EUR WA town profiles U and V. In addition to the usual selector trace, words 57–59 record the low 32 bits of the system tick, cumulative low ticks spent drawing visible pages and number of completed draws. Use unsigned differences at 268,123,480 ticks per second. The overlay can draw more than once per game update. Times are guest measurements on Azahar.

| Page and updates | Original draw time | Border only | Original update | Revised update |
| --- | --- | --- | --- | --- |
| Removal 530–650 | 9.728–9.730 ms | 7.277–7.363 ms | 49.303 ms | 33.565 ms |
| No records in pockets 790–910 | 8.051–8.052 ms | 5.610–5.668 ms | 33.426 ms | 34.262 ms |

The page already has a cream background. Replacing the filled frame and second cream interior with four mint edges removes 109,440 redundant pixel writes per fully visible prompt. The five most frequent lower-screen RGB images matched exactly on both profiles. The empty warning drew faster but its update interval increased by 0.836 ms. These short samples do not establish a general frame-rate improvement.

R6098 additionally skips the 224 × 132 cream area covered by the opaque header and list, saving another 29,568 writes on list pages. The first three settled RGB screens matched R5944 on U, V, Y and Z before Shuffle could change the displayed song. Initial list draw times fell from 8.488 and 8.490 ms in R6042 U and V to 7.888 and 7.990 ms in R6098. No texture cache, extra frame buffer or lower resolution is required.

R6098 and R6091 repeated the eleven overlaps after both changes. R6077 was excluded because the first A press did not open the selector. All revised bursts again reconstructed exactly. Relative to the original indoor offsets in R5944 and R5951, eight maximum spacing errors decreased, two were unchanged and one increased. Cancel and Confirm went from 68.44 ms to zero. The removal question went from 132.00 to 24.44 ms. The empty warning went from 9.78 to 24.44 ms. The largest remaining difference was 39.11 ms on the first eject question. Audio sample spacing can vary between runs even with the same game update numbers. Recheck on hardware rather than changing the verified input countdowns to compensate for a specific recording.

## Language and layout

The game chooses the selector language, independently of the VapeCord menu. The guide, notices, Shuffle, Close, the removal question and its buttons use the running game’s message table. The left action ejects, the middle plays or stops and the right adds music. B closes the list. Use the middle touch control for Play or Stop. Add remains available with empty pockets so the game can explain why there is no disc to register.

Only the game thread looks up messages. It uses the same regional message manager as VapeCord’s item names, with a local 129-unit UTF-16 buffer. The parser accepts plain text, line breaks, title substitution, colour changes and the two agreement forms in French. It reads the gender byte in the current resident ID for that question. Unknown message controls fall back to a short English message. No game text archive is packaged. The renderer reads cached lines and widths and never follows a game string pointer. Scrolling no longer scans the pockets to colour the Add button. The registration path still checks pocket eligibility when invoked.

### European language checks

R802–814 used four isolated EUR Welcome amiibo 1.5 copies. A used French, B German on Old 3DS emulation, C Italian and D Spanish. R812 used English. All 91 names per language matched the local item table, including accents and punctuation. The checker compared 11 labels and messages per language and expanded the removal question for each song with both agreement choices. All 455 titles and 910 questions fit. The second agreement choice was exercised by the diagnostic code, not by creating a second resident.

| Language | Widest title in pixels | Widest message line in pixels |
| --- | ---: | ---: |
| English | 121 | 175 |
| French | 120 | 189 |
| German | 146 | 185 |
| Italian | 115 | 182 |
| Spanish | 124 | 179 |

The list reserves 191 pixels for each title and dialogs allow 274 per line. The renderer measures text before inserting its own highlight codes. It trims overlong lines at UTF-8 boundaries. The European removal question highlights the song in German and Spanish. The other three languages use plain text.

R803 indoors and R806/R811 outdoors selected the first two tracks. R805 and R807 opened Eject and canceled. R808–810 captured the guide, empty list, missing disc and full pockets. R813 outdoors and R814 indoors used only the widest title in each non-English library. Select it at 470, open Eject at 560, confirm at 750 and close at 830. The record reaches pocket 12 at 779, the library clears, playback reaches silence at 785 and the player returns to idle at 859.

Run `python tools/compare_locale.py path/to/Script/Str A B C D` with the private European message directory and four Vapecord directories. Use the navigation trace format with 960 rows. Names files contain 91 records with four little-endian words (console language, index, width in hundredths of a pixel and UTF-8 length) followed by 96 bytes. Captions files contain 193 records with four words (sequence, message ID, maximum line width in hundredths and UTF-8 length) followed by 384 bytes. The last 182 are title substitutions, in two passes. These files, the message archives and screenshots stay local.

Other regional tables, console fonts, presentation timing and actual hardware remain unverified. The selector uses custom graphics and does not replicate the indoor artwork.

## First use and early taps

The two-page guide uses the same resident flag as house menu 62. Press A or tap Next, then OK. B leaves the guide open. The town panel reads both guide messages from the game. The flag belongs to the native resident data. The mod adds no new save field or recovery file.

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

The first mechanical loop cue remains position-sensitive during release. R690–692 used the floor and table coordinates above. Outdoors it remained attached four updates longer during a song change and six longer after pickup of a record player. R693–695 repeated the inputs with the indoor listener at (240,367) when detaching the source. The left placement was (208,336), (176,336) or (240,336) respectively. All six control pairs then matched the cue for the entire comparison. This agrees with the [fixed indoor reference used during detachment](stereo-mix.md#selector-timing-and-stopping-a-song). The reader reports off-reference release differences and rejects differences during steady playback or at the reference position. The [isolated Stop recordings](stereo-mix.md#isolated-phonograph-release) show a faint left-channel tail at the reference position. [Isolated pickup and song changes](stereo-mix.md#isolated-handoff-and-pickup) reproduced both release patterns with matched projections.

## Streaming and interrupted changes

A saved song belongs to one placement even while that placement is outside the active area. The sequence handle belongs to a loaded actor. Leaving the area should stop the handle and restore the town theme. Returning should recover the selection. Selecting a song on a distant stereo moves ownership to it. Stop, picking up the playing source and ejecting the selected disc remain explicit ways to end playback.

R816 exposed a gap between the fade and the next load. Two of four forced jumps removed the source after the old track stopped at 1246 but before the replacement at 1253. Both saved selections became zero. R818 also reproduced the loss by pressing B during that gap without moving the player.

The selector now fades the old sequence without clearing the placement when replacing a song. This applies to song rows, Shuffle, the D-pad and automatic playback after registration. The saved owner changes only when the new selection passes the service, item and actor checks. An interrupted replacement therefore keeps the last accepted song. This uses the existing layout and requires no new save field.

### Distant groups

R815–816 and R843–844 used two placements in different streaming areas. Display 2C46 facing north at (1296,1007). At 320 move to (2736,1743) and Display 2CFE from 460. Return at 750. Open the first player at 930 and select song 0 at 1040, except D uses Shuffle. The library contains songs 0 and 3.

- R843 repeats R815. Close at 1150 and jump to the second player at 1260. B leaves it alone. A and C select song 3 there at 1560. D selects Shuffle. Visit the first, second, first and second areas at 1850, 2160, 2460 and 2730. The inactive stereo stayed silent in all four runs.
- R844 repeats R816. Tap the second row at 1230 and change areas at 1244, 1249, 1254 or 1259 in B, A, D and C. This forced movement stresses unload during the selector. Normal input keeps the player standing. Return at 1630. The early two kept song 0. The later two had accepted song 3. Leave at 1990, play song 0 at the second stereo at 2260, then return to the first and second areas at 2480 and 2720. Every sample from 1200 onward had one saved owner.

### House visits while the town theme fades

R824 and R845 used 2C46. B plays song 0, A shuffles, D stops after starting and C switches to song 3. Close at 620. Move to the house door at 650 and 1331, then walk through it. Both times the door action started during the theme return on the three playing routes. The theme rose from 0.1875 to 1 over 30 updates, with no restart or overshoot. D stayed at 1. Neither room visit retained the outdoor playback handle. After each exit, approach the stereo at 1030 and 1711. The playing cases resumed their saved songs and shuffle mode. The stopped case stayed silent.

These are isolated, muted EUR Welcome amiibo 1.5 Hardware32 runs. Each measures the game's state and theme fader. They do not establish audible balance or persistence through a cold boot. The timed movement and forced jumps are private diagnostics. No test here saves.

### Rapid track changes and close timing

The selector now separates the playback request from the time at which another command is accepted. On a row change, the old song fades 11 updates after release and the new one loads at 18. A second song tap can begin at 23 and B can close at 24. Pressing B exactly one update after a song row release queues the close, returning to idle at 42 without interrupting playback. Shuffle also accepts B at 24, without the early queued close. Stop accepts B at 12. Reopening places the current song in the top row where possible, clamping to the final four rows near the end.

Use the [navigation trace](#reading-the-navigation-captures) for these comparisons. B and A run 2C46. D and C run 2CFE. Distribute consecutive offsets across B, A, D and C. The indoor and outdoor reach use action 98 and 196 respectively. Compare action duration and transitions on every sample. Random selections must be registered, stable during playback and paired with the shuffle flag.

- R817 and R840 press B at 5, 10, 12 or 16 after the second song release at 655. R830 and R836 cover 0–3. R833 and R839 try a third song at 20–23. R818 was the original failed outdoor run.
- R823 and R834 alternate the first two visible songs. Start at 600, repeat every 250 updates for eight trials and press B 10–41 updates after release. Reopen at offset 120 when idle. R825 and R835 close and reopen on songs 0, 1, 45 and 90. The first visible songs on reopening were 0, 1, 45 and 87.
- R826–829 start eight trials at 400 spaced by 450 updates. Select a song or Shuffle at the start, Stop at 180 and try to close at 270 if still open. Reopen at 335. R826 and R828 press B 1–32 updates after releasing the song or Shuffle, reopening at 85 if idle. R827 presses B after Stop. R829 tries a second row after the first. Use the same timings on the outdoor runs R846–849.

### Replaying the fade checks

Run `python tools/compare_fades.py A B C D` on the four private Vapecord folders. For the 3,200-update group traces use 16 little-endian words per sample. Record player X, update, pocket 12, room, manager song, playback state, actor mask, handle, first and second layout items, both layout songs, source index, shuffle flag, player action and town theme target as float bits. The house route substitutes visit count for the second item and current theme level for the second song. Exclude loading frames from the house driver.

Three original outdoor trials entered action 15 directly from idle where the reference started a reach. R846 D diverged at 3186, R847 A at 3436 and R848 C at 2736. These remain failures in the default checker. Use `--repeat-only` to separate the later diagnostic runs. R850–851 and R854–856 reuse the respective input schedules and log facing and position in place of the menu number. The diagnostic driver has no changes to movement or input priority. The original traces do not identify what intercepted A.

The full comparison matched 53 of 56 paired runs, including 20 additional long diagnostic comparisons that all passed. In the repeat traces, word 3 packs X and Z displacement from the approach point as two signed bytes, then the high byte of yaw and the facing slot. R854–856 also requested a screen capture if a new press skipped directly to action 15. No such transition recurred in those repeats. The controls below isolate native dialogue separately.

### Dispatching A near a villager

R857–859 repeated R826–828 in town with a trace at the entrance to the furniture handler. All 127 presses across 12 runs reached the handler and matched the indoor action transitions through the end of the recording. The nearest recorded villager at any of those presses was 95 world units away. This covers an unobstructed approach.

Run `python tools/compare_fades.py A B C D --reaches` with the private Vapecord folders. Compare from 281, including the first five-update press. The R857–859 captures have 4,140 rows each. Use the R854 position format in word 3. Word 8 reports the previous update’s handler calls. Bit 0 records a target query, bit 1 a press and bit 2 a press with a ready actor. Word 9 is the current squared horizontal distance to the nearest listed villager, truncated and capped at 65,535. Words 10 and 11 hold the menu and injected buttons. These replace the library and free pocket fields, so this check scores dispatch and action timing separately from playback.

R860 closed at 400 and pressed A at 485. The test driver put the first listed villager 17 units ahead and 18, 21, 26 or 36 units to the right at 478–485. Only the last press reached the furniture handler. The first three stayed idle. The villager was already out of range on the next sample. This shows the game can intercept A before the furniture hook. It does not reproduce the direct transition to action 15.

R861 used the most recent walking villager, retained the test position through 535 and repeated A at 880. The first inputs had the same outcome as R860. All four retries reached the handler and produced two reach updates followed by standing.

R863 and R864 sampled a walking villager each update from 450 through 485 and put them ahead of the player. These are forced positions, including overlaps. The test checks input priority, not the routes a villager can walk. Press A at 485 for five updates. Capture the upper screen during the response. R860, R861, R863 and R864 use 1,000 rows each.

- R863 put the villager 31 units ahead and 0, 8, 16 or 24 units to the right in B, A, D, C order. All four players went directly from 6 to 15 at 486. The upper screens showed Joan or Rory speaking. None entered the furniture handler.
- R864 placed them 32 units to the right and 10, 20, 30 or 40 ahead. B and C opened the selector, A stayed idle and D spoke with Joan. Distance alone cannot identify a conversation.
- R865 repeated R863 with a one-update tap. All four entered dialogue again. Send B every 20 updates starting at 622 until idle. Return to the approach point after 70 idle updates and press A after another 50. A, B and D still had a nearby character and went directly to standing again. C had clear space, reached the stereo and closed it with B. This trial uses 2,600 rows.
- R867 repeated R865, moving any villager within 80 units aside for the retry only. Tap the first song 45 updates after the retry, hold for five and press B at 90. All four reached for two updates, loaded song 0 at 62, reached playback state 7 at 78 and returned to idle at 114. Playback remained active through the last sample at 2599.

The original R846–848 traces lack the dispatch and screen evidence needed to classify those failures. The controls reproduce the same action transition with native dialogue. Preserve native input priority. Forcing the stereo to open from the raw A button could start it during a conversation.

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

### Three-song cold save

R696–697 predate the three-song minimum. R1416–17 retest the same inputs with tracks 0, 1 and 3 registered before boot. R1414 exposed a setup error in the archived starting copy. Slot 5 still held 2D42, so the second pickup correctly returned that item. Discard that run. Use the amended generation 16 record 5 and its matching second stereo in the dresser. Verify the native checksums, staged copy, layout and all 32 reservations before boot.

| Observation | Q collecting the playing stereo | R collecting the silent stereo |
|---|---|---|
| First Shuffle | Track 0 to 3 | Track 3 to 1 |
| Pickup at 930 | Faded at 938 and stopped at 944 | Same track, source and handle |
| After walking away and back | Silent | Track 1, Shuffle active |
| Fresh launch | Silent | Track 1, Shuffle off |
| Shuffle at 1770 and another return | Track 1 | Track 3 |

Both players received 2C46 at 931. The generation 17 saves retained 31 placements. The other pockets, dresser items, remaining placement bytes outside the expected song and removed entry, and all three library words matched. The building and eight player checksums passed. Each recovery copy matched the committed payload and both player checksum stamps. The second run did not save. Both disposable profiles were restored.

Use `python tools/compare_selector.py A B C D --cold Q R --three-song Q R` with the private trace directories. The updated comparison requires a different registered song on Shuffle, follows that actual selection through streaming and checks the owner and library on every sample.

### Retrying with full pockets

R698 started with the saved 31 pieces and full pockets. Shuffle the remaining stereo at 510 and press Y at 930. Both towns entered action 41 at 931. B at 1100 returned to idle at 1112. The record, source index and playing handle stayed unchanged. Use Display from pocket 12 on the empty tile at 1800. The slot emptied at 1938 and all 32 actors became active. Return to the playing stereo and press Y at 2250. Pocket 12 received 2CFE at 2251, the fade began at 2258 and the player was silent at 2264. Travel away at 2480 and return at 2770. All 31 actors returned without restarting music. Use 3,080 rows in the R697 format. This retry did not save.

## Touch duration and drag cancellation

R699 exposed a one-update difference with four-update taps. R700 swept touch lengths on the phonograph. Indoor playback waited for release and outdoor playback used a fixed delay based on earlier five-update tests. R701 also found that dragging off a row could start it outdoors. R702 and R703 corrected both behaviors.

Pressing a song row, Play, Stop or Back now highlights it. Lifting outside the original target cancels. Returning before release restores the selection. A touch that began on a blank row cannot select a song. An automatic shuffle transition cannot move the cursor during a pending touch. B can still close the list. See [Add, Eject, Remove and Cancel](eject.md#stylus-release-and-cancellation) for the record transfer controls. Paging and Shuffle still use separate input paths.

R706 opened the stereo at 280 after setting the guide bit at 261. Starting at 400, tap alternating song rows every 300 updates. Tap Stop 150 updates after each song press. Use the same duration for both touches, in order 1, 2, 3, 4, 5, 6, 10, 15, 25, 45, 70 and 110. Close at 4000 with a one-update or 45-update touch. The initial load starts 12 updates after release, later ones 18 after release and Stop begins fading six updates after release.

R707 dragged between rows, out to blank space and from blank space to a song. None started playback. A normal touch at 1100 started song 0. From 1340 drag off the second row and back, then release at 1400. Song 3 was selected at 1418. Dragging off Stop kept it playing. Release Stop at 1900 and Play at 2140. The fade began at 1906 and reload at 2147. Drag off Back at 2860. The menu remained open until a valid release at 3180 returned the player to idle at 3204.

Run `python tools/compare_selector.py A B C D --touch` on the local captures. Both runs contain 4,280 rows per profile. B and D are indoors at the reference position. Use the R610 format with words 8–13 replaced by relative X, depth, distance gain, calculated volume, volume before the position update and pan. Compare from update 360 through the end. Check music selection, playback state, handle presence, player action and live record cue throughout. Compare distance gain, pre-update volume and pan within 0.0001 while the record cue is live. See [sound results](stereo-mix.md#record-sound-after-closing-the-selector).

## Scrolling and shuffle

The current outdoor panel shows Shuffle and four songs. Earlier captures used a five-song page with a different button layout. Tap near (160,20) to shuffle. The four song centres are near y = 46, 73, 100 and 127. Use x = 288 for the scroll track and arrows. Tap (70,170), (160,170) and (250,170) for Eject, Stop or Play, and Add. Close is at (160,212).

The first visible row and the selected song are independent. Touching an arrow moves the view immediately, again on update 12 and then every three updates. The D-pad uses the same repeat rate and commits the highlighted song on release. With no previous selection, the first press highlights the first song. Left and Right leave the visible rows unchanged.

R729 and R736 compared Down holds of 1, 9, 20 and 60 updates in profiles B, A, D and C. Start at 420 and repeat at 720. Hold Up for five updates at 1020 and tap the first visible song at 1250. The initial selections were 0, 0, 3 and 17. A direction change during playback began fading one update after release and published the next selection one update later.

R724 and R738 compared Shuffle with a 91-song library. B and A touched at 420 and released at 425 and 480. D slid off onto a song and released at 465. C played the first song and touched Shuffle at 640–644. The manager published its random choice 11 updates after release when idle or 17 when switching. The shuffle flag and loading state followed one update later. The canceled touch stayed silent. Tapping the second row at 910–914 selected song 1 on every copy. A random choice does not move the view.

### Testing the scroll track

All numbers below are zero-based song indices or game updates. Set the guide flag at 261 and open the player at 280. Start with the first N library bits set, defaulting to all 91. Unless noted, hold taps for five updates. For the sweeps use eight trials per profile starting at 420 and spaced 300 updates apart. Tap the first visible song after scrolling to check which song is actually delivered to the game.

| House | Town | Input |
| --- | --- | --- |
| R726 | R748 | At x = 288 sweep y = 40, 50, 51, 60, 70, 80, 90, 100, 110, 120, 128, 130, 45, 55, 65, 75, 85, 95, 105, 115, 125, 131, 134, 137, 140, 143, 146, 149, 152, 155, 158, 161. Distribute successive points across B, A, D, C. Select after 130 updates. |
| R730 | R746 | B starts at y = 120 at 420. At 650 and 1000 hold for five and 50 updates at y = 31, 143, 138, 140 in B, A, D, C. Select at 810 and 1250. |
| R731 | R743 | Give B, A, D, C libraries of 5, 8, 18 and 32 songs. Tap y = 70, 80, 90, 100, 110, 120, 128, 50. Select after 140 updates. |
| R732 | R735 | Hold the lower arrow at y = 143 for 1–32 updates, rotating through B, A, D, C. Select after 140 updates. |
| R733 | R749 | Use the shorter libraries again. Tap y = 134 then 46 after 40 updates. At 80 updates tap y = 72 through 121 in steps of 7. Select after 150 updates. |
| R741 | R750 | Hold x = 288 from 420 to 439 at y = 50, 60, 90, 52. Move to y = 90, 100, 120, 130 from 440 to 479. C moves to x = 160. Select the first row at 670, fourth at 900, scroll to y = 135 at 1110 and select the first at 1300. |

R734 and R740 showed that rounding the thumb to its drawn rectangle lost taps near its edge. The 18-song list jumped from 11 to 14 at y = 128. Use the unrounded thumb bounds including the touch margin. Keep the initial grip offset for drags. R737 and R739 exposed a gap at y = 140 where the outdoor down arrow advanced one extra row. R741 and R750 delivered songs 45, 45, 78 and 87 on the first tap, then 48, 48, 81 and 90. Moving the stylus over the list during the drag did not play a song.

The four visible titles use a rolling cache indexed by absolute row modulo four. A single-row scroll resolves only the incoming title. The cache checks song identity after library changes and invalidates the slot used by the removal prompt. Rendering reads the published copy.

### Ejecting a song outside the visible rows

R742 played song 0 on B and D or 2 on A and C at 420. Tap the scroll track at y = 130 at 600. D and C press Stop at 745. Tap Eject at 880 and Remove at 1120. At 1149 the selected record returned to pocket 12, including when playback was stopped. The first visible row after removal was 86 in the reduced list of 90 songs. Tapping it at 1420 played song 87 at 1437. Close at 1610.

R751 returned the correct record but the same tap played song 0 or 1 outside. Rebuilding the library had reset the view. Preserve the row offset and clamp it to the new last window after removal. R752 matched R742 in all four runs. R753 indoors and R754 outdoors repeated the same procedure midway down the list (y = 90). Both kept row 43 at the top. It played song 44 after the earlier entry was removed. This also checks that the cached row IDs change after removal.

### Warning buttons

R755 and R756 played the first song at 420. B and A tried Add at 610 without a disc. D and C tried Eject with full pockets. At 850, B and D tapped OK for five updates. A and C held the touch for 120 updates and moved to the second song before releasing at 995. Try the second song at 1120, B at 1340, the third song at 1510 and Close at 1670.

R756 dismissed both outdoor warnings on contact, allowing an unintended switch at 1136 after a canceled gesture. R760 kept them open through the canceled gesture and ignored B, matching the room. In the successful cases the second song loaded at 1143. No pocket or library changes occurred. R761 and R762 use the same sequence but B and D press A, while A and C drag off at 900, back at 945 and release at 995. All four acknowledged the warning and played song 1. These checks sample the subsequent playback and action. They do not time the warning artwork.

### Warning input timing

The room ignores a new press during the opening and closing transitions. A touch started too early must be lifted before a new tap counts. The outdoor selector now consumes input during those intervals while continuing playback. The tests measure accepted input through the song change. They do not establish identical animation frames.

R768 swept delays of 1 through 45 updates in steps of four. R769 and R770 narrowed the boundaries to single updates. R772 and R773 repeated the narrow tests outdoors. Use the R755 setup with all 91 tracks registered and song 0 playing. B and A have one empty pocket and no record. D and C have full pockets.

- Begin eight trials at 560, 240 updates apart. Hold Add (B and A) or Eject (D and C) for five updates.
- B and D try OK 13–20 updates after lifting. Tap song 1 at trial offset 95. The earliest accepted OK is 16 updates after lifting.
- A and C try OK at offset 65 and song 1 at offsets 87–94. Touch OK for one update in R769 and R772. Press A for one update instead in R770 and R773. The first accepted song tap is 23 updates after lifting off OK or 23 after pressing A.
- Check playback at offset 144. Press A at 150 to clear an outstanding warning and tap song 0 at 198 to reset. Close with B at 2480.

All 64 trials matched across the four profiles, including the first accepted update and the preceding rejected update. The checker also verifies the starting song, free pocket count and expected response independently of the scene comparison.

### Eject confirmation timing

Use all 91 tracks and one free pocket. R771 tested Cancel and B at the R768 delays. R774 and R782 use the same eight-trial schedule as R769 but open Eject and dismiss with Cancel (A and B profiles) or B (C and D profiles). Try Cancel or B 13–20 updates after Eject release on B and D. Use a second B at offset 150 if the first dismissal failed. On A and C, dismiss at offset 65 and try the next song 28–35 updates after the one-update input ends. Both dismissal methods first work at 16 updates after Eject release. The first accepted song tap is 31 updates after releasing Cancel or pressing B.

For the following routes start song 0 at 420 and touch Eject from 560 through 564. Use one-update Remove taps at (220,187). Times within each set use profile order B, A, D, C.

| House | Town | Input and expected result |
| --- | --- | --- |
| R775 | R783 | Tap Remove at 579–582. The first two fail. The last two transfer the disc at 606 and 607. Tap the first row at 790. Only the successful removals allow song 1. |
| R776 | R784 | Tap Remove at 660. Try the first row 27–30 updates after release. No playback restarts. |
| R777 | R785 | Repeat at 31–34 updates. The disc is in pocket 12 and playback remains stopped. |
| R779 | R787 | Press B at 1, 5, 15 or 23 updates after releasing Remove. All four room runs transfer at 685. Tap the first song at 840. |

R778 and R786 use four consecutive trials starting at 400 and spaced 400 updates apart. Clear pocket 12 in memory at each trial start. Play the first visible song at offset 10, open Eject at 120 and touch Remove at 185 for one update. The disc reaches the pocket at 210. Tap the first visible row 35–50 updates after lifting off Remove, distributing the delays across B, A, D and C. Both scenes start the next track on all 16 attempts. The room transfers the record on update 24 after release, then accepts a song tap at 35. The plugin checks the current pocket and library again at transfer. A late B press cannot cancel a confirmed transfer. R787 matched the four late presses in R779.

R780 and R788 hold a touch from 15 updates after Add or Eject release until 65 updates after release. B and A hold OK, D and C hold Remove. Tap song 1 at 760. Use A or B at 900 to dismiss. Repeat the dialog at 1050, dismiss normally at 1150 and hold a song tap beginning one update too soon. Both scenes ignored the early touches, including when held into the active input window. No song or pocket changed.

### Duplicate record

R763 and R764 used library bits 0 and 3 and a duplicate of song 0 in pocket 12. Start song 3 at 420. Tap Add at 880, pocket 12 at 1090 and Register at 1270. At 1530, B and A tap OK for five and 130 updates. D drags off OK at 1620 and releases at 1660. C presses B. Press B at 1840, try the first song at 2010 and press B at 2240.

R764 reopened registration at 1531 in all cases. R765 waited for release, reopening the outdoor picker at 1536 and 1661 respectively. The canceled cases stayed in the warning, so the tap at 2010 left song 3 playing. The successful cases loaded song 0 at 2033 and returned to idle at 2264. The duplicate stayed in pocket 12 throughout. The house uses one menu ID across these screens. Only the outdoor trace exposes the picker transition directly.

R766 and R767 repeat with A on the controller in B, a drag out and back on A, one update of touch on D and five on C. The outdoor picker reopened at 1531, 1661, 1532 and 1536 respectively. Both scenes kept the duplicate, switched songs at 2033 and returned to idle at 2264.

R781 bracketed the first accepted OK after trying to register a duplicate. R791–793 and R796–798 repeated the registration steps, then tapped OK for one update at 1298 through 1309, using B, A, D, C in order. Press B at 1500, tap song 0 at 1650 and close at 1780. The last rejected tap was at 1305 and the first accepted tap at 1306. Pocket 12 kept the duplicate in all 12 comparisons. The picker returned at 1308 on the first accepted run. Earlier taps left the player in the warning and song 3 continued.

### Controller and touch overlap

R794 opens Eject at 560–564 during playback of song 0. B and A press A at 660 for one or 50 updates. Both transfer at 684. D presses at 580 and stays in the prompt. C presses at 581 and transfers at 605. R795 holds Remove from 660 through 704. B and A also press B at 680, while D and C press A. The room waits until lift in every case, transferring at 729. Both runs tap the first song at 860 and press B at 1040 and 1220. R799 and R800 matched all eight outdoor comparisons. The same 23-update countdown now starts on A press or stylus release. A or B pressed during a held touch cannot change its target.

### Reading the navigation captures

Run `python tools/compare_scroll.py A B C D` with the four private Vapecord directories. Use 16 little-endian 32-bit words per update. Store furniture ID, update, pocket 12, native menu, song, playback state, source slot, playback handle, three library words, empty count, packed record and slot, shuffle byte, player action and mechanical cue. The reader checks contiguous samples and compares from 360 through the common interval. Scene-specific addresses, slots and native menu numbers are excluded. For shuffled playback it checks the timing, library membership and stability of the choice. The random song itself may differ.

All 33 trace pairings passed on A through D (132 comparisons including repeats). R757–759 replayed Shuffle, D-pad and thumb drags after the warning changes. R789 and R790 repeated the two narrow warning sweeps after the Eject changes. The captures used instrumented Hardware32 builds. No save was requested. These measurements do not cover every input combination, exact dialog animation timing, artwork, translated text, audible sound or physical 3DS frame delivery.

## Replay the checks

Run `python tools/compare_selector.py A B C D --cold Q R` with each local Vapecord directory. For A through D and R620 use the [ejection trace format](eject.md#repeat-the-comparison) with 2,100 rows except R611 (5,800), R617 (1,900) and R620 (1,800). R611 stores the change update in word 3. Word 13 holds the first layout song except R610 (pocket 15), R616 (pocket appearance) and R620 (same format as R606). Word indices start at zero.

The outdoor selector still draws its own interface. These checks do not establish matching artwork, audible mix or physical hardware timing.

## Tapping a stopped song

R1360 tested every floor player. On all 26, tapping the selected row after Stop left the music off in the house but restarted the song in town. The row stays highlighted when stopped. A new row and the centre Play button still need to work.

R1361 suppressed the unwanted restart. It tested all 26 with song 0 and the centre Play button. R1362 selected song 3, stopped it, tapped its row again, then chose song 0. All 52 pairs agreed on the selected track, music state and record cue throughout, including pickup. The 15 mixer samples from pickup through the last update of the fade matched within 0.001 on both position axes, distance gain, surround pan, volume and pan.

Use `python tools/compare_record_replay.py A B C D U V Y Z` with the private trace directories. R1360 and R1362 use A/B and C/D, R1361 uses U/V and Y/Z. The first profile in each pair is indoors. Alternate the floor players in ascending ID order across the two pairs. Use 16 little-endian words per update. Log item, sample, pocket 12, menu, song, music state, source, playback handle, the six mixer fields above, player action and record cue.

Open at 280. Use four-update presses. Select at 400, Stop at 520 and tap the same row at 600. Use (160,46) for song 0, (160,73) for song 3 and (160,170) for Stop or Play. In R1360 close at 720 and collect at 800 in a trial of 880 updates. In R1361–62 send the next request at 720, close at 840 and collect at 920 of 1,000. Play began loading at 731, while switching rows began loading at 742.

### Fast Play and Stop after tapping the selected row

The first correction still queued a row transition before discarding the duplicate. R1363 left the phonograph stopped and followed the same-row tap with Play at intervals of 0–31 updates after release. Indoors a continuous drag did nothing, while even one update of separation allowed Play. Outdoors the input was lost for gaps 1–22. R1364 rejected the duplicate before the transition. All 32 pairs then matched.

R1365 left the song playing and followed the tap with Stop. Eight of twelve gap tests differed. R1366 filtered a tap on the current row during normal playback as well. All twelve pairs matched. The control gaps were 0, 1, 2, 5, 10, 15, 20, 21, 22, 23, 24 and 31 updates.

Use the same checker and the R1361 inputs with phonograph 2C46. For the Stop test omit the first Stop at 520. Send the next four-update button touch at 604 plus the gap. Close at 760 and collect at 840. R1363 and R1365 alternate U/V and Y/Z pairs, R1364 and R1366 alternate A/B and C/D.

### Shuffle with a small library

R1367–68 found that the house ignores a Shuffle tap with one or two registered songs. Town previously shuffled either library. The selector now checks for three registrations before starting a new shuffle and dims its label while unavailable. This replaces the two-song setup for starting a shuffle in the historical R696–98 instructions. Register a third song before repeating them. The change does not erase existing songs or stored selections.

R1369 compared making a manual choice from Shuffle with 1, 2, 3, 4, 5, 6, 8 and 91 registered songs. The house fades before starting a manual track even if it is the song that Shuffle selected. Town now follows the same six-update fade before starting it. All 16 comparisons matched the playback state, shuffle flag and mechanical cue. The harness checks the actual choice against each scene's own random track.

R1370 found a second Shuffle tap selected a new song in town while the house kept the existing song. R1372 kept the original song and handle through a second Shuffle tap and matched Stop in the other pair. Both controls passed on all eight library sizes. R1371 verified the previously documented controller shortcut separately. R had no playback effect in the house. The extra outdoor shortcut was later removed in the [song list comparison](#song-list-controls).

For these trials store the initial random choice and shuffle byte in words 10 and 11 of the replay trace, counting from zero. Set the library before opening. Tap (160,20) at 400 for five updates. At 600 tap the currently shuffled song when visible or the first row in U/V, and a different song in Y/Z. In R1372 use A/B for a second Shuffle tap and C/D for Stop at 600. Close at 760 and collect at 840. Each trial is 1,000 updates.

### Stereo reach regression checks

After the [standing transition change](tabletop-audit.md#continuing-the-reach-into-the-selector), R1440 repeated R1362. All 26 music players matched on playback timing, mechanical cue and source fields during pickup. R1441–42 repeated the two three-song saves and restarts. The first selections were again 3 in Q and 1 in R. After the cold boot both players selected 3 on Shuffle. The verifier follows actual registered selections. Repeat choices across separate processes can vary.

## Rendered list transitions

R1557 compared the bottom framebuffer, independent of the native menu ID and the outdoor selector's input flag. With A pressed at 540, the indoor header first appeared at 555. Its top moved through Y 197, 111, 39 and 9. The outdoor list appeared fully formed at 566. B at 740 sent the house header down through 39, 111 and 197 starting at 757. It disappeared at 760. The outdoor frame remained until 764. Counting menu signals had understated both differences.

R1558 drew the cached outdoor page while still draining input, using the same 188, 102 and 30 pixel offsets as the room. The header finished three pixels high. R1559 aligned its top to Y 9 and confirmed B, touch Close and a held early touch. That build still hid the list immediately on Add and restored it five updates early on cancellation.

R1560 matched all four entry and exit paths. For Add at 640–644 the header slid down at 658–660 and disappeared at 661. After canceling at 810 it slid up at 837–839 and settled at 840. The pocket picker retained input ownership while the cached list moved offscreen. No selector draw covered the active picker during samples 725–799. Cancel kept the test record. Neither the early held touch nor the other tests started playback. Y returned the player and then the table in all pairs.

The room menu ID clears one poll before the outdoor input flag. The sampled header is already gone in both scenes at that point. The game thread publishes a vertical offset to the renderer. Offscreen rectangles are clipped and partly visible font lines are omitted. No second framebuffer or per-frame text lookup is needed. This comparison covers header movement and input signals on EUR Welcome amiibo 1.5 Azahar. The panel still has its own artwork and typography. Other prompts, successful registration, exact native pocket animation and physical display timing require separate checks.

### Replaying the frame test

Run `python tools/compare_record_frames.py A B C D U V Y Z --run 1560` with the private recording directories. Use the [tabletop turn setup](rect-turn.md#reproduction) without rotation. Display 29F0 at 0 and one music player at 260. Use the west column facing north for both. Pair A/B, C/D, U/V and Y/Z with the house first and items 2A95, 2C4A, 2C4B and 2C4C. Use a returning player with two songs and the guide bit set. Hold A at 540–544.

- A/B press B at 740–743. C/D touch (160,212) at 735–739 and release. Y/Z hold (160,73) from 558 through 617 before the same B close.
- U/V put 212C in pocket 12 at 530. Touch (250,170) at 640–644, cancel with B at 810–813 and close with B at 1010–1013. Clear the test record at 1080 after checking it is still there.
- Use Y at 1150 and 1240, clearing the test pocket at 1210 after checking the returned player. Record 1,340 R1555 rows with words 6 and 7 replaced by music playback state and player action.
- After the bottom-screen draw callback, append the input sample count, stride, bytes per pixel and selector draw result as four little-endian words, followed by 320 columns of 512 bytes in RGB565 order. Record intervals 530–609, 650–704, 725–799, 810–874 and 1000–1049. The checker locates the header by colour and width. Only the two-song layout with Shuffle disabled uses these reference colours. Keep framebuffer files private.

### Input after canceling Add

R1561 found that B could close the outdoor list 22 updates after B canceled the picker. The house first accepted it at 38. The native picker took 21 updates. The mod now spends the remaining 17 in the same input-draining transition used for normal entry. During that time the page can draw but cannot select a song.

R1562 tested 24 delays from 18 through 41. Both scenes ignored the second B through 37 and accepted it from 38. The standing action ended on the same poll in every pair. Use the frame test command with `--delays --run 1562`. R1561 is the failing baseline. The delay test uses 4,280 rows per profile and no image files. Put 212C in pocket 12 at 530. Start six trials 600 updates apart at 540. Press A for five updates, touch Add at +100 through +104, cancel at +270 through +273 and press B for a single poll after the selected delay from +270. Press B again at +470 through +473 as a fallback. The first delay is 18, 19, 20 or 21 for the four pairs respectively. Add four each trial.

R1563 repeated the four visual pairs after the delay correction and added a hold on song row two from 837–872 during U/V's return from Add. No song started. Each header followed the same path as indoors and the test disc remained in the pocket. Word 8 records the injected touch with X in the low halfword, Y in the high halfword and zero for no contact. Use `--run 1563 --controls`.

For the streaming check, keep the four R1563 house references. In B, D, V and Z, insert 800 updates before 520. At the start of that interval move to X 2736 Z 1712. Return to the same column 400 updates later. Record all 2,140 input rows with consecutive indices and retain the original relative timestamps for the frame captures. R1564 omitted the inserted rows. R1565 flushed one row early in each batch. Both recordings are excluded.

R1566 passed all four pairs with `--run 1566 --stream`. Both actors were absent during the last 200 updates away and ready for the final 20 updates before resuming. Header movement, cancellation, held touches and both pickups matched the R1563 reference checks.

### Returning after successful registration

R1567 found a second path back to the list. Confirming a new record in the pocket picker returned the fully open outdoor selector at 1257. Indoors the header appeared at 1262, moved through the same three positions and settled at 1265. The list now uses the 17-update return delay for both successful transfers and cancellations. Autoplay runs before this delay on the first update after the transfer. Duplicate warnings and rejected transfers have separate paths.

R1569 matched the indoor header, inventory transfer, library change, player clips, playback state, selected track and handle presence. In both pairs pocket 12 emptied at 1256 and the new song was selected at 1257. Playback reached state 7 at 1273 from silence and 1278 when replacing a playing track. The stereo's own animation byte differed even while playback matched. It is tracked separately from the player and audio checks.

Run `python tools/compare_registration.py A B C D --run 1569` with R1563's tabletop setup, 1,900 updates and a 212C record in pocket 12 at 530. A/B use 2A95 and C/D use 2C4A. Start from silence on A/B and tap (160,73) at 650 on C/D. All four tap Add at 840, pocket 12 at 1050 and Register at 1230 for five updates each. Use B at 1570 and Y at 1670 and 1800, clearing the returned music player at 1770. Use the R1563 format with words 10–12 for library bits, 13 for selected song and 14 for playback handle. Capture the bottom screen at 840–919, 1230–1319 and 1560–1609. The enabled Shuffle colour identifies the header after the third song is added.

R1568 accepted B too soon on 13 of 24 attempts. R1570 matched all 24. B first closed the list 43 polls after Register began, 17 after the transfer. Use `python tools/compare_registration.py A B C D U V Y Z --run 1570 --delays`. Begin six trials 920 updates apart from 540. Use a new record in pocket 12 each time, starting at 212F. Open the selector at +0, tap Add at +130, the record at +300 and Register at +460. Send a single B after 30, 31, 32 or 33 polls from Register for each respective pair. Add four to that delay after each trial. Use a fallback B at +715. Record 6,060 updates. This test does not use image files.

### Stereo playback animation

In R1567 the room actor entered preparation, waiting and playing phases (3, 4 and 5 at +0x834). The outdoor sound service selected the right song and produced a handle on the right poll, but the actor remained in phase 0. R1571 tried starting phase 5 when the handle became active. R1572 showed that this alone left the animation running after Stop.

The updated service requests the actor's native waiting phase at track load. The actor transitions to playing on its own update. Stop requests the native idle phase. During the synchronous waiting request only, the service marks the existing track binding at +0x8DC to prevent a second load. It restores the byte before returning. An actor with an existing binding, an unknown table or method, or an unexpected phase is left alone. The checks run on source changes and use no new per-frame polling. The offline executable verifier checks the same fixed locations as the plugin.

R1574 covered 26 floor stereos and six two-cell tabletop placements. The 2C4F placement in V was blocked and the item stayed in its pocket. The other 31 pairs agreed on track selection, handle presence, playback state, clips, Stop and pickup. R1576 repeated the final 20 outdoor trials as a batch, including 2C4F. The resulting 32 valid pairs agree on those checks. R1575 in A–D also repeated the two successful registration tests with the updated service. A preliminary run in other profiles had furniture in the placement area and was excluded.

**R1574 and R1576 difference.** At 666, 1091 and 1322 the indoor actor prepares for one update before waiting, with its two power flags already set. Town goes directly from idle to waiting on the next update. The reader reports all 96 unmatched preparation polls. Playback and flags agree from the waiting phase onward in the tested sequences. This does not establish identical model frames, particle output, track changes during registration, or behavior during natural track completion.

Run `python tools/compare_stereo_pose.py A B C D U V Y Z --run 1574 --repeat 1576`. Omit the repeat to reproduce the blocked placement. Each adjacent pair takes every fourth item in ITEMS, house first. Use the last six entries on 29F0 and the others on the floor. Repeat profiles U, V, Y and Z each take one column from trial four onward. Record 1,900 samples per trial with consecutive indices. Use R1569 fields with word 9 for the actor table address, words 10 and 11 for the four bytes at +0x834 and +0x8DC, and word 12 for the halfword at +0x7A2. Start Display at 260 with optional table Display at 0. Use the returning-player selector and press A at 540. Touch (160,73) at 650, (160,170) at 840 and 1080, then (160,46) at 1300. Close at 1570, collect at 1670 and pick up the support at 1800 if present.

### Preparing a stereo before a load

R1578 compared the two tabletop players again. The game's preparation phase 3 runs one poll before the selection loads. The next native actor update moves through phase 4 to phase 5 when the shared player is ready. The outdoor controller now requests phase 3 for a valid pending selection, leaves the individual actor song unset at +0x8DD and binds the audio only through the shared player. The game checks that song number before attempting a separate bind. The plugin checks the preparation handler and the range check before using this path. It keeps the guarded direct waiting request for a source restored without a selector.

R1579 showed a different schedule for touchscreen Shuffle. The shared manager receives the selection on the preparation poll, one update before the audio load. Directional changes and registration prepare on the poll that queues playback. These paths use the same actor transition without shifting the audio service. The record-selection screen and actor have different internal fields for the active menu and song owner. These fields are not expected to be interchangeable across scenes.

R1580 passed all 32 paired trials in one run. All 96 preparation polls now match, including the power flags. Run `python tools/compare_stereo_pose.py A B C D U V Y Z --run 1580` with trace directories. The checker now rejects the earlier R1574 and R1576 preparation differences.

R1581 repeated the silent and already-playing registration trials against R1575 A and C. Use `python tools/compare_registration.py A 4 C 5 --run 1581 --indoor 1575` with the trace directories. The reader additionally compares every stereo phase from sample 530 through 1889. Both passed.

### Shuffle after Stop

The room keeps Shuffle selected while the list remains open after Stop. A second Shuffle tap leaves it silent. Play resumes random playback, a row tap starts that song even if it was the last random choice, and closing the list clears the stopped selection. Outdoors, Stop previously lost that distinction. The menu now retains the mode locally without saving an active song. Play publishes the selection one update before binding.

Use the R1580 tabletop setup on 2A95, 2C4A, 2C4B and 2C4C with songs 0 through 4. Record the shuffle flag at manager +0x860 in word 11. Touch for five polls. In R1586 the first two pairs tap Shuffle (160,20) at 650 and Stop at 840, then Shuffle or Play respectively at 1080. The third starts row two, stops and touches Shuffle. The fourth uses Down, Down, Up for four polls each at the same times. In R1585 all four start Shuffle and stop. At 1080 test Play, first row and another Shuffle tap in pairs one, three and four. Pair two closes at 950, reopens at 1020 and taps Shuffle at 1150.

Run `python tools/compare_stereo_shuffle.py A B C D U V Y Z --runs 1586 1585` with the trace directories. All eight pairs passed. The reader checks phases, controls, pocket transfers, selection timing, shuffle mode and audio handle presence. Random choices may differ between processes. It does not compare the audible mix. The same check caught five failing pairs in R1582 and R1583 and a one-update delay at 1091 in R1584.

### Saved stereo state and natural endings

R1589 used the two generation 17 saves from R1441 in separate muted Azahar profiles. Q had collected the playing stereo, R the silent one. The remaining 2CFE stayed idle in Q and resumed song 1 in R. On both the initial load and first return, R reached phase 5 one poll after the audio handle appeared. Shuffle was off. Starting Shuffle at 1770 and leaving range again retained the new selection and mode in both profiles. The saved library was 0, 1 and 3. All 31 actors returned. These town restoration checks do not establish frame equality with entering a furnished house.

For the 3,080-row cold trace, count from the first eligible town input. Approach at 320 and 560, move away at 780 and return at 1200. Open the remaining stereo at 1600, press R at 1770 and close at 1940. Leave at 2120 and return at 2570. Use R1442 fields with words 0, 2 and 3 replaced by the stereo's method table address, phase (999 when absent) and power flags. R1588 used a placement-only test driver that bypassed layout loading and watched the collected model. Exclude it. R1589 loaded the real layout and watched 2CFE. Both private profiles were restored from backup.

R1587 compared two regular song selections and two Shuffle selections on tabletop players. The regular selections stayed in phase 5 throughout the observation window. Shuffle exposed an early outdoor reload. The shared player selected a song two updates after the completion flag first rose and the actor stayed in phase 5. Indoors the first change enters phase 7 at +2, selects a different song and enters 6 at +3. Subsequent changes enter 6 at +2. From selection, the audio starts loading after four polls, the handle appears after 20 and phase 7 returns after 21. R1590 reproduced those intervals on two successive changes on each of two outdoor players.

The initial transition out of 5 checks for a house controller. The outdoor plugin requests 7 through the verified native method on the first Shuffle completion. From there the actor follows the shared player. Stop can reset phases 6 and 7. The four-poll delay uses the existing cancellable load timer. No new per-actor state is allocated.

R1591 repeated the natural changes with the guarded implementation. Use `python tools/compare_stereo_end.py A B C D U V Y Z --run 1591 --cold Q R` with the trace directories. Use R1586 setup and fields, replacing word 10 with the completion byte at player +0x54. Collect 6,400 polls. All four pairs start Shuffle at 650. Tap Stop on the first signal in A/B, 60 updates after it in C/D. Close U/V at 800 and the others at 5800. Pick up the stereo at 6030 and the support at 6160.

All eight uninterrupted transitions in U/V and Y/Z matched the indoor schedule relative to completion. Both Stop comparisons matched actor phases, power flags and sound handle presence. All eight profiles recovered the stereo and support. The checker rejects R1591 for one internal difference in A/B. At completion +11, the indoor service spends one poll in cancellation state 4 while town is already idle. Neither has a live handle. The later C/D Stop matched throughout. The room and town play different random sequences, so these results measure the response to completion and do not establish equal song durations or output mixes.

### Interrupting Shuffle

R1591 cancelled a silent load before the native audio update. That update immediately cleared cancellation state 4. The room cancels after the service runs. For a six-poll fade with no handle, an attached source still loading and more than one update left on its countdown, town now queues cancellation until just before the next input sample. It verifies the same manager, attachment and absence of a replacement source first. A skipped input is covered by the next update or source change. Scene exit clears the pending manager. An audible source still begins fading immediately.

R1593 also found that a pickup could clear Shuffle before the shrinking stereo disappeared. The inventory transfer at 1084 removes the placement, but the native actor stays in its slot until 1091. During that interval the stereo follows the audio manager's Shuffle mode. Only the registered shrinking source can advance in furniture state 6. The new selection belongs to the outgoing sound and never updates a freed placement. R1596 still rejected that actor's end transition if the signal arrived after transfer. R1599 covers all four transfer offsets.

Run `python tools/compare_stereo_interrupt.py A B C D U V Y Z` with the R1591 profile directories. The same reader with `--pickup 1593 1593` rejects the old early Shuffle reset. Each pair uses the R1591 stereo, support, song library and input fields. Touch for five polls. The first run lets the song end naturally. To place the end signal precisely in the short tests, the private driver shortens the playing track's end threshold at +0x24 to 1 for the first track only. The game processes the end signal itself. This test control is absent from the plugin.

| Trial | Inputs and observation |
|---|---|
| R1592 | 5,400 polls. Tap Stop on the completion signal, except C/D at +60. U/V tap row one and Y/Z tap Play at +14. Both menus ignore those early inputs. Close at 4800 and pick up at 5030 and 5160. |
| R1598 | 1,800 polls. Shorten at 945. Tap Stop on completion and tap row one or Play at +17 in A/B and C/D, +19 in U/V and Y/Z. All four second taps work with matching animation, selection mode and handle timing. Close at 1350 and pick up at 1480 and 1610. |
| R1593 house and R1599 town | 1,800 polls. Close at 800. Shorten at 1078, 1080, 1084 or 1086 by pair. Pick up at 1080 and 1210. Actor, audio, cancellation and pocket timing match across all four pairs. |
| R1597 town | 1,800 polls. Close at 800. Shorten at 995 through 998 by column. Move out of range at 1000 and return at 1250. Playback stopped at 1003 and the actor left at 1004. All four resumed the queued song with Shuffle by 1271. Pick up at 1490 and 1620. |

R1594 initially scheduled three completions after the stereo had already left range. R1595 included a delayed Stop instead of the intended early Stop on C/D. The reader uses the corrected schedules above. These comparisons verify handle presence and service state, not speaker output.

R1600 repeated R1591 on the updated code with unmodified song lengths. Both Stop comparisons now pass, including the single silent cancellation update. Six uninterrupted changes occurred before pickup, with the same timing relative to completion as the room. The number of changes varies with the songs selected. Run `python tools/compare_stereo_end.py A B C D U V Y Z --run 1600 --cold Q R`. The optional cold check reuses the R1589 traces. This run did not create another save.

### Reopening beside a villager

R1601 and R1602 repeated the three specific opening schedules from R846 D, R847 A and R848 C. Use R857 fields with word 12 reporting selector ownership in bit 0 and visibility in bit 1. Collect 4,140 samples per profile. In each pair the first profile was left alone. The second placed the most recently walking villager 16 units right and 31 ahead from 24 polls before the contested press through the press itself. Capture the upper screen 85 polls later. This deliberately forces proximity and may overlap a model. It tests who gets A, without testing pathfinding.

| Profiles | Item | A at | Standing in original | R1601 with villager | R1602 with villager |
|---|---|---|---|---|---|
| A/B | 2CFE | 3185 | 3186 | Dialogue | Dialogue |
| C/D | 2C46 | 3435 | 3436 | Dialogue | Stereo |
| U/V | 2CFE | 2735 | 2736 | Dialogue | Dialogue |

Run `python tools/compare_reach_priority.py A B C D U V --run 1601` on the private capture folders and repeat with `--run 1602`. Each run had 32 clear approaches with timing matching the house. R1601 showed a speaking villager on all three nearby captures. The player went from idle to standing on exactly the original update. No furniture press reached the hook, the selector stayed closed and playback did not change. R1602 showed two conversations and one departing villager with a working stereo. The latter matched all nine reach timings in the house. A distance test alone cannot determine the input owner. Leave native conversation priority intact.

The first standing intervals in the original traces lasted 378, 308 and 198 updates. The corresponding R1601 intervals lasted 558, 608 and 378. The new results establish a cause for the same onset and playback pattern. They cannot identify the historical speakers or prove the original cause because the old traces lack dispatch bits and screen captures. Keep the original three failures visible in `compare_fades.py`.

### Audio diagnostics

R1601 upper-screen captures showed old music status messages over villager dialogue. The plugin also opened the SD log with synchronous writes on each of these reports. Routine stereo starts, stops and instrument notes now bypass reporting unless the existing TraceFurniture.flag is enabled. Even with tracing they stay off the HUD. Errors, save status, installation checks and memory diagnostics keep their previous paths.

Across the eight R1601 profiles the play and stop lines after Display accounted for 118 writes and 22,892 bytes. R1602 used the same schedules and had zero such lines, including the five unforced profiles with eight complete cycles each. The two recorded conversations showed no music message. R1603 repeated the two-instrument R1015 schedule. All 32 paired attacks matched, including first voice, clock, gain, player clip and pickup timing. Neither outdoor run logged a routine note. This measures avoided log traffic, not physical SD latency.

## A on the song list

Rapid taps on an instrument over the kiddie stereo exposed an unintended shortcut. R1816 opened the selector without selecting a song. Pressing A at 660 started song 0 outdoors at 661. The room kept its empty selection. The outdoor song list now ignores A. The separate guide and confirmation handlers still accept A.

R1819 passed 12 paired controls with the kiddie stereo alone and under the ukulele or toy piano. A and X left an empty selection alone. Touching Shuffle selected a registered song at 676 and produced a live handle at 693. A at 740 left that selection playing. Shuffle can choose a different song in each scene.

Replay with the [stacked services checker](tabletop-audit.md#rapid-taps-on-a-tabletop). Use six 1,240-update trials per profile with R1129 fields, replacing 7, 8 and 13 with touch coordinates (X low), music handle and song index. Use A/C for the ukulele and B/D for the toy piano. Set the returning-player flag and register songs 0–4 at 510 on the isolated profiles. Open with two two-poll taps at 540 and 544 for the first three trials. Omit the instrument and hold A at 540–544 for the last three. At 660 send A, X or touch (160,20) respectively for five polls. After Shuffle press A again at 740 for five polls. Use the rapid tabletop close and pickup schedule.

## Normal playback on 26 floor players

R5657–63 paired one floor player per isolated EUR WA Azahar profile. Wisp interrupted 2DAE and 2E96 outdoors, so R5668 and R5669 repeated those pairs. No saves were requested. At update 220 the probe enabled the first two songs and marked the guide seen in memory. It pressed A at 300, touched the first row at 430–434, closed with B at 580, shifted the resident 52 units west at 700, returned at 1300, reopened at 1350 and closed at 1600.

All 26 pairs started K.K. Chorale at update 463 and retained the same playback handle per session through the move and reopening. The initial two reach updates used different action IDs (98 indoors, 196 outside). Both entered the standing action at 303 and returned to idle at 604. The five sets of motion parameters agreed where present through update 1480. This does not establish identical rendered movement or volume.

In the original sweep, X at 1480 stopped playback outdoors only. In R5671, touching Stop at 1480–1484 on 2A4B and 2A5E instead gave matching results in both locations. Stopping began at 1491 and the source was idle at 1497.

Run `python tools/check_stereo_menu.py local --ffmpeg PATH_TO_FFMPEG` with the private captures to reproduce the [measurements](stereo-selector.csv). Omit the FFmpeg option for trace checks alone. Each recording supplied 180 marked frames at 1110–1289 after the camera settled. Overhead and model columns give maximum channel changes four updates apart. The overhead patch changed by at most seven indoors and zero outside. Movement counts comparisons with at least four pixels changing by more than 24 in the model patch. Background motion, including a snowball behind 2C47, can affect these counts. Review moving parts separately.

### X and touchscreen Stop

The outdoor selector now ignores X and centres the Play or Stop icon without an X hint. This run preceded the remaining button changes below. R5678 AU (2A4B) and R5692 BV (2A5E) kept playing with the original handle through update 1699 after X at 1480, including after closing with B. Wisp spoke in R5678 V at 701, so the second pair was repeated without changing inputs. R5685 CY (2A95) and DZ (2ADB) still began stopping at 1491 and reached idle at 1497 using the touch control. These four pairs compare the motion parameters through 1699. The 26-model CSV retains the original pre-fix measurements. Hardware input remains to be tested.

### Song list controls

The open song list accepts Up, Down and B. Use touch for Eject, Add, Shuffle, Play, Stop and scrolling without selection. Guide pages and confirmation dialogs still have separate A and B handling.

R5699 and R5706 used the same first four models and pairs as R5657. At 220 the probe enabled seven songs and the guide bit in memory. Press A at 300, touch the first song at 430–434, press the test key for one update at 520 and press B at 740 and 890. The original outdoor L and Y shortcuts opened Eject and the empty-pocket warning. R replaced the track. Right and Left moved both cursor and first visible row from 0 to 3. None of these happened in the indoor recordings. The shortcuts and their visual hints were removed.

| Repeat | AU | BV | CY | DZ |
| --- | --- | --- | --- | --- |
| R5713 | L | Y | R | Right |
| R5720 | Up | Down | Left | A |
| R5727 | Eject | Add | Shuffle | Scroll down |

All eight button pairs returned to idle at 764. Only Down changed the first selection. The old source began fading at 522, the new song began loading at 528 and K.K. March played at 544 in both locations. Up was tested at the top of the list.

R5727 substituted touch at 520–524 at (70,170), (250,170), (160,20) and (288,146). Eject opened the removal question. The first B cancelled it and the second returned the player to idle at 914. Add showed the missing-record warning, still open after both B presses. Shuffle began fading at 536 and started a different registered song at 559 in both scenes. The random choices differed. Scrolling moved K.K. March to the top while K.K. Chorale continued. This comparison did not confirm a transfer or register a disc.

Run `python tools/check_stereo_controls.py local --ffmpeg PATH_TO_FFMPEG` on the private captures. Use R5657 rows with words 61 and 62 replaced by the outdoor panel status (visible, prompt, cursor and first row in successive bytes) and the game's inventory pointer. Word 63 stores the player action in the high half and the pad mask shifted left by one with touch in bit zero. The checker compares the indoor list region at 500 and 600 for the button trials. It skips the approach to the house because that route can repeat frame numbers. The three indoor touch outcomes for Eject, Add and Scroll were also inspected at update 600. No saves were requested. These checks cover the specified inputs on EUR WA Azahar, leaving hardware, artwork and other controller combinations open.

### Direction changes and held input

The indoor D-pad keeps its repeat schedule across a direct reversal. A held direction steps on the first poll, the twelfth and every third poll after that. With a song selected beyond either end of the visible list, both Up and Down begin at the first visible row. While browsing, the list ignores B through the release poll. B still closes the list if pressed together with the initial direction or on the poll following release.

Use the seven-song setup from [song list controls](#song-list-controls). Start K.K. Chorale with the same tap, then press B at 740. All intervals below include their endpoints.

| House reference | AU | BV | CY | DZ |
| --- | --- | --- | --- | --- |
| R5734 | Down 520–551, Up 620–651 | Down 520–538, Up 539–554 | Down 520–541, B at 539 | Scroll down 520–541, Up at 590, Down at 650 |
| R5748 | Down 520–532, Up 533–534 | Down 520–537, Up at 538 | Down 520–541, B at 542 | Scroll down 520–541, Down at 590 |
| R5755 | Down 520–551, scroll up 590–611, Up at 650 | Same with Down at 650 | Down 520–541, B at 520 | Down 520–541, B at 543 |

R5734 B reversed between repeat ticks. The indoor highlight returned to the second, first and zeroth rows at updates 541, 544 and 547 (zero-based). It stayed on the original track after release. The previous outdoor timer restarted on reversal and selected song 1. R5748 B held Up for one poll between repeat ticks and stayed on song 4. The earlier outdoor list moved to song 3. Pressing B at 539 or 542 previously closed the outdoor list and discarded song 5. In the house it played at 565 and the list stayed open. Scrolling with a touch arrow kept playback unchanged until the next directional selection.

R5762, R5776 and R5783 repeated the outdoor halves using the revised navigation. R5811 replaced R5762 Y because Wisp was speaking at the initial A press. All twelve paired routes matched on song index, playback state, handle presence, actor phase and player action from 463 through 799. Run the same `tools/check_stereo_controls.py` command as above. The arrows use (288,146) and (288,31). The paired tests used an instrumented build with an experimental load delay for rapid song changes. The held routes did not replace a pending load.

### Rapid song replacement

The room can replace a song while the old one fades or while the next recording is loading. R5741 BV exposed a one-update delay after a four-update gap. CY and DZ started the new song three updates early after eight and twelve. The player could also lose the pending transition to state 9 even when the eventual song started on time.

Use the same room setup and first song as the held trials. Press Down for one update at 520 and again after the listed gap. Repeat with Up at 620 using the same gap. B closes at 740. The table lists the update when song 2 first reached playback state 7. Song 0 returned 100 updates later in each case.

| House | Town | Gaps in AU, BV, CY, DZ order | Song 2 playing |
| --- | --- | --- | --- |
| R5741 | R5832 | 2, 4, 8, 12 | 544, 544, 550, 554 |
| R5797 | R5839 | 3, 5, 6, 7 | 544, 547, 548, 549 |
| R5804 | R5846 | 13, 16, 20, 23 | 555, 558, 562, 567 |

A pending fade retains its remaining time. If the cursor changes on the update when the game would bind the old selection, the selector gets that update to publish the replacement. Once the service reaches state 9, let it finish handing off the old handle before cancelling. After state 4, wait three updates before binding again and account for the different order of menu and audio updates. The extra bookkeeping belongs to the one shared music player and menu. No allocation is made per piece.

The controls checker verifies the two full 16-update loads of the final choices and stable playback handles after each change. It compares song, service state, handle presence, actor phase and player action against the room from 463 to 799. The extra private diagnostics R5769, R5790, R5797 town and R5804 town tested intermediate timing changes. The table uses the final outdoor repeats. These are service observations. They do not establish sample-level audio equality, physical audibility, or behavior under every possible input sequence.

### Upper screen

The indoor selector showed a note pattern, album art and title while the outdoor selector left town visible. This is distinct from effects over a player after closing the menu. In a private R5664 experiment, invoking native menu 62 directly worked in the house but stopped town emulation after update 302 at an unresolved call (PC 01E78020, LR 005206A4). The manager and player both depend on ModuleIndoor, which was unloaded before town entry. Both save copies were unchanged. The experimental call stays out of playable builds.

### Native music menu dependencies on EUR WA 1.5

R5664 Y recorded process 0x242, descriptor 0x955AE0 and return address 0x5206A4. The process creator at 0x520410 selects an eight-byte entry by process ID. The EUR WA table begins at 0x955DBC. Follow the allocation wrapper to its final jump, then compare the import word with the anonymous relocations in the matching update’s static.crs.

| Process | Wrapper | Import word | ModuleIndoor text offset | CRO file offset |
| --- | --- | --- | --- | --- |
| 0x242 BsMenuAudioPlayerMgr | 0x7F0C04 | 0x150CC0 | 0x3CA80 | 0x3CC00 |
| 0x243 BsMenuAudioPlayer | 0x7EF964 | 0x150B18 | 0x27808 | 0x27988 |

Only the first process was reached in the failed town test. With the constructor unresolved, the stub returned 0x7B1C70. The subsequent virtual call failed. The updated module declares 0x8F000 bytes (572 KiB) on disk. The earlier 0x81000 mapping and a sampled 0x70A8 free DLL block describe different stages of loading. A file size alone cannot establish runtime headroom. Keep both constructor imports and memory lifetime in scope before considering native dispatch. Do not redirect an unresolved call or consume the model reserve.
