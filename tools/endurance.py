"""Read-only audit of door, audio and interaction endurance traces."""
import argparse
from collections import Counter
import csv
from pathlib import Path
from struct import Struct
import sys

from benchmark import intervals


CLOCK = 268123480
DOOR = Struct("<18I")
AUDIO = Struct("<21I")
MIX = Struct("<27I")
CUSHION = 0x2D42
EMPTY = 0x7FFE


def require(value, cycle, reason):
    if not value:
        raise ValueError(f"Cycle {cycle}: {reason}")


def check_door(rows, cycle, generation, blocked, audio):
    # The final entry ends at the cluster without another distance trip.
    final = cycle == (26 if audio else 101)
    for i, count in [(79, 32), (229, 32 if final else 0), (399, 32)]:
        sample = rows[i]
        require(sample[5:9] == (count, count, count, 32), cycle,
                f"actor, ready, ID or backing mismatch at update {i+1}")
        require(sample[15] == ((2 if audio else 1) if count else 0), cycle, "lamp state mismatch")
        if audio:
            require(sample[19:] == ((2, 8) if count else (0, 0)), cycle, "TV or fan state mismatch")
            if not count or i == 399:
                require(sample[18] == (7 if count else 0), cycle, "stereo did not stop or resume")
        require(sample[13] >= 98304 and sample[14] >= 384*1024, cycle, "reserve breached")
    if audio:
        require(any(r[18] == 7 for r in rows[:229]), cycle, "stereo never played after entry")
    if not final:
        require(rows[229][9] == 761688 and rows[229][11:13] == (172032, 172032),
                cycle, "model or graphics heap did not recover")
    if blocked and cycle % 2 == 0:
        require(not any(r[15] for r in rows[:16]) and any(r[15] for r in rows[16:65]),
                cycle, "blocked lamp admitted too early or missed the fade")
    require(all(not r[17] and (not r[16] or r[16] == generation) for r in rows)
            and generation and rows[-1][16] == generation, cycle, "layout error or generation changed")


def check_mix(rows, cycle):
    for i, z, turn, player_z in [(70, 31, 1, 1039), (148, 30, 1, 1007),
                                (238, 31, 1, 1039), (599, 31, 0, 974)]:
        require(rows[i][17:22] == (CUSHION, 40, z, turn, EMPTY) and rows[i][24] == player_z,
                cycle, f"movement or pocket mismatch at update {i}")
    require(rows[465][5:9] == (31, 31, 31, 31) and rows[465][17] == 0
            and rows[465][21] == CUSHION, cycle, "pickup failed")
    require(rows[475][22] == 10 and rows[-1][5:9] == (32, 32, 32, 32),
            cycle, "Display or restoration failed")
    require(rows[0][15] == 2 - (cycle-1) % 2 and rows[-1][15] == 2 - cycle % 2,
            cycle, "lamp toggle failed")
    require(all(r[14] == 2 and r[16] == 8 for r in rows), cycle, "TV or fan stopped")
    require(any(r[13] == 7 for r in rows), cycle, "no stereo playback during cycle")


def audit(data, mixed=False, minimum=1, blocked=False, audio=False):
    fmt, length = (MIX, 600) if mixed else (AUDIO if audio else DOOR, 400)
    stride = fmt.size * length
    if minimum < 1 or not data or len(data) % stride or len(data) < minimum * stride:
        raise ValueError("Incomplete trace or insufficient cycles")
    if sum((blocked, mixed, audio)) > 1:
        raise ValueError("Choose one diagnostic route")
    if not mixed and len(data) > (26 if audio else 101) * stride:
        raise ValueError("Expected one door session")
    ticks, entry, end = [], [], []
    states = Counter()
    generation = None
    cycles = len(data) // stride
    for cycle in range(1, cycles+1):
        rows = list(fmt.iter_unpack(data[(cycle-1)*stride:cycle*stride]))
        for index, row in enumerate(rows):
            expected = (121 + (cycle-1)*length + index, index) if mixed else (cycle, index+1)
            require(row[:2] == expected, cycle, "out-of-order or missing sample")
            if index:
                delta = (row[2] - rows[index-1][2]) & 0xffffffff
                require(delta > 0, cycle, "invalid tick interval")
                (entry if not mixed and index < 66 else ticks).append(delta)
        if mixed:
            check_mix(rows, cycle)
            states.update(r[13] for r in rows)
        else:
            if generation is None:
                generation = rows[-1][16]
            check_door(rows, cycle, generation, blocked, audio)
        end.append(rows[-1][9:13])
    median, p95, p99, slow, very_slow = intervals(ticks, CLOCK)
    result = dict(cycles=cycles, intervals=len(ticks), median_ms=median, p95_ms=p95, p99_ms=p99,
                  max_ms=round(max(ticks)*1000/CLOCK, 3), over_50=slow, over_100=very_slow,
                  entry_max_ms=round(max(entry)*1000/CLOCK, 3) if entry else "",
                  stereo_playing=states[7] if mixed else "",
                  stereo_other=sum(states.values())-states[7] if mixed else "")
    for key, values in zip(("model_free", "model_aligned", "graphics_a", "graphics_b"), zip(*end)):
        result[key+"_min"] = min(values)
        result[key+"_max"] = max(values)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--mixed", action="store_true")
    parser.add_argument("--blocked", action="store_true", help="Require the R313 even-entry probe")
    parser.add_argument("--audio", action="store_true", help="Audit the R315 audio route")
    parser.add_argument("--minimum", type=int, default=1)
    args = parser.parse_args()
    try:
        report = audit(args.trace.read_bytes(), args.mixed, args.minimum, args.blocked, args.audio)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    out = csv.DictWriter(sys.stdout, fieldnames=report.keys(), lineterminator="\n")
    out.writeheader()
    out.writerow(report)
