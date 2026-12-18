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
