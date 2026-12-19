import unittest

from compare_resident_switch import check_empty_visit, gameplay


def history():
    rows = []
    for cycle, key in enumerate((10, 20, 10)):
        title = [0]*16
        title[0], title[2] = cycle, 94
        if cycle == 1:
            title[7:9] = 10, 2
        rows.append(title)
        for sample in range(1, 890):
            row = [0]*16
            row[0] = cycle
            row[4] = sample
            row[6] = row[7] = key
            if cycle < 2:
                row[5] = {650: 8, 758: 1, 858: 1}.get(sample, 0)
            if cycle == 0 and sample == 350:
                row[5] = 2048
            if cycle == 1:
                row[8:14] = 12, 0x7ffe, 32, 17, 0, 9
            elif cycle == 0 and sample <= 350:
                row[8:14] = 1, 0x7ffe, 2, 2, 2, 0
            else:
                row[8:14] = 1 if cycle == 0 else 2, 0x29ef, 1, 1, 1, 0
            row[15] = (1 << row[11])-1
            rows.append(tuple(row))
        menu = title.copy()
        menu[2] = 96
        rows.append(menu)
    return rows


class ResidentSwitchTests(unittest.TestCase):
    def test_returns_to_correct_resident(self):
        rows = history()
        gameplay(rows, 20, 10, 0x29ef, 2026)
        with self.assertRaises(ValueError):
            gameplay(rows, 20, 10, 0x29ef, 2025)
        with self.assertRaises(ValueError):
            gameplay(rows, 20, 10, 0x29ef, 2027)
        next(r for r in rows if r[0] == 1 and r[2] == 94)[8] = 1
        gameplay(rows, 20, 10, 0x29ef, 2027)

    def test_direct_reload_requires_published_generation(self):
        rows = [list(r) for r in history() if r[0] != 1]
        for r in rows:
            if r[0] == 2:
                r[0] = 1
                if r[2] == 94:
                    r[7:9] = 10, 1
        gameplay(list(map(tuple, rows)), 20, 10, 0x29ef, 2029)
        for r in rows:
            if r[0] == 1 and r[6]:
                r[8] = 1
        with self.assertRaises(ValueError):
            gameplay(list(map(tuple, rows)), 20, 10, 0x29ef, 2029)
        gameplay(list(map(tuple, rows)), 20, 10, 0x29ef, 2028)

    def test_two_failed_writes_with_intervening_mayor_save(self):
        rows = history()
        next(r for r in rows if r[0] == 1 and r[2] == 94)[8] = 1
        gameplay(rows, 20, 10, 0x29ef, 2035)
        for run in (2034, 2036):
            with self.assertRaises(ValueError):
                gameplay(rows, 20, 10, 0x29ef, run)
        for i, row in enumerate(rows):
            if row[0] == 2 and row[6]:
                rows[i] = row[:8] + (1,) + row[9:]
        for run in (2034, 2036):
            gameplay(rows, 20, 10, 0x29ef, run)
        with self.assertRaises(ValueError):
            gameplay(rows, 20, 10, 0x29ef, 2035)

    def test_empty_visit_requires_generation_and_no_transient_actor(self):
        rows = [(0, 0, 94) + (0,)*13]
        rows.extend((0, t, 0, t, t, 0, 10, 10, 3, 0x29ef, 0, 0, 0, 0, 6, 0)
                    for t in range(1, 1401))
        check_empty_visit(rows, 10, 0x29ef)
        with self.assertRaises(ValueError):
            check_empty_visit(rows[:-1], 10, 0x29ef)
        for field, value in ((5, 2048), (6, 20), (7, 20), (8, 2), (9, 0x7ffe),
                             (10, 1), (11, 1), (12, 1), (13, 1), (15, 2)):
            with self.subTest(field=field):
                changed = rows.copy()
                row = list(rows[1])
                row[field] = value
                changed[1] = tuple(row)
                with self.assertRaises(ValueError):
                    check_empty_visit(changed, 10, 0x29ef)

    def test_rejects_stale_state(self):
        for cycle, sample, field, value in (
            (0, 350, 5, 0), (0, 650, 5, 0), (1, 0, 15, 1), (1, 401, 12, 1),
            (2, 412, 6, 20), (2, 420, 7, 20), (2, 430, 8, 1),
            (2, 440, 9, 0x7ffe), (2, 450, 10, 2), (2, 460, 15, 3),
        ):
            with self.subTest(cycle=cycle, sample=sample, field=field):
                rows = history()
                index = next(i for i, r in enumerate(rows) if r[0] == cycle and r[4] == sample)
                row = list(rows[index])
                row[field] = value
                rows[index] = tuple(row)
                with self.assertRaises(ValueError):
                    gameplay(rows, 20, 10, 0x29ef, 2026)
