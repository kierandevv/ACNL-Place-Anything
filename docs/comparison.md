# Indoor and outdoor comparison

The [97 paired results](comparison.csv) cover one item from every previously unsampled class, shape, interaction and surface combination. The baseline used 59 taps and 38 idle checks. The follow-up gave those 38 items a tap with cancellation or seat recovery, bringing the total to 97 paired A inputs. These were offline EUR Welcome amiibo 1.5 tests on two disposable Azahar profiles. No physical hardware results are included.

| Classification | Groups | Interpretation |
| --- | ---: | --- |
| Same sampled transition | 21 | Same initial and final state, transition observed, same sampled cue and handle presence |
| Different start | 16 | Compare again with the same starting power or pose before judging the direction of the change |
| Check menu | 6 | A menu was detected on one side only. Check facing, actual Display placement and native menu handling |
| Manual review | 54 | The available samples do not establish equivalent behavior. Check movement, dialogue, visuals, touch actions or playback separately |

## Fresh tests through pockets

The [Display audit](display.md) repeats all 97 groups, replaces the earlier service references and adds 21 side and rear dresser approaches. Use that report for current timing. The historical comparison below sampled a different point in the update.

## Player animation audit

[All 97 sampled groups](animation-audit.csv) have an outdoor tap trace from this audit. The house column uses 82 new traces and 15 earlier service references from [the original review](review.csv). The table combines passes as fixes landed. A match means the same sampled player clip IDs began on the same updates. The sampler holds A for five polls, records changes and uses B to dismiss menus. It cannot certify every model, blending, audio or all dialogue branches. Some earlier house service samples ended while still in a menu.

