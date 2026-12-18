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
