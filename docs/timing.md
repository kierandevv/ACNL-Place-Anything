# Storage, launchers and furniture sound

Azahar, EUR Welcome amiibo 1.5, isolated copies of a 32-piece town. Count the first sampled update of the A tap as 1. The [Display audit](display.md) describes input and pocket checks. This pass reuses its indoor references. It does not rerun all 97 groups.

## Storage

The [full variant sweep](variants.md) extends these seven examples and supersedes the single class 26 timing for other models.

Before this change every outdoor dresser opened menu 0x3D on update 21. The outdoor map fade was part of the delay. The house uses different opening times for each type of drawer.

| Class | Items (hex) | House first menu | Town first menu | Both clear |
|---|---|---:|---:|---:|
| 23 | 29E0, 29EB, 29F6, 2A38 | 19 | 19 | 90 |
| 24 | 2C3E | 25 | 25 | 90 |
| 25 | 29E1 | 21 | 21 | 90 |
| 26 | 2C6E | 30 | 30 | 90 |

R359–364 isolated the delay. Requesting storage during the reach could fail. Dismissing the map on release opened the short drawer two updates early. R364 delayed only classes 24 and 26. The newer sequence below replaces that timing. The game owns the menu throughout.

R372 repeated the front, rear and two side approaches in both New and Old 3DS emulation. All 56 player clip and menu traces matched R340 over 155 updates per approach. Only the front opened storage. Closing at 90 reflects the scripted B input. In R372 the actor state at +0x834 still entered the open and settled states one update later outdoors. This comparison measures menu IDs and player clips, not every rendered drawer pose. The [combined CSV](display-audit.csv) includes one outdoor set to avoid double counting.

### Matching the drawer and its sound

R373–375 separated the furniture animation from the player clip. The town service starts after the furniture update. On successful entry to opening or closing, the plugin now runs the first native animation step once (0x570320, mask 31, speed sentinel −10). Subsequent updates belong to the game. The four classes reached open on updates 18, 24, 20 and 29 respectively. With the standard close at 90, they settled on 98, 104, 100 and 109.

Starting storage early also started a fade before the short opening sounds finished. R374 still measured gain 0.787 on update 19 for 29E0 and 0.834 on update 17 for 29E1. R375 let the hand reach its hold pose before requesting storage for every class. The map can start closing separately for class 23 while its request byte is idle. The normal storage service still controls the fade. No global gain changes are needed.

- [R376 angles](drawers-angles.csv) compared seven front taps and 21 non-opening approaches. Town used New 3DS emulation and the house used Old.
- [R377 repeats](drawers-repeat.csv) reversed those profiles. Each displayed piece stayed in place for three opens before pickup. B attempts started 52, 144 and 72 updates after the tap and repeated every 30 updates. The early attempt sometimes fell before the menu accepted input.
- Player clips, drawer states, menu IDs, cached cue IDs and the final gain word matched across 8,855 paired updates. All 56 opening and closing sounds started on matching updates. The first audio handle cleared one update earlier outside for one 2C3E close and two 29E1 closes. A handle is a playback reference. Its release alone cannot establish whether an audible sample was cut off.

Two additional R377 runs used identical indoor and outdoor sequences on each emulated model. The extra 42 cycles brought the total to 70 opens and 21 side or rear taps. Across 17,885 paired updates there were zero differences in player clip, drawer state, menu, cached cue ID or final gain. Three additional closing handles differed by one update. Two identical outdoor runs on the Old profile also differed by one update on the early 29E1 close. Both indoor control runs matched. We leave release timing to the engine. These tests do not compare PCM waveforms or physical speakers.

Run `python tools/compare_drawers.py house.bin town.bin` on paired drawer diagnostics. Each 16-word little-endian row records item, tick, pocket, action, clip, height, scale, distance gain, menu, final gain, two flag words, type, drawer state, cached cue and first handle. Keep raw pointers local. Record 1,060 rows per angle trial or 1,100 per repeat trial. Compare 155 updates from tick 272 at intervals of 170 for angles, or 215 at intervals of 240 for repeats. The reader checks pickup, state sequence and sound starts. It reports handle lifetime differences separately from clip, state, menu, cue and gain failures.