- All 97 sampled A-tap sequences matched across the combined runs, including the seven dresser fixtures. The earlier pass that used a shovel and the fixtures facing the wrong tile were discarded. Repeats used empty hands and the correct tile. For storage, use a closed drawer and require a complete menu cycle.
- R193 repeated the five seat fixtures (2A0F, 2D42, 2D88, 2F2A and 2FD8) with the same five-poll A input. All showed idle 12 on update 1, grip 159 on update 2 and idle 12 on update 8, matching the house. The earlier outdoor A shortcut started sitting. Test walking contact separately from A. See the [seat heights](seats.csv).
- For floor and tabletop pickup, turning, push and pull, see [the measured phase timings and remaining differences](engine.md#player-and-actor-animation-audit-eur-wa-15). These inputs are outside the tap comparison.

## Switch and trigger animation pass

[37 tap traces](motion.csv) cover the 21 matching transitions and the 16 groups previously flagged for different starting states. In the first outdoor retest the player returned to idle one update later than indoors. After shortening this group’s grip, all 37 pairs showed clip 12 on update 1, clip 159 on update 2 and clip 12 again on update 8. Eleven cue IDs differed. Each of those pairs began in different states and switched in opposite directions. These runs measured clip selection and timing. They do not establish identical audio, hand position, blending, or the full animation of every model.

Use the disposable profiles described below with `./build.ps1 -Comparison inside -Motion` and `./build.ps1 -Comparison outside -Motion`. Run `python tools/compare.py compare-inside-motion-0.log compare-outside-motion-0.log --motion` on the collected logs. Use a fresh log name for each repeat. The [earlier 54 traces](review.csv) and six storage checks below are separate runs.

## Storage through Display

The six original flags were false negatives for front access. These results use actual pocket placement on the floor in both profiles. Each row passed Display, A to open, B to close, and Y to pick up. IDs are hexadecimal. An open menu alone does not establish matching motion or audio.

| Item | Class | Shape | House menu | Town menu | Open / close cues in both scenes |
| --- | ---: | ---: | --- | --- | --- |
| 29E0 | 23 | 0 | 3D | 3D | 100084D / 100084E |
| 29EB | 23 | 1 | 3D | 3D | 100084D / 100084E |
| 29F6 | 23 | 1 | 3D | 3D | 100084D / 100084E |
| 2A38 | 23 | 0 | 3D | 3D | 100084D / 100084E |
| 2C3E | 24 | 0 | 3D | 3D | 1000859 / 100085A |
| 2C6E | 26 | 0 | 3D | 3D | 100085B / 100085C |

The original outdoor code opened storage without requesting the drawer motion. The updated build used the same open and close cue IDs as the house for all six. The control 29E1 used 100084F and 1000850. In the final 200-update outdoor test, all seven reached menu 3D and ended closed with saved power zero. The sound device was muted. The player pose and the relative timing of the menu and drawer remain separate checks.

For the indoor reference, face north in the main room away from the door. Display from pockets, then walk up to the front before tapping A. The player stood near X 272, Z 335 with furniture at X 272, Z 304. Outside, face south at X 2096, Z 2144. For both scenes confirm menu 3D, close it and pick up before the next attempt. The isolated profiles used temporary pocket items and were never saved.

The doorway test for 29F6 failed even after Display. Farther into the room, Z 342 was still too far in this trial. At Z 335 the same item opened twice. Directly creating successive actors in the room also produced inconsistent starting poses and missed menus. Use the pocket workflow above to adjudicate storage results. Keep the original flags in the baseline for reproducibility.

## Motion and sound review

The [54-group trace](review.csv) follows the original manual-review cohort. Each run used offline EUR WA 1.5 on a disposable Azahar profile with audio muted. A clip entry such as `159@2` means that the player started the second sampled update with the furniture grip animation. Clip 12 is idle. Cue IDs are hexadecimal. A cue may already be present when the test starts, especially on clocks. Note onset is the first update with an instrument voice handle. Blank fields mean no observation. A recorded sample describes the end of a trial, without certifying the behavior. Busy means the interaction did not return to idle before the timeout.

Of the 54 groups, 46 showed the same non-idle grip sequence and transition updates in both scenes. Two contact effects remained in idle during A. The remaining six were the dresser control and five seats. Four outdoor seats showed clips 171, 174 and 175 after approach, while the indoor actor fixtures only produced grip. Cushion 2D42 failed in this baseline. The [low-seat follow-up](#low-seat-follow-up) fixed it. The house dresser fixture began open on a reused tile. Keep the separate storage test as the reference.

The six indoor music players entered menu 62 and the automatic B sequence did not reliably dismiss it. Each was checked on a fresh visit. The phone also timed out. Keep these busy rows for onset comparisons only. The baseline recorded cue mismatches for the trash containers 2BF5 and 2BF8, phone 2CA1, Bellpoint 2CA4, bamboo grass 2CA8 and console 2F92. Dialogue, transactions, controller behavior and rendered motion still need their own tests, even on rows with matching clip IDs.

The report combines instrumented trials R112 through R128. The normal build excludes the lab driver and the comparison overlay. The test driver retried misaligned outdoor seat trials after walking the player back into position, ran separate indoor sessions for music, and used the first 80 updates of the repeated bank trial for the table. A fresh review run may produce different timing because of the tile, contact distance, dialogue and initial pose.

### Special actions after the baseline

The [engine notes](engine.md) describe the R137–R145 follow-up. The original CSV preserves the earlier measurements. The [24 outdoor traces](services.csv) show the first grip and standing updates, last sampled return to idle, picker ID and first occurrence of each cue during cancellation or dialogue dismissal in R141, R146 and R156. Update counts include time waiting for input. These new results are from muted EUR WA Azahar runs. Cue IDs establish requests only. Listen for audio quality and check visual timing separately.

| Item | Outdoor observation |
| --- | --- |
| Trash can 2BF5 and trash bin 2BF8 | Both opened menu 2A with indoor cue 1000463. Confirmed one and two items respectively in separate pocket tests. |
| Lovely Phone 2CA1 | Opening cues 10008A0 and 10008A2 matched indoors. Closing cue 10008A1 and return to idle observed outdoors. |
| Bellpoint 2CA4 and 2ECA | Both requested 1000960 at update 9 and 1000961 at 217, then returned to idle at 229 on the cancellation path. [R149](engine.md#bellpoint-transactions-r149) also checked balances for actual deposits and withdrawals. |
| Bamboo grass 2CA8 | Native wish dialogue with indoor cue 1000948. |
| Instruction manual 30CB and Gossip Stone 3084 | Native text and clean exit. No new cue required by the baseline. |
| Wii U 2F92 | R155 requested 1000996, entered Desert Island Escape (9D) and returned to the same town tile. |
| New Nintendo 3DS 3015 | R155 requested 100098C, entered Puzzle League (9E) and returned to the same town tile. |

For the eight disposal entries, repeat Display, tap A, check menu 2A, cancel and verify the original pockets. R141 passed on 2BF5, 2BF6, 2BF7, 2BF8, 2F76, 2F98, 2FB9 and 30B0. The busing station 2F76 requested 10009C2. Use a disposable town for confirmation tests. Select expendable items, confirm once, verify the exact pocket changes, then reopen and cancel to check for a stale selection.

### Repeating the 54-group review

Use the same disposable profiles and marker described below. Face north at X 272, Z 335 in the main room or south at X 2096, Z 2144 outdoors. Keep space clear on both sides. Each tap lasts five input polls. The review uses 80 observation updates for ordinary cases, 200 for storage, and waits longer before tapping the urinal so its initial automatic flush can finish. If a menu stays open, record the ID and restart at the next manifest index with `-StartIndex`. Add the new log with `--more-inside` or `--more-outside`.

~~~powershell
./build.ps1 -Comparison inside -Review
./build.ps1 -Comparison outside -Review
python tools/compare.py local/compare-inside-review-0.log local/compare-outside-review-0.log --review > local/review.csv
~~~

## Low-seat follow-up

The [11 seat measurements](seats.csv) cover all seven low seats in the EUR WA table plus four controls. The resident sat down, reached the seated loop, stood up and returned to idle for every row. Separate pocket tests also confirmed Display and Y pickup on all eleven items. The vertical offset is relative to the standard chair height of 16. The check uses world units. The entry and exit columns are sampled cue IDs from a muted emulator.

To repeat the player test, use Pockets → Display on a clear tile, walk toward the front of the seat in both scenes. Release the stick after sitting, then move toward a clear exit. Face the seat and press Y. An NPC conversation is a different action and invalidates the attempt.

Use the optional `--indoor` path in the [host checks](../README.md) with the matching `--catalog` file to compare the recorded heights and offsets to the room table. The host checks do not launch Azahar.

## Matched switch retest

[All 32 direction pairs](retest.csv) matched on the measured transition, last nonempty cue and handle presence. This brings the total to 37 groups with a matching sample. For 30A6, the earlier 48-update window caught state 2 in progress. The longer window captured 1 to 3 and back in both scenes. Handle duration can still differ, and the muted runs do not verify audible playback.

Use `-Matched` in place of `-Follow` for the 16 rows marked different start. This targets the original manifest indices. It requires both a fresh log and a fresh `.log.reverse` file. After 36 ready updates the sampler taps A if needed to reach the indoor starting pose. At update 146 it checks the pose, then measures a tap for 100 updates and repeats in reverse on the same actor. The second tap has its own counters. A stale cue ID may remain after playback ends, so check handle presence alongside the ID.

~~~powershell
./build.ps1 -Comparison inside -Matched
./build.ps1 -Comparison outside -Matched
# Collect both files from each disposable profile
python tools/compare.py local/compare-inside-matched-0.log local/compare-outside-matched-0.log --reverse local/compare-inside-matched-0.log.reverse local/compare-outside-matched-0.log.reverse > local/retest.csv
~~~

## How to read the results

Each row identifies the test item, numeric class, shape, behavior and potential surface role. All fixtures used the ground layer, including tabletop candidates. The indoor run used native stationary actor creation in a house. The outdoor run used the normal restore path. Neither exercises the entire pocket placement workflow. A tap is five input polls. Sampling starts after initialization, and usually runs for 48 further updates. Different initial poses may reflect previously used indoor tiles or native defaults. The two sides use different player actions. A difference in action number alone does not imply a broken interaction.

Each trace gives the initial and final byte, whether it changed in between, last nonempty sampled cue in hexadecimal, whether a sound handle was seen and the last non-idle player action. The new probe records the menu ID in hexadecimal when readable. It encodes the ID as 1000 plus the byte in the action column of raw logs. The marker 999 means the inventory pointer appeared during the cancellation pass. It is not an action ID. A menu can be missed, and custom selectors use different state. The raw byte is class-specific. Only known switch families are scored for transitions. The report does not measure actual sound output, frame-perfect timing, screen contents, collision, storage transfers or persistence.

The report uses the last attempt for a case, including retries after an interrupted attempt. One initial dresser timeout was retried. A bench crash was fixed and repeated. Eight outdoor follow-ups from index 74 were repeated after a stool exit left the resident facing away. The full run used a development driver with automatic boot and input. The reusable overlay below requires manual positioning and pauses if the player moves out of alignment. Its outdoor baseline was smoke-tested from index 92 through 96. Both overlay modes compiled independently of the normal build.

## Repeating a comparison

**Use a disposable, offline Azahar profile only. Never save a comparison session.** The overlay uses fixed coordinates from the test town, replaces the in-memory layout and temporarily writes to dresser slot 179. A different town, room or terrain needs a new fixture. Keep the normal plugin and the original save outside this profile. The lab build does not install itself.

1. Prepare separate copies for indoors and outdoors. Verify that the floor area in front of the resident is clear, including space for 3×3 furniture. Use the house main room with the player at X 272, Z 431 facing north, or the town at X 2096, Z 2144 facing south. For indoor follow-up dresser cases, use Z 335 facing north and return to Z 431 for other cases. These are world units. Make an empty file named `sdmc/Vapecord/DisposableComparison.flag` in the disposable profile before boot.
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
