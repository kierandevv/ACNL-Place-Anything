"""Compare isolated EUR WA synchronized forecasts with the same routes."""
import csv
from pathlib import Path
import sys

from check_cluster_walk import ROW, pos
from check_stream_order import compare
from check_walk_turns import measure

RUNS = {2526: 2520, 2527: 2523, 2528: 2504, 2529: 2523}


def play(root, run, lab):
    data = (root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin').read_bytes()
    return [r for r in ROW.iter_unpack(data) if r[3] < 4300]


def durations(samples):
    if not samples:
        return [0, 0, 0]
    times = sorted(samples)
    return [len(times), times[(95*len(times)-1)//100], times[-1]]


def timing(rows, reference, busy, limit=4300):
    if len(rows) != 4300 or len(rows) != len(reference):
        raise ValueError('Incomplete run')
    changes = attempts = failures = first = mature = 0
    record, decide = [], []
    for t, (row, control) in enumerate(zip(rows, reference)):
        if t < limit and any(row[i] != control[i] for i in (3, 5, 6, 7, 8, 9, *range(16, 48), 61, 62)):
            raise ValueError(f'Position, membership or allocation decision changed at {t}')
        first += row[10:12] != control[10:12]
        mature += row[12:14] != control[12:14]
        failures += row[63] >> 16
        attempts += row[63] & 65535
        if row[14]:
            record.append(row[14])
        if row[15]:
            decide.append(row[15])
        if row[62] >> 28 == 9:
            if t+1 == len(rows) or rows[t+1][9].bit_count() <= row[9].bit_count():
                raise ValueError('No admission after changed choice')
            changes += 1
    if busy and (changes or not failures or failures < attempts):
        raise ValueError('Busy fallback failed')
    if not busy and failures:
        raise ValueError('Check rejected observations separately')
    if not record or attempts != len(decide):
        raise ValueError('Missing instrumentation')
    return [changes, failures, first, mature, *durations(record), *durations(decide)]


def verify(root, run, index, lab):
    observed = run == 2527 and lab == 'D'
    drift = run == 2529 and lab == 'V'
    rows = play(root, run, lab)
    ref = play(root, RUNS[run], lab)
    if run in (2527, 2529):
        result = compare(root, run, index, lab)
        if observed:
            if (result[2] != 9 or result[-4] != 1 or not 1080 < pos(rows[390])[0] < 1082 or
                    pos(rows[105]) == pos(ref[105]) or any(r[62] >> 28 == 9 for r in rows[:221])):
                raise ValueError('Recheck westbound interruption')
        elif result[2:5] != [10, 32, 48] or result[8] or result[-4]:
            raise ValueError('Straight route mismatch')
    else:
        phases = list(measure(root, run, index, lab))
        if run == 2526 and phases[1][3] != 12:
            raise ValueError('Missing device at turn')
    if run == 2529:
        trace = root/f'azdense{lab}/user/sdmc/Vapecord/Walk2529.bin'
        import struct
        walk = list(struct.iter_unpack('<12I', trace.read_bytes()))
        if len(walk) != 420 or any(r[0] != t or (r[4], r[6]) != (rows[t][5], rows[t][7])
                                  for t, r in enumerate(walk)):
            raise ValueError('Unmatched movement trace')
        if drift and (any(r[1:4] != (13, 14, 49152) or r[11] != 65386 for r in walk[100:180])
                      or pos(rows[105]) == pos(ref[105]) or pos(rows[106])[1] != 911):
            raise ValueError('Recheck lateral movement')
    limit = 105 if observed or drift else 4300
    return [limit, *timing(rows, ref, run == 2528, limit)]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'matched_prefix', 'changes', 'skipped', 'first_diff', 'mature_diff',
                     'record_count', 'record_p95', 'record_max', 'choice_count', 'choice_p95', 'choice_max'])
    for run in RUNS:
        for index, lab in enumerate('ABCDUVYZ'):
            writer.writerow([run, lab, *verify(Path(sys.argv[1]), run, index, lab)])