## Launchers

R357–358 found that changing room position changed the stop time. The indoor tile check always failed outside, and calling 0x570320 again to check completion actually advanced flight twice. R363 removed the extra advance. R368 put activation on the same post-update path as other switches.

The joint used for drawing already includes the village curve. Testing that position directly could check Z 457 for a launch near Z 944. The guarded tile callback now projects the joint back to the town grid. A structure or town boundary can stop flight. The separate native completion callback still ends an unobstructed shot. Only the active launcher's joint needs this calculation.

| Item | House at X 272 / 240 | Old town | R370 open | R370 near house |
|---|---:|---:|---:|---:|
| 2EA0 Ultra Machine | 96 / 94 | 57 | 108 | 92 |
| 2C8D | 47 / 38 | 47 | 88 | 30 |

To repeat, fire west on clear ground at (40,29), then from (70,64) toward the test building near (65,65). Both entered the firing state at update 7. Compare the return to idle against the available travel distance. Room walls shorten the shot. These measurements do not establish collision with moving residents or loose objects.

## Sound mixing

R365–366 traced a quiet centred motor to the camera projection. At 31 units the town listener measured about 96.8 depth and applied 0.804 gain. The room measured 28.46 and applied full gain. Eight guarded start and update sites cover furniture, instruments, music players and music boxes. They use the local player's position cached once per update, the room's 35° projection and compensation for the town's rear scaling. The engine still calculates attenuation, panning and master fades. Scene teardown clears the listener.

R369 sampled the [mixer values](mix.csv) in a town and a house. Start each case 31 units south of the pivot. The motor (2C3F) had full gain and zero pan. Moving 48 units left or right gave 0.94551 gain and opposite pan of magnitude 0.13333 in both scenes. The instrument (2AB7) and TV (2F28) also reached full gain. A rear wall constrained the house camera at tick 655. Before the storage fix (29E0, tick 2090), distance gain matched but the town fade reduced final gain to 0.787 versus 1 indoors. At tick 2100 the gains were 0.739 and 0.976. Both returned to 1 by tick 2170. Boosting all effects would also boost sounds outside this fade.

For the music player camera fade and moving listener, see [stereo mixer comparisons](stereo-mix.md).

The synchronized Azahar stereo captures cover about 120 seconds per scene at 32,728 Hz. With the whole soundtrack included, town RMS was −23.54 / −24.45 dBFS and house RMS was −26.95 / −27.43 dBFS. Neither capture reached full scale. These are mixed levels including ambient audio and music. They cannot establish isolated cue loudness or physical speaker output.

## Regression checks

R371 ran six leave-and-return cycles per emulated model. Each cycle streamed all 32 actors out and restored all 32 with alternating lamp state. The final away sample retained 32 backed records. After shutdown all three test profiles matched the original inventory, dresser and layout files with no pending write. Physical 3DS playback and other game regions remain unverified.

### First sound after standing still

R951–955 used isolated EUR Welcome amiibo 1.5 Azahar profiles. After a long pause the town camera reduced the gain of a centred Bellpoint and handheld from 1 to 0.728. The first tap started while the camera was still recovering. Subsequent taps sounded normal. The room kept both pieces at 1.

R952 cleared the actor sound object's camera flag at 605 in town. That alone removed the loss. R953 applied the fix at actor creation instead. Both the stationary and Display factories publish the actor through the same function. It checks the audio Start method against the three known wrappers for standard furniture, instruments and music boxes. Only those actor-owned objects have their extra camera fade disabled. The existing listener projection, position, master fade, ambient sound and [shared stereo path](stereo-mix.md#why-the-volume-changed-in-town) remain independent. There is no new hook, per-update scan, heap reservation or boost. Runtime and offline instruction checks cover the audio pointer, embedded object offsets and fade byte.

#### What reached the output

The table reports the level of each opening sound relative to its later repeats in the same recording. Measurements use both channels from the game output before emulator speaker volume. R951 was the control, R953 the fix.

