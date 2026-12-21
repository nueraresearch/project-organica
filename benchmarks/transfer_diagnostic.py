"""Saved-artifact transfer diagnostic for Project Organica.

Reads docs/functional_utility_transfer_replication.json and reports whether the
withheld and transfer margins co-vary across seeds, whether headroom is stable,
and whether positive rates are consistent.  No engine run, no database.

Pre-registration context: docs/FUNCTIONAL-UTILITY-TRANSFER-PREREGISTRATION.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

ARTIFACT = REPO / "docs" / "functional_utility_transfer_replication.json"


def load_artifact(path: Path = ARTIFACT) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _corr(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = (sum((x - mx) ** 2 for x in xs)) ** 0.5
    dy = (sum((y - my) ** 2 for y in ys)) ** 0.5
    if dx == 0 or dy == 0:
        return None
    return round(num / (dx * dy), 6)


def run_diagnostic(path: Path = ARTIFACT) -> dict[str, Any]:
    art = load_artifact(path)
    seeds = art.get("runs", [])

    withheld_margins = []
    transfer_margins = []
    withheld_headrooms = []
    transfer_headrooms = []
    withheld_rates = []
    transfer_rates = []
    for s in seeds:
        w = s["withheld"]
        t = s["transfer"]
        withheld_margins.append(w["margin_baseline_minus_organica"])
        transfer_margins.append(t["margin_baseline_minus_organica"])
        withheld_headrooms.append(w["difficulty"]["headroom_log_loss"])
        transfer_headrooms.append(t["difficulty"]["headroom_log_loss"])
        withheld_rates.append(w["label_balance"]["positive_rate"])
        transfer_rates.append(t["label_balance"]["positive_rate"])

    return {
        "ok": True,
        "n_seeds": len(seeds),
        "withheld_margin": {
            "min": min(withheld_margins), "max": max(withheld_margins),
            "mean": round(sum(withheld_margins) / len(withheld_margins), 6),
        },
        "transfer_margin": {
            "min": min(transfer_margins), "max": max(transfer_margins),
            "mean": round(sum(transfer_margins) / len(transfer_margins), 6),
        },
        "withheld_headroom": {
            "min": min(withheld_headrooms), "max": max(withheld_headrooms),
            "mean": round(sum(withheld_headrooms) / len(withheld_headrooms), 6),
        },
        "transfer_headroom": {
            "min": min(transfer_headrooms), "max": max(transfer_headrooms),
            "mean": round(sum(transfer_headrooms) / len(transfer_headrooms), 6),
        },
        "positive_rate_withheld": sorted(set(withheld_rates)),
        "positive_rate_transfer": sorted(set(transfer_rates)),
        "corr_withheld_vs_transfer_margin": _corr(withheld_margins, transfer_margins),
        "transfer_pass_count": sum(1 for m in transfer_margins if m >= 0.05),
        "withheld_pass_count": sum(1 for m in withheld_margins if m >= 0.05),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, default=ARTIFACT)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    result = run_diagnostic(args.artifact)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("transfer diagnostic: %s" % ("ok" if result["ok"] else "failed"))
        print("seeds: %d" % result["n_seeds"])
        print("withheld margin: %.6f .. %.6f (mean %.6f)"
              % (result["withheld_margin"]["min"], result["withheld_margin"]["max"],
                 result["withheld_margin"]["mean"]))
        print("transfer margin: %.6f .. %.6f (mean %.6f)"
              % (result["transfer_margin"]["min"], result["transfer_margin"]["max"],
                 result["transfer_margin"]["mean"]))
        print("withheld headroom: %.6f .. %.6f" % (result["withheld_headroom"]["min"],
              result["withheld_headroom"]["max"]))
        print("transfer headroom: %.6f .. %.6f" % (result["transfer_headroom"]["min"],
              result["transfer_headroom"]["max"]))
        print("positive rates withheld/transfer: %s / %s"
              % (result["positive_rate_withheld"], result["positive_rate_transfer"]))
        print("corr(withheld, transfer) margin: %s" % result["corr_withheld_vs_transfer_margin"])
        print("passes: withheld %d/%d, transfer %d/%d"
              % (result["withheld_pass_count"], result["n_seeds"],
                 result["transfer_pass_count"], result["n_seeds"]))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())