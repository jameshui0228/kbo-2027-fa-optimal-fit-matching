#!/usr/bin/env python3
"""
Standalone verification & summary demo for the 2027 KBO Unsigned FA Valuation & Optimal Fit study.
Reads only exported CSVs and outputs/fa_optimal_fit_verified.json with zero external raw-data dependencies.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERIFIED_JSON = ROOT / "outputs" / "fa_optimal_fit_verified.json"
DATA_DIR = ROOT / "outputs" / "data"


def main() -> None:
    d = json.loads(VERIFIED_JSON.read_text(encoding="utf-8"))
    csvs = sorted(DATA_DIR.glob("*.csv"))

    print("=" * 82)
    print("2027 KBO UNSIGNED FA VALUATION & OPTIMAL FIT — STANDALONE VERIFICATION SUMMARY")
    print("=" * 82)
    print(f"As of: {d['as_of_date']} | Valuation Rate: {d['krw_eok_per_war']:.1f}B KRW/WAR | Exported CSVs: {len(csvs)}")
    print()

    print("[1] TOP 8 UNSIGNED FA VALUATION & EXTERNAL BID CEILINGS")
    print(f"  {'Player':<10} {'Pos·Grd':<8} {'2027 WAR':>9} {'FairVal':>9} {'ExtCeil':>9} {'Best Fit':<10} {'Plan B':<10}")
    for r in d["top_recommendations"]:
        print(
            f"  {r['player']:<10} {r['pos'] + '·' + r['grade']:<8} {r['proj_war_2027']:>9.2f} "
            f"{r['fair_value_eok']:>7.1f}억 {r['ext_ceiling_eok']:>7.1f}억 "
            f"{r['best_overall_team']:<10} {r['best_external_team']:<10}"
        )
    print()

    print("[2] HUNGARIAN LINEAR ASSIGNMENT — GLOBAL EQUILIBRIUM (8 HEADLINE FAs)")
    for r in d["global_equilibrium"]:
        print(
            f"  {r['player']:<8} ({r['pos']}·{r['grade']}) -> {r['assigned_team']} {r['move_type']:<4} | "
            f"ΔWAR {r['delta_war_2027']:+.2f} | Top-5 {r['dp_top5']:+.1f}%p | FitScore {r['fit_score']:.1f}"
        )
    print()

    print("[3] 10,000-RUN 2027 MONTE CARLO OPTIMAL TEAM PACKAGES")
    for s in d["scenarios"]:
        print(
            f"  {s['scenario']:<34} | {s['wins_before']:.1f}->{s['wins_after']:.1f}W | "
            f"Top-5 {s['top5_before']:.1f}%->{s['top5_after']:.1f}% ({s['d_top5']:+.1f}%p) | "
            f"Champ {s['champ_before']:.1f}%->{s['champ_after']:.1f}% ({s['est_total_cost_eok']:.0f}억)"
        )
    print("=" * 82)


if __name__ == "__main__":
    main()
