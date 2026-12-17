# Storage, launchers and furniture sound

Azahar, EUR Welcome amiibo 1.5, isolated copies of a 32-piece town. Count the first sampled update of the A tap as 1. The [Display audit](display.md) describes input and pocket checks. This pass reuses its indoor references. It does not rerun all 97 groups.

## Storage

Before this change every outdoor dresser opened menu 0x3D on update 21. The outdoor map fade was part of the delay. The house uses different opening times for each type of drawer.

| Class | Items (hex) | House first menu | Town first menu | Both clear |
|---|---|---:|---:|---:|
| 23 | 29E0, 29EB, 29F6, 2A38 | 19 | 19 | 90 |
| 24 | 2C3E | 25 | 25 | 90 |
| 25 | 29E1 | 21 | 21 | 90 |
| 26 | 2C6E | 30 | 30 | 90 |

R359–364 isolated the delay. Requesting storage during the reach could fail. Dismissing the map on release opened the short drawer two updates early. For class 23 the plugin now asks the map to close only after storage accepts the request and the map request byte is idle. Class 25 retains its normal path. Classes 24 and 26 wait for drawer age 16 and 21 respectively, then check the actor and menu again. The game owns the menu throughout.

R372 repeated the front, rear and two side approaches in both New and Old 3DS emulation. All 56 player clip and menu traces matched R340 over 155 updates per approach. Only the front opened storage. Closing at 90 reflects the scripted B input. The actor state at +0x834 still enters the open and settled states one update later outdoors. This comparison measures menu IDs and player clips, not every rendered drawer pose. The [combined CSV](display-audit.csv) includes one outdoor set to avoid double counting.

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

R369 sampled the [mixer values](mix.csv) in a town and a house. Start each case 31 units south of the pivot. The motor (2C3F) had full gain and zero pan. Moving 48 units left or right gave 0.94551 gain and opposite pan of magnitude 0.13333 in both scenes. The instrument (2AB7) and TV (2F28) also reached full gain. A rear wall constrained the house camera at tick 655. During storage (29E0, tick 2090), distance gain matched but the town fade reduced final gain to 0.787 versus 1 indoors. At tick 2100 the gains were 0.739 and 0.976. Both returned to 1 by tick 2170. Boosting all effects would also boost sounds outside this fade.

The synchronized Azahar stereo captures cover about 120 seconds per scene at 32,728 Hz. With the whole soundtrack included, town RMS was −23.54 / −24.45 dBFS and house RMS was −26.95 / −27.43 dBFS. Neither capture reached full scale. These are mixed levels including ambient audio and music. They cannot establish isolated cue loudness or physical speaker output.

## Regression checks

R371 ran six leave-and-return cycles per emulated model. Each cycle streamed all 32 actors out and restored all 32 with alternating lamp state. The final away sample retained 32 backed records. After shutdown all three test profiles matched the original inventory, dresser and layout files with no pending write. Physical 3DS playback and other game regions remain unverified.
