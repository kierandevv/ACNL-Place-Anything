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
- R971 found that when the song finished, town playback correctly stopped but the lid stayed in phase 3. The next tap closed it instead of playing again. The plugin now tracks open slots in a bit mask and checks the native playback state after actor updates. Removing a piece or leaving the stage clears its tracking. R975 repeated the full wind-down on 21E7 and 223B. In both scenes the lid started closing at 3438, reached phase 1 at 3469 and restarted the song at 3717. One closing cue handle differed by one sampled update for 223B. Both pairs recovered the box on 4041.

## Repeat the checks

Use isolated, offline EUR Welcome amiibo 1.5 profiles. Run `python tools/compare_boxes.py A B C D --audio AUDIO` with the four Vapecord directories and the private [PCM capture folder](stereo-mix.md#running-the-checks). All trace rows contain 16 little-endian 32-bit words. No game files, saves, captures or instrumented builds belong in Git.

- R968 has 1,800 rows. Display from pocket 12 as in the [dialogue tests](variants.md#rechecking-the-private-captures). Use the four taps above. Pick up at 1640. Use 21E4 in B/D and 223E in A/C. Record item, update, pocket 12, menu, song state, song handle, first cue, input, lid phase, song index, frame, second cue, clip, actor readiness, action and final gain. Compare the handle's lifetime within a run. Its address is scene-specific. Align the first second of the excerpt and score the following three seconds against both towns. The timing anchors in the checker are specific to these recordings.
- R975 has 4,200 rows with the same fields. Use 21E7 in B/D and 223B in A/C. Tap at 640 and 3680, then pick up at 4040.
- R972 and R973 have 2,740 rows each. For each run and profile, substitute a different group of 12 consecutive songs in memory and update their dresser reservations. Wrap at 91. From 360, open one per 120 updates and pause at +70. Leave range at 1830 and return at 2140. Record active count, update, supported sources, enabled camera fades, resting actors, other audio objects, drawn actors, duplicate sources, item, lid phase, active mask, mode, song state, song index, handle and frame.
- R974 stores one row per entry. Check active count, entry index, ready count, enabled or missing camera flags, registered music box files, banks, external group 6 files, wave address, disposal count, mode and active mask. The last five words are unused.

## Remaining checks

Layout version 5 stores the original item and shelf. A music box has no separate stereo library selection or saved switch power. The loader starts it closed. Older builds reject this item category in the layout. Back up both save and sidecars before testing and pick up all boxes before downgrading. Check an actual save and cold reload, tabletops, approach directions, overlapping playback, pauses across room changes, interrupted startup, natural completion after a resume and Old 3DS capacity before release.