| Model | Idle before | Idle after | First tap before | First tap after |
|---|---:|---:|---:|---:|
| Handheld 3015 | .728 / .728 | 1.001 / 1.001 | .881 / .881 | .999 / .999 |
| Bellpoint 2CA4 | .727 / .729 | .999 / .998 | .843 / .844 | 1.001 / .998 |

R953 matched all 48 cue start updates across scenes. The first live handle differed at release on six sampled updates for the handheld and nine for the Bellpoint. For example the Bellpoint's first opening stayed live for 16 updates in both scenes, while the fourth stayed live for 16 inside and 18 outside. Across eight player-triggered uses, the median town-to-room ratios for the later Bellpoint window were .994 opening and .996 closing. All eight repetitions in each scene retained a measurable signal in both windows. This supports keeping native release timing. It does not establish sample-identical endings, speaker output or clipping performance with many simultaneous sources.

#### Reproduce the comparison

Use the [muted PCM capture procedure](stereo-mix.md#running-the-checks). Run `python tools/compare_idle_audio.py AUDIO A B C D` with the folder of extracted a951C.pcm, a951D.pcm and a953A.pcm through a953D.pcm, then the four Vapecord directories. The captures and instrumented plugins stay private.

- Use the [dialogue trace layout](variants.md#rechecking-the-private-captures), 3,520 rows. Word 15 is the final gain. In R953, words 4, 5, 8, 9 and 10 hold the word at sound object +38 hex, distance gain, relative X, depth and volume scale. The object is at audio +8 and the camera byte is at object +39 hex. Test 3015 in B/D and 2CA4 in A/C, room first. Display as in R932.
- At updates 640, 713, 798, 864, 965, 1044, 1115 and 1216 request alternating native opening and closing sounds from the actor. Then use ordinary A presses for 1, 5, 12 and 17 updates twice, starting at 1360 at intervals of 240. Dismiss with five updates of B every 24 from +80 through +214. Pick up at 3370.
- Use the first outdoor R951 calibration of each cue as an independent reference for R953. Align 7,800 stereo samples at 32,728 Hz by cross-correlation on second differences, which reduce unrelated music. Fit each channel to the reference and normalize idle and first-use levels by the median of the seven later uses. The script's approximate start times are specific to these captures. For the late Bellpoint check, use samples 15,000–18,999 relative to the matched window start. Project onto the median of the eight direct plays and compare the two scenes using only player-triggered uses.

#### Distance and menu controls

R954 and R955 displayed motor 2C3F, instrument 2AB7, TV 2F28 and drawer 29E0. Tap at 640 and 1360. Try B at 740 and 1460. At 1080 and 1160 move the player 48 units left and right of the original position. At 1240 return to centre 63 units south and at 1280 return to 31 units. All four pairs returned the item to slot 12 at 1641.

The motor settled at .94551 and pan ±.13333 on either side and .97651 at 63 units, matching the room. The town reacted one update earlier to the forced position changes. Check ordinary walking separately. The drawer still faded to .976 at 660 and 1380 in both scenes. The TV switch and drawer handles matched from 640 onward. Instrument reach clips matched but its sampled handles contained no note, so this test cannot confirm instrument output. Music box playback and dense restoration still need separate runs.

### Restored actors and walking

R957 repeated a cold load, stream-out and return in four isolated 32-piece towns. All 32 sound objects still had their camera flag set. Stationary creation publishes the actor one update before its sound object appears. R960 checked the first model matrix and still arrived too early. R962 uses the second matrix for stationary actors and keeps Display on the original immediate path. It reuses the existing matrix counter. All four profiles reached 32 unique actor sound objects with the flag clear, streamed out completely, then reached 32 again. The diagnostic checked object binding, not simultaneous audibility.

R956 walked past a running 2C3F with the circle pad. The house camera hit its limit before the outdoor player stopped. In R958 a shorter route kept the player clear of the walls. Over 240 updates at each of two stick strengths, the sound X offset in both scenes followed the preceding sampled player position exactly. Peak paired differences stayed below .00009 for pan and .000063 for gain. The one-update discrepancy from forcing a new position did not reproduce with these inputs.

R959 sampled the [instrument voice](sound-banks.md) at audio +A4 hex. Eight taps on each of 2AB7 and 2BE4 in both scenes produced all 32 expected starts on the next update. R964 recorded the signed note at +B4 hex for 16 presses per instrument per scene. The game picks notes from its chord tracker. The sequences differed, so comparing the same press number does not control for pitch. For example, 2AB7 note 14 at B1120 and D820 matched at .997/.994 correlation across channels using the second differences of 6,600 samples at 32,728 Hz. Start the D reference at (62.68 + 820 × .03343) seconds and align it within one second beginning at (91 + 1120 × .03343) in B. Other comparisons were less conclusive with ambient audio. This confirms a matching note in the mix, not every instrument or note.

Run `python tools/compare_world_audio.py A B C D` on private Vapecord folders.

- R962 uses 2,300 rows. Record active count, update, supported audio objects, enabled fades, resting actors, other audio objects, actors with matrices, duplicate audio addresses, player X and Z, active mask, profile mode, first actor matrix count, zero, action and zero. Stand at (1328,912), move away at 800 and return at 1100.
- R958 uses 1,800 R953 rows with player X and Z in words 3 and 4 and pan in word 10. Tap at 640. Move left for 13 updates from 1040, right for 26 from 1094 and left for 13 from 1172. Use 90 in B/D and 135 in A/C. Reset position at 1320, tap at 1360 and pick up at 1640.
- R959 uses 1,800 R953 rows with the separate voice in word 6 and pan in word 10. Use five-update taps every 120 from 640 through 1480. R964 uses a 60-update interval through 1540 and words 8–10 for note, elapsed updates and phrase counter. Keep all traces local.

## Repeated instrument presses

R989 found a one-update lead in the outdoor note clock. A press was calling the native instrument before the actor advanced, so the first live voice already read 1. Defer the press to the end of the same update and verify the slot still owns that actor. The reach still starts on press. Dragging and release do not request a second note.

Use `python tools/compare_world_audio.py A B C D --instruments` with the earlier recordings. R999 recorded 16 five-update presses each for 2AB7 and 2BE4 starting at 640 every 60 updates, followed by pickup at 1640. R1002–1004 each recorded six consecutive 1,040-update trials per profile. Read [the list](instruments.csv) in order, alternating B/D and A/C. Repeat 2AB7 in the final slot. Place at 483, press five times from 640 through 880, pick up at 940. Each row contains item, continuous update, pocket 12, menu, audio field 38 hex, distance gain, instrument voice, buttons, note, packed note history, note clock, secondary cue, clip, actor state, player action and final gain.

R1015 repeated R999 after removing a duplicate parameter lookup. All 244 indoor/outdoor pairs including this retest across 35 instruments started on the next update with clock zero. Both gains, clip and clock matched throughout the sampled press intervals. The town uses a different player action for the same clip. The game still selects the note. The check does not assume equal pitch, voice duration or identical mixed output.

## Moving effects in daylight and at night

R1108 and R1109 used separate muted Azahar profiles on EUR Welcome amiibo 1.5 at about 14:24 and 22:26. U and Y ran oil lamp 2D02 then snow machine 2E77. V and Z ran sprinkler 2B35 then garden faucet 2FCE. U and V were indoors. Each 1,800-update trial displayed pocket 12 facing north, switched the faucet on at 280, held A at 640–719 and pushed north at 667–675. Switch off at 1010, back on at 1340 and pick up at 1670. Step aside between actions to see the effect.

All eight pairs moved 32 units. Player clips, switch flags, power and loop presence agreed through the push and both taps. The daytime indoor snow machine held the separate stop cue 01000935 for one extra sample. No point light was active in these trials. The flame itself dimmed and returned after the push. Mean gray values over 18 frames at 880, 1200 and 1520 were as follows.

| Time | Room on / off / relit | Town on / off / relit |
|---|---|---|
| Day | 129.1 / 114.9 / 129.6 | 238.8 / 234.8 / 237.8 |
| Night | 121.2 / 105.0 / 121.9 | 153.3 / 132.1 / 149.1 |

Snow behind the lamp limits daytime contrast. All three sprays also dimmed in the moved crop when stopped and returned on restart. This checks visibility at the new location, without measuring light cast on scenery or proving identical particles.

Run `python tools/compare_moved_effects.py captures U V Y Z` with private trace directories, 400×480 out<run><profile>.mkv and stereo a<run><profile>.pcm in captures. The 16 words record item, update, pocket, action, clip, power, actor Z, two cue IDs, actor, switch flags, field 784 hex, readiness, point strength, player Z and buttons. The three loops matched indoor sound windows before movement, after movement and after restart. Both lamp clicks matched daytime indoor templates. Across 22 comparisons the lowest correlation was 0.127 and the highest stopped control was 0.064. These are presence checks within 450 ms, not sample-accurate mix measurements.

## Equipped storage and tap length

R1493 repeated front taps on all seven dressers with a net or shovel in town. The room keeps the tool in pockets. Clip, menu and drawer timing matched for a five-update tap. The equipment overlay returned during storage, moving a hand by up to 14.65 units. R1494 cleared the tool layer on each drawer pose through PlayerModel without removing the tool. Keep the tool model hidden through the idle transition and the owned standing action. Check both the overlay and the actual hand joints.

R1495 found that presses of 9–17 updates failed to open storage. The previous threshold was eight. For one- and two-update taps the class 23 storage menu instead opened up to three updates late. At 18 the room starts a sustained grab. R1496–1497 matched the menu, clips and drawer states for 68 front taps on four drawer classes. The body controller still restarted the reach at the longest taps. Starting at 18 wraps to zero. R1498 used the previous representable float (17.999998), within 0.000002 frame of the terminal pose. Keep the two reach updates before the handoff, advance one frame for a generic class 26 reach, and let each dedicated drawer clip start normally.

R1499–1500 tried sharing the immediate menu handoff. That skipped the drawer's intermediate standing update, inserting one idle pose even though storage still opened on time. Keep the full tap window independent of the immediate handoff. Check for late activation when a hold becomes a grab.

R1503–1506 repeated the tests on all seven models. With a net or shovel equipped, 136 storage openings and 16 sustained grabs passed for menu ID, button duration, player clip, yaw, drawer state, body frame within 0.000002, cue starts, equipment overlay removal, return to the equipped idle and pickup. These are eight combinations including 2C6E with both tools. The hand position comparison still reached 6.187 game units with the two-update closing blend, despite matching body frames.

R1507 varied the blend from 0 to 16 on 2C3E and 29E1. The two-update blend suited opening. Eight updates brought the sampled waiting and closing hand differences below 0.001 on both models. The initial transition to reach is a separate comparison.

To reproduce, record 6,400 updates per profile. Use the [equipped movement trace format](engine.md#continuous-movement-with-tools) with menu and drawer state in Pa columns 10 and 11, and the same Arms, Feet and Frames records. Display the piece in pocket 12 facing north from X 240 Z 399 in the room or X 1296 Z 1007 in town. Put the tool in pocket 1 at 265. Press right in town at 285. Approach at 425 every 300 updates. Start A at 455 for 1 through 19 updates in consecutive trials. Try B at +72 and every 30 updates for six attempts. Return at 6140, Y at 6180 and stow in town at 6300. Run `python tools/compare_drawer_poses.py A B C D U V Y Z` with the private trace folders. Use A/C and B/D for the first two runs and U/Y and V/Z for the next two.

### Preserving the reach into storage

R1508–1509 improved the closing path but the initial transition was still wrong with empty hands. R1510 kept the reach for another update and made the drawer late. R1511–1512 continued the reach into the standing action, using the same permission checks as the song selector. Standing consumes its preserve-pose bit. Check permission before taking the reach, then revalidate the live target, player, action, clip and remaining time before the handoff. An ordinary standing request remains available for the fallback path. A class 26 drawer keeps the running reach. Dedicated drawer clips use two updates for entry and eight for waiting and closing. The selector still requests pose preservation only after the appropriate note.

Use the R1503–1506 procedure again for R1513–1516. Compare the hand joints from four updates after pressing A until the last drawer or grip pose. The earlier transition from equipped idle differs from the indoor start. Check all 19 input lengths for arm ownership, return to the equipped idle and both item counts. Only the A press triggers storage.

R1513–1516 and R1518 passed 162 openings and 20 sustained grabs. The largest measured hand difference was 0.000322 game units across those contact windows. R1517 passed 24 paired selector trials with intervening services after sharing the standing request. These results cover the model and menu transitions in the European Welcome amiibo 1.5 emulator profiles.

R1514 had eight additional interrupted taps on 2C3E, lengths 7–14. The player entered action 15 on the first update instead of reaching, turned to yaw 41126 and left the actor closed. The original trace did not include a villager position. The comparator requires that exact interruption sequence and a separate successful repeat. R1518 repeated 2C3E and 29E1 in U/Y and V/Z with the town start moved to Z 1071. Column 13 held the nearest sampled villager distance squared, capped at 65535. No nearer villager was recorded on those presses. All lengths passed. The earlier cause remains unconfirmed. Preserve native dialogue priority.

## Angled storage access

R1526–1527 tested four single-cell dressers from all sides. Short non-opening presses stayed in the hand pose for three extra updates in town. For longer presses a side or rear approach could miss the last step. At the front, 29E1 missed the five-step approach to the handle. The player could be 11.746 game units away from the indoor position at the same update. The generic door 2C6E should keep the player facing the item while the player settles onto the quarter-unit grid.

R1528–1531 established the minimum two-update reach, the normal release tail and the extra lateral step on refused approaches. Classes 23, 24 and 25 move toward the centre over four, seven and five updates after the first two standing updates. Class 24 can take another update to settle at the edge of the allowed range. A separate trial on the west side of 2C3E started with a displaced player and action 109. Exclude it from the controlled comparisons.

R1532–1533 tested the smaller offsets. The room uses a straight path when the squared displacement per remaining update is at most 0.001. The implementation decides once when the drawer takes over. With four steps, a residual of 0.12361 moved linearly while 0.13614 followed the curved path. With five steps, 0.15312 and 0.17014 fell on opposite sides. The seven-step trajectory from 0.19168 was linear.

Run `python tools/compare_drawer_angles.py A B C D U V Y Z` on disposable traces. Use 9,280 updates and the same Pa and Arms format as the tap tests. R1534 and R1536 use 29E0 and 2C6E in A/C and B/D. R1535 and R1537 use 2C3E and 29E1 in U/Y and V/Z. The reference centres are X 240 Z 336 in the house and X 1296 Z 1040 in town. Starting at 425 approach every 180 updates at a depth of 31 and press A after 20. For the regular approaches cycle front, west, rear and east, using lateral offsets 0, 10 and −14 for each of the four press lengths 1, 5, 9 and 17. For the fine approaches tap for two updates from the front at offsets 1/32 to 24/32, then the same distances on the other side. Attempt B at 76 and every 25 updates through 151. Return at 9065, collect at 9090 and stow at 9210.

R1534 and R1536 on 2C6E contained native action 58 or 15 at 11 approaches. Two more had a displaced player at the press. R1538 and R1540 repeated all 192 approaches for the 29E0 and 2C6E pair in fresh profiles, with handler flags in column 2 and nearest villager distance squared in column 13. All repeats passed. The comparator checks the original interruption or displacement at those 13 indices and requires clean repeats, without averaging away errors.

Across all four drawer types there are 384 distinct paired approaches with a successful comparison. This includes 144 non-opening side or rear attempts and 240 front openings. Clips, yaw, drawer state, menu and cue starts agreed. The peak player coordinate difference was 0.0002442 game units over the 150 updates per approach. Each test recovered the furniture and stowed the tool. This checks a single unrotated footprint per drawer class in a controlled open area.

### Instrument reporting retest

R1603 repeated R1015 after [suppressing routine audio notifications](selector.md#audio-diagnostics). Include Pa1603.bin for each profile with the earlier recordings in `compare_world_audio.py --instruments`. The additional 32 attacks take the total across all runs to 276. Pitch and mixed speaker output remain separate checks.
