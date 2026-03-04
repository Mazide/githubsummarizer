"""
Compare two stress test reports.

Usage:
    python compare_reports.py reports/a.json reports/b.json
    python compare_reports.py              # compare two latest reports
"""
import json
import sys
from pathlib import Path

REPORTS_DIR = Path(__file__).parent / "reports"


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def by_url(report: dict) -> dict[str, dict]:
    return {r["url"]: r for r in report["results"]}


def fmt_techs(techs: list | None) -> str:
    if not techs:
        return "—"
    return ", ".join(techs[:5]) + ("…" if len(techs) > 5 else "")


def compare(path_a: Path, path_b: Path) -> None:
    a, b = load(path_a), load(path_b)
    ma, mb = a["meta"], b["meta"]

    print(f"A: {path_a.name}  ({ma['timestamp'][:19]})")
    print(f"B: {path_b.name}  ({mb['timestamp'][:19]})")
    print()

    # summary stats
    print(f"{'':30s} {'A':>8} {'B':>8} {'Δ':>8}")
    print("-" * 58)
    print(f"{'passed':30s} {ma['passed']:>8} {mb['passed']:>8} {mb['passed']-ma['passed']:>+8}")
    print(f"{'failed':30s} {ma['failed']:>8} {mb['failed']:>8} {mb['failed']-ma['failed']:>+8}")
    print(f"{'total elapsed (s)':30s} {ma['total_elapsed']:>8.1f} {mb['total_elapsed']:>8.1f} {mb['total_elapsed']-ma['total_elapsed']:>+8.1f}")
    print(f"{'avg elapsed (s)':30s} {ma['avg_elapsed']:>8.1f} {mb['avg_elapsed']:>8.1f} {mb['avg_elapsed']-ma['avg_elapsed']:>+8.1f}")
    print()

    ra, rb = by_url(a), by_url(b)
    all_urls = sorted(set(ra) | set(rb))

    changed = []
    for url in all_urls:
        ea = ra.get(url)
        eb = rb.get(url)
        name = url.split("github.com/")[-1]

        if ea is None:
            changed.append(("NEW", name, None, eb))
        elif eb is None:
            changed.append(("GONE", name, ea, None))
        elif ea["ok"] != eb["ok"]:
            changed.append(("STATUS", name, ea, eb))
        elif abs(eb["elapsed"] - ea["elapsed"]) > 3:
            changed.append(("TIMING", name, ea, eb))

    if not changed:
        print("No notable changes between runs.")
        return

    print("Changes:")
    print()
    for kind, name, ea, eb in changed:
        if kind == "NEW":
            status = "OK" if eb["ok"] else "FAIL"
            print(f"  [NEW   ] {name}  → {status} {eb['elapsed']:.1f}s")
        elif kind == "GONE":
            print(f"  [GONE  ] {name}")
        elif kind == "STATUS":
            old = "OK" if ea["ok"] else "FAIL"
            new = "OK" if eb["ok"] else "FAIL"
            print(f"  [STATUS] {name}")
            print(f"           {old} → {new}")
            if not eb["ok"]:
                print(f"           error: {eb['error']}")
            else:
                print(f"           techs: {fmt_techs(eb['technologies'])}")
        elif kind == "TIMING":
            delta = eb["elapsed"] - ea["elapsed"]
            print(f"  [TIMING] {name}  {ea['elapsed']:.1f}s → {eb['elapsed']:.1f}s  ({delta:+.1f}s)")

    print()

    # per-repo timing table for repos present in both
    common = [(url, ra[url], rb[url]) for url in all_urls if url in ra and url in rb]
    if common:
        print(f"{'Repo':45s} {'A (s)':>7} {'B (s)':>7} {'Δ (s)':>7}  status")
        print("-" * 75)
        for url, ea, eb in common:
            name = url.split("github.com/")[-1][:44]
            delta = eb["elapsed"] - ea["elapsed"]
            status = ""
            if ea["ok"] != eb["ok"]:
                status = f"{'OK' if ea['ok'] else 'FAIL'} → {'OK' if eb['ok'] else 'FAIL'}"
            print(f"  {name:43s} {ea['elapsed']:>7.1f} {eb['elapsed']:>7.1f} {delta:>+7.1f}  {status}")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        path_a, path_b = Path(sys.argv[1]), Path(sys.argv[2])
    elif len(sys.argv) == 1:
        reports = sorted(REPORTS_DIR.glob("*.json"))
        if len(reports) < 2:
            print("Need at least 2 reports in reports/ to compare.")
            sys.exit(1)
        path_a, path_b = reports[-2], reports[-1]
        print(f"Auto-selected latest two reports.")
    else:
        print(__doc__)
        sys.exit(1)

    compare(path_a, path_b)
