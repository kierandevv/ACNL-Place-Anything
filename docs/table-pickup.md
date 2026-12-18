# Picking up furniture across a table

Press Y facing the table. A reachable item on the near edge takes priority over an item behind it. If the near edge is empty, the player can reach across the same table. After the last item has gone, Y can pick up the table itself. No plugin menu or modifier is needed.

## Selection

The [game's search](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr.cpp#L557-L585) has a fifth probe on the upper layer two cells ahead. R479 placed a paper tiger on either end of an exotic table. The house picked up the tiger from the opposite end with clip 167. Outdoors the first occupied floor cell selected the loaded table and blocked the pickup. R480 reproduced this on a 2×2 table with a second item diagonally in front of the player.

The outdoor search now keeps the front support while finishing the [four near probes](wide.md#near-pickup-search). Looking for a child also reports whether the table carries anything, in the same scan. A loaded base cannot take precedence over a nearby child. Only when the near probes fail, project the front direction one more cell and look on the same support. No new furniture slots or save fields are needed.

The upper reach is 49.6 units for near cells and 81.6 for the distant cell. R483 tested a 79-unit forward separation with a 16-unit lateral offset. The near cell is just outside its radius, yet the far one is within reach. Test these independently. R484's east approach moved about 0.11 units across a tile boundary before Y. The west side passed. R487 moved the east setup one tile west and both passed. Never round the measured player position to force a passing start.

## Animation and sound timing

| Action | Player clip | Pocket transfer | First reduced scale | Actor gone | Idle clip |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pick up table | 37 | +1 | +1 | +8 | +28 |
| Pick up near item | 166 | +4 | +4 | +11 | +32 |
| Reach across table | 167 | +4 | +4 | +11 | +32 |

Offsets are updates from the Y press in the isolated European Welcome amiibo 1.5 tests. The player clip first appears at +2. The expected clip travels with the pending pickup and the pocket rustle cue. A different clip cancels the pending transfer. Both tabletop clips use the upper timing for the rustle. Sound dispatch timing has host tests. The new runs measured motion and inventory, without an audible mix comparison.

R481 matched pocket timing but the tabletop model started shrinking at +5. The parent had already updated the child on the transfer tick. For a linked child entering state 6 at full scale, call the native shrink update at 0x571A18 once on transfer. The parent continues the remaining updates. R482 matched the seven samples from 6/7 through zero. Keep the attachment until removal.

## Facing the item

R485–487 showed a difference even when player clips, inventory and scale agreed. The house turned toward the model centre while outdoor action 196 held the initial direction. On wide furniture the actor pivot can be a different tile. Take the centre from the model matrix before retirement, calculate the heading with the game's angle conversion and retain the target and current heading through the pickup. Each update closes one ninth of the remaining shortest arc with a minimum of 256 angle units, stopping at the target.

R488 used the live yaw as the starting value for each update. [Action 196](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Ac/dAcPlayerAction.cpp#L15777-L15794) independently steers toward a quantized angle. Storing the full heading separately avoids that correction. Stop on a different player, scene, action or clip. Carry the final heading through the normal transition to idle. No pointer to the removed model is needed.

## Repeating the comparisons

[Results by layout](table-pickup.csv) cover 12 paired pickups across six setups. The reader checks input, clip, inventory and actor presence across 100 updates per pickup, plus equal player headings. All seven scale samples agreed in the ten pickups with scale telemetry. The two empty-table pickups after the flat-screen TV had actor presence and inventory telemetry only for the disappearing model, alongside the player measurements.

Use `python tools/compare_table_pickup.py` with each of the six flags below followed by a house file and a town file. Use the [movement row format](reach.md), one file per scene and layout. Keep the tick counter running between items. Record the current item in word 0, pocket 12 in word 2, the tracked actor in word 9 and the second actor in word 13. Word 14 holds the scale at actor +0x2EC as float bits. Word 8 must be zero during the pickup. Keep private traces out of the repository.

- `--direct` and `--diagonal` use R489. Place 29F0, a paper tiger on the far left and a desktop TV on the near left or near right. Face north from the left column. Press Y at 792, 922 and 1052. Track the TV, tiger and table in columns 9, 13 and 9 respectively. Log the scale of the item being picked up. Record 1,200 updates.
- `--near` and `--far` use the R486 house and R490 town. Place a flat-screen TV across the near or far row of 29F0. Press Y at 532 and 662. Column 9 tracks the TV and 13 the table. Log TV scale. Record 800 updates.
- `--east` and `--west` use the R487 house and R491 town. On 29E4, place the paper tiger at the opposite end. Stand 79 units east or west of the tiger and 16 units north, facing along the table. Press Y at 532. Track the tiger and table in columns 9 and 13 and log tiger scale. Record 800 updates.

Each setup uses in-game Display from pocket 12, waiting 260 updates between placements. The disposable driver empties that pocket between successful pickups to reuse it. There is no save operation. Use house X 240 Z 368 and town X 1296 Z 976 for the starting placement, except X 1264 for the east approach in town. Hold Y for four input polls. A failed comparison is not a reason to remove the ownership or collision checks.

These tests cover two table sizes in one orientation. The later [loaded table tests](pickup-priority.md) cover parent rotation, streaming, blocked corners and full pockets. The [cold reload tests](cold-table.md) cover independent TV slides and turns on a rotated table. Physical 3DS verification remains open.

## Turning before the player model update

R1220–22 found that action 196 could report the right final angle while the hands followed a different path. Action 196 applies its own turn toward an eight-bit direction before drawing the player. The previous correction ran after the skeleton had already used that direction. For the local call to TurnTo in UpdateAnimation (EUR WA 678438), use the tracked pickup's full target with divisor 9 and minimum step 256. All other calls pass the supplied values. The remote branch is unchanged. Clear ownership on another player, action, clip or room. The new call and destination 6542F4 are guarded. The callback replaces the previous end-of-update yaw calculation.

R1223–25 used the live hand bones because the cached left hand can refer to an earlier tool or actor position. The diagnostic uses PlayerModel at player +1B4, hand indices at +258 and +25C and GetBonePosition at 70A7B0. These are diagnostic reads only. In model space the village bends around the X axis. Compare each hand's lateral distance from the player and the 3D distance between hands. These quantities survive the bend. They do not measure the gap between fingers and a particular model's surface.

### Reproduction

Run `python tools/compare_pickup_pose.py A B C D U V Y Z 0 1 2 3` with private trace directories in that order. Each trace has eight 900-update trials. The 16 words are item, update, pocket 12, player yaw, clip, player XYZ, actor state, actor pointer and XYZ of each hand. Read the joints from updates 510 through 754. Keep the captures private. The lateral offsets are 0, 6, −6, 12, −12, 14, −14 and 0. Display the panel or table at 0 when needed, display the test item at 260, return to the chosen position at 520 and 635, and press Y at 675. On wall trials tap A at 560. At 758 clear the test pocket before the second pickup at 795.

Use R1223 A, 1, C and D for indoor wall references. An unrelated clip 28 interrupted B, so use its complete repeat in profile 1. R1226–27 cover floor and near tabletop televisions and R1228 covers the wall trial. These first runs use the same input times. R1229 and R1230 wait for idle before continuing the comparison clock at 493. That extra wait belongs to the test only.

R1229–30 matched the same starting idle phase by extending only the diagnostic wait while clip 26 was active. Each repeat used the same 32 approaches per group. For the original timing, compare the first four frames of blending separately. The largest initial difference in either lateral reach or hand separation was 0.1751 units for the mounted group and 0.3252 for the floor and table group. After blending, and across the full aligned repeats, it was below 0.0007. Facing, clip, pocket and position checks include the blend.

R1231 repeated 32 approaches from four sides of the simple panel and glass partition at lateral offsets +6 and −14. The reference direction is north, with successive quarter turns applied to the input and expected angle. R1232–33 used a non-wall diagnostic on the ranch table, placing the desktop and flat-screen TVs from the opposite side for 16 far pickups and from the front for 16 near pickups. The maximum joint difference was 0.000572. All 32 reached the correct pocket with clips 166 or 167.

R1234 opened pockets with X at 15 and closed with B at 210, without selecting furniture. Clip 12 resumed at 233 indoors in 20 trials and at 235 or 236 outdoors in 20 trials. The difference exists without Display. Leave the native menu timing unchanged. No player pose is forced to align these idle phases in normal play.

## Near and far pickup sound

R1286 used a desktop TV (2F28) and flat-screen TV (2DF7) on the ranch table. Each ran near, far, near, far in both scenes. The diagnostic pressed Y at 675 on each 900-update trial, with the same wait at update 493 used for the hand comparison. Every trial showed clip 166 or 167 at +2, the exact TV in pocket 12 and furniture cue 01000951 at +4, then a single player cue 01000557 at +23. The support remained in place.

We also checked the mixed output. Capture muted Azahar at 32,728 Hz stereo with lossless signed 16-bit samples. Run `python tools/compare_far_pickup.py captures U V Y Z` with private a1286U.pcm through a1286Z.pcm and trace directories in that order. U and V are indoor. U and Y use the desktop model. The 16 words are item, update, pocket 12, input, clip, fields 784 and 834, two model cues, model and support pointers, four player cues and the low system tick word.

The reader compares the short shrink chirp and the broadband pocket rustle with the first indoor far pickup on the flat-screen TV. Each cue has a separate 1.5-second search and a control window three seconds earlier. Outdoor far-pickup spectral similarities were 0.982–0.992 for shrink and 0.991–0.993 for rustle. The respective template gains were 0.982–1.002 and 0.972–0.993. All 16 rustles scored at least 0.958. Four indoor shrink windows had more interference, with similarities as low as 0.581. All control gains were below 0.46. These are comparisons against one mixed recording. They establish audible cue presence and timing, with no claim of identical waveforms or physical speaker levels.
