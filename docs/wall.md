# Wall mounting experiments

The normal build still rejects wall items. Experimental profiles use a disposable EUR Welcome amiibo 1.5 town in Azahar. Only the dedicated cold-boot profiles save. The player's inventory path remains **Pockets → furniture → Display**. Any support must be a real placed object. A mount needs a free spot, its own dresser reservation and a verified way to remove it before the support.

Build with `./build.ps1 -WallTrial` for a separate `local/WallTrial.3gx`. Use a disposable offline Azahar profile with a copy of both the town and its matching Outdoor files. Keep your normal plugin and save together in their original profile. To stop testing, return to that profile. Do not take a wall layout back to a build that lacks mount support.

## Why the shelf disappeared

The [original partition experiment](engine.md#catalog-and-wall-placement) created an exotic wall shelf 29E9 but could not show it outside. R1165 measured its source transform at the model callback before applying the village curve.

| Scene | Actor X, Y, Z | Model X, Y, Z | Ground height |
|---|---|---|---|
| House at the back wall | 240, 0, 208 | 240, 80, 224 | 0 |
| Town | 1296, 0, 976 | 1296, 80, 992 | 112 |

Both actors reached state 2 and continued updating. The shelf model origin was 32 units underground in town. The indoor X/Z tile scan found the back wall at row 6, columns 5–10, with wall code 3. Front was row 13, code 1. The side walls were at columns 4 and 11. There was no corresponding house wall in the outdoor scene.

R1166 compared four outdoor placements with an exhibit partition 2CD4 one row behind the shelf. The unmodified shelf remained invisible. Adding the ground height made the shelf visible above the partition. Moving the origin to the middle of the partition and using heights 48 and 32 above ground put it near the top edge and over the picture respectively. These are rendering probes. They do not supply physical support, move collision, relocate sound sources or make the mount safe to save.

## Coverage and next checks

The 119 wall candidates have two mounting groups in Item.bin byte 25. Group 4 has 84 single-cell and 15 double-cell entries. Group 5 has five single-cell and 15 double-cell entries. The measurements below cover both groups. Check all four rotations, player clearance, interactions, pickup order and ownership through a cold reload. Keep wide items off narrow supports.

## Simple panel

R1167 placed the simple panel 2FE3 and the exotic wall shelf in the same cell. The panel owns the floor reservation. The test links the shelf to the panel record, without invoking the native tabletop parent path. Heights 48, 40, 32 and 28 relative to ground were visible. At 48 the top of the shelf was close to the trim. At 28 it was near the bottom half. R1168 used height 36 and moved the model origin from 16 to three units in front of the panel centre. The shelf faced the player at placement in all four directions. The rear view showed the plain back and the side views showed a thin shelf against the panel. Y returned the shelf first, then the panel, on all four runs. The probe used a floor pickup clip and fixed pose offsets. Movement and save safety are still open.

Use the panel at X 1296 Z 976. Start 31 units away facing the cell. Display the panel at 0 and shelf at 300 using pocket 12, confirming at +120. Step away at 610, inspect at 750, return at 810, press Y at 850, clear pocket 12 at 980 and press Y at 1020. A through D approach from south, east, north and west. Inspect the transforms before correction, then the rendered result. Never allow the diagnostic driver to save.

## Choosing a support and using the native attachment

R1169–70 surveyed all 119 models and repeated one case. A render correction alone was insufficient. Wide models clipped into the tile screen (2FEF). R1172 compared 16 supports with the wall TV and selected the glass partition (2F3C) for the wide group. Use the simple panel (2FE3) for the other 89. Stand facing the panel's front and use Display again with the wall item. Bare ground, a mismatched support or a different orientation should be refused. Only one mount fits. Move the support and mounted piece together. Y takes down the mounted item before it takes the panel.

R1171 and R1173 used an upper-layer actor with a real parent index at +60C and one child on the panel at +62C. The attachment already includes terrain height. Group 4 starts 80 units above the support origin, group 5 starts 48 above. Both are 16 units forward. Adjust the local vertical and forward offsets at +614 and +618 to finish 36 above and 3 forward on the simple panel or 32 above and 6 forward on glass. R1173 verified the shelf in all four directions. The parent count cleared before the second pickup.

R1174–75 checked 120 native placements including one repeat. Start at X 1296 Z 1007 facing north. Select pocket index 12 at update 65, confirm Display at 120, repeat 260 updates later, step aside at 520 and capture at 595. Return at 635. Y at 675 returned the mount at 679. After clearing the test pocket at 758, Y at 795 returned the panel at 796. Each trial lasts 900 updates. The validator checks model updates, pivots, attachment and pickup order. Frame file size checks do not establish visual parity.

R1176–77 pushed and pulled eight pairs with the trial placement code. The shelf and lamp completed all four turns with the simple panel. The wide TV and map followed the glass partition on two right turns in R1177. Other wide attempts did not turn. Check player clearance at both ends before treating these refusals as correct. Both pieces could be picked up in order in all eight runs.

## Cold starts

R1178–80 used four new copies of the private town. First place a panel and mount using pocket indices 12 and 13. Press A, save normally, restart Azahar, press A again and save. Restart again and pick up both pieces. The shelf, wall TV, lamp and world map kept their reservations. The TV and lamp switched saved power states. All four restored models were too high and too far forward. On ground at 112 the shelf returned at Y 192 instead of 148 and the TV at 160 instead of 144. A correct layout and parent link alone miss this regression.

R1182–85 repeated placement and three cold starts per town with the fix. During a pocket throw the actor accepts the offset immediately. On restore, set the two offsets to their target values after validating the parent and child link in the existing startup check. This avoids accumulating corrections on repeated updates. The four pivots matched before and after both loaded restarts. The TV saved power 2 then 1 and the lamp saved 1 then 2. The shelf and map saved 0 both times. After both pickups the last restart showed no actors or placements. All four inventories matched their R1180 baselines. Building and player checksums passed throughout.

R1186–87 varied the approach for the third wide turn. With both a TV and a map, face north at (1296, 1007) for the first two right turns. Move to (1264, 1007) for the other two. All four turns worked, ending two cells west of the original anchor as the pivot changed. Both items returned in order. This verifies a route through all orientations, without establishing indoor parity for every approach.

Run `python tools/compare_wall_mounts.py Item.bin A B C D U V Y Z --cold 0 1 2 3 --saves snapshots` with the actual private trace directories in place of the profile names. Snapshots contain the town and both layout slots under profile/run, including R1180 as the inventory baseline. Omit both optional arguments for the no-save probes alone.
