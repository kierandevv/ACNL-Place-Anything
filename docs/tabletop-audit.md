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
