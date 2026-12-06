#!/usr/bin/env python3
"""
2027 KBO 미계약 FA 적정가치 & 10개 구단 최적 매칭 — R&D 시각화 4종 (PNG 300 DPI + SVG)
Tufte / FanGraphs / Upshot aesthetic. Zero overlaps, zero tildes, zero AI clutter.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd

plt.rcParams["font.family"] = "AppleGothic"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["grid.color"] = "#E2E8F0"
plt.rcParams["grid.linewidth"] = 0.65
plt.rcParams["xtick.color"] = "#334155"
plt.rcParams["ytick.color"] = "#334155"
plt.rcParams["text.color"] = "#0F172A"

NAVY = "#1B365D"
COBALT = "#2563EB"
SKY = "#60A5FA"
SLATE = "#64748B"
LIGHT_SLATE = "#94A3B8"
CRIMSON = "#B91C1C"
TEAL = "#0F766E"
AMBER = "#B45309"


def clean_ax(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(axis="both", length=3, width=0.7, labelsize=8.8)


def save_fig(fig: plt.Figure, out_base: Path) -> None:
    fig.savefig(out_base.with_suffix(".png"), dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    fig.savefig(out_base.with_suffix(".svg"), bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved {out_base.name}.png & .svg")


def make_fig1(fa: pd.DataFrame, fig_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.7), gridspec_kw={"width_ratios": [1.32, 0.96]})
    fig.subplots_adjust(wspace=0.28, top=0.77, bottom=0.14)

    # Panel A: Top 8 Unsigned Hitters — 2026 Headline WAR vs 2027 3D-Adjusted Projected WAR
    ax = axes[0]
    clean_ax(ax)
    h_order = ["박동원", "홍창기", "정수빈", "권희동", "김호령", "김상수", "최재훈", "김민혁"]
    hs = fa[fa["name"].isin(h_order)].copy()
    hs["ord"] = hs["name"].map({n: i for i, n in enumerate(h_order)})
    hs = hs.sort_values("ord", ascending=False).reset_index(drop=True)
    y = np.arange(len(hs))

    ax.axvline(0, color="#0F172A", lw=0.8, alpha=0.6)
    for yi, r in hs.iterrows():
        w26, w27 = float(r["war_2026"]), float(r["proj_war_2027"])
        col = TEAL if (w27 - w26) >= 0.8 else (CRIMSON if (w27 - w26) < -0.3 else NAVY)
        ax.plot([w26, w27], [yi, yi], color=col, lw=2.2, alpha=0.85, zorder=2)
    ax.scatter(hs["war_2026"], y, s=54, facecolors="#FFFFFF", edgecolors=SLATE, lw=1.6, label="2026 실제 WAR", zorder=3)
    ax.scatter(hs["proj_war_2027"], y, s=62, color=NAVY, label="2027 3D 보정 예상 WAR", zorder=4)

    notes_h = {
        "박동원": "BB% 13.1% · ABS 수혜",
        "홍창기": "O-Swing% 14.7% · Z-Contact% 86.8% 하락",
        "정수빈": "Z-Contact% 92.0% 안정",
        "권희동": "O-Swing% 17.8% · BABIP .265 저평가",
        "김호령": "C등급 보상선수 0 · O-Swing% 34.8%",
        "김상수": "Z-Contact% 95.5% · 만 37세 에이징",
        "최재훈": "OPS .462 · ABS 프레이밍 소멸",
        "김민혁": "A등급 22억 보상 부담 · 오버페이 주의",
    }
    for yi, r in hs.iterrows():
        diff = float(r["proj_war_2027"]) - float(r["war_2026"])
        col = TEAL if diff >= 0.8 else (CRIMSON if diff < -0.3 else "#334155")
        ax.text(4.10, yi, f"{diff:+.2f} ({notes_h[r['name']]})", va="center", ha="left", fontsize=7.4, color=col, fontweight="bold" if abs(diff) >= 1.2 else "normal")

    lbls = [f"{r['name']} ({r['incumbent']} · {r['pos']} · {r['grade']})" for _, r in hs.iterrows()]
    ax.set_yticks(y)
    ax.set_yticklabels(lbls, fontsize=8.4)
    ax.set_xlabel("시즌 WAR (2026 결과 vs 2027 3D 과정 보정)", fontsize=9.1)
    ax.set_xlim(-1.05, 9.35)
    ax.set_xticks([-1, 0, 1, 2, 3, 4])
    ax.xaxis.grid(True, linestyle="-", alpha=0.7)
    ax.set_title("A. 미계약 야수 FA 8인: 결과 WAR vs 3D 보정 가치", fontsize=10.6, fontweight="bold", loc="left", pad=22)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.00), ncol=2, fontsize=8.2)

    # Panel B: 4 Unsigned Bullpen FAs — 2026 ERA vs FIP Dumbbell + ML Stuff+ / Pitching+
    ax = axes[1]
    clean_ax(ax)
    p_order = ["박상원", "박치국", "김민수", "한승혁"]
    ps = fa[fa["name"].isin(p_order)].copy()
    ps["ord"] = ps["name"].map({n: i for i, n in enumerate(p_order)})
    ps = ps.sort_values("ord", ascending=False).reset_index(drop=True)
    yp = np.arange(len(ps))

    for yi, r in ps.iterrows():
        era, fip = float(r["era_2026"]), float(r["fip_2026"])
        col = TEAL if float(r["pit_plus_2026"]) >= 105 else CRIMSON
        ax.plot([fip, era], [yi, yi], color=col, lw=2.6, alpha=0.85, zorder=2)
        ax.text(fip - 0.12, yi, f"{fip:.2f}", va="center", ha="right", fontsize=8.2, color=NAVY, fontweight="bold")
        ax.text(era + 0.10, yi, f"{era:.2f}", va="center", ha="left", fontsize=8.2, color=CRIMSON)
        sub_txt = f"Stuff+ {r['stuff_plus_2026']:.0f} | Location+ {r['loc_plus_2026']:.0f} | Pitching+ {r['pit_plus_2026']:.1f} | 포심 {r['ff_v_2026']:.1f}"
        ax.text(2.96, yi - 0.30, sub_txt, va="top", ha="left", fontsize=7.1, color="#475569")

    ax.scatter(ps["fip_2026"], yp, s=65, color=NAVY, label="2026 FIP (실력 지표)", zorder=4)
    ax.scatter(ps["era_2026"], yp, s=58, facecolors="#FFFFFF", edgecolors=CRIMSON, lw=1.7, label="2026 ERA (표면 성적)", zorder=3)

    plbls = [f"{r['name']}\n({r['incumbent']} · {r['grade']} · {int(r['age27'])}세)" for _, r in ps.iterrows()]
    ax.set_yticks(yp)
    ax.set_yticklabels(plbls, fontsize=8.4)
    ax.set_xlabel("2026 FIP vs ERA (낮을수록 우수)", fontsize=9.1)
    ax.set_xlim(2.9, 7.35)
    ax.set_ylim(-0.62, 3.55)
    ax.xaxis.grid(True, linestyle="-", alpha=0.7)
    ax.set_title("B. 미계약 불펜 FA 4인: ERA 착시와 ML Pitching+ 실체", fontsize=10.6, fontweight="bold", loc="left", pad=22)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.00), ncol=2, fontsize=8.2)

    fig.suptitle("미계약 FA 12인의 결과 vs 3D 과정 괴리: 권희동·박동원·박치국·김민수는 저평가, 한승혁·김민혁은 경고 신호", fontsize=12.3, fontweight="bold", y=0.955, x=0.04, ha="left")
    fig.text(0.04, 0.90, "2023–2026 KBO 882,837구 3D 트래킹·ML 구위+(Stuff+)/제구+(Location+)/종합투구+(Pitching+) 결합 | 2026년 12월 6일 기준 미계약 FA 대상", fontsize=8.8, color="#475569")
    fig.text(0.04, 0.015, "주: 야수 2027 예상 WAR은 타석(PA) 가중 다년 성적·BABIP 회귀·3D 선구안(O-Swing%/Z-Contact%)·에이징 커브·ABS 포수 보정 반영 | 불펜 Pitching+ 리그 평균 = 100", fontsize=7.8, color="#64748B")
    save_fig(fig, fig_dir / "fig1_fa_3d_mispricing_audit")


def make_fig2(gaps: pd.DataFrame, fa: pd.DataFrame, fig_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 5.8), gridspec_kw={"width_ratios": [1.05, 1.15]})
    fig.subplots_adjust(wspace=0.45, top=0.77, bottom=0.14)

    # Panel A: 10-Team 2027 Pre-Sign Positional WAR Deficit Heatmap
    ax = axes[0]
    cols_pos = ["C", "IF", "OF", "SP", "RP"]
    cols_vs = [f"{c}_vs_avg" for c in cols_pos]
    mat_val = gaps[cols_pos].values
    mat_z = gaps[cols_vs].values
    # Standardize per column for diverging red-white-blue heatmap so each position's scarcity pops cleanly!
    col_std = np.std(mat_z, axis=0, keepdims=True)
    mat_norm = np.clip(mat_z / np.where(col_std > 0, col_std, 1.0), -2.0, 2.0)

    im = ax.imshow(mat_norm, cmap="RdBu", vmin=-2.0, vmax=2.0, aspect="auto")
    for i in range(len(gaps)):
        for j in range(len(cols_pos)):
            v = mat_val[i, j]
            txt_c = "#FFFFFF" if abs(mat_norm[i, j]) > 1.15 else "#0F172A"
            ax.text(j, i, f"{v:+.1f}", ha="center", va="center", fontsize=8.4, color=txt_c, fontweight="bold" if abs(mat_norm[i, j]) > 0.9 else "normal")

    ax.set_xticks(np.arange(len(cols_pos)))
    ax.set_xticklabels(["포수(C)", "내야(IF)", "외야(OF)", "선발(SP)", "불펜(RP)"], fontsize=8.8, fontweight="bold")
    ylbls = [f"{r['team']} ({r['exp_wins']:.1f}승)" for _, r in gaps.iterrows()]
    ax.set_yticks(np.arange(len(gaps)))
    ax.set_yticklabels(ylbls, fontsize=8.6)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("A. 2027 FA 계약 전 구단별 포지션 WAR 공백", fontsize=10.6, fontweight="bold", loc="left", pad=18)
    cbar = fig.colorbar(im, ax=ax, fraction=0.036, pad=0.03)
    cbar.set_label("포지션별 리그 평균 대비 (표준편차)", fontsize=8.0, color="#475569")
    cbar.ax.tick_params(labelsize=7.6)

    # Panel B: Fair Value (Incumbent Ceiling) vs External Bid Ceiling after A/B/C Grade Compensation Tax!
    ax = axes[1]
    clean_ax(ax)
    top10 = fa.head(10).iloc[::-1].reset_index(drop=True)
    y = np.arange(len(top10))

    # Draw horizontal range from ext_bid_ceiling to fair_value (representing the Compensation Tax wedge!)
    for yi, r in top10.iterrows():
        g_col = CRIMSON if r["grade"] == "A" else (COBALT if r["grade"] == "B" else TEAL)
        ax.plot([r["ext_bid_ceiling_eok"], r["fair_value_eok"]], [yi, yi], color=g_col, lw=3.0, alpha=0.55, zorder=2)
    ax.scatter(top10["fair_value_eok"], y, s=62, color=NAVY, label="적정 몸값 (원소속 잔류 상한)", zorder=4)
    ax.scatter(top10["ext_bid_ceiling_eok"], y, s=56, facecolors="#FFFFFF", edgecolors=CRIMSON, lw=1.7, label="보상 부담 차감 후 타구단 상한선", zorder=3)

    for yi, r in top10.iterrows():
        g_col = CRIMSON if r["grade"] == "A" else (COBALT if r["grade"] == "B" else TEAL)
        ax.text(r["fair_value_eok"] + 1.8, yi, f"{r['fair_value_eok']:.0f}억 (타구단 {r['ext_bid_ceiling_eok']:.0f}억 · -{r['comp_tax_eok']:.0f}억)", va="center", ha="left", fontsize=7.6, color="#1E293B")

    blbls = [f"{r['name']} ({r['grade']} · {int(r['term_yrs'])}년)" for _, r in top10.iterrows()]
    ax.set_yticks(y)
    ax.set_yticklabels(blbls, fontsize=8.5)
    ax.set_xlabel("적정 계약 총액 (다년 NPV, 억 원 · WAR당 9.0억 기준)", fontsize=9.1)
    ax.set_xlim(0, 132)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.xaxis.grid(True, linestyle="-", alpha=0.7)
    ax.set_title("B. A·B·C 등급 보상 부담이 만드는 잔류 vs 이적 가격 격차", fontsize=10.6, fontweight="bold", loc="left", pad=22)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.00), ncol=2, fontsize=7.9, columnspacing=0.8)

    fig.suptitle("구단별 2027 전력 공백과 FA 보상 부담의 경제학: LG 포수·삼성 외야·NC/한화 불펜이 가장 절실하다", fontsize=12.4, fontweight="bold", y=0.955, x=0.04, ha="left")
    fig.text(0.04, 0.90, "좌: 구자욱 SSG 이적·원태인 잔류·미계약 14인 이탈 반영 기준 (붉을수록 결핍) | 우: A등급(-22–27억)이 외부 영입을 막고 C등급 김호령(-3.3억)은 보상선수 0", fontsize=8.8, color="#475569")
    fig.text(0.04, 0.015, "주: A등급 보상 부담 = 20인 외 보상선수 가치(16억) + 연봉 200%, B등급 = 25인 외(6.5억) + 연봉 100%, C등급 = 보상선수 없음 + 연봉 150%", fontsize=7.9, color="#64748B")
    save_fig(fig, fig_dir / "fig2_team_2027_positional_gaps")


def make_fig3(fit: pd.DataFrame, eq: pd.DataFrame, gaps: pd.DataFrame, fig_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 5.9), gridspec_kw={"width_ratios": [1.32, 0.98]})
    fig.subplots_adjust(wspace=0.40, top=0.77, bottom=0.14)

    # Panel A: 10 Teams x 8 Headline Unsigned FAs Fit Matrix (cell text = ΔTop5%p, color = Fit Score, Box = Hungarian Optimal!)
    ax = axes[0]
    players = ["박동원", "홍창기", "정수빈", "권희동", "박상원", "박치국", "김호령", "김민수"]
    teams = gaps["team"].tolist()
    piv_score = fit.pivot(index="team", columns="player", values="fit_score").loc[teams, players]
    piv_top5 = fit.pivot(index="team", columns="player", values="dp_top5").loc[teams, players]
    piv_inc = fit.pivot(index="team", columns="player", values="is_incumbent").loc[teams, players]

    eq_pairs = set(zip(eq["assigned_team"], eq["player"]))

    im = ax.imshow(piv_score.values, cmap="YlGnBu", vmin=-5, vmax=75, aspect="auto")
    for i, tm in enumerate(teams):
        for j, pl in enumerate(players):
            sc = piv_score.loc[tm, pl]
            dt5 = piv_top5.loc[tm, pl]
            is_eq = (tm, pl) in eq_pairs
            is_inc = piv_inc.loc[tm, pl] == 1
            txt_c = "#FFFFFF" if sc >= 42 else "#0F172A"
            lbl = f"+{dt5:.1f}%"
            if is_inc:
                lbl += "*"
            ax.text(j, i, lbl, ha="center", va="center", fontsize=7.7, color=txt_c, fontweight="bold" if (is_eq or sc >= 35) else "normal")
            if is_eq:
                rect = patches.Rectangle((j - 0.48, i - 0.48), 0.96, 0.96, linewidth=2.2, edgecolor=CRIMSON, facecolor="none", zorder=5)
                ax.add_patch(rect)

    p_hdr = [f"{p}\n({fit.loc[fit['player']==p,'pos'].iloc[0]}·{fit.loc[fit['player']==p,'grade'].iloc[0]})" for p in players]
    ax.set_xticks(np.arange(len(players)))
    ax.set_xticklabels(p_hdr, fontsize=8.1, fontweight="bold")
    ax.set_yticks(np.arange(len(teams)))
    ax.set_yticklabels(teams, fontsize=8.8, fontweight="bold")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("A. 구단 × 미계약 FA 최적 매칭 지도 (셀 = 5강 확률 상승)", fontsize=10.5, fontweight="bold", loc="left", pad=16)

    # Panel B: Global Equilibrium (Hungarian Linear Assignment) Bar Chart
    ax = axes[1]
    clean_ax(ax)
    eq_s = eq.sort_values("fit_score", ascending=True).reset_index(drop=True)
    y = np.arange(len(eq_s))
    cols = [NAVY if m == "잔류" else TEAL for m in eq_s["move_type"]]
    ax.barh(y, eq_s["fit_score"], color=cols, height=0.60)
    for yi, r in eq_s.iterrows():
        tag_m = f"{r['assigned_team']} {r['move_type']} (+{r['delta_war_2027']:.2f} WAR · 5강 +{r['dp_top5']:.1f}%p)"
        ax.text(r["fit_score"] + 1.8, yi, tag_m, va="center", ha="left", fontsize=7.8, color=NAVY if r["move_type"] == "잔류" else TEAL, fontweight="bold")

    ax.set_yticks(y)
    ax.set_yticklabels([f"{r['player']} ({r['pos']}·{r['grade']})" for _, r in eq_s.iterrows()], fontsize=8.5)
    ax.set_xlabel("최적 매칭 종합 점수 (Fit Score)", fontsize=9.0)
    ax.set_xlim(0, 194)
    ax.set_xticks([0, 30, 60, 90, 120])
    ax.xaxis.grid(True, linestyle="-", alpha=0.7)
    ax.set_title("B. 헝가리안 알고리즘 리그 전체 최적 배정", fontsize=10.5, fontweight="bold", loc="left", pad=22)

    # Manual clean legend above Panel B
    h1 = patches.Patch(color=NAVY, label="원소속 잔류 최적 (5명)")
    h2 = patches.Patch(color=TEAL, label="타구단 이적 최적 (3명)")
    ax.legend(handles=[h1, h2], frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.00), ncol=2, fontsize=8.1)

    fig.suptitle("누가 어디로 가야 최적일까: 헝가리안 배정 모델이 찾은 2027 FA 8인 최적 행선지", fontsize=12.6, fontweight="bold", y=0.955, x=0.04, ha="left")
    fig.text(0.04, 0.90, "좌: 붉은 테두리 = 리그 전체 추가 전력 상승폭 극대화 최적 배정, * = 원소속 구단 | 우: 박동원·홍창기(LG)·박상원(한화)·권희동(NC)·정수빈(두산) 잔류, 김호령→롯데·김민수→NC·박치국→키움 이적", fontsize=8.4, color="#475569")
    fig.text(0.04, 0.015, "주: Fit Score는 포지션별 ΔWAR, 10,000회 몬테카를로 5강·우승 확률 상승폭, A/B/C 등급 보상 부담을 동시 반영 | 각 구단 포지션당 최대 1명 제약 적용", fontsize=7.9, color="#64748B")
    save_fig(fig, fig_dir / "fig3_optimal_fit_matrix_and_equilibrium")


def make_fig4(scen: pd.DataFrame, fig_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14.0, 5.3), gridspec_kw={"width_ratios": [1.12, 1.0]})
    fig.subplots_adjust(wspace=0.34, top=0.77, bottom=0.15)

    sc = scen.iloc[::-1].reset_index(drop=True)
    y = np.arange(len(sc))

    # Panel A: 2027 Playoff (Top-5) Probability Shift Before -> After
    ax = axes[0]
    clean_ax(ax)
    ax.axvline(50.0, color="#94A3B8", linestyle="--", lw=0.9, alpha=0.8)
    for yi, r in sc.iterrows():
        ax.annotate(
            "",
            xy=(r["top5_after"], yi),
            xytext=(r["top5_before"], yi),
            arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2.3, mutation_scale=12),
            zorder=3,
        )
        ax.text(r["top5_before"] - 1.5, yi, f"{r['top5_before']:.1f}%", va="center", ha="right", fontsize=8.2, color=SLATE)
        ax.text(r["top5_after"] + 1.5, yi, f"{r['top5_after']:.1f}% (+{r['d_top5']:.1f}%p)", va="center", ha="left", fontsize=8.3, color=NAVY, fontweight="bold")
    ax.scatter(sc["top5_before"], y, s=55, facecolors="#FFFFFF", edgecolors=SLATE, lw=1.6, label="미계약 상태 (기준선)", zorder=4)
    ax.scatter(sc["top5_after"], y, s=62, color=NAVY, label="최적 FA 패키지 보강 후", zorder=4)

    ax.set_yticks(y)
    ax.set_yticklabels(sc["scenario"], fontsize=8.4)
    ax.set_xlabel("2027 정규시즌 5강 진출 확률 (%)", fontsize=9.1)
    ax.set_xlim(15, 114)
    ax.set_xticks([20, 40, 60, 80, 100])
    ax.xaxis.grid(True, linestyle="-", alpha=0.7)
    ax.set_title("A. 5강 진출 확률 변화 (10,000회 시뮬레이션)", fontsize=10.6, fontweight="bold", loc="left", pad=22)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.00), ncol=2, fontsize=8.2)

    # Panel B: 2027 Championship Probability Before vs After + Total Cost
    ax = axes[1]
    clean_ax(ax)
    h = 0.34
    ax.barh(y - h / 2, sc["champ_before"], height=h, color=LIGHT_SLATE, label="보강 전 우승 확률 (%)")
    ax.barh(y + h / 2, sc["champ_after"], height=h, color=CRIMSON, label="최적 패키지 보강 후 (%)")
    for yi, r in sc.iterrows():
        ax.text(r["champ_after"] + 0.5, yi + h / 2, f"{r['champ_after']:.1f}% (+{r['d_champ']:.1f}%p | 총 {r['est_total_cost_eok']:.0f}억)", va="center", ha="left", fontsize=8.0, color=CRIMSON, fontweight="bold")
        ax.text(r["champ_before"] + 0.5, yi - h / 2, f"{r['champ_before']:.1f}% ({r['wins_before']:.1f}→{r['wins_after']:.1f}승)", va="center", ha="left", fontsize=7.8, color="#475569")

    ax.set_yticks(y)
    ax.set_yticklabels(sc["team"], fontsize=9.2, fontweight="bold")
    ax.set_xlabel("2027 한국시리즈 우승 확률 (%)", fontsize=9.1)
    ax.set_xlim(0, 39.5)
    ax.set_xticks([0, 5, 10, 15, 20, 25])
    ax.xaxis.grid(True, linestyle="-", alpha=0.7)
    ax.set_title("B. 우승 확률 도약 및 총 투자 규모 (보상 비용 포함)", fontsize=10.6, fontweight="bold", loc="left", pad=22)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.00), ncol=2, fontsize=8.1)

    fig.suptitle("2027 시즌 10,000회 몬테카를로 시뮬레이션: LG·롯데는 +31%p 5강 점프, 삼성은 우승 확률 21.7% 복원", fontsize=12.3, fontweight="bold", y=0.955, x=0.04, ha="left")
    fig.text(0.04, 0.90, "구자욱(SSG)·원태인(삼성)·최지훈(SSG)·양의지(두산) 체결 반영 후, 5개 구단별 최적 미계약 FA 패키지 영입·잔류 시나리오 비교", fontsize=8.9, color="#475569")
    fig.text(0.04, 0.015, "자료: 2023–2026 KBO 882,837구 3D 트래킹·Statiz WAR 기반 | 144경기 시즌 편차 σ = 6.8승, KBO 포스트시즌 계단식 우승 가중치 적용", fontsize=7.9, color="#64748B")
    save_fig(fig, fig_dir / "fig4_2027_monte_carlo_scenarios")


def main() -> None:
    root = Path(__file__).resolve().parent
    data_dir = root / "outputs" / "data"
    fig_dir = root / "outputs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    fa = pd.read_csv(data_dir / "unsigned_fa_14_valuation_3d.csv")
    gaps = pd.read_csv(data_dir / "team_2027_positional_gaps.csv")
    fit = pd.read_csv(data_dir / "optimal_fit_matrix_10x8.csv")
    eq = pd.read_csv(data_dir / "global_equilibrium_assignment.csv")
    scen = pd.read_csv(data_dir / "monte_carlo_2027_scenarios.csv")

    make_fig1(fa, fig_dir)
    make_fig2(gaps, fa, fig_dir)
    make_fig3(fit, eq, gaps, fig_dir)
    make_fig4(scen, fig_dir)


if __name__ == "__main__":
    main()
