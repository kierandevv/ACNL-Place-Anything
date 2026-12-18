# Music boxes

## Scope

The [game's item category table](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Sv/dSvFgCategory.h#L59-L63) separates the 91 music boxes (21E4–223E) from records, wall songs and the 1,773 entries in the furniture category. The EUR Welcome amiibo 1.5 item data gives every box category 50, interaction 64, shape 0 and mounting byte 2D hex. Each can fit a single cell or a tabletop. Keep the existing furniture audit separate so adding support cannot hide changes to that set.

## Indoor observations and failures

R961 tested the first and last songs in muted isolated Azahar profiles. The diagnostic allowed just those two IDs through the town inventory gate. Both could be displayed and picked up. The room reached for the lid and opened it. Outdoors the class was unmapped, so neither actor responded.

R963 recorded the room phases after four five-update taps at 640, 880, 1120 and 1360. Actor byte 834 hex moved from 1 to 2 at 646, then 3 at 677. It moved to 4 at 886, then 5 at 917. Reopening entered 6 at 1126 and 7 at 1157. The final close used 4 and 5 again. Native song state went from idle to playing, paused, playing and paused. Playback advanced only while playing. A fresh start would incorrectly rewind the tune on reopening.

The outdoor diagnostic started the lid animation but lacked the song. Azahar reported a null sequence read at 4C89E0 followed by invalid parser reads. The [native parser](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundSeqParser.cpp#L107-L124) expects the archive file to be resident. Guard playback before invoking the state method. Never use the song number alone as evidence that playback started.

## Sound resources

The local EUR archive places sequences 504–594 together in group 5 at offset B3520 hex. The complete command data is 163,424 bytes. All songs share bank 1456 with 15 original waves in archive 2245. Keep wave indices 0–14, leave indices 15–39 unused and retain the previous furniture samples at 40–61. This adds 29,024 wave bytes and 2,464 bank bytes. Moving 18 more command streams (757–774) from group 6 to CPU memory frees 32,256 device bytes. Total device use decreases by 768 bytes before alignment. CPU static storage grows by 195,680 bytes for those streams and the songs.

R965 kept the lid closed on a failed readiness check. R966 showed all commands had loaded and their hash matched, but the temporary heap variable had already been cleared at the end of the sound worker queue. Use the registered file addresses and current stage lifetime to verify the resources before starting playback.

## Results

The outdoor service now uses the native phase method after validating the actor, relocated method, stage, bank, archive and selected command file. The sound worker verifies the original sequences before publishing them. Teardown uses the existing CPU command disposal range. The previous TV reservations and device heap size are unchanged. The larger command buffer stays allocated even without a displayed box. Physical plugin heap headroom remains unverified.

- R967 and R968 opened, paused, resumed, closed and picked up 21E4 and 223E through normal controls. R968 matched player clips, lid phases, cue IDs, gain, current song, playback frame and pocket transfers. The direct recording comparison identified both songs on first play and resume. Matching left and right correlations ranged from .334 to .662. The other song scored between −.012 and .020. This is evidence of song identity in a mixed recording.
- R970 requested 32 different boxes in each test town. Only 12 became active per profile. This is a capacity result for that layout. It does not identify the limiting allocation. Do not assume 32 heavy actors fit because 32 mixed pieces loaded.
- R972–973 exercised all 91 song IDs with 12 restored actors per trial. Each selected sequence acquired a live voice, advanced to frame 39 and paused. The probe called the outdoor switch routine directly. Only the separate paired trials used normal inventory and player interaction. This does not establish that every sample of every song was audible.
- R974 checked the existing 32-piece mixed town on four profiles. All 28 entries restored 32 ready actors, 11 banks, 102 moved group 6 files and 91 music box files. All 24 exits submitted the extended command range for disposal. The wave address stabilized after the first return. This tested the updated loader independently of the later lid fix.
- R971 found that when the song finished, town playback correctly stopped but the lid stayed in phase 3. The next tap closed it instead of playing again. The first fix tracked open slots in a bit mask and checked the native playback state after actor updates. Removing a piece or leaving the stage clears its tracking. R975 repeated the full wind-down on 21E7 and 223B. In both scenes the lid started closing at 3438, reached phase 1 at 3469 and restarted the song at 3717. One closing cue handle differed by one sampled update for 223B. Both pairs recovered the box on 4041.

## Repeat the checks

Use isolated, offline EUR Welcome amiibo 1.5 profiles. Run `python tools/compare_boxes.py A B C D --audio AUDIO` with the four Vapecord directories and the private [PCM capture folder](stereo-mix.md#running-the-checks). All trace rows contain 16 little-endian 32-bit words. No game files, saves, captures or instrumented builds belong in Git.

- R968 has 1,800 rows. Display from pocket 12 as in the [dialogue tests](variants.md#rechecking-the-private-captures). Use the four taps above. Pick up at 1640. Use 21E4 in B/D and 223E in A/C. Record item, update, pocket 12, menu, song state, song handle, first cue, input, lid phase, song index, frame, second cue, clip, actor readiness, action and final gain. Compare the handle's lifetime within a run. Its address is scene-specific. Align the first second of the excerpt and score the following three seconds against both towns. The timing anchors in the checker are specific to these recordings.
- R975 has 4,200 rows with the same fields. Use 21E7 in B/D and 223B in A/C. Tap at 640 and 3680, then pick up at 4040.
- R972 and R973 have 2,740 rows each. For each run and profile, substitute a different group of 12 consecutive songs in memory and update their dresser reservations. Wrap at 91. From 360, open one per 120 updates and pause at +70. Leave range at 1830 and return at 2140. Record active count, update, supported sources, enabled camera fades, resting actors, other audio objects, drawn actors, duplicate sources, item, lid phase, active mask, mode, song state, song index, handle and frame.
- R974 stores one row per entry. Check active count, entry index, ready count, enabled or missing camera flags, registered music box files, banks, external group 6 files, wave address, disposal count, mode and active mask. The last five words are unused.

## Tabletop playback and cold saves

In R976, display table 29E4 at 483 and the first or last song on it at 843. Tap A at 1000, 1240, 1480 and 1720. Pick up at 2000. Both scenes used clip 166 at 2002 and returned the box at 2004. Use 2,500 R968 rows with the parent index replacing the second cue. Parent indices depend on the scene.

The placement sound was louder outdoors. The town mixer adds 20 units of depth on creation and 50 on later updates. We had compensated for 50 throughout. With the source 24 units above the floor, R981–982 saw about 18.119 depth and full gain outside against 48.119 and .972 inside. The start hooks now compensate for 20 and use the player position even during creation of the first actor. R983–984 and R1000–1001 compare 21E4, 2BA3, 2F28 and 2C2A. At 870 both scenes played cue 01000950 with gain within .00001 of .972. This measures the actor mixer before ambient audio. For each of 1,320 rows record item, tick, pocket 12, menu, relative X and depth, cue, buttons, audio height, distance gain, actor Y, parent index, player Y, actor state, action and final gain.

Use the four profile directories as before and append `--table --cold ROOT U V` to the checker. U and V are disposable New and Old mode Azahar trace directories. Keep snapshots under ROOT/U and ROOT/V by run number. The two profiles used 21E4 and 223E respectively. Save through the normal game menu and fully restart between steps.

| Runs | Procedure | Verified result |
|---|---|---|
| R977–980 | Place at 483, play at 740, pause at 980 on U only. Save at 1560. Repeat after boot without placing, pausing on V instead. On boot three pick up at 740 and save. Boot four has no input. | 31 to 32 to 31 records. Both reloads started closed and playback restarted at frame zero. Shelf 159 released on pickup. |
| R985–988 U, R995–998 V | Clear a floor piece at 120. Place table and box as in R976. Play at 1040 and swap which town pauses at 1280 on the second boot. On that boot leave range at 600 and return at 820 before playing. Save at 1960. Pick up box at 740 and table at 1040 on boot three, save and boot again. | 30 to 32 to 30 records. Box on shelf 158 linked to table on shelf 159 across both saves. Both returned separately at 744 and 1041. The displaced floor piece stayed in pocket 14. |

Use 1,800 rows for floor trials and 2,200 for tables. Record item, tick, pocket 12, menu (pocket 13 for tables), song state, voice, live mask, buttons, matching record count, shelf, stored item, lid, song, playback frame, action and save request tick. The checker also compares inventories, save checksums, parent links, journal and fallback generations. Two earlier table setups in V failed before saving. Clearing the stereo at (40,27) allowed the table to fit. These trials cover streaming a closed box and reloading a playing or paused box. They do not establish whether leaving range during playback should preserve the song.

## Switching boxes and interrupting playback

R1005 found two outdoor lids left open. The previous song clock kept advancing even after its sound handle disappeared. R1007 found the same issue with paused boxes retaining an obsolete resume point. A house has a single current music box. Opening another stops the first immediately, even when paused. Switching back starts at frame zero. Track one owner until removal, stage exit, handoff or natural completion. Skip per-update checks while paused.

Use `--handoff` with the same A–D folders.

- R1008–1009 matched both song clocks, but the second lid finished closing one update late when switching back. The room updates actors in slot order. If the previous owner comes later, begin closing it on release after checking the new box and sequence. Otherwise close it after the actor updates. R1012 showed that the field at 844 hex stayed at 30 across the transition. Leave that field untouched.
- R1013–1014 place two boxes 64 units apart at 483 and 843. Alternate five-update presses every 240 updates from 1040 through 1760. R1014 also pauses the first at 1160. Use 21E4 and 223E for R1013, 21E7 and 223B for R1014. Swap their order in the other pair of profiles. Pick up the second at 2070. Each of 2,500 rows has the first item, tick, pocket 12, buttons, clip, action and two sets of lid, state, handle, song and frame. Both lid phases, voice lifetimes, song clocks and player clips matched through 2069 in all four pairs. The second item returned at 2071.
- R1010 tapped at 640 and sent five-update inputs at 660, 680, 700 and 720. A/C picked up 223E during opening and recovered it at 661 without starting the song. B/D tapped 21E4 again, pausing at frame 9 and resuming from 9. Tap again at 880 and 1120 and pick up at 1640. Opening and closing cues began together. One cached opening cue in D cleared one update later at 749. The checker compares cue starts separately from song voice lifetime.
- R1011 used the R975 setup with taps at 640, 880, 1120 and 3820. The paused songs resumed from frame 209. In both scenes they finished at 3709, closed at 3740, played from the start at 3857 and returned to the pocket at 4041.

## Leaving playback range

R1016–1017 tested 223E playing and 21E4 paused. Use 2,400 R968 rows with word 3 replaced by a flag set on entering the other scene. Tap at 640 and pause only 21E4 at 880. Leave at 1070. Stop recording during loading and in the other scene. The actor scan also skips 1080–1449 during the transition. In the room reference, exit the house and return. In the village, move out of range in R1016 and enter the house in R1017. Return to the box at 1500, tap at 1800 and pick up at 2160.

All four pairs returned closed with no song. Each tap opened the lid at 1806, started at frame zero at 1837 and returned the correct item at 2161. This matches the tested house visit. A distance-only exit has no direct equivalent inside a single room. No background song timer or save format change was needed. Include these runs with `--handoff`.

## Capacity and stereo coexistence

R1019 measured the largest free model block after returning to a cluster of 32 records. Start at (1328,912), leave at 720 and return at 1020. Mode 1 uses distinct boxes, mode 2 repeats one and mode 3 alternates two. All three restored 12 before and after the trip. The largest block fell from 760,520 to 76,488 bytes. In mode 4 four boxes plus 22 mixed pieces left 92,872 bytes. Both are below the 96,000 bytes reserved for one new model. Repeated songs did not share enough memory to change the result. The model guard stopped admission before the stage or graphics guards. This is specific to those layouts on the 32-piece trial.

Record 1,540 rows with active count, tick, supported sources, camera fades, ready actors, other sources, drawn actors, duplicate sources, live boxes, last admission result (1 for model limit), live mask, mode, largest model and stage blocks and two graphics remainders. These numbers are sampled during admission. Ignore stale block values while away.

R1018 and R1020 placed a box and phonograph 2C46 64 units apart. In B/D start 21E4 at 1040 and open the stereo at 1280. In A/C open the stereo first at 1040 beside 223E. Select track 0 at +110 and close at +220. Tap the box at 1650 and 1890. Open the stereo at 2070, select track 1 at 2180 and close at 2290. Tap the box at 2460 and pick it up at 2700. Both voices played together. Song selection, player clips, handle lifetimes, lid states and the box clock matched. Both stereo loops resumed from the menu with two zeros and the same eighths ramp. The separate mechanical cue stopped at 2200 indoors and 2204 outside during track change. The [reference-position approximation](stereo-mix.md#record-sound-after-closing-the-selector) leaves .01253 gain instead of zero at the second position.

Use 2,900 rows with item, tick, pocket 12, input, clip, menu, lid, box state, box voice, box song, frame, stereo song, stereo state, stereo voice, final gain and distance gain. R1020 replaces clip and menu with record gain before position update and record cue. Both tests and R1019 use `--handoff`.

R1021 repeated the coexistence test with a walk past both actors in place of the 1890 tap. At 1740 move left for 13 updates, at 1794 right for 26, at 1872 left for 13. Use 135 in A/C, 90 in B/D. Record player X in word 3 and stereo X, box X, box final gain, box distance gain and stereo pan in words 6–10. The box was playing in A/C and paused in B/D. Across 240 updates per pair, the two audio sources stayed 64 units apart. Position errors stayed below .02 units. Record gain before position update, final and distance gains for both sources and stereo pan matched within .0001. These are mixer values. They do not establish identical hardware output.

## Eight directions

R1022 placed the player 31 units south, west, north and east, then at each diagonal with 22 units on both axes. Start each stance at 580 plus 240 per direction. Face the box and tap for five updates at +60. R1023 doubled the starting offsets and walked toward the box from +10 through +41 with stick magnitude 140 on an axis or 100 on each diagonal axis. Return south at 2510 and pick up at 2620. Use 2,840 R968 rows with player X and Z in words 3 and 11. Include both with `--handoff`.

Both songs responded to all four straight approaches and ignored the four diagonal taps in both scenes. Clips, lid states, pocket transfers and playback clocks matched. Walking positions stayed within .012 units on each axis. Artificially starting inside the collision margin reproduced the [known difference](wide.md#near-pickup-search). On a diagonal the room let an idle player remain at 22 on each axis, while the village pushed them out to 26.607. Walking into the same corner settled near 26.607 in both scenes.

R1024 replaced words 4–10 with the listener X, depth, source height, distance gain, pan, flags and player height. During the west approach the room camera stopped at its wall, giving X 48 and gain .9684. The outdoor listener followed the player to X 62 and gain .9210. From the east both measured −62. Keep outdoor panning tied to the player. A wall limit copied from this house would misplace sounds in open space.

## Remaining checks

Layout version 5 stores the original item and shelf. A music box has no separate stereo library selection or saved switch power. The loader starts it closed. Older builds reject this item category in the layout. Back up both save and sidecars before testing and pick up all boxes before downgrading. Check off-centre record tails and physical Old 3DS capacity before release.
