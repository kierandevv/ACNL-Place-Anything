"""Generate an isolated Azahar-only comparison overlay under local/."""
from pathlib import Path
import argparse
import compare

ROOT = Path(__file__).resolve().parents[1]


def inject(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Expected one injection site for {before!r}")
    return source.replace(before, after)


def generate(scene, follow=False, start=0, matched=False, review=False, motion=False):
    if sum((matched, follow, review, motion))>1:
        raise ValueError("Choose a single comparison pass")
    if scene not in ("inside", "outside"):
        raise ValueError("Unknown scene")
    rows = compare.cases()
    if not 0 <= start < len(rows):
        raise ValueError("Invalid start index")
    subset = compare.matched_cases(rows) if matched else range(len(rows))
    if review:
        subset = compare.matched_cases(rows, "manual review")
    if motion:
        subset = compare.motion_cases(rows)
        review = True
    selected = []
    for i, row in enumerate(rows):
        if i not in subset or i < start or (follow and row["input"] != "idle"):
            continue
        tap = "true" if follow or review or row["input"] == "tap" else "false"
        selected.append("    {%d,0x%s,%s,%s,%s}," %
                        (i, row["item"], row["kind"], row["shape"], tap))
    if not selected:
        raise ValueError("No matching cases")
    overlay = (compare.CASES.parent / "sampler.inc").read_text()
    suffix = "motion" if motion else "review" if review else "matched" if matched else "follow" if follow else "baseline"
    for token, value in (("@ROOM@", "3" if scene == "inside" else "0"),
                         ("@REVIEW@", str(review).lower()),
                         ("@MATCHED@", str(matched).lower()),
                         ("@FOLLOW@", str(follow or review).lower()),
                         ("@LOG@", f"compare-{scene}-{suffix}-{start}"),
                         ("@CASES@", "\n".join(selected))):
        overlay = inject(overlay, token, value)
    src = (ROOT / "plugin/Outdoor.cpp").read_text()
    site = '#include "Services.inc"'
    src = inject(src, site, "namespace comparison { void pad(outdoor::PadSample&); }\n" + site)
    site = "void restoreVillage(u32 player,bool entering=false);"
    src = inject(src, site, overlay + "\n" + site)
    site = "    if (loading) openLayout(key);"
    src = inject(src, site, site + "\n    if (loading) comparison::prepare();")
    site = "    const bool ok=HookContext::GetCurrent().OriginalFunction<bool,u32>(player);"
    src = inject(src, site, site + "\n    comparison::step(player);")
    panel = (ROOT / "plugin/Playlist.inc").read_text()
    site = "    upperModifier=(pad->held&512)!=0;"
    panel = inject(panel, site, "    comparison::pad(*pad);\n" + site)
    return src, panel


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", choices=["inside", "outside"])
    parser.add_argument("--follow", action="store_true")
    parser.add_argument("--matched", action="store_true")
    parser.add_argument("--motion", action="store_true")
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--start", type=int, default=0)
    args = parser.parse_args()
    src, panel = generate(args.scene, args.follow, args.start, args.matched, args.review, args.motion)
    target = ROOT / "local/comparison"
    target.mkdir(parents=True, exist_ok=True)
    (target / "Outdoor.cpp").write_text(src)
    (target / "Playlist.inc").write_text(panel)
