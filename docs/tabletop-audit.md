# Tabletop catalog audit

On EUR Welcome amiibo 1.5 the catalog contains 442 upper items and 194 possible supports. R1092–1098 used **one ranch table** and real pocket Display and Y inputs in isolated Azahar profiles. All 421 one-cell, 20 two-cell and one four-cell items attached, grew and returned to the pocket in both scenes. Their scale samples matched through growth and removal. The actor height was 24 in the room and 136 on ground at 112 in town. The support stayed present.

The [original paired observations](tabletop-audit.csv) retain the failures before the two fixes below. Differences count unequal sampled updates. The tap column records whether this first pass included a five-update A press. The 28 items marked 0 received separate tests. Actor byte means 834 hex unless the state resides at 836 (metronome), 83C (bread box family) or 8DC (VCR). The byte alone cannot establish that every interaction works. The checker compares unordered pairs of live cue IDs to accommodate the throw sound occupying one handle.

## Findings

- The pocket clip ended two updates later outside on 348 items and three later on 94. The [empty pockets control](receivers.md) reproduces this difference before placing anything. All pickup clips agreed.
- **Heart and Rupee.** These two contact effects correctly ignored A on the floor, but also skipped the six-update tabletop reach. The support now gets the reach without activating the effect. R1100 matched both floor and tabletop controls on both columns. Floor pickup used 37 and upper pickup used 166.
- **Ultra Machine.** The projectile stopped 14 updates earlier in the room on this route. In R1100 it ended at 373 or 375 indoors and 387 outdoors. The start remained at 286. The [launcher checks](timing.md#launchers) show that the available travel distance varies with the scene.
- **Audio.** 408 pairs had identical live cue samples. Thirteen clocks used the same tick IDs with intervals of 28–31 updates. Their time of day differed. Twenty other pairs differed by one or two samples. The remaining item, the Nabiru ornament, exposed an animation timing error.
- **Motors.** In R1101 a stopped motor did not take the first animation step until the next update. Each restart added one update to the lag. Starting the entire interaction earlier advanced loop playback and shortened coast-down. R1102 identified the native rate setter at 571E50 hex. In R1103 setting speed alone still lagged. Applying the actor's rate and advancing its model once on a successful stopped-to-running transition fixed it. The code checks the three-state motor method and the instructions reading and applying its speed. It leaves shutdown, saved-state restoration and other switches alone. R1104 matched all 80 taps across 14 floor models and two runs of the three tabletop models. This includes the clip, actor state, frame supplied to the sound object, sound flags and cue starts. Neither wall motor was loaded.

## Additional interactions

R1105 tested four cushions, the piggy bank in both profile pairs, eight handheld variants, Wii U and the manual. The cushions reached without seating. Both piggy bank tests debited one Bell at offset 6 in each scene. These were unsaved copies. All nine console openings and cancellations matched, including cue starts. Four handhelds had a single unequal handle sample. The [unavailable reader fallback](variants.md#rechecking-the-private-captures) ended 46 updates earlier outside. Launching the real applet still requires a provisioned system.

R1106–1107 repeated the [near and far stereo trials](selector.md#tabletop-music-players) for 13 players. The near side opened the selector and played the selected song. The far approach did not open it. The appropriate pickup reached the player from both sides.

This pass covers each item on one support. It does not establish arbitrary support compatibility, every orientation, every dialogue branch, visual or acoustic identity, persistence of all items, other editions or physical hardware. See the [paired cold saves](cold-table.md#paired-tabletop-interactions) for eight separately verified items.

## Reproduction

Run `python tools/compare_upper_catalog.py ITEM A B C D U V Y Z` with the private EUR Item.bin and the eight trace directories. Add `--csv FILE` for the first pass. Keep all test items, profiles, traces and recordings local. Use empty in-memory outdoor layouts and the cleared indoor fixture, with no saves. The driver substitutes each test item in pocket 12 only in the disposable process.

1. For R1092–1098, order upper entries by class then hex ID, moving class 1 to the end. Take 64 per run, alternating A/C and B/D, room first. Repeat the first six items to fill the last group. Use the R1041 pocket controls. Stand north-facing at X 240 Z 399 or X 1296 Z 1007. Display 29F0 first, then 32 items, leaving 260 updates for the table and 540 for each item. Open at 15, touch (136,187) at 65, confirm at 120 and close at 210. Tap at 280 except for the separate classes in the checker. Pick up at 450.
2. Record 16 unsigned little-endian words per sample. Use item, running update, pocket 12, action, clip, actor byte, class, two live cue IDs, child and table pointers, support index, actor state, height, scale and buttons. Height and scale are float bits.
3. R1100 and R1104–1105 use U/Y and V/Z, room first. For R1100 use 540 updates per contact effect on the floor, 260 for the table, then 540 per Heart, Rupee, Nabiru ornament and launcher. V/Z approach the second column. Substitute audio frame and power word for height and scale. For R1104 use the same substitutions, 1,040 updates per motor, alternating floor IDs in ascending order. Display the table after seven floor trials and repeat the three upper motors in the order in the checker. Tap at 280, 450, 620 and 790, then pick up at 960.
4. R1105 uses the sequence in the checker. Start with the table, then 980 updates per item. Tap at 280, send B every 24 updates from 365 through 779 for consoles and manual, pick up at 880. Substitute the manual state and Bell total for height and scale. R1106–1107 follow R685–686, including the original order of the four profiles.

## Support coverage

R1115–1119 covered all 194 support candidates with an oil lamp, including low seats. All 200 paired runs including six repeats matched the support height from ItemIndoor, the expected lamp X and Z, attachment lifetime, scale samples and both pocket transfers. In each scene the support appeared at 138 and the lamp at 398. The lamp returned at 714 and disappeared at 721. The support returned at 841 and disappeared at 848. The player clips matched from 520 through pickup. Returning to idle after closing the inventory is a separate timing check.

The 442 upper items on one table and one lamp on 194 supports cover two dimensions separately. They do not prove every combination works.

## Ayers Rock on every four-cell support

R2048–50 compared the only four-cell tabletop item (2E71) with all 35 two-by-two support candidates on EUR Welcome amiibo in Azahar. All 35 combinations passed. The rock stayed centred at the indoor height on all 11 observed surfaces (16–30 world units above the support origin). Player facing and pickup clips matched. Y returned the rock at update 714 with clip 166 and the support at 841 with clip 37. Each actor stayed in phase 6 for seven updates, disappearing at 721 and 848 respectively. These checks measure actor position and phase, not rendered scale or every rotation.

Use `python tools/compare_four_cell.py local` with the private catalog CSV and captures. Start from the R2006 copies with outdoor restoration suppressed in the driver. Pair A/B, C/D, U/V and Y/Z, room first. Take the supports in catalog order, append 29F0 once, and distribute round-robin. Each trial takes 940 updates. Stand north-facing at (240,399) or (1296,1007). Use pocket 12 with the R1092 controls at 0 and 260, first the support and then the rock. Press Y for four updates at 710 and 840. Free pocket 12 in memory at 800. Do not save.

Record 16 little-endian words per update. Use support ID, running sample, pocket, input, player clip, both actor phases (999 if absent), both actor pointers, support XYZ, upper XYZ and player yaw. Positions are float bits.

- R2048 provided 36 indoor references and 36 outdoor trials. Profile D placed the support one column west of the other towns, and the pickup turn was mirrored. The first outdoor recorder stopped tracking the actor at transfer. Use those traces only for placement, transfer, player motion and facing.
- R2049 repeated the outdoor sequence and followed the retiring actor while it owned its native slot. Move D to X 1264 for the same relative approach as indoors. In trial 7 on D, Display refused support 2E84 and kept it in pockets. The driver then substituted the rock. It landed directly on the ground and returned at 711 with clip 37. Check that refusal separately. The trace did not identify what blocked the tile.
- R2050 repeated 2E84 on B, D, V and Z. All four paired against the original indoor reference, including D at X 1264. Across all 16 disposable boots, the saved pocket and dresser bytes and resident layout files stayed unchanged.

### Turning the rock and turning the table

Hold **L + A** outdoors to turn Ayers Rock on the spot. Hold **A** alone to turn the table with it. Indoors both inputs turn the loaded table. The independent outdoor control is an extra feature, so its rotation reference is the indoor table's arc.

R2051–53 exercised all 35 four-cell supports on EUR Welcome amiibo in Azahar. On each support, both outdoor controls completed a right turn followed by a left turn. The player held still and the centres, attachment height, pickup clips and pickup turns matched the indoor references. The independent turn left the base stationary. During whole-table turns, the child kept its relative angle and its world yaw changed at the end. These checks cover sampled transforms and player clips. They do not measure rendered joints, audio or hardware performance.

Repeat R2048 with profile D at X 1264 as in R2049. After both placements, start the two grips at updates 540 and 620. Hold for 52 updates each. Send horizontal stick +150 for the first turn and −150 for the second from +25 through +33. Keep both Y pickups. R2051 uses L + A in both scenes. R2052 repeats the outdoor sequence with A alone.

- The turning actor entered phase 3 at +26. Player clip 159 began at +2, switched to 164 or 165 at +27, resumed at +51 and ended at +54. The first yaw change was at +29 and the quarter turn completed at +41. The reverse turn restored the original heading.
- R2051 profile D trial 6 (2DEC) and Z trial 9 (29F0) retained the support in pockets until the driver substituted the rock. The rock went on the ground and used floor pickup clip 37. The recordings do not identify what prevented the placements. Check those attempts separately. R2053 repeated 2DEC on B/D and 29F0 on V/Z. All four passed. The paired checker uses D and Z for the replacements.
- All 16 disposable boots retained the original on-disk pocket and dresser bytes and resident layouts.

Run the same four-cell checker. Alongside each Pa file record an Arc file with 16 little-endian words per update. Record support item, sample, support yaw, rock yaw, relative yaw, player XYZ, action, buttons, clip, rock local XYZ, player yaw and parent index. XYZ entries are float bits. The checker validates the grip and both actor phases, requires a stable parent and compares player and actor headings through pickup. Outdoor action 196 can drive the same clips as the indoor grip actions.

## Two-cell turns from either end

On the ranch table (29F0), position the two-cell item along the near edge. Face north from the west end and turn left, then right to return. From the east end turn right, then left. With these inputs the item passes over the same cells whether turning the table indoors, turning the table outdoors with **A** or turning the item independently outdoors with **L + A**. Other pivots can follow different paths because independent rotation keeps the contacted cell covered.

Use `python tools/compare_two_cell.py local` on the private EUR Welcome amiibo traces. Repeat the R2051 schedule with the 20 shape-1 rows from `docs/tabletop-audit.csv` in file order, five per pair, distributed round-robin across A/B, C/D, U/V and Y/Z. Start at the west end. For the east approach add 32 to player X at update 510. Keep the original pickup times. Both trace files now identify the upper item in word 0. Record the upper model XYZ from actor offsets 554, 564 and 574 hex in Arc words 11–13. The Pa file still records the two actor positions.

- R2054 and R2056 use **L + A** from the west and east respectively, in both scenes. The house turns the loaded table. The outdoor table stays still.
- R2055 and R2057 use **A** outdoors from the west and east respectively. Compare these to the same indoor references.

The model moves during the turn, while the actor's world position changes at completion. Check the model against the corresponding indoor sample after subtracting the table centre. Also check the room path against a radius of 16 at the expected angle. Reject an incorrect pivot even if both recordings agree. Require the original parent, stationary player, support position and final actor coordinates, then verify the upper pickup before the table pickup.

All 20 two-cell items passed both ends and both controls in muted EUR Welcome amiibo 1.5 Azahar tests. Across the 80 distinct combinations the greatest model-centre difference from the indoor reference was 0.000069 world units or less. The player clips and facing matched through both pickups. The table stayed fixed during independent turns. The upper actor changed cells at 581 and 661, returned to pocket 12 at 714 and cleared at 721. The table returned at 841 and cleared at 848.

In the last R2055 trial on B, Display refused the ranch table. The support stayed in pockets until the driver substituted 2E96, which landed directly on the ground. Pickup used floor clip 37 and returned the item at 711. The recording does not establish why placement was refused. Check the floor result separately. R2058 repeated the 2E96 west-end whole-table test on B, D, V and Z. All four passed against the same indoor reference. All 28 disposable boots retained the original on-disk inventory and layout bytes. These tests used one support, no saves and no direct audio comparison.

## Sliding two-cell furniture

Use `python tools/compare_two_cell_slides.py local` with the same item order, ranch table and profile pairs as the two-cell turns. Each trial lasts 1,220 updates. The house always moves the loaded table. Use its model path as the reference for both outdoor controls. During an independent slide the player keeps the grip instead of stepping through the stationary table.

- R2062 uses L + A from the west end. Push, pull and push again at 540, 700 and 860. Each grip lasts 80 updates with directional input from +27 to +35 inclusive. At 980 put the indoor player across the table facing south at Z 273. Leave the outdoor player facing north on the original side. Mirror the pickup heading over the Z axis.
- R2063 moves the player 32 units east at 510. Push then pull and stay on that side. R2064 and R2065 repeat the two sequences outdoors with A alone. In R2064 approach from Z 881 facing south at 980.
- Press Y for four updates at 1,010 and 1,120. Clear test pocket 12 in memory at 1,090. Compare the long reach (167) after the final push, short reach (166) after a pull and floor pickup (37) for the empty table.

Record the Pa fields from the turn tests. Replace Arc with a Glide trace containing the item, sample, player XYZ, occupied table cells, Display result, candidate count, both candidate reasons, upper model XYZ, table and child yaw and parent index. Store 16 little-endian words and use float bits for positions. Starting at the west column of the table, scan each row west to east, south to north, beginning at tile Z 30. Mask 15 covers the original four cells, 60 the four after a northward push. This checks the placement registry. It does not establish NPC clearance along the entire swept area.

R2064 B trial 5 refused the first push of the loaded table. It stayed in place, then pulled south and pushed back. The intended far pickup was now out of range. R2064 D trial 1 turned from 32768 to 41126 instead of grabbing at the pull. Both pieces stayed loaded and invalidated the next four setups. R2066 repeated both profiles. Replace the last B trial and all five D trials only after checking the original interruptions. On this repeat Glide words 7–9 contain the player action, nearest listed villager squared distance capped at 65535 and first candidate reason. The B push entered clip 163 at 575. The D pull entered action 196 with clip 159 at 702. Both distance readings were capped, which also happens with no listed villager. The original captures cannot explain the interruptions.

All 20 items passed both approaches with both outdoor controls, including the repeats. Across the 80 combinations the greatest model position differences against the indoor reference were 0.000245 game units or less for independent travel and 0.000031 or less for loaded tables. The upper actor changed cells 57 updates after each grip began. The table kept the original four cells during independent slides. Both pickups completed with the expected clips and facing. All 26 disposable Azahar boots retained the original on-disk pocket and dresser bytes and outdoor layout files. This covers the ranch table on EUR Welcome amiibo and does not test saving the moved layout.

## Which object gets A?

R1120 reproduced an outdoor targeting bug. Put an oil lamp on the ranch dresser, safe, minifridge or kiddie stereo. Facing the front, the room opened storage or the music panel. Outside, the lamp switched off. R1121 showed that from the back the lamp did switch indoors on the ranch dresser, safe and stereo. The minifridge absorbed the rear tap without opening.

The A path now checks the support's menu family and ItemIndoor side flag after finding an upper item. A usable menu gets priority. A front-only support approached from behind passes the tap to the lamp. The minifridge and office cabinet lack the front-only flag. The existing drawer check still prevents opening from behind. A child that has not finished loading still blocks dispatch. Y and independent tabletop movement keep their previous targeting. The change needs no extra actor slots, persistent fields or per-frame catalog scan.

R1122 compared 32 front taps in private EUR Welcome amiibo 1.5 Azahar sessions. All 19 storage models accepted the front tap and reached drawer state 3 with the lamp still on. The kiddie stereo entered the standing menu action. The other 12 supports let the lamp switch. Player clips, drawer and lamp states matched from before the tap through both pickups. The player action numbers can differ even with matching clips.

R1123 repeated the test from behind on 31 supports, with a front control on the two-row ranch table. Both the minifridge and office cabinet kept the lamp on and the drawer closed. The other 29 rear taps switched the lamp. The test only samples the chosen approach cell. It checks the stereo standing action without identifying the selected track or comparing panel artwork.

### Support test procedure

Use `python tools/compare_supports.py PARAM U V Y Z --targets A B C D`. PARAM is the private Item/Param folder. The letters stand for trace directories. No saves are needed. Use the same X, Z and Display sequence as the upper audit. Display the support first, then oil lamp 2D02 at offset 260. Each trial uses pocket 12 in the isolated process. Clear that slot after returning the lamp so the support can go there too.

- R1115–1119 follow the catalog's support candidates in ID order, alternating U/Y and V/Z, room first. Run 20 trials of 940 updates per profile. Repeat the first six IDs to fill the last run. Press Y at 710, clear at 800 and press Y at 840.
- R1122–1123 follow TARGETS in the checker, alternating A/C and B/D. Use 1,240 updates per trial. Set the stereo guide flag at 510. Approach at 520 and hold A at 540–544. Send B every 24 updates from 696 through 936. Return to the front at 970. Press Y at 1000, clear at 1090 and press Y at 1140. The second run moves behind the support for A except for the ranch table, whose second row occupies that position.
- Each sample contains 16 little-endian words. Record support ID, continuous update, pocket, player action, clip, lamp state, support Y, lamp X and Z, lamp and support actor addresses, parent index, lamp readiness, lamp Y, scale and buttons. Scale is for the lamp when present, otherwise the support. For tap tests replace scale with support state. Compare coordinates relative to the scene and keep the native actor addresses local.

## Mixed interactions and instruments

A tap can have separate press and release effects. R1124 showed why a single preference for the lower menu was insufficient. With a ukulele on the ranch dresser, safe, minifridge or kiddie stereo, the house did the short reach without opening the service. R1126 measured the instrument voice too. Forcing the note instead of the service was still wrong. The indoor voice remained empty and the clock advanced without a reset.

- R1129 checked both the ukulele and toy piano from the front. The four menu supports kept the tap silent. The ranch table, conveyor belt, fireplace and air purifier allowed the note on the next update, with clock zero.
- R1127 identified a different rule from behind. A ukulele on the ranch dresser, safe or kiddie stereo was playable from there. The minifridge still intercepted it. The toy piano has a front restriction. R1130 suppressed the note correctly but missed the underlying switch on the conveyor belt, fireplace and air purifier. R1140 matched all 16 pairs, including that switch on the first update and the front control on the ranch table.
- R1124–1125 also exercised the phonograph, piggy bank and Wii U on those supports. The checker compares the single Bell debit or its absence throughout the tap, storage menu 61, the standing action for the outdoor music panel and console state. Indoor music menu 98 has no equivalent menu number in town. Neither opening a selector nor cancelling it establishes which of two music players will own a new song.
- R1124 held clip 159 indoors for 174 extra updates once with a Wii U on the kiddie stereo. R1128 included four independent repetitions of that combination and 12 other pairs, including New 3DS variants. All matched. The [later sequence tests](#a-reach-that-lasts-through-the-music-menu) identified a preceding silent note as the trigger.

Use `python tools/compare_stacked_services.py A B C D U V Y Z` with the same private trace directories. R1124 uses U/Y and V/Z, R1125 uses A/C and B/D. Follow the 1,240-update schedule above, cycling through BASES for each of MIXED in the reader. Use rear approaches in R1125 except for the ranch table. Replace support height, lamp X and lamp Z with native menu number, upper ID and Bell balance for the bank. In R1128 repeat STEREO on the kiddie stereo in both columns and record remaining player frames in place of upper Y. In R1129 and R1140 use the two INSTRUMENTS and store the voice pointer and note clock in place of balance and upper Y. R1129 uses A/C and B/D. R1140 uses U/Y and V/Z. The voice test checks onset and silent controls. It does not measure pitch or final volume.

### Rapid taps on a tabletop

R1812 sent 65 presses to each stack in isolated EUR WA 1.5 Azahar profiles. A ukulele on a ranch table played 65 times in the room and 29 in town. The outdoor action kept a six-update hand pose and ignored fresh presses. A second press during the return to idle also missed the menu underneath a silent instrument.

Keep the upper actor as the note owner and the support as the grip owner. On a fresh edge during the hand pose, check both actors and the interaction side again. On return to idle a playable instrument takes the note without another reach. A silent instrument over an accessible drawer or stereo passes the tap to the underlying service. R1813 opened the drawers two updates early. R1815 matched the ranch dresser at 677 and the safe and minifridge at 683 by waiting two updates in standing before the drawer clip. An isolated R1813 toy piano on the ranch table changed target at 677. R1815 did not reproduce it.

R1814 found a rear tap restarting the fireplace and air purifier during shutdown. The press arrived at state 2, but dispatch saw idle after the last motor update. Check the support on press before queuing the switch. The toy piano remains silent from the rear.

R1817 and R1818 passed 32 paired trials, including 1,040 matched notes. The ukulele and toy piano used all eight supports. R1817 approached from behind except for the two-row ranch table. R1818 approached from the front. The checker compares button duration, both actors, fresh instrument handles, note resets, silent presses, drawer and stereo handoffs, lower switch states, clips and pickup order. These traces do not compare the mixed output.

Use the same command and R1129 fields above. Each trial starts six blocks at 540 through 840 every 60 updates. Press A in the first 40 updates at intervals of 2 through 7 respectively. Hold for one poll in the first two blocks and two in the others. Send B at 912–915 and 936–939. Keep the two Y inputs at 1000 and 1140.

The upper actor enters pickup phase 6 at 1004 and disappears at 1011 in both scenes. Both note clocks freeze on entry to phase 6. The outdoor clock finishes one count higher. No new note was observed during that interval. See [pickup during a note](#pickup-during-a-note) for measured output.

### Pickup during a note

R1820–22 checked the ukulele (2BED, cue 01000890) and toy piano (2ED6, cue 01000969) on a ranch table. Both instruments transferred to slot 12 on update 1004 and disappeared at 1011. Across 32 paired pickups the outdoor clock still froze one count higher. The handle can disappear before the audible decay ends. In R1820 the last outdoor ukulele handle lasted 17 updates versus 18 inside, before the pickup started.

R1821 and R1822 isolated the instrument using the [private sound filter](stereo-mix.md#isolated-phonograph-release). Every one of the 20 outdoor pickup recordings had an uninterrupted indoor control of the same pitch. All had equal length and identical last 2,000 stereo sample frames. The reverse comparison found 16 matching outdoor controls for 20 indoor pickups. Four indoor piano pickups used indoor controls. Comparing every eligible reference gave 215 pairs, a minimum per-channel correlation of 0.999930 and maximum relative waveform error of 1.398%. There is no evidence here of clipping the note on pickup. The clock remains under observation. This test excludes other sounds and does not compare physical speakers.

Run `python tools/compare_instrument_pickup.py local` with NumPy. Use R1129 fields with words 5, 6 and 14 replaced by the note and two gains. R1821–22 also replace 11 with the filtered cue. Use profiles A/C for ukulele and B/D for toy piano, room first. Tap A for two polls at 540 and every 60 through 900, then once more before Y at 1000. Use gaps 8, 12, 16, 20, 24 and 28 in R1820 and R1821 and 4 through 7 in R1822. R1820 is an unfiltered state control. The emulator stopped before closing the video containers, so the reader verifies sample spacing, all expected bursts and at least a second after the last note in the extracted 32,728 Hz stereo PCM.

### Overlapping instrument notes

R1823 measured 120 double strikes, 30 per instrument per scene. Both notes remained in the mix. The peak relative waveform error against the sum of independent recordings was 0.517% for the ukulele and 1.057% for the toy piano. This comparison measures the two instruments in isolation. It does not establish how competing ambient voices affect them.

Use the pickup checker and R1821 setup. For trial indexes 0 through 5 use 2, 4, 6, 8, 10 and 12 updates between presses. Tap A for one poll at 540, 640, 740, 840 and 940 and again after the chosen interval. R1824 supplied extra piano references for pitches 18 and 19. It used the toy piano on all four profiles for five trials each. Start at 540 and tap every 37 updates for twelve notes.

For each pitch take the first available uninterrupted recording. Align the first note at the first nonzero sample. Subtract it before locating the second attack, since a repeated pitch could otherwise match itself. Use the first 5,000 samples to locate the second voice. Require its onset within 20 ms of the scheduled interval, both complete lengths and residual stereo norm below 3% of the recorded pair. No pitch shifting or volume fitting is applied.

### Notes in the full mix

All 144 outdoor attacks and 144 indoor attacks were identifiable in EUR WA Azahar audio. The comparison covers a ukulele and a toy piano on a ranch table, played from directly in front. The ordinary game mix remained enabled in R1820 and R1825. The table reports the lowest attack correlation, highest background correlation and range of per-profile median channel levels relative to the same pitches played solo.

| Run | Scene | Attacks | Weakest | Background | Median levels |
| --- | --- | ---: | ---: | ---: | ---: |
| R1820 | House | 96 | 0.305 | 0.080 | 0.9995–1.0000 |
| R1820 | Town | 96 | 0.556 | 0.080 | 0.9999–1.0007 |
| R1825 with stereo | House | 48 | 0.257 | 0.078 | 0.9974–1.0002 |
| R1825 with stereo | Town | 48 | 0.387 | 0.076 | 0.9993–1.0026 |

Run `python tools/compare_instrument_mix.py local` using the preceding pickup and overlap files plus R1825–26. R1825 places the kiddie stereo 64 units east of the table approach. Register songs 0–4 and set the guide flag at 250. Open at 280, touch (160,45) at 360 and close at 460. Verify selection 0 from 377 and a live handle from 393. At 560 begin the first three R1820 trials. Disregard the final 200 updates of incomplete setup for another trial. Words 6 and 11 carry music handle and song index, 14 the current menu. R1826 keeps the same song active with the private instrument filter, replacing 14 with the cue. Use six trials of eight single-poll taps from 540 every 55 updates. These supply pitches absent from the earlier reference set.

Find the first 8,000 samples of each recorded pitch using the [instrument whitening method](sound-banks.md#seven-silent-instruments) and a 180 ms search radius. Require correlation above 0.16 and at least 0.10 above a background search 420 ms earlier. At that alignment project the second differences of each channel onto the solo reference. Accompaniment can bias individual estimates. Require median levels within 5% of unity for each profile. No measured attack window contained a full-scale sample. This measures presence and relative signal level, without establishing perceived loudness, masking on 3DS speakers or behaviour at other distances.

### Passing a tap through to the lower switch

R1133 found that an upper item with front-only controls should pass a rear tap through to an accessible switch below. The reel-to-reel and New 3DS could previously open their own panels from behind. R1138 and R1139 compare eight upper items on the conveyor belt, fireplace, air purifier and minifridge. The toy piano passes the press to the lower switch at 541 even if A stays down. The other seven pass a tap at 546 and do nothing on a sustained grab. The minifridge remains closed on every rear approach. All 64 comparisons matched clips, actor states, pocket transfers and pickup order.

The Heart and Rupee have no A interaction. In R1141 the three active supports ignored taps through the Heart outdoors. R1144 verifies the correction with both contact items on eight supports from the front and back, using the two-row ranch table as a front control. All 32 pairs passed. R1141 retains 28 separate controls with decorations, a trigger, an alarm clock, cushion, laptop and ukulele.

For R1138 and R1139 use the rear test order in the checker with U/Y and V/Z. Send A from 540 up to but excluding 545 and 570 respectively. Use the instrument trace format. R1141 uses A/C and B/D with the mixed format. R1144 uses U/Y and V/Z with the same format. Use the contact order in the checker, alternating columns. The combined checker validates 219 paired trials across revisions. Earlier mismatches are replaced by their specific retests. The console observation above remains an open intermittent difference.

## A reach that lasts through the music menu

The R1124 Wii U on the kiddie stereo was reproducible. The trigger came from an earlier tap. R1266 varied the A duration from one through eight updates twice on both emulated console settings. All 32 indoor/outdoor pairs held clip 159 for the longer of two updates or the duration of the press. R1267 replayed the original sequence leading up to the console. Both indoor runs then held 159 for 179 updates and both outdoor runs released after five. The standing action lasted the same length.

R1270 alternated a ukulele tap on one of four supports with a Wii U on the kiddie stereo, rotating the order. All four minifridge cases held the reach. The other 12 released it. R1271 kept the minifridge and changed the preceding action. The long reach followed a silent ukulele press, never the no-press control or opening the drawer with a piggy bank or phonograph on top. At update 600 the indoor hands were about eight units apart in the held pose and about 20 in idle.

R1274 tried a ukulele over the ranch dresser, safe, minifridge and kiddie stereo, followed first by a piggy bank on the kiddie stereo and then by the Wii U on that stereo. All 12 drawer cases held the first selector reach and released normally on the next. All four stereo controls released both normally. The drawer did not need to remain placed. The player picked it up between tests.

R1275 started the extra pose in the selector update and lost one frame to idle. R1278 applied it when the game accepted the standing action. A four-update blend matched the indoor contact update more closely than three or the default six. R1279 also shortened the return from the silent tap, but a non-looping idle clip left the hands at their final positions.

R1280 restored looping idle. R1281 compared 24 pairs with the integrated checks for action and clip ownership. The largest difference across the two lateral hand offsets and the distance between hands was 1.6262 units on the first two frames, 0.0371 through update 554 and under 0.0002 from 555 through 754. R1282 matched all 32 pairs in the R1267 sequence including both long holds. The ukulele part of R1282 checks the suppressed menu and poses. R1129 remains the separate note-clock check.

R1283 waited at update 493 only while clip 26 was still active, up to seven extra updates, then compared reach starts at frames six and zero. The latter matched the first contact more closely. R1285 used that aligned wait and frame zero on all four supports. The first two updates differed by at most 0.000031 units. The peak across the following eleven updates was 0.04332 on the transition to the menu. Later the difference stayed under 0.0002. This is a small remaining blend difference. The measured contact timing and held clip durations matched.

R1284 tested another 24 indoor/outdoor pairs. After the silent minifridge tap an ordinary stereo consumed the hold and opening storage cleared it. Using a lamp or playing a floor ukulele left it pending for the next selector. A room exit clears both temporary player references. The pose is separate from playback and is never saved.

Use `python tools/compare_selector_reach.py A B C D U V Y Z` with the private trace directories in that order. R1281 and R1285 cycle through BASES indices 0–3 in groups of three. The first tap uses the ukulele on that support. The next two use the piggy bank then Wii U on the kiddie stereo. Record item, update, pocket 12, action, clip, support index, menu, upper item, input, player X and both hand XYZ positions. R1284 cycles through the four intervening items using the same fields. R1266 and R1282 use the R1128 fields.

### Stereo handoff to standing

R1418 repeated the first three R1285 trials on each column. The normal selector reproduced the peak hand-separation error of 0.043314 at 550. When a quiet drawer note left a held reach, the peak was 0.016251 at 547. R1419 traced the animation requests. At 546 a regular indoor tap started idle once. The town returned from action 196 through idle and then started idle again on entering action 15. A held reach used neither idle request indoors.

Suppressing the first low-level idle request and removing the held correction in R1420 broke the held reach without fixing the normal case. R1421 and R1423 placed the extra request at the call from 6590F4 hex. Skipping that call in R1424 left the same error. R1422 showed the outdoor handoff repeating the preceding pose briefly. R1425 compared the player frame counter at 153C hex. It progressed from 1 through 5 on both sides, then reset to 0. The visible clip stayed on 159 through 546 in both scenes. The diagnostic hooks are absent from the plugin source.

### Continuing the reach into the selector

R1426–27 separated a restarted reach from a continuous one. The held pose was restarting from frame six. Suppressing both idle calls still left the outdoor controller one update behind. R1428 changed only the input-side completion path and missed the service callback. Starting at frame five in R1429 did not recover the missing step. R1430 kept one update on the reach timer. This restored the fifth hand position but opened the selector late.

R1431 used the game's action 15 transition directly after the last step. The ordinary tap then matched. R1432 confirmed that the general talk request rejects action 196. Omitting the held pose in R1433 released the hands during the menu. R1434 restarted at frame six without a blend, which worked on the five-update example. R1435 used the game's own keep-pose bit instead. This lets the current reach advance naturally regardless of the press duration.

The plugin checks the normal menu permission before taking over a stereo reach. Only the local offline player finishing our hold on the same live furniture may continue. The final request rechecks the room, menu, player and target. At 668FC8 hex the standing action consumes bit 0 of AADAD4 to retain the current animation. A quiet note can request that bit for one transition. The plugin clears only its own request if it goes unused. R1436 confirmed the native permission change from idle to action 196. Other menu types keep their normal entry path. No new per-frame hook or animation asset is needed.

- R1437 alternates a ukulele and a piggy bank for eight cycles. Use the class 24 dresser (2C3E) in U/Y and kiddie stereo in V/Z for the ukulele. The piggy bank always sits on the kiddie stereo. Hold A for five updates on the ukulele and one through eight on the piggy bank. Both scenes entered action 15 at 541 plus the larger of two and the press duration, and returned to idle at 720. The peak difference across all 32 hand trajectories was 0.000260 units or less.
- R1438 repeats R1285 on A/B/C/D. The 24 paired trajectories stayed within 0.000184 units. The old peak over updates 544–554 was 0.043314 units.

Use the same hand checker as above. Its original tolerances remain only for the historical traces. The new checks require less than 0.001 units throughout updates 542–754 and compare both sides against the expected input, clip and standing-action windows.

R1439 repeated R1284. In U/Y trial 5 the outdoor player went directly from action 6 to 15 at 541 without clip 159. This resembles the [native dialogue controls](selector.md#dispatching-a-near-a-villager). The original recording cannot establish the caller. The verifier reports this separately and requires the observed interruption signature. The other 23 pairs matched.

R1443 repeats that route with the final six words replaced by previous dispatch bits, nearest listed villager squared distance capped at 65535, pending actor, stereo reach permission, player Z and yaw. Bit 1 at 541 indicates that the press reached the handler. A zero distance field is distinct from the cap, which can also mean no villager was listed.

In R1443 V/Z trial 9, the nearest recorded villager was 44.83 units away at 540. The town player changed from action 6 to 15 without reaching the furniture press handler. The indoor player performed the quiet note. The following town tap therefore had the ordinary five-update reach while the indoor stereo held the pose. The next tap matched again. Both pickups succeeded. The comparison excludes the interrupted tap and its dependent follow-up, verifies the actual town response to both, and counts the other 22 pairs. Distance alone does not identify the character or input recipient.

R1444 repeats the sequence on A/C and B/D, pausing the test counter before A while a listed villager is within 80 units, up to 480 updates. The gameplay code never moves a villager or forces priority for A. Logs use the R1443 format. Run `python tools/compare_selector_reach.py A B C D U V Y Z` with the eight trace directories. All 24 R1444 pairs matched. All 24 outdoor presses reached the handler.

## Hand height and release during slides

R2077 compared the [west-end slide route](#sliding-two-cell-furniture) with A alone indoors and outdoors. Matching clip IDs hid two differences. For 12 of the 20 upper items, action 196 used its six-update transition instead of reaching the item in four. All 60 releases reached idle on time but lowered the hands too quickly. The largest difference on one coordinate during release was 4.175603 game units.

The tabletop reach now takes four updates even for a passive item. After a sustained grab, the existing return to idle checks the player, action and last displayed clip before requesting an eleven-update visual transition. A silent note or short switch tap retains its three-update transition. This adds no input lock, bone sampling or per-item allocation to the normal plugin.

R2079 tested transition lengths 9, 10, 11 and 12 on B, D, V and Z respectively for the first item in each column. Only 11 brought the first release below 0.003 units. R2081 and R2082 then repeated all 20 items on B/D/V/Z against R2077 A/C/U/Y on muted EUR Welcome amiibo 1.5 Azahar. Each push, pull and final push had its own grip. Both pickups and the existing actor, table cell and model path checks passed.

| Peak absolute coordinate difference | Loaded table (A) | Upper item (L + A) |
|---|---:|---:|
| Hands during first four updates | 1.541022 | 1.541022 |
| Hands from +4 through shared movement | 0.001599 | 0.062199 |
| Vertical component of that hand measurement | 0.000508 | 0.017058 |
| Feet over the same interval | 0.071423 | 0.071423 |
| Hands during release (+82 through +95) | 0.000245 | 0.000245 |

The shared interval ends at +81 for the whole table. For L + A it ends at +34 because the indoor player then steps with the table. During +35 through +81 the independent outdoor slide kept the root within 0.001 of the stationary player and each hand within 0.02 X, 0.21 Y and 0.61 Z of its hold position. The opening difference includes the idle pose after closing pockets. Check that transition separately, along with other supports, equipped tools, early releases and physical hardware.

### Replaying the measurements

Run `python tools/compare_slide_joints.py local`. Keep the Pa rows from the west-end route. Reach files contain 48 words per sample. Start with the 16 Glide fields, repeat item and sample, then store a validity mask, left and right hands, left and right feet and root XYZ, the 3×4 player projection matrix and two spare words. The private sampler reads bones through 70A7B0 with indices from player offsets 258–264 hex and root zero. For town, call 52D988 at the player's flat position and yaw zero. Subtract the projected origin and invert the measured basis, which has small rounding errors. Indoors subtract the flat player position. Compare on the original input timeline without shifting samples. The test checks the earlier failures separately from the fixed runs.

## Grabbing after pockets close

In R2077 and R2081 the player held A at the same poll in both scenes. The outdoor character had spent fewer updates in idle by then. R2083–84 test the effect of that timing on a loaded ranch table. These runs use muted, disposable EUR Welcome amiibo 1.5 profiles in Azahar. They leave the native pocket close untouched.

- R2083 uses four indoor and outdoor pairs with 2A95, 2A96, 2B0D and 2BA8 respectively. First open and close pockets three times without selecting an item. Next display the table and upper item and open and close pockets again before moving them. Repeat three times without that extra pocket opening. For the four movement trials hold A for 80, 80, 36 and 46 updates respectively on each of the three moves.
- R2084 repeats the two Display actions with all 20 two-cell items in [slide order](#sliding-two-cell-furniture). Hold for 80 updates on the push, 36 on the pull and 46 on the last push. For both early releases the game finishes the step, shows one update of the grip and enters idle at +61.
- Record five 1,500-update trials per boot using the [joint trace](#replaying-the-measurements). Open pockets at 15 and 275, plus 535 for the first two trials of R2083. Close with B after 195 updates. Wait for clip 26 to change to 12 and start the first grip 47 updates later. The diagnostic schedules the input in game. The verifier derives the anchor from the clips independently. No search for the closest matching pose is involved.
- Repeat at +160 and +320, with stick input at +27 through +35 on each move. Reposition across the table at +440, pick up the upper item at +470, clear test pocket 12 at +550 and pick up the table at +580. Verify both returns, player coordinates, table travel, child attachment position, grip and release clips. Run `python tools/compare_grip_idle.py local` on the private traces.

### Results with the same idle duration

The player returned to idle 23 updates after B in all 88 house closes. The town took 26 updates in 87 cases and 25 in one. The plain-pocket control reproduced the phase difference before placing anything. At equal clock times the peak pre-grip hand difference reached 1.995342 units. Even when measured from idle entry, the first seven updates differed by up to 0.228882. The remaining 40 idle updates differed by at most 0.000153.

With equal idle duration, all 108 paired moves passed, including 64 early releases. Over the first four updates of each grip the maximum hand coordinate difference was 0.000229. Across the first 112 updates of each grip the peaks were 0.001599 for hands and 0.001020 for feet. Flat player coordinates matched throughout the 440-update movement sequence. The projected root differed by up to 0.002445. These results explain the earlier opening difference on this route. The ordinary pocket delay remains in the game. No runtime adjustment or artificial input delay was added. Repeat with equipment and other approaches before generalizing to those cases.

## Sliding a loaded table with a tool equipped

The player can move the ranch table with the flat-screen TV on top while holding a tool. The game keeps the tool equipped, hides it during the furniture action and restores the normal pose afterward. Pressing down stows the tool. No save or item format changes are needed.

### Right-hand motion

R2085 exposed a brief right-hand deviation at +28–30 and +34–36 from grip start. Each new push or pull clip started the equipped arm layer again. The ordinary three-update fade was still running as the player made contact. The plugin now clears that layer immediately on entry to the push and pull wind-ups and steps. Keep the existing fade into the first grip and leave turning, pickup and idle alone. This reuses the existing animation call without extra per-frame work.

The baseline has 23 usable outdoor trials. In D trial 3 the shovel player entered clip 21 and action 15 with both actors present. The trace does not identify the caller. The two actors remained through the following four trials, so those attempts cannot establish clean pickups. Also, right on the D-pad changed the indoor camera, producing turns on later trials. Use fresh R2087 house references without the D-pad to check the original town traces. In 22 of 23 clean cases the largest hand difference during the grip was between 0.23 and 0.24 units. The remaining slingshot control had no active arm overlay.

### Reproduction

Run `python tools/compare_tool_slides.py local` with private EUR Welcome amiibo 1.5 captures. R2087 uses muted Azahar on copied saves. A/B and C/D use the regular [tool list](engine.md#continuous-movement-with-tools) from west and east respectively. U/V and Y/Z repeat with rental, silver and gold axes and shovels plus a regular shovel. The first profile in each pair is indoors. Each boot contains seven 1,500-update trials. Clear pockets in the test process only and never save.

1. Display 29F0 and 2D31 at 0 and 260. Supply one tool in pocket 1 at 530. Press right outdoors at 550. Indoors the tool stays in pockets.
2. Set the approach at 675. Face north at the west or east end. Push, pull and push at 705, 865 and 1025. Hold A for 80, 36 and 46 updates respectively with stick input at +27 through +35.
3. At 1145 face south from across the table. Press Y at 1175 and 1285. Keep both pickups and stow the tool outdoors at 1370.
4. Use the [joint trace](#replaying-the-measurements) with TV pocket count in Pa word 2. Reach words 6–9 contain tool ID, tool and table pocket counts, and tool layer flags. Words 46–47 contain requested clip and action. Word indices start at zero.
5. In R2088 repeat only the indoor runs. Start the approach and all subsequent furniture inputs 86 updates earlier. Pocket idle begins at 493 indoors and equipped idle at 579 outdoors, so each first grip now follows 126 idle updates. Compare with the original R2087 town recordings.

### Equipped results

R2087 passed 28 paired trials comprising 84 moves, including 56 early releases. Both pickup clips, the player and table paths, TV position, pocket counts and tool layer flags passed. All 28 ended with exactly one of each item in pockets. This includes the east-end shovel replay. The earlier dialogue interruption remains unexplained.

From grip update +4 through the last hold, the largest hand coordinate difference fell from 0.238217 to 0.001599 game units. The peak foot difference was 0.413942 at equal poll numbers and 0.001023 after matching idle duration in R2088. The first four updates still include the equipped starting pose outdoors and empty hands indoors, with a peak hand difference of 11.246051. Settled pickups starting at +6 differed by at most 0.000245 for hands and feet. The flag check cannot establish tool visibility on every rendered frame. Further tests should cover interrupted grips, independent movement and physical hardware.

## Sliding the TV independently with tools

Hold L + A to move the TV across the ranch table. The support and player stay in place. The house moves the loaded table on this input, so compare the TV path with the indoor model and the stationary player with a separate empty-handed town control.

R2089 found that the transition from wind-up to a stationary hold restarted the tool layer for five updates (+34 through +38). The largest measured hand difference was 0.767329 units. Of 27 clean pairs, 25 reproduced the difference and two slingshot cases had no active overlay. A trial 5 never placed the table. Its table stayed in pockets, the paired equipped trial succeeded, and R2090 repeated both. The diagnostic did not retain the reason for that placement refusal.

The fix uses the same immediate tool-layer clear as a loaded slide only when entering hold during an active upper-item slide. Initial reach, ordinary stationary grips, tap handling and the return to idle keep their existing transitions. No new storage or hook is required.

### Independent movement checks

Use `python tools/compare_tool_tabletop.py local` with private EUR Welcome amiibo 1.5 traces. Repeat the [equipped route](#sliding-a-loaded-table-with-a-tool-equipped) in four town pairs, with the tool in pockets on A/C/U/Y and equipped on B/D/V/Z. Hold L with A and skip the repositioning across the table. Test from both ends. The player picks up the TV across the table first, then the support from the same spot.

- R2089 records the original problem. R2090 repeats after the correction. Compare the upper model's relative XYZ with the loaded-table R2087 house reference, including the full push, pull and second push. Require a stationary player root, unchanged table, attached TV, expected clips, two pickups and one copy of each item after stowing.
- R2090 U trial 4 placed the table one tile west. The actor centre was X 1280 and the two-column scan saw mask 5. The player at X 1296 was now on the east end. Compare that trial with Z's east approach. Use the clean west-end empty-hand U trial 4 from R2089 to check V. The change only affects equipped players.
- R2091 repeats all empty-handed controls with 126 idle updates before the first grip. Reuse the R2090 equipped captures. This matches the idle duration without changing the player's timing in the mod.

All 28 equipped trials passed 84 independent slides with 56 early releases. From grip update +4 to the last hold, the sampled hand coordinates matched the empty-handed town controls exactly. Peak foot difference was 0.639426 game units at equal poll numbers and zero at equal idle duration. The first four updates still include different starting poses with a peak hand difference of 11.246041. Both pickup comparisons from +6 matched. These results cover the sampled joints and tool flags on EUR Welcome amiibo in Azahar. They do not establish hardware tool visibility or independent sliding indoors.

## Powered items on adjacent tables

R2132–37 use eight private EUR Welcome amiibo 1.5 Azahar saves in ABCDUVYZ order. Run `python tools/check_table_power.py local` with the private traces and snapshots. The 61 one-cell items come from the floor light and switch comparisons plus the three small TVs. Three repeats fill the final row. This comparison checks outdoor power, position, native attachment, clips and inventory across cold saves. It does not measure audio output, screen content or rendered light spill.

* Seed tablePower copies with generations 39 and 40. Place four ranch tables (29F0) at X 40 and 42 on rows 25 and 29, ground height 112. Give each two children along the south edge. Use the corresponding column from ITEMS, records 4–11. Pocket and dresser indices equal record indices. Turn by profile plus record index modulo four and alternate saved power by the same parity.
* In R2132 and R2133, face north from 31 units south of each child. Starting at update 320, hold A for five polls every 150 updates. Reposition 40 polls before each tap. In R2134 use Y instead. Save and Quit at 1700 with confirmations at 1808 and 1908. Load the previous save for each new process.
* R2135–37 repeat from tableTurn copies with opposite initial power, half-turned tables and half-turned children. Set the three front-only models to rotation zero. The mixer (2C2A), 2EA2 and 2E08 had bit 3 set in byte 4 of the game's indoor interaction data. Each rear reach played 159 and left power unchanged. Their front controls switched at +6.
* Record 4,400 Pa rows with the [usual eight leading words](recovery.md#adjacent-tables-and-interrupted-saves). Each of eight six-word groups contains item, state and flag packed as 16/8/8 bits, then power, pending budget and yaw as 8/8/16 bits, XYZ floats and the parent and actor slots as two halfwords. From R2134 the top byte of the actor slot at 250 holds the indoor side flags. The final eight words hold four packed table ID and slot pairs, pocket mask, player XZ and yaw.

Two R2133 observations matter for interpreting the traces. In A, the player moved from X 1296 to 1322.135 before the fifth tap, crossing the boundary at 1312. The next two taps switched the same item twice. The trace identifies the contact cell but does not identify what displaced the player. [Subsequent controls](navigation.md#sideways-movement-before-a-tabletop-tap) reproduced the crossing with a walking villager on both occupied and empty ground. In U, the player stood less than 15 units from the south edge of the fourth table. It stayed absent until the player moved at 280. The table appeared at 281 and its children at 282 and 283. Neither child appeared without its support.

All 48 saves passed the resident, inventory, attachment, previous layout, checksum and pending journal checks. Across 256 A taps there were 250 switches and six expected rear refusals. The switch flag matched the saved value at creation and each native parent link was present on the following update. All 128 pickups played clip 166 at +2 through +31 and returned the exact item to its original pocket at +4. The four supports remained in each final layout.

## A two-cell TV across different supports

R2150–57 use the latest European Welcome amiibo 1.5 update in private Azahar copies with the Hardware32 diagnostic. Run `python tools/check_wide_supports.py local` with the private catalog, Pa traces, fixtures and snapshots. The tests compare one two-cell TV (2D31) across support shapes. Other two-cell items and support combinations still need separate coverage.

### What changed on pickup

Y now scans pockets in order, as observed indoors, even if the original pocket is free. The transfer repeats the scan after checking the owner and the reserved dresser item. This handles changes during the animation and skips slots with a nonzero appearance byte. A full inventory retains the piece in its dresser reservation. The record ejection and furniture paths share this scan. The separate bulk-return helper still reserves original destinations first.

Older recordings that verify a return to the original pocket document the earlier behaviour. No layout migration is needed. The original pocket field remains in the save. New checks must compare destinations against current pocket availability.

R2150 sampled only pocket 12. Indoor pickup could fill an earlier pocket and the outdoor actor tracker stopped at transfer, before the seven shrinking updates finished. Exclude this pilot. R2151–53 read both native actor lists and record every matching pocket. In each completed pair, the house returned both pieces to pocket 1 while the mod returned them to pocket 12. These trials clear the TV from the temporary inventory before picking up the support. R2152 C hit indoor clip 28 and action 42 at 234 on support 2E05, preventing the TV from being displayed. Keep that interruption as evidence and check its outdoor half separately.

### Reproduction

* Use the empty layout from waseedA. Pair A/U, B/V, C/Y and D/Z, house first. Use X 240 Z 399 in the house and X 1296 Z 1007 outside. Face north. Clear the dresser indoors with Y at 16. Start at 260 and run ten trials per profile. Use the two-cell and four-cell support entries from the private catalog sorted by ID, moving menu supports to the end. Append 29F0, 2A4B, 29EB, 2C44 and 2EFD. Take every fourth entry by pair, using blocks of 40 starting at 40, 80 and 0 respectively.
* Use pocket 12 to Display the support at 0 and TV at 260 with the [standard controls](#reproduction). Set the music guide flag at 510. Reposition at 520 and tap A at 540 for five updates. R2151 and R2153 last 940 updates per trial. R2152 lasts 1,240. In the longer trials send B for four updates every 24 from 696 through 936. Reposition 270 updates before the end, take the TV with Y at −240, clear the returned TV at −150, take the support at −100 and clear it at −20.
* R2154 repeats R2151 with the new pickup rule. At 620, assign the empty slots from the checker's 40 masks, filling all other pockets with 2BC7. R2157 repeats 2E05, 2A4B, 29EB and 29F0 with pocket 0 clear at the start. Each trial uses a fresh boot for this repeat. No save input is issued during these placement tests.
* Record 12,400 rows of 32 little-endian words, 15,400 on R2152 and 3,700 on R2157. After the usual eight leading fields record pocket 12 and support ID. For each of support and TV record actor pointer, one-based native slot and parent, state byte 834 hex, phase and XYZ float bits. End with player XZ and heading, indoor support height and the two pocket masks. From 620 in R2154 replace pocket 12 with the filler mask in the low half and empty mask in the high half.

### Results

The two-cell TV passed on all 80 two-cell and 35 four-cell supports at 17 observed heights, including the fresh 2E05 pair. The two actors entered their pickup phases on schedule and stayed present for seven shrinking updates. The player clips agreed from 520 through both pickups. The 12 dresser models opened and the stereo entered its menu action while the TV stayed off. Other supports passed the tap to the TV. R2154 matched both indoor pickup slots across all 40 patterns, preserving every filler. These checks measure sampled positions, states and clips. They do not compare rendered TV frames or the contents of every menu.

R2155 starts from the eight [R2136 saves](#powered-items-on-adjacent-tables). Repeat the R2137 pickup sequence and Save and Quit. All 64 children transferred to pockets 0–7 in pickup order while their supports stayed in the layout. R2156 starts from those saves. Approach the west column of each table, in row order, with Y at 320, 470, 620 and 770. All 32 tables transferred to pockets 8–11 and the final layouts were empty. All 16 saves passed resident identity, all inventory bytes, native checksums, previous generation and recovery journal checks. The host loan tests exercise all 65,536 occupancy masks for one pickup and separately for three bulk returns.
