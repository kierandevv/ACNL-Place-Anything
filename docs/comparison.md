# Indoor and outdoor comparison

The [97 paired results](comparison.csv) cover one item from every previously unsampled class, shape, interaction and surface combination. The baseline used 59 taps and 38 idle checks. The follow-up gave those 38 items a tap with cancellation or seat recovery, bringing the total to 97 paired A inputs. These were offline EUR Welcome amiibo 1.5 tests on two disposable Azahar profiles. No physical hardware results are included.

| Classification | Groups | Interpretation |
| --- | ---: | --- |
| Same sampled transition | 21 | Same initial and final state, transition observed, same sampled cue and handle presence |
| Different start | 16 | Compare again with the same starting power or pose before judging the direction of the change |
| Check menu | 6 | A menu was detected on one side only. Check facing, actual Display placement and native menu handling |
| Manual review | 54 | The available samples do not establish equivalent behavior. Check movement, dialogue, visuals, touch actions or playback separately |

## How to read the results

Each row identifies the test item, numeric class, shape, behavior and potential surface role. All fixtures used the ground layer, including tabletop candidates. The indoor run used native stationary actor creation in a house. The outdoor run used the normal restore path. Neither exercises the entire pocket placement workflow. A tap is five input polls. Sampling starts after initialization, and usually runs for 48 further updates. Different initial poses may reflect previously used indoor tiles or native defaults. The two sides use different player actions. A difference in action number alone does not imply a broken interaction.

Each trace gives the initial and final byte, whether it changed in between, last nonempty sampled cue in hexadecimal, whether a sound handle was seen and the last non-idle player action. The marker 999 means the inventory pointer appeared during the cancellation pass. It is not an action ID. A menu can be missed, and custom selectors use different state. The raw byte is class-specific. Only known switch families are scored for transitions. The report does not measure actual sound output, frame-perfect timing, screen contents, collision, storage transfers or persistence.

The report uses the last attempt for a case, including retries after an interrupted attempt. One initial dresser timeout was retried. A bench crash was fixed and repeated. Eight outdoor follow-ups from index 74 were repeated after a stool exit left the resident facing away. The full run used a development driver with automatic boot and input. The reusable overlay below requires manual positioning and pauses if the player moves out of alignment. Its outdoor baseline was smoke-tested from index 92 through 96. Both overlay modes compiled independently of the normal build.

## Repeating a comparison

**Use a disposable, offline Azahar profile only. Never save a comparison session.** The overlay uses fixed coordinates from the test town, replaces the in-memory layout and temporarily writes to dresser slot 179. A different town, room or terrain needs a new fixture. Keep the normal plugin and the original save outside this profile. The lab build does not install itself.

1. Prepare separate copies for indoors and outdoors. Verify that the floor area in front of the resident is clear, including space for 3×3 furniture. Use the house main room with the player at X 272, Z 431 facing north, or the town at X 2096, Z 2144 facing south. These are world units. Make an empty file named `sdmc/Vapecord/DisposableComparison.flag` in the disposable profile before boot.
2. Build from the project root as below. Use the generated `local/Comparison-inside.3gx` or `local/Comparison-outside.3gx` as the profile's only plugin. The second pair of commands replaces those lab artifacts, so collect the first logs before starting the second pair.
3. Start normally and move into position. The sampler runs automatically once aligned. After a seat exit, face the fixture again if progress pauses. The last case ends at index 96. Close emulation without saving. Remove the marker and discard the test profiles after copying the logs.
4. Each log in `sdmc/Vapecord` includes the scene, pass and start index in its name. The sampler refuses to append to a previous run. Use `-StartIndex N` to resume from a zero-based index. Preserve the earlier log. The comparison tool accepts repeated `--more-inside`, `--more-outside`, `--follow-inside` and `--follow-outside` arguments in chronological order. A missing or interrupted follow-up stays incomplete.

~~~powershell
./build.ps1 -Comparison inside
./build.ps1 -Comparison outside
# After collecting baseline logs
./build.ps1 -Comparison inside -Follow
./build.ps1 -Comparison outside -Follow
python tools/compare.py local/compare-inside-baseline-0.log local/compare-outside-baseline-0.log --follow-inside local/compare-inside-follow-0.log --follow-outside local/compare-outside-follow-0.log > local/comparison.csv
# Return to the ordinary plugin
./build.ps1
~~~

The [manifest](../tools/comparison/cases.csv) is frozen so later observations cannot renumber prior tests. Optional `--catalog` checks item membership and group metadata against the local table. The normal build checks that the test sampler is absent. Never ship a comparison build.
