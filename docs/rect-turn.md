# Two-cell TV turns

In offline EUR Welcome amiibo 1.5 Azahar tests, the flat-screen TV (2D31) rested across the near row of a ranch table (29F0). A turns the loaded table in both scenes. Outdoors L+A selects the TV independently. The house turns the whole table even with L held. Compare the player's clips and the moving actor's yaw directly. For independent turns compare the model path after rotating the indoor displacement around the contacted end. An independent turn leaves the table fixed.

## Results

| Trial | Input and geometry | Turns | Peak XZ error in world units |
|---|---|---:|---:|
| R517 and R518 | Independent, both ends before adjustment | 8 | 0.001045 |
| R519 | Whole table, full circle each way | 8 | 0.0000683 |
| R520 and R521 | Independent, both ends after adjustment | 8 | 0.0000683 |

All paired 100-update windows matched player clips and moving actor yaw. From the first held input, the turn clip ran at +29 through +52. The TV actor's XZ changed at +43 in the house and town. The independent second quarter-turn returns the TV to the near row facing the opposite way. The whole-table second turn carries it to the far row.

The earlier sine approximation sampled twelve evenly spaced angles. Indoor positions fit linear interpolation every 256 yaw units within 0.000018 units on the first R518 turns. The revised quarter wave has 65 constant floats instead of 13, adding 208 bytes of table data. It uses shifts and a mask to select samples. No runtime trigonometry, heap storage or extra actor updates are needed. The host test checks all 16,385 headings including both endpoints. This measures model centres and timing, without a pixel or audio comparison.

In the separate R516 test two mirrored 32-piece layouts used table turns 1 and 3. A paper tiger occupied the far corner behind one end of a powered TV. Turning from the blocked end kept the original poses and never entered the turn clip. Two turns from the free end moved both actor and model from the near row to the side and back. Y returned the TV, leaving 31 pieces. This was an unsaved test before the interpolation change. See [cold starts](cold-table.md) for the separate desktop TV trials.

## Replay

Use independent disposable saves and [the near TV setup](table-pickup.md). Display the table at update 0 and TV at 260. Face north at Z 399 in the house or 1007 in town. Stand at X 240 or 272 in the house and 1296 or 1328 in town. For `inner` use west for right turns and east for left turns. For `outer` swap ends. For `whole` use the same approach as `inner`. Reposition at 520, then 30 updates before each subsequent hold.

Hold A for 80 updates starting at 540 and every 250 updates thereafter. Add L for independent trials. Hold the stick horizontally at +27 through +35. Record 1,000 updates for two independent turns and 1,600 for four whole-table turns. Each row contains 16 little-endian 32-bit words in order. Record item ID, update, pocket 12, TV target yaw, player clip, relative yaw, model X and Z, actor X, TV pointer, actor Z, table yaw, TV state, table pointer, TV yaw and held buttons. Store coordinates as floats.

Run `python tools/compare_rect_turn.py whole HOUSE TOWN` with R519 and repeat with `inner` for R520 and `outer` for R521. Add `--left` for left-turn pairs. R517 and R518 fail the 0.0001-unit threshold on the original build. The checker derives the expected pivot from the input direction and chosen end. It never fits the radius to the recorded outcome.

## Independent rotation through streaming

R1553 placed all 20 two-cell tabletop models on a ranch table, one at a time. In each trial the upper piece turned once, left the active area, returned, completed three more turns, then left and returned again. A five-update tap and Y pickups followed. The house kept both actors present and turned the whole table with L+A. Compare the upper item's travel around its contacted end against the rotated indoor arc, as in R520. The table itself must stay still outdoors.

Both flat-screen models (2D31 and 2DF7) started off after Display, then returned on after the first trip. A turned them off while the indoor TVs turned on. The untouched power field is zero. This left the village factory free to choose an initial state when making a stationary actor. The fix applies the TV's initial flags immediately after creation, before its first model update. It requires class 41, stationary creation and the linked TV virtual table. Only an explicitly saved on state starts on. Pocket throws and the separate monitor path are unchanged. This adds no per-frame work or save data.

### Reproduction

Run `python tools/compare_stream_turn.py A B C D U V Y Z --run 1555` with private trace directories. Use the R519 word layout with word 1 counting continuously, word 3 recording the upper actor's byte at 0x834 and word 5 recording the menu ID, plus bit 8 for the outdoor selector owner and bit 9 for its visible panel. R1553 has only the native menu ID. This earlier trace cannot confirm the custom panel opened.

