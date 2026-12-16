import io
import unittest
import compare
import make_comparison


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.rows = compare.cases()
        self.log = [
            "2 29E5 1 0 1 begin",
            "2 29E5 1 0 1 ready 0 BC4764 BB7434 FFFFFFFF 0 272 431 8000 272 400",
            "2 29E5 1 0 1 end 1 100095E 4 98 1 0 1",
        ]

    def test_manifest(self):
        self.assertEqual(len(self.rows), 97)
        self.assertEqual(sum(r["input"] == "idle" for r in self.rows), 38)
        follow = compare.follow_up(self.rows)
        self.assertEqual(follow[0]["input"], "tap/cancel")
        self.assertEqual(self.rows[0]["input"], "idle")

    def test_generated_overlay(self):
        for scene in ("inside", "outside"):
            for follow, expected in ((False, 97), (True, 38)):
                source, panel = make_comparison.generate(scene, follow)
                self.assertEqual(source.count("comparison::step(player);"), 1)
                self.assertEqual(panel.count("comparison::pad(*pad);"), 1)
                cases = source.split("constexpr Case cases[] = {")[1].split("};")[0]
                self.assertEqual(cases.count("{"), expected)
                self.assertIn("DisposableComparison.flag", source)
        with self.assertRaises(ValueError):
            make_comparison.generate("outside", start=97)

    def test_identity_and_order(self):
        for bad in ("2 29E4 1 0 1 begin", "2 29E5 1 0 0 begin",
                    "-1 30CB 83 0 0 begin", self.log[1], self.log[2]):
            with self.assertRaises(ValueError):
                compare.read_log([bad], self.rows)

    def test_interrupted_attempt(self):
        inside = compare.read_log(self.log, self.rows)
        outside = compare.read_log(self.log + self.log[:2], self.rows)
        self.assertEqual(outside[2]["status"], "ready")
        counts = compare.report(self.rows, inside, outside, io.StringIO())
        self.assertEqual(counts["incomplete"], len(self.rows))

    def test_follow_up_requires_taps(self):
        with self.assertRaises(ValueError):
            compare.read_log(["0 29E0 23 0 0 begin"], compare.follow_up(self.rows))

    def test_different_starts_and_signals(self):
        a = compare.read_log(self.log, self.rows)[2]
        row = dict(self.rows[2], kind="2")
        self.assertEqual(compare.compare(row, a, a), "same sampled transition")
        for update, result in [
            (dict(initial=1, final=0), "different start"),
            (dict(final=0), "check switch"),
            (dict(cue=0), "check cue"),
            (dict(live=False), "check handle"),
        ]:
            self.assertEqual(compare.compare(row, a, dict(a, **update)), result)
        self.assertEqual(compare.compare(self.rows[0], a, a), "idle only")
        self.assertEqual(compare.compare(self.rows[2], a, a), "manual review")


if __name__ == "__main__":
    unittest.main()
