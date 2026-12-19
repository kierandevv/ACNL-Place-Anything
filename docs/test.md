# Pocket placement test on Azahar

## Interactions through Display

Check [dialogue and variant tests](variants.md) for repeated taps, full pockets and different door lengths.

Repeat the [storage, launcher and audio checks](timing.md) at the same player offsets and record scenery and menu fades separately.

Follow the [paired Display protocol](display.md#repeat-the-audit). Check the short reach on a rear tap separately from a long grab. Compare the same pocket item, starting state, approach, tap duration and angle. Record menu and sound timing separately from the player animation.

## Villagers and furniture

1. On level ground, choose a spot where a villager walks between two landmarks. Leave a clear lane on either side of a single cushion. Check the villager can pass in either direction without walking in place or crossing the piece. Try a diagonal approach and a two-tile dresser.
2. Leave the piece on the villager's destination and check the villager can stop beside it and start a different action. Confirm normal conversation, player collision and seating still work. Avoid trapping a villager inside a ring of objects.
3. Push, turn or pick up the obstruction while the villager approaches. Check both footprints remain blocked throughout the motion. Try turning a dresser just as a villager approaches its outer corner, then retry with clearance. After pickup, walk a villager directly through the old tile. See [dense test cases](navigation.md). Walk far enough away to unload the group, return, then repeat after entering a building. Verify open paths stay direct.
4. On hardware, compare the same route in a sparse area and at the active limit. Record the model, edition, cap, frame intervals and any blocked location. See [the controlled Azahar walks](engine.md#villager-navigation).

## Handling sounds

Use the same music and effects settings for both runs. Test on a plain indoor floor, then on level ground outdoors. Leave room for a push and a pull. Keep a free pocket for pickup.

1. Hold A without moving, then release. Compare against an ordinary fan indoors. Check for an extra click or a switch triggered on release.
2. Turn left once and right once. Listen for one turn sound per successful turn. Push once, pull back, then try to push against an occupied tile. Listen for one slide per successful step and one error cue for rejection. Continue holding the rejected direction and check for repeated beeps.
3. Pick up a piece with Y. Check the shrink and later pocket rustle separately. Repeat with a desktop TV on a ranch table. Check that a full inventory leaves the item in place without a pickup sound.
4. Move and turn only the TV using L + A. Listen for a single cue on the moving item. Repeat after a room change, with a nearby music player running. Check the balance and stereo position on hardware.

See [the sound trace](engine.md#furniture-handling-audio) for cue IDs and timing.

## Memory pressure and replacement

1. Use a disposable town, an empty pocket and a level site with space for two-tile furniture. Record the build, ceiling and other nearby actors. Keep other furniture outside the retention radius.
2. Place nine Alpine Dressers if space permits. Pick up a middle one with Y and use Display to put it back. Check the other eight still work. Try the tenth and then one more. A rejected piece must remain in pockets.
3. Leave the area, return and visit the house repeatedly. Count restored models and compare the largest free model block after each complete unload. If a placement is temporarily invisible, confirm its item is still reserved. Do not count reserved records as live models.
4. Repeat with duplicate cushions and mixed furniture. Remove alternating pieces, replace them and check interaction, sound and graphics. Test a normal save and cold reload before increasing any ceiling. Compare the [reference run](graphics.md#memory-and-fragmentation-follow-up) using the same game update.

## Test the player workflow

Use European Welcome amiibo **0004000000198F00** with update 1.5, the 3GX loader enabled and a backed-up test town. Cold boot after installation. Decline version overrides. Keep multiplayer and optional cheats off, including Move Furniture.

1. Look for **Pocket Display enabled**. The plugin starts automatically. You should never need to open the VapeCord menu to place anything.
2. Start with an unwrapped desktop TV and pine chair, a fan, a green lamp, nine more test pieces, at least thirteen empty dresser slots and clear level ground. Avoid buildings, water, trees and villagers. The checks cover bounds, occupancy, locks, preview overlap, surface category and five height samples. The mod also checks structure markers, player-house approaches and villager positions including walking clearance. Leave room for moving villagers and for doors on other buildings.
3. Choose **Pockets → desktop TV → Display**. Check the leaf arc, landing and growth. The selected pocket should become empty. **Put on Ground** remains the ordinary leaf drop.
4. Close pockets. Wait for landing, face the TV from one tile away and press **A** twice with a pause. If the screen faces away, hold A and turn the TV twice, releasing between turns. During a scheduled program, check that the picture moves and the sound follows the switch. Repeat after entering and leaving the house. On the second run, leave the TV playing for pickup and listen for lingering sound. Press **Y**. Check that the TV, shadow and obstruction disappear. Confirm exactly one TV is back in pockets. Place the chair on that same tile. Close pockets and face its front. Tap A and check for a brief grip. Walk into the front to sit and move forward to stand. Repeat once. Stand, turn toward the chair and press Y. Confirm the pine chair is back. Try Put on Ground and check for an ordinary leaf.
5. On flat ground, hold A facing the chair and wait for the prompt. Tilt sideways. Release both controls, then repeat three times. Check that the seat faces you again and walk into it to sit. Test forward pushes with space beyond the chair. With A held, tilt straight away. Check that the item slides into the tile you just left and you still face it. Release A and steer sideways mid-slide. Check that walking only resumes after the final step. Verify Y from the new location. Check for collision left on previous tiles. A blocked push must leave the piece where it was.
6. Try another item on the occupied tile. It must stay in pockets. Move to a different clear tile, place a second piece and check both stay visible. Use the [mixed group](optimisation.md) and add pieces until the memory or layout limit appears. Verify the refused piece stays in pockets. Pick up a piece and try displaying it again. Try 24 ordinary cushions together. If all slots are active, the next attempt should report **Too many nearby pieces**. Leave the group and try again with free dresser space. Test A on the fan, wait for it to stop, then press A to restart. Compare the lamp shade and nearby ground before and after A.
7. Enter a building with a piece still outside. Check the pocket stays empty and the ordinary indoor menu works. Return outdoors and wait for the piece to reappear. Check its orientation and collision. Use the save test below on a disposable town.
8. Report the menu photo, outcome and the last lines of the log at **%APPDATA%/Azahar/sdmc/Vapecord/PlaceAnything.log**. For crashes record the last action and exception PC and LR. Omit personal paths and save data.

## Distance and recovery

1. Start with a backup of the town and both matching layout files if present. Place three pieces in one area. Walk over 13 tiles away on either axis. Listen for loops that should stop. At least 26 tiles from each previous anchor, place a fourth item.
2. Return to within ten tiles of the first group. Check all three models, rotation, sound, interaction and collision. Cross the boundary several times. Furniture must remain stable between the two thresholds. Revisit the fourth item and try Y.
3. Save and quit, close Azahar, then use `python tools/check_layout.py path/to/garden_plus.dat path/to/sdmc/Vapecord` on the backup or closed test instance. Add `--player 2` for the second resident. This reads both generations, verifies eight player checksums and checks the newest valid layout against the actual dresser. Slot numbers start at one. A warning about an invalid generation indicates a fallback. Preserve both files for diagnosis.
4. Cold boot and revisit each area. Check that a withdrawn item does not reappear after streaming. Repeat after a house visit. Record any failure to load before saving over evidence.

## Inventory recovery checks

Display the paper tiger on a clear tile and close pockets. Tap A briefly, watch its head, wait for the animation to finish, then repeat. Pick it up with Y and place a different item in the same space.

Use an unsaved copy. Display the green lamp with exactly one other pocket empty. Withdraw 100 Bells into the lamp's former pocket and 1,000 Bells into the other. Y should report **Pockets full** and leave the lamp usable. Put away only the 1,000 Bells. Y should return the lamp to that free slot. Verify both the lamp name and the untouched 100 Bells.

For a room change, display two different pieces. Enter the house, verify both original pockets remain empty, then return outside. Check both models and use Y on each. With a full dresser, Display should refuse before spawning anything.

## Checking a disposable save

Use isolated copies only. Close the emulator before copying the complete town directory. Back up the matching Outdoor files too. Start with the desktop TV in pockets. Display it away from doors and turn it twice. Enter and leave a building. Verify the TV reappears on the same tile with its new rotation. Use Save and continue, then Save and quit and cold boot the same resident. Check for one TV outdoors, one reserved slot in the dresser and an empty pocket. The dresser item is the original. Do not move it. Pick the TV up with Y and save again. Reload and check the TV name in pockets and the empty outdoor tile. Leave other pockets and storage unchanged throughout.

Compare the baseline with the final save **after pickup**. The intermediate save intentionally differs. The script is read-only and prints no resident names or item contents.

~~~powershell
python tools/check_recovery.py local/before/garden_plus.dat local/after/garden_plus.dat
~~~

It checks two CRC32C regions for each of four player records and compares all pocket words, appearance bytes and regular dresser items. It rejects identical inputs since they cannot demonstrate a new save. Intentional inventory changes will also fail this comparison. It does not verify the rest of the town or prove that interrupted writes are recoverable.

## Catalog checklist

The [floor comparison](floor-sweep.md#complete-floor-display-and-pickup-comparison) checks Display and pickup for every EUR WA floor candidate. The observation column below tracks separate interaction notes. An empty observation does not mean the item lacks a Display test.

Use the matching local RomFS table. The tool checks its SHA-256 and refuses other revisions. From the project root in PowerShell 7, substitute your own path.

~~~powershell
python tools/test_catalog.py
python tools/catalog.py 'path/to/romfs/Item/Param/Item.bin'
python tools/catalog.py 'path/to/romfs/Item/Param/Item.bin' --csv > local/catalog.csv
python tools/catalog.py 'path/to/romfs/Item/Param/Item.bin' --groups > local/representatives.csv
python tools/catalog.py 'path/to/romfs/Item/Param/Item.bin' --queue > local/test-queue.csv
~~~

The local sample contains 1,126 single-cell candidates, 40 two-cell bed candidates, 488 other large pieces and 119 wall pieces. The candidate count measures only the current ID, furniture class, mounting and shape filters. There is no claim that these items are safe to place or fully functional. The observation column records limited Azahar results for individual items. The class, shape and test family guide testing. A family label does not establish successful interaction. Add evidence from the indoor comparison, placement, interaction and recovery tests as each item is checked. Keep the generated checklist local.

The shared class list lives in [families.def](../core/families.def). The catalog check rejects a missing or duplicate class. The representative report groups the 1,654 floor candidates by class, shape, interaction and surface role. It separates lamps from ordinary decorations and tabletop candidates from floor-only items. Each group lists an observed example when available, otherwise the first candidate. An observation may be a failure or a partial test. The counts do not measure parity.

The early catalog snapshot records 119 item observations across 60 of 146 floor groups. Its queue predates the [full floor sweep](floor-sweep.md#complete-floor-display-and-pickup-comparison), [tabletop audit](tabletop-audit.md) and [wall tests](wall.md#indoor-interaction-baseline). Use those results for current action coverage. The [automated comparison](comparison.md) keeps its original 97 representatives so that later observations do not change the baseline.

Run `python tools/check.py --catalog 'path/to/romfs/Item/Param/Item.bin'` to exercise each floor footprint, blocked cell and tabletop layout. To compare an existing diagnostic capture, run `python tools/catalog.py 'path/to/romfs/Item/Param/Item.bin' --probe local/Audit219.bin`. The [capture format and results](engine.md#furniture-coverage-r218r223) describe what these checks establish. Normal builds do not record captures.

For a tabletop regression, use a disposable town with a 2×2 table. Display a two-cell item, turn it independently, pick it up with Y and repeat at least five times without moving the table. Confirm the fifth item appears, turns and returns to pockets. Repeat with two small items, leaving one in place throughout. Compare actions, visuals, sound and reload separately for each item.

### Checks for lighting, clocks and sound

1. Face a desk light and switch it off at night. Save, leave and reload while standing nearby. Watch from the first visible frame for a bright shade or light on the player. Repeat with power on. A second nearby lit lamp should take over when the closer one goes dark.
2. Leave an automatic washer open, then reload. Check that its lid stays open and listen for a motor continuing after the opening finishes. Close it, wait for the motor, and repeat. Test the fan independently after coast-down. Check [2B45 on return](sound-banks.md#restoring-appliance-poses-without-an-extra-switch-sound) for a repeated opening sound and 2E57 for interruptions in the repeating effect.
3. Check a clock across a minute boundary, compare with the town time and watch its hands or digits. Tap once, then hold A and turn the piece. A tap on a passive clock should leave the layout unchanged. Compare ticks and the hour change with the same clock indoors.
4. Put a candle on a table at night. Check the flame and the light on the player separately. Switch it off, leave the area and return. Test with a second lit item, then turn the table and check the source position.
5. Switch off a snow machine and check the spray and loop separately. Repeat with a sprinkler. Neither should illuminate the player. For the campfire and fireplace, stand directly in front and verify the state changes on two taps. Step aside after each one. Expect a continuous flame and the same active sound handle, as observed indoors. Use a candle as a control. Its flame should disappear and return.
6. Check the selected sound cue, start and stop handles and actual audible output separately. A cached cue ID can remain after the handle has cleared.

## Two-cell placement beside an obstacle

Face south. Pick a tile with an obstacle immediately to its west and a clear tile to its east. Display a bench. Expect the tile in front and its eastern neighbor to become the two seats. Sit, stand and try Y from each half in separate runs. Repeat with the eastern neighbor blocked as well. The bench must remain in pockets if neither side is clear. Repeat facing north, east and west relative to the bench.

## Common bed trial

Face south on level ground with the tile ahead and its western neighbor empty. Display the common bed. Walk into the long side, then move the stick north to get up. Try to place a TV on the foot half. Confirm the TV stays in pockets. Face the foot half and press Y. Place the TV there and try the bed again from the original spot. The bed should stay in pockets even when the pillow tile is clear. Clear the TV and repeat pickup at the pillow end. Test pushing by one tile into empty space, then into an obstruction. Record both actor coordinates after each attempt. Test direct rotation and pulling separately.

## Native services on an isolated town

1. Display a kiddie wardrobe. Tap A and wait for the regular dresser. Select each page, move an ordinary item from a pocket into storage and back, close with B and pick up with Y. Check exact item words and inventory counts. Repeat with a full dresser and a changed reserved slot on a separate copy.
2. Start with a robo stereo, two unregistered songs and a duplicate. Display the stereo. Tap A to open the bottom-screen selector. If the two-page guide appears, check that B leaves the page open. Press A to advance and tap OK. Reopen and check that the guide stays dismissed. Choose Add or press Y, cancel once and check the pocket copies. Tap one copy, then tap Register at bottom right. Check that playback starts automatically. Confirm the duplicate, dismiss the message and check the record stayed in pockets. Add the second song and verify it replaces the first automatically. Check that the selector stays open. Tap Stop, then Play, and listen for the highlighted track. Use the D-pad and A to switch to the first. Close with B, approach again and check the active row. Start shuffle with R. With one song, wait for a repeat. With two, wait for a natural fade and check for a different song. Check X to stop, B to cancel and pickup with Y after closing. With a song selected, press L and verify its title. Cancel once and check playback. Hold Remove, slide off and lift. Check that the song stays in the library. Then slide off and back onto Remove before lifting. Check for exactly one copy in pockets. Repeat with full pockets. Register it again. Test left and right paging with more than five songs. Try an empty last row. Verify that touches do not open the map or pockets underneath. Walk away and back. Save on the second song and check its selection on restart.
3. Place a conga next to the stereo. Tap A twice with and without music. Check the handle, then listen for both notes and any interruption to the stereo. Confirm the house music is unchanged after entering and leaving.
4. Place a running fan and turn it off. Let it coast to a stop. Save and continue. A must start it again. Repeat with a lamp and TV. Check what is visible and audible in addition to switch state.

## Install or revert

With Azahar closed, run in PowerShell 7 from the project root. These commands assume a standard Windows profile and a working matching VapeCord install. Back up the entire town separately. The switch script backs up only the plugin.

~~~powershell
$sd = "$env:APPDATA/Azahar/sdmc"
$update = Get-Item "$sd/Nintendo 3DS/*/*/title/0004000e/00198f00/content/00000000.app"
python tools/verify.py $update.FullName
./azahar.ps1 Check
~~~

Stop on any mismatch. For the first install run **./azahar.ps1 Enable**. If an older development build is active, run **./azahar.ps1 Restore** before enabling the new build. Restore also returns to the previous custom plugin after testing.

## Diagnostics

| Observation | Interpretation |
|---|---|
| No log | Check plugin loading, version and SD file access. |
| Unsupported game or emulator / Hook conflict | The inventory feature did not activate. |
| Only a normal drop option | Verify the item is unwrapped and a supported floor piece. Check the log for a wall or large item exclusion. |
| Display available | The menu predicate ran. Confirm both choices appeared. |
| Clear the tile ahead | Check the adjacent cell, locks and map bounds. |
| Furniture pool unavailable | The manager pointer was null. Check the setup mask below. |
| Pool read failed / Pool allocation failed | A game memory read failed or the pool buffer was null. |
| Not enough stage memory | The largest aligned stage block was under 96 KiB or unavailable. A refused Display keeps the item. Check the log for available bytes and test with other town model overrides separately. |
| Not enough graphics memory | At least one graphics heap lacks a contiguous block for another full request. The item stays in pockets. Check both aligned byte counts in the log. Leave the entire group and return before retrying. |
| Not enough model memory | Another full native allocation would not fit. If this follows a pickup, leave the area and return to free fragmented space. Check the aligned model bytes in the log. |
| Outdoor layout full | This resident has 180 stored pieces, including distant and tabletop items. Pick one up to free a record. |
| Too many nearby pieces | Native slots or pending requests have filled the pool. Tabletop pieces count individually. |
| Town setup incomplete / Unexpected pool size | The full startup sequence or 24-block layout was not observed. |
| Game declined actor | The factory returned zero. |
| Displayed. Y to pick up. | The factory accepted the request and the item moved to the dresser. Verify appearance separately. |
| Furniture still loading | Wait for the animation to finish, then try Y again. |
| No empty dresser slot | Placement declined before spawning. |
| Pockets full | Make room and try pickup again. |
| Check dresser / Furniture left in dresser | Verify the item before continuing. Never create a replacement on the assumption it was lost. |

## Reading the village setup log

Cold boot from the game list. Do not reload an emulator state. First verify the village loads. If startup fails, restore the prior plugin and capture the last Azahar log lines around ModuleFtr. The setup mask in PlaceAnything.log is hexadecimal. Add the flags observed during startup.

| Flag | Meaning |
|---|---|
| 01 | Requested Ftr from the stage module loader |
| 02 | Submitted the expanded village process list |
| 04 | Reached the 24-slot allocation request |
| 08 | Reached the furniture manager field scan and skipped it |
| 10 | Unexpected process or command layout |
| 20 | Skipped non-offline stage |
| 40 | Module request or linked TV reference missing during village build |

The expected first placement attempt has setup 0F, 24 slots, a 2944-byte block and nonzero manager and buffer addresses. Read the action result line. Display available alone does not sample the pool. An actor request still requires visual confirmation.

## Module link diagnostics

After a cold boot select the desktop TV in pockets and choose Display on clear terrain. If the game reports **Furniture module not linked**, stop the test and keep the log. That message means the guard prevented a factory call. A successful link still needs a visibility and interaction check.

Stay offline from startup until exit. The route field reports 0 if the Ftr request was unseen, 1 for stock heap settings and 3 for the revised split. Route 2 belongs to the previous stage-buffer build. DLL and net show the largest aligned blocks in hexadecimal bytes when sampled. Check for route 3, setup 0F and a resolved TV address. DLL can be below 48000 after the file has been allocated. If the town fails to load, close Azahar and use ./azahar.ps1 Restore before resuming ordinary play. TV and fn show the import and first initialization method. A table value of 007B1C68 or 007B1C70 indicates an unresolved import. Check the emulator log for ModuleFtr loading during the village transition, after the last unload. A load earlier in player selection does not count.

## Outdoor model regression

On a fresh boot, face clear level ground and use **Pockets → desktop TV → Display**. Close pockets and walk around the TV. Tilt the camera and return to the normal view. Check that the model stays on the shadow, blocks movement in the same place and faces the expected direction. Check A separately for power. Quit without saving. Use a separate run for the paper tiger. Record chair entry and exit separately from visibility.

For a rendering diagnosis, create an empty `Vapecord/TraceFurniture.flag` on the emulated SD card before starting the game. Remove it and restart after testing. Leave it absent for sound comparisons. The regular event log remains enabled either way. With the flag, the plugin writes Curve samples for each tracked actor at 15, 60 and 150 menu callbacks. Divide map and scene coordinates by 100. The map pivot should remain stationary. Scene Y and Z can differ substantially from the map and change with the camera. A rising matrix count confirms updates, not visible pixels. Capture the upper screen and the last three Curve lines if the model vanishes. Older Render lines describe R5 only.

Flight 0 means the tracked throw has not been observed, 1 means the call ran without a confirmed height correction, and 2 means the launch height and velocity were adjusted. Check the later samples too. These numbers cannot prove that the effect was visible. Successful Display lines should show 1/12 through 12/12 for the mixed group. A thirteenth in the same area should be refused.

### Facing regression

Face north before opening pockets and select Display. The furniture should appear one tile north. Turn around on the same tile and display another item to the south. Check east and west on a separate visit. A filled target must reject the request without using a slot. In the result line, from and to each pack X in the first four hex digits and Z in the last four. Yaw 0000 increases Z, 4000 increases X, 8000 decreases Z and C000 decreases X.

## Animation and lighting comparison

Use the same furniture and camera angle in the house and in town. Capture both screens where relevant. Record time of day, weather, switch state, active actor count, player approach and any additional light sources.

1. Display a green lamp on clear ground. Compare the shade pattern and the player's face before and after tapping A. A successful switch message alone is insufficient. Move away and back. Check for a stale glow at the old location after pickup.
2. Turn both ways, then push and pull. Check hand contact during a long hold, foot sliding, collisions and whether the light follows. Compare a blocked move with an accepted one.
3. Leave the lamp off and enter the house. Return and check that it stays off, the shade is dim and each nearby item returns once. Expect at most one success notification for that scene. Turn it on, repeat at night and check a second lamp at the edge of range.
4. Face a landed piece and press Y. Check the pickup bend, disappearance, sound and pocket count. Repeat with full pockets. On an instrumented copy interrupt the clip before frame six and verify that no inventory transfer occurs. Keep the town and layout paired during recovery tests.
5. Record separate results for audible output and sound handles. Listen for a late or doubled sound, a drop in town ambience or ongoing audio after removal. Repeat with camera captures and with the lamp beside a playing stereo.

## Two stereos and a full collection

Use a disposable town. Start with two nearby robo stereos, a few empty pockets and two registered songs. Repeat with all 91 titles.

1. Open the first player. From the first page go left to the last. With a complete collection only one title belongs there. Touch an empty row and verify the panel stays open without changing playback. Choose the last track.
2. Select the current song on the second stereo. Verify the first retains the same handle and source index. Choose a different song on the second and check the source changes. Pick up the playing stereo. Verify one inventory return, a fade after shrinking and no saved song on the other player.
3. Enter the house and return. The remaining player should stay silent. Start another track, use X to stop and restart it, then pick up the final unit. Check that no sound or saved selection remains.
4. Repeat with shuffle and with one player still landing. Test a second stereo beyond streaming range separately. Keep natural unloading distinct from deliberate pickup when checking saved ownership.

## Chair approaches

Use a level area with the four adjacent cells empty. Test the lab chair, massage chair, and massage recliner from the front. For the space captain's seat, tap A at the front to check the grip. Confirm walking into the instrument panel does not seat the resident. With the chair facing south, start east of the seat, walk west into it and release the stick. Push east to stand. Turn the chair left once and repeat from the south, walking north. Verify the stand-up animation completes, walk away and return to collect it with Y. Check the player's final location against the seat center, the stand-up path, collision after standing and the return to pockets. Check sounds and powered effects separately from sitting.

For a green chair, test from the front and both sides. Keep the player on the same tile and rotate the chair between attempts to compare left, back and right. Entry from behind should be rejected. Check that the player ends facing forward relative to the chair. Try the same setup against the arm of a sofa. For a stool, check that the approach still determines the final facing. Test occupied seats and obstructed exits on a separate copy.

For the box corner sofa, approach from the same tile after each quarter turn. Walking into it should seat the player twice and refuse twice. From each accepted position check the forward exit and the other open side. Repeat beside a blocked tile. Confirm that a closed side never sends the player through the backrest. Check the emulator log for unmapped reads even if the game keeps running. Repeat with the captain’s seat and sofa occupying different actor slots. Verify that a clear tile next to the first actor stays usable after a rotation or pickup.

## House access and villager regression

1. On a test copy, stand in front of the player's house. Face the entrance, choose an unwrapped green lamp and select Display. Verify refusal and check its pocket. Face away and display it on a clear patch. Pick it up once.
2. Display the two-cell exotic table just beyond the approach. Rotate it lengthwise. Pull toward the entrance. If either cell would cover the approach, confirm that the actor, collision and placement stay put. Push it one tile away, then pull it back on open ground.
3. Enter the house and return. Check the player's exit, the table orientation and the other restored items. For an old placement blocked by the new rule, verify its original dresser copy before attempting recovery. Withdraw it and let the game return to normal play before displaying it again.
4. Repeat beside a moving villager. Check a multi-cell target, a turn that would sweep through the villager, and a pull that would back the player into the villager. After the villager leaves, retry. For a saved spot, stand clear and check that it returns without having to leave the area. Record movement during the animation separately.
5. Place two desktop TVs on clear ground. Turn both toward the camera and switch them on. Compare pictures, leave only one on across a house visit, restart the other, then pick up one while both are running. Check that the remaining set keeps playing. Verify actual sound separately.

## Tabletops on an isolated EUR WA save

1. Leave room for a table and two active pieces. Display the exotic table on level ground. Face one end and display the desktop TV. Expect a throw, a supported screen and one fewer pocket item. Attempt another Display on that end and check the pocket stays intact.
2. Tap A to power the TV. Turn the table, enter the house and come outside. Turn the screen toward the camera and check that the picture is still playing. Switch it off and press Y. Check that the table remains and the TV returns once.
3. Put the paper tiger in the freed spot and tap A twice with a pause. Press Y facing the bare half. The table should remain. Display the TV on the bare half and verify each A press reaches only its own item.
4. Turn, push and pull the loaded table. Check the model, collision and both targets after each motion. Pick the items up in both orders. Reuse the freed slots on the ground and confirm they stay independent of the table.
5. For persistence testing use a disposable save with normal inventory. Save and quit, cold boot, compare both coordinates, power and all three dresser entries. Withdraw the table from the dresser. Verify both top items remain recoverable. Never save a town with a temporary inventory fixture.

For interaction coverage, swap in the ukulele and tap A twice, then the exotic lamp and compare both shade states. Use the phonograph to play a registered track. Enter the house and return, select another song by touch, then pick it up during playback. Check the native handle and gain separately from listening to the result.

## Wide items and independent turns

Use a disposable town with two free actor slots, a ranch table, desktop TV, flat-screen TV and Ayers Rock. Keep a copy of the garden and both layout generations together.

1. Display the table and a desktop TV through pockets. Hold L and A until the grab, then move the Circle Pad sideways to turn only the TV. Check the screen direction, the table direction and which tile A targets. Turn the whole table and check the relative angle again.
2. Save and quit through the game. Close the emulator and start a new process without using a save state. Use `python tools/check_layout.py <garden_plus.dat> <Vapecord-directory>` to check the newest generation, dresser slots, support links, power, position and orientation. Inspect pocket contents separately. Confirm the item can still be switched and picked up once.
3. Display the flat-screen TV across two cells. Check A and Y from either end. An overhang or overlap must leave the original placement and inventory intact. Try a turn toward an occupied cell and a turn toward a clear cell.
4. Try Ayers Rock on a two-cell support and a clear four-cell support. Check all four cells after moving and turning the table. Repeat the save and restart test.

## Sliding on a table

1. Face the near half of a two-row support. With a powered two-cell TV across that edge, hold L + A through the grab and press forward. Check that the screen moves one row and keeps playing, with no motion of the table. Release, repeat toward the player and check the original position.
2. Try pulling again. Verify the front edge blocks the move and that the player stays in place. Put a small item behind one end of the TV. A push from the other end must still fail.
3. Save with the TV on the far side, quit and launch a fresh emulator process. Check the display and both dresser slots. Pull the TV back, activate it, then pick it up. Check the released area accepts another item.
4. Try an item that fills the table. Test from all four sides and after rotating the table. A blocked upper move must never fall through to a floor push.

## Repeated interactions

- Tap the bell, let it reset and tap again. Check the globe after rotating the table. Neither action should restart on entering town.
- Open and close the bread box and the pop-up book. Wait for each animation to finish. Try another tap during the transition. Leave each item in a different resting pose, enter the house and return. Compare the actual models and stored poses.
- Place the laptop next to a TV with VCR. Turn one screen off and check the other continues to run. Compare off and on states after moving each item.

## Animation regression checks

1. Display a desktop TV on flat ground with three clear tiles in front. Tap A briefly. Check the short two-handed reach and the screen change. Hold A without moving the stick. The hands should stay on the piece without an idle gap or another switch.
2. After the grab prompt, push and release A during the movement. Steer sideways briefly before the move finishes. Repeat for a pull. The player should remain facing the TV throughout and finish one tile forward or back. With space behind, the return trip should restore both starting tiles. Watch the transition to idle for an extra step or a snap. Repeat facing all four directions and check that the resident stays in place during L + A tabletop slides.
3. Try both sideways directions. Let go during a quarter turn. The hands should spread during the first half and come back together during the second half. Watch for arms frozen at full reach. Try holding A and the stick for a second turn.
4. With an empty pocket, press Y. Watch the piece shrink and verify one return. Display it again. Repeat with the TV on a ranch table. The tabletop reach should be higher, the table should remain, and the freed spot should accept another item. Check full pockets separately.

### Two-cell rotation regression

Display the exotic table facing north with its second cell to the east. Walk to the eastern end. With the player facing north, hold A and tilt left. Expect the free end to swing north. Leave streaming range, come back and verify collision and appearance on the same two tiles. Turn right to return to the starting layout. From the western end, a left turn into the player should be blocked. Right should swing the free end north. Repeat with another item blocking the destination. Confirm Y works on both ends in separate runs. Save, close and reopen the game on a disposable profile before signing off persistence.

### Walking and seat alignment

Use an empty-handed resident on level ground. Face the seat, tap A and release. The resident should grip briefly. Walk directly into the open face, first centred and then ten units to one side. Compare the delay, lateral position and front offset. Release the stick and then move toward the exit. Check both bench cells. Try the green chair from the front, both sides and back. Give a side exit time to turn and step away. Test the corner sofa from all four sides. A cushion should accept each direction. Check a nearby ordinary public bench separately. After standing, press Y and confirm one item returns.

### Blocked movement

With the player facing a large item, block the destination and keep A and the stick held through wind-up. Expect a single refusal and a return to the grip, with no walking or yaw change. Keep A held, centre the stick and try another clear direction. Release A. Repeat with the retreat tile blocked and with a quarter turn that would cover the player. Check that Y picks up the item from its actual occupied cells.

For a sandbox, check each half of the long edge. Approach from one end, turn in the direction that swings the furniture away from the player, and leave streaming range. Check the centre on return and then reverse the turn. Repeat while carrying tabletop items on a compatible two-cell table. Check that an obstacle in the swept rectangle still blocks rotation.


### Restored grabs and TV rotation

1. Place a flat-screen TV along the near edge of a ranch table. Face north from the western half. Hold L + A and turn left. Check that only the TV rotates, that it stays attached and that the picture and chassis finish together. Turn it back and repeat using A alone to rotate both pieces.
2. Go beyond the streaming radius, return and press L + A just as the table reappears. Keep holding until the grip is ready. No walking, switch or turn should occur before input is ready. Turn and repeat from the other end. Try releasing during loading and check that no delayed motion starts.
3. Repeat after entering a building and after a cold boot. Confirm that normal walking still works on empty ground and Y still targets the TV ahead of the table.

### Special seat effects

1. Use an isolated town and a house with one copy of the seat in range. Walk north into a south-facing massage chair (2C71) or massage recliner (2F8D). Wait 55 seated updates before pressing A. Leave by walking south after 145 seated updates. Repeat without A, staying seated for at least 270 updates to cover the recliner's ending.
2. Enter the captain’s seat (2E51) from the east and exit east. Start 31 units from its centre. Repeat from 38 with and without a second floor item centred 64 units east. Record the approach before comparing clip 173. Furniture on the opposite side of the aisle can change the initial walk.
3. For legacy single-slot logs only, sample one row per model update. Use the buffered comparison below for simultaneous sounds. For `python tools/seat_cues.py Model.log 2F8D`, supply the R206 format of 35 space-separated fields. Column 1 is the hex item, 4–6 are decimal player action, clip and action frame. Columns 21–22 are the hex cue and handle from the sound object at actor + 0x300, offsets 0x54 and 0x4C. Other columns are ignored. Include non-seat rows between trials. Keep only one actor of that type in range.
4. Add `--reference HouseModel.log --run 2` to compare the second trial in both traces by action, clip, frame and cue. Use matching input timings. A cue that stays live across two clips counts once. Compare the first live handle for each cue, its release, and any extra triggers. A stored cue ID with a null handle does not imply playback. Compare actual audio and visible motion separately. The normal plugin has no trace writer.

### Buffered seat comparison

Use an isolated EUR Welcome amiibo 1.5 Azahar profile. Build the separate recorder with `./build.ps1 -SeatTrace`. Only `local/SeatTrace.3gx` has this recorder. Keep the normal plugin for play. Do not combine diagnostic builds. The recorder reads the game state and writes `Vapecord/SeatTrace2.bin` on the emulated SD card. It does not supply controls, edit pockets or save the game.

1. Start with a fresh trace file in each profile. Keep a single test seat within reach and leave `TraceFurniture.flag` absent. Use room 3 for the house and room 0 for the village.
2. Use a front approach on 2F8D, 2C71 and 2B42, then the east approach on 2E51. Use the same order and orientation in both scenes. Keep each complete trial below 400 updates. The R212 automation issued the exit direction on seated update 275. For manual comparisons, repeat trials until the seated durations match.
3. Allow the player to finish standing. Each completed trial appends one block after exit. Preserve both files separately, then run `python tools/compare_seats.py house.bin town.bin`. The reader rejects partial frames, mixed rooms, mismatched clips and different trial lengths. Do not trim traces to minimise errors.
4. Add `--check-cues` to compare the two live sound slots against the [expected cue frames](engine.md#overlapping-seat-sounds). Use matching recordings with at least one expected seated sound and at most 275 seated updates after frame zero. This check catches missing cues even if both runs missed them. The reader also supports the original single-slot files without this switch. Keep the same format for each pair.
5. Compare the reported pose and joint motion with [the measured reference](engine.md#buffered-seat-comparison). A cue line shows its hex ID, player action, clip, action frame and elapsed milliseconds until neither slot holds that handle. An open handle was still present when capture ended. The samples cannot establish speaker loudness or how a material looks on screen.

### Rotated recliner

Start with 2F8D facing south. Stand on the southern tile facing north and hold A while turning right. Approach the new front from 31 units away. Enter by walking toward the seat, then leave by walking toward its open front. Repeat the quarter turn from the same southern tile for the four headings. Log each completed sit and check the resident returns to action 6 after standing. For the final pickup, face north from the southern tile and press Y. Record any obstruction separately.