- Pair A/B, C/D, U/V and Y/Z with the indoor run first. Each column takes every fourth item from ITEMS. The four controls are inner right, inner left, outer right and outer left. Record five trials of 4,100 updates per profile.
- Use the R519 Display inputs and an 80-update L+A hold at 540, 1590, 1840 and 2090, with horizontal input at +27 through +35. Approach the same end 20 updates before each hold. In the village move to (2736,1712) at 700 and 2250. Return to the table at 1100 and 2650. Require both actors absent for the last 200 updates away. Check the returned item against its pre-departure position, heading and state.
- Use a returning player with the record guide already read. Face the same end at 3060, tap A at 3090 and press B for four polls at multiples of 24 between 3300 and 3700. Reposition at 3720 and 3900. Pick up the upper item at 3750, clear the test pocket at 3890 only after successful transfer and collect the table at 3930. No test save is made.

### Results after the TV correction

R1555 completed 80 quarter-turns and 40 returns. Maximum model centre error relative to the expected arc was 0.00006824 game units. All 20 items and tables returned to pockets in order. Player clips, upper state at +0x834, actor phases and yaw agreed during the final interaction and pickups. Byte 0x834 alone does not describe every animation.

The six wide music players opened the selector. The house reported native menu 98 at 3099–3334. The outdoor panel acquired its player at 3096, set its visible flag at 3116 and released both at 3336. The checker verifies these separately. The flags measure different events. The [rendered frame comparison](selector.md#rendered-list-transitions) subsequently isolated the difference between those signals and screen timing. No song was selected.

### Television power replay

R1556 uses `python tools/compare_tv_stream.py 4 5 6 7 8 --run 1556` with the private directories. Each profile takes every fifth item from that reader, starting with a tabletop trial and then four floor trials. Use the R1555 format, with words 5–7 replaced by the two flag bytes at 0x7A2 and 0x7A3 and the actor's virtual table address. Only place the ranch table for the first trial. Display the TV at 260. Leave at 700, 1650 and 2600 and return 400 polls later. Tap A at 1450, 2400 and 3400 for five polls each. Collect the TV at 3750 and the support if present at 3930. Require both flags on the first actor sample and the switch state from the first ready sample. This separates a TV that initializes correctly from a late correction.

All 20 floor-capable class 41 TVs and the five tabletop placements passed, with 75 returns and 75 switches. Each TV came back off before any tap, on after the first tap and off after the second. The third tap switched it on. Y returned each item and each occupied support. These are actor and flag measurements in EUR Welcome amiibo 1.5 Azahar. The recordings do not establish audio, picture timing, wall-mounted TVs or physical console performance.

## One-cell turns after streaming

R1749 used a one-cell support (29E5) with eight upper items. The desktop TV, phonograph, compass, merry-go-round, desk light, toaster and cash register passed. The mixer (2C2A) started off but came back on at update 1105. A at 3090 then stopped the motor instead of starting it. The orientation itself matched.

R1752 repeated this after the motor fix. Use `python tools/compare_stream_turn.py A B C D U V Y Z --run 1752 --single` with private folders. Keep the R1555 timing and fields. Use two 4100-update trials per profile with the SINGLE list in the reader. Approach the same cell for all turns at X 240 Z 399 indoors or X 1296 Z 1007 outdoors. The house rotates the support with its child. Town rotates the child independently. Compare the town child yaw to the house support yaw and require the town support to stay fixed.

All eight pairs passed. The actor and model stayed centred through 32 turns, including the frames between quarter turns. All 16 returns kept heading and state. A and both Y pickups matched the indoor reference with the separate selector timing described above. These eight examples cover both turn directions across the group. This comparison does not cover every one-cell item or every support.

## Motor power on return

R1750 tested class 7. Normal Display and stationary creation have different defaults. The latter started all 14 floor-capable motors on. Besides 2C2A, items 2C3F and 309C should start off. Even a saved off motor could initialize on and spend several updates coasting down. R1751 sets both native switch flags during stationary creation before the first update. It requires the linked motor table and method, skips wall items, respects saved overrides and uses the measured defaults for untouched pieces. Existing saves need no conversion. There is no extra per-frame work.

Run `python tools/compare_motor_stream.py local`. The reader uses the R1322–32 [floor index](floor-catalog.csv) to check each initial state independently in both scenes. Use R1556 timing with two 4100-update trials in each of A B C D U V Y Z. Use the reader's ITEMS order, the first eight then the second eight. Put the first three items on 29E5 and the others on the ground. Store the actor's method at vtable offset 0x98 in trace word 11 (zero-based). The two wall-only controls 2D71 and 2D75 follow the ordinary ground drop and pickup route.

All 42 returns and 42 switches passed in EUR WA Azahar. The checker requires both switch bits from the first actor sample, the expected state from readiness, ten coast-down updates only when switching off, and the pocket transfers. This measures distance streaming. A separate cold-save and cartridge check is still needed for the three initially idle motors.
