# Pickup priority and loaded tables

All results below are from isolated, offline EUR Welcome amiibo 1.5 sessions in Azahar. They use in-game Display, movement and Y pickup. The test drivers reposition the player and refill a test pocket in memory. These trials never save the town.

## Which item does Y take?

The [priority results](pickup-priority.csv) show the first response to Y. Furniture directly ahead gets the first chance. Before trying a second furniture candidate the house checks for an ordinary item at a point 12 units in front of the player. That point can still be in the player's own tile. See the [house search](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr.cpp#L557-L611) and the [field pickup routine](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Ac/dAcPlayerAction.cpp#L4760-L4796).

R494's menu selection did not drop the second furniture item indoors, so it was unsuitable for comparison. R496 used fruit 2001. With the player facing north 31 units south of the target row, fruit on the player's tile won indoors. Outdoors the mod incorrectly picked up diagonal furniture 2A6C. R498 put fruit on the target row. At depth 31, the same furniture should win. At depth 26, Y should pick up the fruit. The previous whole-tile test blocked the first case.

Use the game's forward-position routine at EUR WA 0x7635C0 and unit conversion at 0x316FAC. Test clearance once, only when a later furniture candidate could intercept Y. Return to the normal field path if that projected spot is occupied. The game owns the dropped item throughout. R500 and R501 matched the house in both directions and on both sides of the boundary. In R501, the second press at depth 26 collected the remaining item.

### Blocked corners

R502 kept the same table, player and target for both tests. A 2×2 ranch table occupied the cell ahead and held a paper tiger at its far right. Y could reach the furniture diagonally left through the open side. Adding 2ED6 in the cell immediately left of the player closed the second route. Neither scene removed anything. This exercises the native reach test. It does not resolve the two [forced collision differences](wide.md#near-pickup-search).

### Full pockets

R505 retained the far item correctly, but outdoors only the plugin notification appeared. The house starts player action 41 with SysPlayer message 24. The plugin now requests the same localized message at the model centre, adding 20 units of height for floor items. The normal notification remains available if the game refuses the request. The check runs before animation, shrink or inventory transfer. A later ownership conflict still cancels the pickup.

R506 tested the far edge from either end of 29E4. R510 repeated the refusal with 2BA3 diagonally ahead on the ground. All four comparisons entered action 41 one update after Y and returned to idle at +140 with the same dismissal inputs. The actor stayed idle and pocket 12 remained occupied. Freeing one pocket and retrying Y returned 2BA3 using clip 167 on the table and 37 on the floor. These traces verify action timing and item ownership. Message selection was checked against the game call site, without comparing rendered translations.

## Turning a loaded table

R495 showed that picking up the items in the expected order was insufficient evidence. In R497 the TV model followed the rotating tabletop, but its live actor kept the previous angle. R499 corrected the angle. R504 then showed that the TV's live X and Z still referred to its old position until it streamed out and back. The recorded layout already contained the rotated cells.

On the first idle update after a move, the plugin checks the parent's native child count, visits active upper items belonging to that record and verifies the native parent link. It copies the centre of the rotated footprint into current and previous XZ and updates world yaw. The parent still controls the animated model throughout the turn. This adds no per-frame search at rest, actor capacity or save fields.

[Rotation results](rotated-table.csv) cover one turn in each direction with desktop TV 2F28 and paper tiger 2BA3 on 29F0. The TV's heading changed at +41 in both scenes. Its sampled matrix axes matched and peak centre error was 0.000107 units. Turning left brought the TV first, then the tiger, both on the far edge. Turning right put the tiger first, then the TV, both on the near edge. Both sequences ended with the empty table. The six pickups also matched after streaming both children out and back. This is a live streaming test. The separate [cold reload trials](cold-table.md) verify both directions after saving and restarting.

## Reproduction

Use the 16-word movement format described in [reach](reach.md), with the overrides below. All times are zero-based input updates. Reader arguments are paths to private captures. The readers reject partial windows.

- Run `tools/compare_pickup_priority.py` with a house and town file for each flag. For `--feet-left` and `--feet-right` use R496 and R500. For `--edge` and `--close` use R498 and R501. Record 800 updates. Word 13 tracks the diagonal actor. Word 14 is the fruit mask for a 5×5 square scanned by rows about the front cell. Display at 0 and drop fruit at 260. Press Y at 532 and, for the latter two tests, again at 662 after emptying pocket 12.
- For `--open` and `--closed` use R502. Display the table, tiger and 2A6C at 260-update intervals, adding 2ED6 at 780 for closed. Press Y at 1052 and record 1280 updates. Use word 0 for the four presence bits and words 6–15 for the XZ pairs of table, tiger, player, target and obstacle.
- For both `--full-top-east` and `--full-top-west` use R506. For both `--full-floor-east` and `--full-floor-west` use R510. Fill empty pockets at 519, press Y at 532, press B for four polls every 50 updates from 610 through 1010, empty pocket 12 at 1100 and retry Y at 1122. Record 1320 updates. Use word 13 for the support and 14 for the first halfword of the active player action data.
- Run `tools/compare_turn_pickup.py` with four files per direction (`--left` and `--right`). Use R499 house and R508 town for the model, R495 house and R509 town for pickups. Record 1400 updates. Start the tiger on the back left and TV on the front left. Hold A from 792 through 865, with the indicated stick input at 817–825. Press Y at 992, 1122 and 1252, reusing pocket 12. For model traces use words 3, 5 and 14 for target, relative and world yaw, 6–7 for matrix centre, and 8, 10, 11 for the XZ matrix axes. For pickup traces use the [table pickup fields](table-pickup.md), with TV in word 9, tiger in 13 and the empty table in 9 for the last pickup.
- Add `--stream` with R507 left and right town files. At 980 move to X 2736 Z 1712 and return at 1380. Delay the three pickups by 800 updates. The 2200-update recording must show both children absent, restored and settled before comparing the same Y windows against the house.
