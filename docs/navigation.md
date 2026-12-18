# Dense villager navigation

## What changes during play

Leave a continuous walking lane. A one-tile aisle can work on clear, level ground. A villager close to the edge of the next tile can block a push or turn. Wait for them to pass and try again. A sealed enclosure has no usable exit.

The game still owns walking, collision, animation and the requested destination. Ordinary outdoor walks can take temporary detours. Special scripts, doors, events and interactions that bypass this walk routine need separate checks.

- **Slides and turns.** The layout changes to its destination at the start of the animation. Previously the old tile became available too early. Keep the rectangle covering the old and new footprints blocked until the actor leaves native states 3–5. A turn uses the same rectangle for admission and steering.
- **Pickup.** Keep the floor footprint through state 6 even when the actor has left the active list. The last piece in town receives the same protection. A tabletop item adds no extra obstacle.
- **Clearance.** Read current villager positions once per footprint check. Apply the same 15.5 world units of clearance used by walking collision, including the player's retreat tile for a pull. Do not retain pointers into the villager list.
- **Route changes.** Invalidate cached directions at both ends of a move or shrink. Skip an unnecessary return to the centre when the villager is already aligned within half a unit of the next leg. A room reset drops the temporary bounds.

## Search budget

Clear paths skip the search and terrain checks. Start a blocked walk with a 15 × 15 search. When that window clips a route, a 35 × 35 fallback can reach around longer rows. A far goal can also extend from a boundary. Check ground and height along candidate paths and reuse results during replanning. An occupied goal can end the walk at a nearby reachable tile.

One packed node per tile holds the terrain status and the direction back to its parent. The queue doubles as the reverse path. Each of 16 routes stores up to 21 turns or endpoints plus a starting centre. If the route is longer, resume with the wider search at the last cached turn. Reverting to the smaller window there caused a loop in a winding host test. The shared search and routes stay under 5 KiB by compile-time assertion. The temporary move and pickup bounds are separate fixed fields. There is no new heap allocation or save format.

## Azahar comparison

Muted, isolated European Welcome amiibo 1.5 profiles with the Hardware32 override. The test driver chose a live walking villager, checked membership in the NPC list, set the starting position once per case and requested a native walk. It simulated grip, stick and pickup inputs. The native schedule could resume after arrival. Driver controls, temporary layout substitutions and trace collection are absent from distributed plugins.

The initial layout had four rows at Z 25, 27, 29 and 31, each spanning X 37–40 and 43–46. The New profile moved a cushion at (40,31). The Old profile substituted a two-tile alpine dresser in memory. Both started with 32 active actors. The first control used (44,30), which contained a native town item. The scored control ends at (42,30).

| R332 first run | New, cushion | Old, dresser |
|---|---:|---:|
| Direct aisle | 165 | 165 |
| Cross an occupied row | 211 | 215 |
| Push into walking lane | 374 | 373 |
| Pull out of lane | 191 | 217 |
| Turn | 138 | 361 |
| Reverse turn | 166 | 327, turn blocked |
| Pickup during approach | 246 | 248 |
| Direct walk through former footprint | 84 | 84 |

Values are movement updates to the first arrival signal within four world units of the requested goal. Each case sampled 600 updates. Slide revisions occurred at 41 and 64, accepted turns at 35 and 50, pickup at 61 and 68. At 61 the item was in the pocket and 31 actors remained. The last walk crossed (40,31) along X 1296. Median emulated interval was 33.426 ms and maximum 34.197 ms across the within-case samples. These timings include instrumentation and do not measure physical hardware.

R327 had already aimed across the old tile at the start of the pull. R328 held the detour through motion. In R330 a near-edge approach prevented a push before the villager entered the tile. In R331 the dresser turned back successfully with clearance. In R332 the villager reached X 1358.3 on update 34, within the swept edge at X 1344 plus 15.5. The turn was refused, orientation stayed unchanged and the walk continued. In the R332 repeat the villager was at X 1360.7 on update 34. The same reverse turn succeeded, the villager arrived at update 225 and the reopened lane again took 84 updates. An intervening boot produced no walking samples and is excluded.

A separate 32-actor test put 15 pieces across X 32–46 at Z 29. The requested walk ran from (39,30) to (39,28). R329 ended it on update 1 at the starting point. R332 routed around the end and reached the original goal at update 600. Host tests additionally cover 32-cell barriers on both axes, a sealed barrier, sub-tile margins, route invalidation and a staircase exceeding the turn cache.

## Physical follow-up

Start with the default cap. Repeat the aisle, dresser turn, pull and pickup near a walking villager. Confirm that the blocked move succeeds after the villager leaves and that the reopened tile can be crossed. Repeat after a building visit and streaming out and back. Check spontaneous schedules, conversations, special events and sustained frame times separately on console. Record the town location, model, build, active limit and direction for any stall.

## Walking across a seat exit

A check when the player starts to stand can miss a villager arriving during the animation. R1646 placed the walking villager one tile to the side at update 650 and aimed across the landing. The player finished standing on target but could slide afterwards without input. On the massage recliner X changed from 1296 to 1270.2 by update 730. R1647 started the walk two tiles away at 610 and reproduced the push on approaches already in progress.

Reserve one cell for ordinary walking routes after a successful exit check. Reuse the existing route workspace and invalidate cached directions when the reservation starts and ends. Hold it through actions 125 and 126 and idle action 6 on the landing tile. Release on movement, other actions, room reset or the last active piece leaving. There is no change to the saved layout. In R1649 and R1650 the first implementation missed the last pickup because listener updates had stopped. The checker rejects all six stale reservations from R1649.

### Azahar verification

R1651 and R1652 repeated the two schedules in eight isolated EUR WA profiles each. Pair opposite approaches on the ranch chair, polka-dot stool, massage recliner and space captain's seat. Request an exit at 650, retry at 740 if seated, reposition for pickup at 835 and press Y at 855. The driver placed a villager once, then supplied a temporary crossing goal on native walk updates through 737. Native movement, collision and scheduling continued.

| Run | Moving during first successful stand at 651 | Minimum separation | Largest idle displacement through 834 |
|---|---:|---:|---:|
| R1651 | 6 | 31.250 | 0.293 |
| R1652 | 3 | 33.609 | 0.000 |

Only count an active walk with an updated target and at least one unit of net movement during the stand. Five more initial exits succeeded without meeting that movement threshold. In R1652 C the player stood on retry. In D the walker stopped at X 1323.91, Z 1008.28, still within the 31.5-unit margin on both axes. Both attempts played refusal 127. Y left the occupied stool in place. All 15 successful exits ended in pickup and cleared the reservation by update 857.

Use the [seat trace checker](floor-sweep.md#villagers-in-the-way) with the same profile order. In these two runs word 5 is the landing reservation width, 6 counts redirected goals, 7 and 10 are villager X and Z as float bits and 8 identifies the villager. The earlier 76 house and town pairs are historical controls. These tests do not establish behaviour for scripted movement or another resident sharing a seat.
