# Wide furniture and decoration state

These are offline EUR Welcome amiibo 1.5 measurements on disposable Azahar profiles. The player uses Display in pocket 12, then A and Y. The plugin does not need a menu for these interactions.

## Choosing the point to reach

The actor position can be one end of a TV at one instant and the other end after the player walks around it. R447 also showed that the player does not slide toward a single central point on the bonfire. A ten-unit offset from its middle remained unchanged. With a 22-unit offset the player moved toward the nearer end tile, leaving 18.716 units at the start of warming.

For an ordinary floor reach, project the player position onto the rectangle connecting the outer tile centres of the current rotated footprint. Use that displacement in the facing direction for reach distance. Only correct the lateral component beyond an end centre. This also handles a one-cell footprint, where the rectangle reduces to a point. The placement registry already records the bounds, so the calculation takes constant time and needs no extra table, allocation or model. A child on a table still has its own interaction point. Seats, beds, storage and special dialogue keep their separate approaches.

## Four-sided tests

R448 ran into a town obstruction at the northeast corner of the square items. R449 moved the placement two tiles south and checked the bonfire, 2B08, 2BEE, 2E58, 2A5F, fireplace, 2AB7 and 2B45. In 224 paired approaches all player clips, facing angles, actor states and instrument note starts matched. Peak coordinate error was 0.000107. The two instruments each sounded seven times in the front tests and stayed quiet on the other sides. This checks the onset of the voice only.

R450 and R451 showed why an empty approach tile is important. Existing furnishings in the copied house displaced the player during the reach. For subsequent large tests use Y to pick up interfering pieces in the temporary room before starting measurements. No test room edits are saved. A failed comparison is never a reason to bypass terrain, storage or collision checks in the plugin.

[Combined results](wide.csv) include four two-cell, four four-cell, all six six-cell and all twenty nine-cell floor candidates in this catalogue. Across 952 paired taps, 936 had the reach clip two updates after the press in each scene. The other 16 were on two-cell items. All 147,560 paired updates agreed on clips, facing and the sampled actor byte. Maximum player displacement difference was 0.000107 units. The state column cannot establish a visible effect or the final state of a sequence longer than the 155-update window.

R453 and R455 supplied the large models. The original R453 house run on 303A entered player action 42 with clip 28 during the test. R455 repeated 303A cleanly. On 3032 and 303C in R455, the same action started before the first tap and lasted 451 updates. R457 recovered 3032, but house action 42 interrupted 303C again after tap 17 (zero based), changing the facing on approaches 18 and 19. R458 delayed setup by 180 updates and recovered 303C. The source of that action remains unknown. These interruptions are excluded from the idle comparisons and need a separate interruption test.

### Reproduction

Run `python tools/compare_wide.py --catalog Item.bin --house house.bin --town town.bin` on the [reach capture format](reach.md#capture-and-replay). Supply multiple files after each scene argument for combined results. The reader uses the item dimensions and original target cell, independent of any mid-test pivot change. Use target X 240, Z 368 in the house and X 1296, Z 1008 outdoors. For a two-tile-wide piece the centre lies 16 units east of that cell. Move the centre north by 16 units per additional row.

Collect 5,980 updates per item. At tick 260 and every 200 updates thereafter stand 31 units beyond the outside tile centre. At each offset approach from front, back, left and right. Use the offsets in `compare_wide.contact`. Press A for five polls beginning 12 updates after repositioning. Compare 155 updates starting with the press. Return to the placement approach at 5,860, then press Y at 5,878. Use `--require-large` to check coverage of every six- and nine-cell floor candidate. For a documented invalid first attempt, `--repeat ID` excludes that first pair and requires a second complete pair. Unexplained duplicates fail validation.

For the table, supply paired R449, R453 and R455 files followed by R457 for 3032 and R458 for 303C. Use `--repeat 303A --repeat 3032 --repeat 303C --require-large`. The interrupted 303C pair from R457 is outside this input set.

## Moving from either end

[Movement results](wide-movement.csv) cover 2A5F, 2C44, 2C1A and 2B08. Each end had a push, pull and both turns. Across 32 paired movements the player clip and yaw, actor phase, switch byte and final orientation agreed. Peak errors were 0.000061 units for the player and 0.000031 for furniture. Six- and nine-cell drags remain untested here.

Use the [movement procedure](reach.md) with `--catalog Item.bin --end west` or `--end east` in compare_drag.py. Approach facing north at X minus 10 or plus 42 relative to the target tile. Reverse the two turn directions on the west end. Compare R454 house and town for west. For east, compare R454 house against R456 town at X 1296, Z 976. Both R454 and the R456 control at Z 1008 stalled on 2A5F. The control reported 65542 on the pull, meaning the player retreat failed the ground check. The driver then tried to pick up at the expected return position and could not advance. The terrain check stays enabled.

## Static decorations

In R426 the internal state at actor +0x834 changed indoors on 29E5. The outdoor filter had skipped the entire interaction. R450 reproduced this with a six-cell sandbox. The plugin now lets the validated native method change a decoration's live state and returns before writing a power setting, marking the layout dirty or reporting a powered switch. A saved power restoration cannot replay these transient changes.

R452 compared eleven decorations including 29E5 and garden gnome 2B2B with exotic lamp 29E6. Each received two taps from each side. All clips, facing and actor state changes matched and all items returned to pockets. The eleven decorations retained zero in the outdoor power field throughout. The lamp recorded both saved settings. To repeat, use the single-cell reach procedure and record one plus the tracked layout power in column 14, with zero indicating no matching record. Do not use that column for instrument notes in this trial. This test does not establish that a static model should have a visible light.
