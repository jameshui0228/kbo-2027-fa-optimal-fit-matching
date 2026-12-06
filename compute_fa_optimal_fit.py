#!/usr/bin/env python3
"""
2027 KBO 미계약 FA 3D 트래킹 적정가치 & 10개 구단 최적 매칭(Optimal Fit) 파이프라인
- 2026년 12월 6일 기준 (구자욱 SSG 8년 308억 · 원태인 삼성 4년 195억 · 최지훈 67억 · 양의지 55억 체결 반영)
- 2023–2026 KBO 882,837구 3D 트래킹 + ML Stuff+/Location+/Pitching+ + Statiz 4개 시즌 결합
- 14명 주요 미계약 FA의 결과 vs 3D 과정 괴리 진단, 다년 에이징 커브 공정가치(억원), A/B/C 등급 보상 차감 순가치
- 10개 구단 포지션별 2027 전력 공백(C/IF/OF/SP/RP) × 10,000회 2027 몬테카를로 5강·우승 레버리지 최적 매칭
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

TCODE_KO = {
    1001: "삼성",
    2002: "KIA",
    3001: "롯데",
    5002: "LG",
    6002: "두산",
    7002: "한화",
    9002: "SSG",
    10001: "키움",
    11001: "NC",
    12001: "KT",
}

# Verified Dec 6, 2026 unsigned 2027 KBO FA metadata (official KBO grade, 2027 season age, incumbent team, position)
UNSIGNED_META = [
    {"name": "홍창기", "team": "LG", "pos": "OF", "grade": "A", "age27": 34, "term_yrs": 4, "sal26_krw_eok": 5.5},
    {"name": "박동원", "team": "LG", "pos": "C", "grade": "B", "age27": 37, "term_yrs": 3, "sal26_krw_eok": 12.0},
    {"name": "정수빈", "team": "두산", "pos": "OF", "grade": "B", "age27": 37, "term_yrs": 3, "sal26_krw_eok": 6.0},
    {"name": "김호령", "team": "KIA", "pos": "OF", "grade": "C", "age27": 35, "term_yrs": 3, "sal26_krw_eok": 2.2},
    {"name": "권희동", "team": "NC", "pos": "OF", "grade": "B", "age27": 36, "term_yrs": 3, "sal26_krw_eok": 2.5},
    {"name": "김민혁", "team": "KT", "pos": "OF", "grade": "A", "age27": 32, "term_yrs": 3, "sal26_krw_eok": 3.0},
    {"name": "배정대", "team": "KT", "pos": "OF", "grade": "A", "age27": 32, "term_yrs": 3, "sal26_krw_eok": 3.4},
    {"name": "최재훈", "team": "한화", "pos": "C", "grade": "B", "age27": 38, "term_yrs": 2, "sal26_krw_eok": 6.0},
    {"name": "김태군", "team": "KIA", "pos": "C", "grade": "B", "age27": 37, "term_yrs": 2, "sal26_krw_eok": 6.0},
    {"name": "김상수", "team": "KT", "pos": "IF", "grade": "B", "age27": 37, "term_yrs": 2, "sal26_krw_eok": 5.0},
    {"name": "박상원", "team": "한화", "pos": "RP", "grade": "A", "age27": 33, "term_yrs": 4, "sal26_krw_eok": 2.8},
    {"name": "박치국", "team": "두산", "pos": "RP", "grade": "B", "age27": 29, "term_yrs": 4, "sal26_krw_eok": 2.4},
    {"name": "한승혁", "team": "KT", "pos": "RP", "grade": "B", "age27": 34, "term_yrs": 3, "sal26_krw_eok": 2.2},
    {"name": "김민수", "team": "KT", "pos": "RP", "grade": "B", "age27": 35, "term_yrs": 3, "sal26_krw_eok": 2.5},
]

# KBO 2026–2027 Market Clearing Value per WAR (calibrated to 원태인 195억/4yr, 구자욱 308억/8yr, 최지훈 67억/4yr, 양의지 55억/2yr)
KRW_EOK_PER_WAR = 9.0  # 9.0억 원 per 1.0 WAR (conservative market clearing rate; elite scarcity pushes to 10-11억)
DISCOUNT_RATE = 0.05

# External FA Grade Compensation Tax (in WAR-equivalent & 억원):
# A-grade: 1 player outside 20-man protected list (~1.8 WAR asset value = ~16억) + 200% salary
# B-grade: 1 player outside 25-man protected list (~0.7 WAR asset value = ~6.5억) + 100% salary
# C-grade: NO player compensation + 150% salary only
GRADE_ASSET_PENALTY_EOK = {"A": 16.0, "B": 6.5, "C": 0.0}
GRADE_CASH_MULT = {"A": 2.0, "B": 1.0, "C": 1.5}

# Park HR / Offensive adjustment for hitters (moving to hitter-friendly vs pitcher-friendly park)
PARK_BAT_ADJ = {
    "삼성": +0.18,  # 라팍 (strongest hitter park)
    "SSG": +0.12,   # 문학
    "한화": +0.08,  # 대전 신구장
    "NC": +0.06,    # 창원
    "KT": +0.02,    # 수원
    "KIA": 0.00,    # 광주
    "롯데": 0.00,   # 사직
    "키움": -0.02,  # 고척
    "LG": -0.10,    # 잠실
    "두산": -0.10,  # 잠실
}


def pos_bucket(row: pd.Series) -> str:
    pos = row["p_position"]
    if pos == 1 or (pd.notna(row["IP"]) and row["IP"] > 0 and (pd.isna(row["PA"]) or row["PA"] < 20)):
        return "SP" if (pd.notna(row["GS"]) and row["GS"] >= 5) else "RP"
    if pos == 2:
        return "C"
    if pos in (7, 8, 9):
        return "OF"
    return "IF"  # 3,4,5,6,10 (IF/DH)


def aging_delta(age: int, pos: str) -> float:
    if pos == "RP":
        if age <= 29:
            return +0.05
        if age <= 32:
            return -0.10
        return -0.22
    if pos == "C":
        if age <= 33:
            return -0.18
        if age <= 36:
            return -0.32
        return -0.45
    # OF / IF
    if age <= 31:
        return -0.05
    if age <= 34:
        return -0.22
    if age <= 36:
        return -0.35
    return -0.45


def simulate_season_mc(
    team_wins_mean: dict[str, float],
    n_sims: int = 10000,
    seed: int = 2027,
    sigma: float = 6.8,
) -> pd.DataFrame:
    """Vectorized 10,000-run KBO 144-game Monte Carlo season simulation."""
    rng = np.random.default_rng(seed)
    teams = list(team_wins_mean.keys())
    means = np.array([team_wins_mean[t] for t in teams], dtype=float)
    # Draw independent team performance shocks, then re-center each season to 720 total wins (144*10/2)
    draws = rng.normal(loc=means[:, None], scale=sigma, size=(len(teams), n_sims))
    draws = draws - (draws.mean(axis=0, keepdims=True) - 72.0)
    # Ranks: 1 = highest wins
    order = np.argsort(-draws, axis=0)
    ranks = np.empty_like(order)
    cols = np.arange(n_sims)
    for r in range(len(teams)):
        ranks[order[r, :], cols] = r + 1

    # KBO Postseason Championship Probability by regular-season finish (historical KBO step-ladder):
    # 1st: 58%, 2nd: 22%, 3rd: 11%, 4th: 6%, 5th: 3% (sums to 100%)
    ks_weights = np.array([0.58, 0.22, 0.11, 0.06, 0.03, 0.0, 0.0, 0.0, 0.0, 0.0])
    ks_prob = ks_weights[ranks - 1].mean(axis=1) * 100.0
    rows = []
    for i, t in enumerate(teams):
        rows.append(
            {
                "team": t,
                "exp_wins": float(draws[i].mean()),
                "p_top5": float((ranks[i] <= 5).mean() * 100.0),
                "p_top2": float((ranks[i] <= 2).mean() * 100.0),
                "p_1st": float((ranks[i] == 1).mean() * 100.0),
                "p_champ": float(ks_prob[i]),
            }
        )
    return pd.DataFrame(rows).set_index("team")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--statiz-dir", default=os.environ.get("STATIZ_DIR", "data/statiz_tables"))
    parser.add_argument("--pbp-dir", default=os.environ.get("KBO_PBP_DIR", "data/hf_kbo_pbp"))
    parser.add_argument("--stuff-csv", default=os.environ.get("KBO_STUFF_CSV", "data/kbo_stuff_location_pitching_plus_2023_2026.csv"))
    parser.add_argument("--out-dir", default="outputs")
    args = parser.parse_args()

    statiz_dir = Path(args.statiz_dir)
    pbp_dir = Path(args.pbp_dir)
    stuff_csv = Path(args.stuff_csv)
    out_dir = Path(args.out_dir)
    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load 2023-2026 Statiz basic + 882,837-pitch 3D tracking + Stuff+
    psb = pd.read_csv(statiz_dir / "player_season_basic.csv")
    psb["team"] = psb["t_code"].map(TCODE_KO)
    stf = pd.read_csv(stuff_csv)

    pbp = pd.concat(
        [pd.read_parquet(pbp_dir / f"kbo_pbp_{yr}.parquet").assign(year=yr) for yr in [2023, 2024, 2025, 2026]],
        ignore_index=True,
    )
    pbp["in_zone"] = (
        (pbp["plate_x"].abs() <= 0.83)
        & (pbp["plate_z"] >= pbp["sz_bot"])
        & (pbp["plate_z"] <= pbp["sz_top"])
    ).astype(int)
    pbp["is_swing"] = pbp["pitch_result"].isin(["S", "F", "H", "W", "V"]).astype(int)
    pbp["is_whiff"] = pbp["pitch_result"].isin(["S", "V"]).astype(int)
    pbp["is_csw"] = pbp["pitch_result"].isin(["T", "S", "V"]).astype(int)
    pbp["ooz"] = 1 - pbp["in_zone"]
    pbp["ooz_sw"] = pbp["ooz"] * pbp["is_swing"]
    pbp["iz_sw"] = pbp["in_zone"] * pbp["is_swing"]
    pbp["iz_wh"] = pbp["in_zone"] * pbp["is_whiff"]
    dy = 1.417 - pbp["release_pos_y"]
    disc = pbp["vy0"] ** 2 + 2.0 * pbp["ay"] * dy
    t_plate = np.where(
        disc > 0,
        (-pbp["vy0"] - np.sqrt(np.maximum(disc, 0.0))) / np.where(pbp["ay"].abs() > 1e-6, pbp["ay"], np.nan),
        np.nan,
    )
    pbp["ivb_in"] = 0.5 * (pbp["az"] + 32.174) * (t_plate ** 2) * 12.0

    # League 2026 hitter 3D benchmarks
    p26_pbp = pbp[pbp["year"] == 2026]
    lg_chase26 = float(p26_pbp["ooz_sw"].sum() / p26_pbp["ooz"].sum() * 100.0)
    lg_whiff26 = float(p26_pbp["is_whiff"].sum() / p26_pbp["is_swing"].sum() * 100.0)
    lg_zcon26 = float((1.0 - p26_pbp["iz_wh"].sum() / p26_pbp["iz_sw"].sum()) * 100.0)

    # 2. Build 14 Unsigned FAs 3D Diagnostic & Fair Valuation Table
    fa_rows = []
    hong_4yr = []
    rp_4yr = []

    for meta in UNSIGNED_META:
        nm = meta["name"]
        pos = meta["pos"]
        grade = meta["grade"]
        age27 = meta["age27"]
        term = meta["term_yrs"]
        sal26 = meta["sal26_krw_eok"]

        if pos != "RP":
            # Aggregate per season in case of mid-season trade (e.g. 김태군 2023)
            g = (
                psb[(psb["p_name"] == nm) & (psb["PA"] >= 40)]
                .groupby("year", as_index=False)
                .agg(
                    PA=("PA", "sum"), AB=("AB", "sum"), H=("H", "sum"),
                    HR=("HR", "sum"), BB=("BB", "sum"), SO=("SO", "sum"), SF=("SF", "sum"),
                    WAR=("WAR", "sum"),
                    OPS=("OPS", lambda s: np.average(s, weights=psb.loc[s.index, "PA"])),
                    wRCplus=("wRCplus", lambda s: np.average(s, weights=psb.loc[s.index, "PA"])),
                )
                .sort_values("year")
            )
            g["babip"] = (g["H"] - g["HR"]) / np.maximum(g["AB"] - g["SO"] - g["HR"] + g["SF"].fillna(0), 1)
            g["bb_pct"] = g["BB"] / g["PA"] * 100.0
            g["k_pct"] = g["SO"] / g["PA"] * 100.0

            # 3D tracking by year
            hb = pbp[pbp["batter_name"] == nm].groupby("year", as_index=False)[
                ["ooz", "ooz_sw", "is_swing", "is_whiff", "iz_sw", "iz_wh"]
            ].sum()
            hb["chase"] = hb["ooz_sw"] / np.maximum(hb["ooz"], 1) * 100.0
            hb["whiff"] = hb["is_whiff"] / np.maximum(hb["is_swing"], 1) * 100.0
            hb["zcon"] = (1.0 - hb["iz_wh"] / np.maximum(hb["iz_sw"], 1)) * 100.0
            g = g.merge(hb[["year", "chase", "whiff", "zcon"]], on="year", how="left")

            if nm == "홍창기":
                for r in g.itertuples():
                    hong_4yr.append(
                        {
                            "year": int(r.year), "PA": int(r.PA), "OPS": round(float(r.OPS), 3),
                            "wRCplus": round(float(r.wRCplus), 1), "WAR": round(float(r.WAR), 2),
                            "BABIP": round(float(r.babip), 3), "BB_pct": round(float(r.bb_pct), 1),
                            "K_pct": round(float(r.k_pct), 1), "Chase_pct": round(float(r.chase), 1),
                            "Whiff_pct": round(float(r.whiff), 1), "ZCon_pct": round(float(r.zcon), 1),
                        }
                    )

            r26 = g[g["year"] == 2026].iloc[0]
            # PA-weighted multi-year WAR (prevents injury/bench 67-PA micro-seasons from distorting full-time starters!)
            yr_w = {2023: 0.12, 2024: 0.23, 2025: 0.30, 2026: 0.35}
            w_sum, val_sum = 0.0, 0.0
            for r in g.itertuples():
                wt = yr_w.get(int(r.year), 0.0) * min(float(r.PA) / 380.0, 1.0)
                if wt > 0:
                    w_sum += wt
                    val_sum += wt * float(r.WAR)
            base_war = val_sum / w_sum

            # 3D Process & BABIP Rebound Adjustment:
            car_babip = float(np.average(g["babip"], weights=g["PA"]))
            babip_gap = car_babip - float(r26["babip"])
            disc_adj = 0.0
            if float(r26["chase"]) <= 20.0 and float(r26["zcon"]) >= 89.0:
                disc_adj += 0.35  # elite eye + contact (권희동)
            elif float(r26["chase"]) <= 18.0 and float(r26["zcon"]) < 88.0:
                disc_adj -= 0.15  # eye intact but contact/bat-speed drop warning (홍창기)
            elif float(r26["chase"]) >= 32.0:
                disc_adj -= 0.25  # high-chase volatility risk (김호령, 배정대)

            babip_rebound = float(np.clip(babip_gap * 4.5, -0.30, 0.50)) if float(r26["PA"]) >= 200 else 0.0
            proj27_war = max(0.25, base_war + babip_rebound + disc_adj + aging_delta(age27, pos))

            # ABS Catcher Framing Structural Adjustment (박동원 framing drag removed vs 최재훈 +7.5R framing erased)
            if nm == "박동원":
                proj27_war += 0.25
            elif nm == "최재훈":
                # Also account for severe 2026 decline (122 PA, OPS .462, age 38)
                proj27_war = max(0.35, min(proj27_war * 0.55, 1.15))

            war26 = float(r26["WAR"])
            ops26 = float(r26["OPS"])
            wrc26 = float(r26["wRCplus"])
            babip26 = float(r26["babip"])
            chase26 = float(r26["chase"])
            whiff26 = float(r26["whiff"])
            zcon26 = float(r26["zcon"])
            bb26 = float(r26["bb_pct"])
            k26 = float(r26["k_pct"])
            era26 = fip26 = stuff26 = loc26 = pit26 = ffv26 = zone26 = csw26 = np.nan

            # Mispricing Index = Projected 2027 WAR - 2026 Headline WAR (positive = Undervalued Buy-Low!)
            misprice_war = proj27_war - war26

        else:
            # Bullpen FA
            g = psb[(psb["p_name"] == nm) & (psb["IP"] >= 15)].sort_values("year").copy()
            st_sub = stf[stf["name"] == nm].rename(columns={"season": "year"})
            g = g.merge(st_sub[["year", "Stuff_plus", "Location_plus", "Pitching_plus"]], on="year", how="left")
            p_tr = pbp[pbp["pitcher_name"] == nm].groupby("year", as_index=False).agg(
                zone=("in_zone", lambda s: s.mean() * 100.0),
                csw=("is_csw", lambda s: s.mean() * 100.0),
                sw=("is_swing", "sum"),
                wh=("is_whiff", "sum"),
            )
            p_tr["whiff"] = p_tr["wh"] / np.maximum(p_tr["sw"], 1) * 100.0
            ff_tr = pbp[(pbp["pitcher_name"] == nm) & (pbp["pitch_type"] == "FF")].groupby("year", as_index=False).agg(
                ff_v=("release_speed_kmh", "mean"), ff_ivb=("ivb_in", "mean")
            )
            g = g.merge(p_tr[["year", "zone", "csw", "whiff"]], on="year", how="left").merge(ff_tr, on="year", how="left")

            for r in g.itertuples():
                rp_4yr.append(
                    {
                        "name": nm, "year": int(r.year), "team": str(r.team), "IP": round(float(r.IP), 1),
                        "ERA": round(float(r.ERA), 2), "FIP": round(float(r.FIP), 2), "WAR": round(float(r.WAR), 2),
                        "FF_v": round(float(r.ff_v), 1) if pd.notna(r.ff_v) else np.nan,
                        "FF_iVB": round(float(r.ff_ivb), 1) if pd.notna(r.ff_ivb) else np.nan,
                        "Zone_pct": round(float(r.zone), 1) if pd.notna(r.zone) else np.nan,
                        "CSW_pct": round(float(r.csw), 1) if pd.notna(r.csw) else np.nan,
                        "Whiff_pct": round(float(r.whiff), 1) if pd.notna(r.whiff) else np.nan,
                        "Stuff_plus": round(float(r.Stuff_plus), 1) if pd.notna(r.Stuff_plus) else np.nan,
                        "Location_plus": round(float(r.Location_plus), 1) if pd.notna(r.Location_plus) else np.nan,
                        "Pitching_plus": round(float(r.Pitching_plus), 1) if pd.notna(r.Pitching_plus) else np.nan,
                    }
                )

            r26 = g[g["year"] == 2026].iloc[0]
            # Project 2027 Reliever WAR from FIP + ML Pitching+ (not noisy reliever ERA!)
            # KBO 60 IP reliever WAR mapping: FIP 3.50 -> ~1.65 WAR, FIP 4.00 -> ~1.10 WAR, FIP 4.50 -> ~0.55 WAR, FIP 5.00 -> ~0.10 WAR
            yr_w = {2023: 0.10, 2024: 0.20, 2025: 0.30, 2026: 0.40}
            w_fip = sum(yr_w.get(int(r.year), 0) * float(r.FIP) for r in g.itertuples()) / sum(yr_w.get(int(r.year), 0) for r in g.itertuples())
            pit_plus_26 = float(r26["Pitching_plus"])
            # Blend FIP-implied WAR + Pitching+ adjustment (+0.045 WAR per Pitching+ point above 100)
            fip_war = max(0.10, (5.10 - w_fip) * 1.05)
            pit_adj = (pit_plus_26 - 100.0) * 0.045
            proj27_war = max(0.25, fip_war + pit_adj + aging_delta(age27, "RP"))

            war26 = float(r26["WAR"])
            era26 = float(r26["ERA"])
            fip26 = float(r26["FIP"])
            stuff26 = float(r26["Stuff_plus"])
            loc26 = float(r26["Location_plus"])
            pit26 = float(r26["Pitching_plus"])
            ffv26 = float(r26["ff_v"])
            zone26 = float(r26["zone"])
            csw26 = float(r26["csw"])
            whiff26 = float(r26["whiff"])
            ops26 = wrc26 = babip26 = chase26 = zcon26 = bb26 = k26 = np.nan
            misprice_war = proj27_war - war26

        # Multi-year NPV Fair Contract Value (Incumbent vs External after Grade Compensation Tax!)
        cum_war = 0.0
        npv_eok = 0.0
        cur_w = proj27_war
        for yr_i in range(term):
            if yr_i > 0:
                cur_w = max(0.0, cur_w + aging_delta(age27 + yr_i, pos))
            cum_war += cur_w
            npv_eok += (cur_w * KRW_EOK_PER_WAR) / ((1.0 + DISCOUNT_RATE) ** yr_i)

        comp_tax_eok = GRADE_ASSET_PENALTY_EOK[grade] + sal26 * GRADE_CASH_MULT[grade]
        ext_ceiling_eok = max(5.0, npv_eok - comp_tax_eok)

        # Classification tag
        if pos == "RP":
            if pit26 >= 105 and (era26 - fip26) >= 1.0 and grade == "B":
                tag = "저평가 바겐세일"
            elif pit26 >= 105 and grade == "A":
                tag = "원소속 필수 사수"
            elif pit26 < 95:
                tag = "구위·제구 리스크"
            else:
                tag = "ABS 특화 불펜"
        else:
            if nm == "박동원":
                tag = "시장 실질 1순위"
            elif nm == "권희동":
                tag = "저평가 머니볼"
            elif nm == "김호령":
                tag = "C등급 보상 0"
            elif nm == "홍창기":
                tag = "고위험·고수익 최대어"
            elif grade == "A" and proj27_war < 1.2:
                tag = "A등급 가치 함정"
            elif nm == "최재훈":
                tag = "에이징·ABS 경고"
            else:
                tag = "합리적 중견/베테랑"

        fa_rows.append(
            {
                "name": nm,
                "incumbent": meta["team"],
                "pos": pos,
                "grade": grade,
                "age27": age27,
                "term_yrs": term,
                "war_2026": round(war26, 2),
                "proj_war_2027": round(proj27_war, 2),
                "misprice_war": round(misprice_war, 2),
                "cum_war_term": round(cum_war, 2),
                "fair_value_eok": round(npv_eok, 1),
                "comp_tax_eok": round(comp_tax_eok, 1),
                "ext_bid_ceiling_eok": round(ext_ceiling_eok, 1),
                "ops_2026": round(ops26, 3) if pd.notna(ops26) else np.nan,
                "wrc_2026": round(wrc26, 1) if pd.notna(wrc26) else np.nan,
                "babip_2026": round(babip26, 3) if pd.notna(babip26) else np.nan,
                "chase_2026": round(chase26, 1) if pd.notna(chase26) else np.nan,
                "whiff_2026": round(whiff26, 1) if pd.notna(whiff26) else np.nan,
                "zcon_2026": round(zcon26, 1) if pd.notna(zcon26) else np.nan,
                "bb_2026": round(bb26, 1) if pd.notna(bb26) else np.nan,
                "era_2026": round(era26, 2) if pd.notna(era26) else np.nan,
                "fip_2026": round(fip26, 2) if pd.notna(fip26) else np.nan,
                "ff_v_2026": round(ffv26, 1) if pd.notna(ffv26) else np.nan,
                "stuff_plus_2026": round(stuff26, 1) if pd.notna(stuff26) else np.nan,
                "loc_plus_2026": round(loc26, 1) if pd.notna(loc26) else np.nan,
                "pit_plus_2026": round(pit26, 1) if pd.notna(pit26) else np.nan,
                "zone_2026": round(zone26, 1) if pd.notna(zone26) else np.nan,
                "csw_2026": round(csw26, 1) if pd.notna(csw26) else np.nan,
                "tag": tag,
            }
        )

    fa_df = pd.DataFrame(fa_rows).sort_values("fair_value_eok", ascending=False).reset_index(drop=True)
    fa_df.to_csv(data_dir / "unsigned_fa_14_valuation_3d.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(hong_4yr).to_csv(data_dir / "hong_changki_4yr_3d_profile.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(rp_4yr).to_csv(data_dir / "bullpen_fa_4_3d_profile.csv", index=False, encoding="utf-8-sig")

    # 3. 10-Team 2027 Positional WAR Baseline (incorporating Dec 3–6 signed moves & stripping unsigned FAs!)
    p26 = psb[psb["year"] == 2026].copy()
    p26["bucket"] = p26.apply(pos_bucket, axis=1)
    # Remove the 14 unsigned FAs from their 2026 teams to see TRUE pre-signing 2027 roster gaps!
    unsigned_set = set(fa_df["name"])
    # Also move 구자욱 (Samsung -> SSG) per Dec 3, 2026 signed 8yr/308억 contract!
    p26_post = p26[~p26["p_name"].isin(unsigned_set)].copy()
    p26_post.loc[p26_post["p_name"] == "구자욱", "team"] = "SSG"

    raw_mat = p26.groupby(["team", "bucket"])["WAR"].sum().unstack(fill_value=0.0)[["C", "IF", "OF", "SP", "RP"]]
    post_mat = p26_post.groupby(["team", "bucket"])["WAR"].sum().unstack(fill_value=0.0)[["C", "IF", "OF", "SP", "RP"]]
    post_mat["Total_PreSign"] = post_mat.sum(axis=1)

    # Compute each team's realistic replacement/weakest-starter WAR at C, OF, IF, RP (what a signed FA actually replaces!)
    # Calibrate position replacement baseline for each team cleanly from their post-Dec-6 roster!
    pos_baseline = {}
    for tm in post_mat.index:
        sub = p26_post[p26_post["team"] == tm]
        # Catcher: team's top remaining catcher WAR (if <0.3, replacement = 0.2)
        c_top = sub[sub["bucket"] == "C"]["WAR"].max() if len(sub[sub["bucket"] == "C"]) else 0.0
        # Outfield: weakest of top-3 starting OF slots (if team has <3 strong OFs, replacement ~ 0.3)
        ofs = sorted(sub[sub["bucket"] == "OF"]["WAR"].tolist(), reverse=True)
        of_3rd = ofs[2] if len(ofs) >= 3 else 0.2
        # Infield: weakest of top-4 IF slots
        ifs = sorted(sub[sub["bucket"] == "IF"]["WAR"].tolist(), reverse=True)
        if_4th = ifs[3] if len(ifs) >= 4 else 0.2
        # Bullpen: team RP WAR / 5 high-leverage arms (clipped to [-0.4, 1.0])
        rp_slot = float(np.clip(post_mat.loc[tm, "RP"] / 6.0, -0.45, 0.90))
        pos_baseline[tm] = {
            "C": float(np.clip(c_top * 0.75, -0.20, 2.60)),
            "OF": float(np.clip(of_3rd, 0.10, 2.80)),
            "IF": float(np.clip(if_4th, 0.10, 2.40)),
            "RP": rp_slot,
        }

    # Baseline 2027 Projected Wins (mean-regressed 75% Post-Dec-6 Roster WAR + 25% League Mean, centered at 72.0 wins)
    # First map Team Total WAR to expected wins: in KBO, ~48 base wins + ~0.68 * Team_WAR (regressed slightly for 2027)
    tot_w = post_mat["Total_PreSign"]
    # Regress extreme 2026 outliers (KT 59 -> ~51, Kiwoom 10 -> ~21) by 30% toward league mean for realistic 2027 priors
    lg_m = float(tot_w.mean())
    proj27_war_team = 0.72 * tot_w + 0.28 * lg_m
    base_wins = 72.0 + (proj27_war_team - float(proj27_war_team.mean())) * 0.88
    base_wins_dict = {t: float(base_wins.loc[t]) for t in post_mat.index}
    base_mc = simulate_season_mc(base_wins_dict, n_sims=10000, seed=2027)

    # Save 10-team positional gap & 2027 pre-signing baseline CSV
    gap_df = post_mat.copy()
    for b in ["C", "IF", "OF", "SP", "RP"]:
        gap_df[f"{b}_vs_avg"] = gap_df[b] - gap_df[b].mean()
    gap_df = gap_df.join(base_mc[["exp_wins", "p_top5", "p_champ"]]).sort_values("exp_wins", ascending=False).reset_index()
    gap_df.to_csv(data_dir / "team_2027_positional_gaps.csv", index=False, encoding="utf-8-sig")

    # 4. Optimal Team x Top 8 Unsigned FA Matching Matrix (10 Teams x 8 Headline FAs)
    top8_names = ["홍창기", "박동원", "박상원", "박치국", "정수빈", "권희동", "김호령", "김민수"]
    top8 = fa_df[fa_df["name"].isin(top8_names)].copy()
    # Keep clear ordering by role/stature
    top8["ord"] = top8["name"].map({n: i for i, n in enumerate(top8_names)})
    top8 = top8.sort_values("ord").drop(columns="ord")

    fit_rows = []
    for _, fa in top8.iterrows():
        nm = fa["name"]
        pos = fa["pos"]
        inc = fa["incumbent"]
        p_war = float(fa["proj_war_2027"])
        comp_war = float(fa["comp_tax_eok"]) / KRW_EOK_PER_WAR  # WAR equivalent of compensation cost
        # Amortize compensation over contract term for 1-year net gain & keep full multi-year surplus in 억원!
        term = int(fa["term_yrs"])
        cum_war = float(fa["cum_war_term"])

        for tm in gap_df["team"]:
            rep_war = pos_baseline[tm][pos]
            park_adj = PARK_BAT_ADJ[tm] if pos in ("C", "OF", "IF") else 0.0
            # Net 2027 positional upgrade (above current team slot, capped cleanly >= 0.1)
            delta_war_2027 = max(0.10, (p_war + park_adj) - rep_war * 0.72)
            # Multi-year marginal team value (억원) accounting for team need + park factor
            need_mult = delta_war_2027 / max(p_war, 0.5)
            gross_surplus_eok = float(fa["fair_value_eok"]) * (0.55 + 0.45 * need_mult)
            is_inc = (tm == inc)
            comp_cost_eok = 0.0 if is_inc else float(fa["comp_tax_eok"])
            net_bid_ceiling_eok = gross_surplus_eok - comp_cost_eok

            # 10,000-run Monte Carlo marginal playoff & championship shift for adding this player to Team tm!
            mod_wins = dict(base_wins_dict)
            mod_wins[tm] += delta_war_2027
            # If external A-grade signing, subtract small immediate 2027 depth cost (~0.35 WAR) for lost 21st-man prospect/reliever
            if not is_inc and fa["grade"] == "A":
                mod_wins[tm] -= 0.35
            mc_new = simulate_season_mc(mod_wins, n_sims=10000, seed=2027)
            dp_top5 = float(mc_new.loc[tm, "p_top5"] - base_mc.loc[tm, "p_top5"])
            dp_champ = float(mc_new.loc[tm, "p_champ"] - base_mc.loc[tm, "p_champ"])

            # Composite Optimal Fit Score combining Positional ΔWAR, Playoff/Champ Leverage (real contender urgency!), and Grade Tax
            # Rebuilding teams with near-zero playoff odds avoid burning external compensation on 34+ veterans
            rebuild_pen = 12.0 if (not is_inc and float(base_mc.loc[tm, "p_top5"]) < 5.0 and int(fa["age27"]) >= 32) else 0.0
            fit_score = (
                delta_war_2027 * 14.0
                + dp_top5 * 2.10
                + dp_champ * 3.00
                - (comp_cost_eok / KRW_EOK_PER_WAR) * 5.5
                - rebuild_pen
            )
            fit_rows.append(
                {
                    "player": nm,
                    "pos": pos,
                    "grade": fa["grade"],
                    "incumbent": inc,
                    "team": tm,
                    "is_incumbent": int(is_inc),
                    "delta_war_2027": round(delta_war_2027, 2),
                    "dp_top5": round(dp_top5, 2),
                    "dp_champ": round(dp_champ, 2),
                    "comp_cost_eok": round(comp_cost_eok, 1),
                    "net_bid_ceiling_eok": round(net_bid_ceiling_eok, 1),
                    "fit_score": round(fit_score, 2),
                }
            )

    fit_df = pd.DataFrame(fit_rows)
    fit_df.to_csv(data_dir / "optimal_fit_matrix_10x8.csv", index=False, encoding="utf-8-sig")

    # 5. Extract Best Overall & Best External Destination for each of Top 8 Unsigned FAs
    rec_rows = []
    for nm in top8_names:
        sub = fit_df[fit_df["player"] == nm].sort_values("fit_score", ascending=False)
        best_all = sub.iloc[0]
        best_ext = sub[sub["is_incumbent"] == 0].iloc[0]
        fa_row = fa_df[fa_df["name"] == nm].iloc[0]
        rec_rows.append(
            {
                "player": nm,
                "pos": fa_row["pos"],
                "grade": fa_row["grade"],
                "incumbent": fa_row["incumbent"],
                "proj_war_2027": fa_row["proj_war_2027"],
                "fair_value_eok": fa_row["fair_value_eok"],
                "ext_ceiling_eok": fa_row["ext_bid_ceiling_eok"],
                "best_overall_team": best_all["team"],
                "best_overall_fit": best_all["fit_score"],
                "best_overall_dwar": best_all["delta_war_2027"],
                "best_overall_dtop5": best_all["dp_top5"],
                "best_overall_dchamp": best_all["dp_champ"],
                "best_external_team": best_ext["team"],
                "best_external_fit": best_ext["fit_score"],
                "best_external_dwar": best_ext["delta_war_2027"],
                "best_external_dtop5": best_ext["dp_top5"],
                "best_external_dchamp": best_ext["dp_champ"],
                "tag": fa_row["tag"],
            }
        )
    rec_df = pd.DataFrame(rec_rows)
    rec_df.to_csv(data_dir / "optimal_destinations_summary.csv", index=False, encoding="utf-8-sig")

    # 5B. Global Market Equilibrium Assignment (Hungarian Algorithm: 1 player per team-position slot!)
    # Available team-position slots: every team can sign at most 1 C, 1 OF, and 1 RP from the Top 8 pool
    slots = []
    for tm in gap_df["team"]:
        for p_slot in ["C", "OF", "RP"]:
            slots.append((tm, p_slot))
    score_mat = np.full((len(top8_names), len(slots)), -1e6, dtype=float)
    for i, nm in enumerate(top8_names):
        p_pos = fa_df.loc[fa_df["name"] == nm, "pos"].iloc[0]
        for j, (tm, s_pos) in enumerate(slots):
            if s_pos == p_pos:
                val = fit_df.loc[(fit_df["player"] == nm) & (fit_df["team"] == tm), "fit_score"].iloc[0]
                score_mat[i, j] = float(val)
    row_ind, col_ind = linear_sum_assignment(-score_mat)
    eq_rows = []
    for i, j in zip(row_ind, col_ind):
        nm = top8_names[i]
        tm, s_pos = slots[j]
        fr = fit_df[(fit_df["player"] == nm) & (fit_df["team"] == tm)].iloc[0]
        fa_r = fa_df[fa_df["name"] == nm].iloc[0]
        eq_rows.append(
            {
                "player": nm, "pos": s_pos, "grade": fa_r["grade"], "incumbent": fa_r["incumbent"],
                "assigned_team": tm, "move_type": "잔류" if tm == fa_r["incumbent"] else "이적",
                "delta_war_2027": fr["delta_war_2027"], "dp_top5": fr["dp_top5"], "dp_champ": fr["dp_champ"],
                "fair_value_eok": fa_r["fair_value_eok"], "comp_cost_eok": fr["comp_cost_eok"],
                "fit_score": fr["fit_score"],
            }
        )
    eq_df = pd.DataFrame(eq_rows)
    eq_df.to_csv(data_dir / "global_equilibrium_assignment.csv", index=False, encoding="utf-8-sig")

    # 6. 5 Headline 2027 Monte Carlo Team Scenarios (Before vs After Optimal FA Package!)
    # Scenario 1: LG — Both 박동원+홍창기 Leave (Baseline Pre-Sign) vs Both Re-Sign!
    # Scenario 2: 삼성 — Post-구자욱 Loss vs Signing 박동원(B) + 김호령(C) (or 홍창기(A))!
    # Scenario 3: 롯데 — Baseline (63W) vs Signing 박동원(B) + 권희동(B) + 김호령(C) (Offense Reboot)!
    # Scenario 4: NC / 한화 — NC Signing 박치국(B) + 권희동(B) + 김호령(C) / 한화 Re-signing 박상원(A) + 박치국(B) + 김민수(B)!
    scenarios = [
        ("LG", "LG: 박동원·홍창기 동시 잔류", [("박동원", True), ("홍창기", True)]),
        ("삼성", "삼성: 구자욱 공백에 박동원(B)+김호령(C)", [("박동원", False), ("김호령", False)]),
        ("롯데", "롯데: 박동원(B)+권희동(B)+김호령(C) 타선 보강", [("박동원", False), ("권희동", False), ("김호령", False)]),
        ("NC", "NC: 박치국(B)+권희동(B)+김호령(C) 약점 메우기", [("박치국", False), ("권희동", True), ("김호령", False)]),
        ("한화", "한화: 박상원(A) 사수+박치국(B)+김민수(B) 불펜 재건", [("박상원", True), ("박치국", False), ("김민수", False)]),
    ]
    scen_rows = []
    for tm, label, moves in scenarios:
        tot_dwar = 0.0
        tot_cost = 0.0
        for p_nm, is_inc in moves:
            r_fit = fit_df[(fit_df["player"] == p_nm) & (fit_df["team"] == tm)].iloc[0]
            r_fa = fa_df[fa_df["name"] == p_nm].iloc[0]
            tot_dwar += float(r_fit["delta_war_2027"])
            tot_cost += float(r_fa["fair_value_eok"]) + (0.0 if is_inc else float(r_fa["comp_tax_eok"]))
        mod_w = dict(base_wins_dict)
        mod_w[tm] += tot_dwar
        mc_after = simulate_season_mc(mod_w, n_sims=10000, seed=2027)
        scen_rows.append(
            {
                "team": tm,
                "scenario": label,
                "added_war_2027": round(tot_dwar, 2),
                "est_total_cost_eok": round(tot_cost, 1),
                "wins_before": round(float(base_mc.loc[tm, "exp_wins"]), 1),
                "wins_after": round(float(mc_after.loc[tm, "exp_wins"]), 1),
                "top5_before": round(float(base_mc.loc[tm, "p_top5"]), 1),
                "top5_after": round(float(mc_after.loc[tm, "p_top5"]), 1),
                "d_top5": round(float(mc_after.loc[tm, "p_top5"] - base_mc.loc[tm, "p_top5"]), 1),
                "champ_before": round(float(base_mc.loc[tm, "p_champ"]), 1),
                "champ_after": round(float(mc_after.loc[tm, "p_champ"]), 1),
                "d_champ": round(float(mc_after.loc[tm, "p_champ"] - base_mc.loc[tm, "p_champ"]), 1),
            }
        )
    scen_df = pd.DataFrame(scen_rows)
    scen_df.to_csv(data_dir / "monte_carlo_2027_scenarios.csv", index=False, encoding="utf-8-sig")

    summary = {
        "as_of_date": "2026-12-06",
        "league_2026_3d_benchmarks": {
            "chase_pct": round(lg_chase26, 2),
            "whiff_pct": round(lg_whiff26, 2),
            "zcon_pct": round(lg_zcon26, 2),
            "total_pbp_pitches_2023_2026": int(len(pbp)),
        },
        "signed_anchor_deals": {
            "구자욱": "SSG 8년 308억 (12월 3일)",
            "원태인": "삼성 4년 195억 (12월 6일)",
            "최지훈": "SSG 4년 67억 (11월 18일)",
            "양의지": "두산 2년 55억 (11월 17일)",
        },
        "krw_eok_per_war": KRW_EOK_PER_WAR,
        "top_recommendations": rec_df.to_dict(orient="records"),
        "global_equilibrium": eq_df.to_dict(orient="records"),
        "scenarios": scen_df.to_dict(orient="records"),
    }
    with open(out_dir / "fa_optimal_fit_verified.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("=== 1. 14 UNSIGNED FA 3D VALUATION & FAIR VALUE ===")
    print(fa_df[["name","incumbent","pos","grade","age27","war_2026","proj_war_2027","misprice_war","fair_value_eok","comp_tax_eok","ext_bid_ceiling_eok","tag"]].to_string(index=False))
    print("\n=== 2. 10-TEAM 2027 PRE-SIGN POSITIONAL GAPS ===")
    print(gap_df[["team","C","IF","OF","SP","RP","Total_PreSign","exp_wins","p_top5","p_champ"]].round(2).to_string(index=False))
    print("\n=== 3. TOP 8 UNSIGNED FA OPTIMAL DESTINATIONS (INDIVIDUAL) ===")
    print(rec_df[["player","pos","grade","incumbent","fair_value_eok","ext_ceiling_eok","best_overall_team","best_overall_dwar","best_overall_dtop5","best_external_team","best_external_dwar","best_external_dtop5"]].to_string(index=False))
    print("\n=== 4. GLOBAL MARKET EQUILIBRIUM (HUNGARIAN LINEAR ASSIGNMENT) ===")
    print(eq_df.to_string(index=False))
    print("\n=== 5. 2027 10,000-RUN MONTE CARLO SCENARIOS ===")
    print(scen_df.to_string(index=False))


if __name__ == "__main__":
    main()
