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
