# 2027 KBO Free Agent Valuation & 10-Team Optimal Fit Matching (As of Dec 6, 2026)

[한국어 README (Korean)](README.ko.md) · [Magazine Article (Korean Markdown)](ku_sda_2027_kbo_fa_optimal_fit.md) · [Print PDF (4 pages)](ku_sda_2027_kbo_fa_optimal_fit.pdf)

> **Post-Blockbuster Stove League Valuation & Optimal Assignment Study** — Immediately following Koo Ja-wook's record 8-yr / 30.8B KRW signing with SSG (Dec 3) and Won Tae-in's 4-yr / 19.5B KRW extension with Samsung (Dec 6), this study combines **882,837 3D tracked pitches (2023–2026)**, ML `Stuff+`/`Location+`/`Pitching+`, A/B/C grade compensation costs, **Hungarian linear assignment**, and **10,000-run 2027 Monte Carlo simulations** to price all 14 headline unsigned KBO free agents and identify the optimal club-player match across all 10 teams.

![Incheon SSG Landers Field](outputs/media/hero_kbo_fa_optimal_fit_16x9.jpg)

---

## Key Findings

1. **Park Dong-won (`C`, Grade B) Is the True #1 Unsigned Value — Not Hong Chang-ki (`OF`, Grade A)**:
   - **Park Dong-won (LG, B, age 37):** Career-high `13.1% BB%` underneath an unlucky `.268 BABIP`, plus structural ABS benefit (framing drag eliminated). Projected **2027 `3.81 WAR`**, 3-year fair value **86.9B KRW** (external ceiling **68.4B KRW**).
   - **Hong Chang-ki (LG, A, age 34):** Plate eye remains #1 in KBO (`14.7% O-Swing%`, `15.1% BB%`), yet 3D tracking exposes a **`-5.7%p` drop in `Z-Contact%` (`92.5% → 86.8%`)** and K% spike (`12.9% → 20.8%`). Fair value **82.3B KRW**, but A-grade compensation cost (`27.0B KRW`) drops external bid ceiling to **55.3B KRW**.
2. **Top 3 Undervalued Moneyball Targets vs. Overpay Risks**:
   - **Undervalued:** **Kwon Hee-dong (`NC, OF, B`)** (`-0.06` WAR in 2026 hiding `17.8% O-Swing%`, `91.8% Z-Contact%`, `.265 BABIP` → projected **`2.29 WAR`, `+2.35` mispricing**); **Park Chi-guk (`Doosan, RP, B, age 29`)** (`5.40 ERA vs 4.04 FIP`, career-high `Pitching+ 105.4`); **Kim Min-soo (`KT, RP, B`)** (`Location+ 113.5`, `Pitching+ 110.8`, `30.3% CSW%`); and **Kim Ho-ryeong (`KIA, OF, Grade C`)** — the sole zero-player-compensation starter.
   - **Overpay Risks:** **Han Seung-hyuk (`KT, RP, B`)** (`148.6 km/h` velo masking `38.1% Zone%` & `Pitching+ 90.6`), KT's Grade-A outfielders (**Kim Min-hyuk & Bae Jeong-dae**, `22B+ KRW` compensation cost on near-`0 WAR` production), and **Choi Jae-hoon (`Hanwha, C, B, age 38`)**.
3. **Hungarian Global Market Equilibrium (5 Re-Signings + 3 Transfers)**:
   - **Re-sign optimal:** Park Dong-won → **LG** (`+3.83 WAR`, `+20.4%p` Top-5), Hong Chang-ki → **LG** (`+12.3%p`), Kwon Hee-dong → **NC** (`+10.0%p`), Park Sang-won → **Hanwha** (`+7.6%p`), Jung Soo-bin → **Doosan** (`+6.5%p`).
   - **Transfer optimal:** Kim Ho-ryeong (Grade C) → **Lotte** (`+5.7%p`), Kim Min-soo (Grade B) → **NC** (`+5.7%p`), Park Chi-guk (Grade B, 29) → **Kiwoom** (Contender Plan B: **NC `+6.6%p` / Hanwha `+5.8%p`**).
4. **10,000-Run 2027 Monte Carlo Team Packages**:
   - **LG** (keep Park + Hong, 169B): Top-5 **`42.5% → 73.2% (+30.8%p)`**, Championship **`5.0% → 13.7%`**.
   - **Samsung** (replace Koo Ja-wook with Park B + Kim Ho-ryeong C, 137B): Championship **`14.2% → 21.7% (+7.5%p)`**.
   - **Lotte** (Park B + Kwon B + Kim Ho-ryeong C, 194B): Top-5 **`31.6% → 63.2% (+31.6%p)`**.
   - **NC** (keep Kwon + Park Chi-guk B + Kim Ho-ryeong C, 120B): Top-5 **`33.5% → 56.1% (+22.6%p)`**.
   - **Hanwha** (keep Park Sang-won + Park Chi-guk B + Kim Min-soo B, 107B): Top-5 **`30.0% → 49.9% (+19.9%p)`**.

---

## Visualizations

| Figure | Description |
| :--- | :--- |
| ![3D Mispricing Audit](outputs/figures/fig1_fa_3d_mispricing_audit.png) | **Fig 1. Result vs. 3D Process Mispricing Audit** — 2026 headline WAR vs. 2027 3D-adjusted WAR (hitters) & 2026 ERA vs. FIP + ML `Stuff+`/`Pitching+` (bullpen). |
| ![Positional Gaps & Grade Compensation](outputs/figures/fig2_team_2027_positional_gaps.png) | **Fig 2. 10-Team 2027 Positional WAR Gaps & Grade Compensation Costs** — Pre-signing roster deficits (post-Koo Ja-wook move) & incumbent vs. external bid ceilings. |
| ![Optimal Fit Matrix](outputs/figures/fig3_optimal_fit_matrix_and_equilibrium.png) | **Fig 3. 10×8 Optimal Fit Matrix & Hungarian Global Equilibrium** — Marginal Top-5%p boost across all 80 team-player pairs with optimal market clearing highlights. |
| ![Monte Carlo 2027](outputs/figures/fig4_2027_monte_carlo_scenarios.png) | **Fig 4. 10,000-Run 2027 Monte Carlo Scenarios** — Before-vs-after Top-5 & Championship odds for LG, Samsung, Lotte, NC, and Hanwha optimal packages. |

---

## Repository Structure & Data Dictionary

```text
├── compute_fa_optimal_fit.py              # Valuation, 3D audit, Hungarian assignment & Monte Carlo pipeline (CLI)
├── generate_fa_fit_charts.py              # Standalone Matplotlib 4-figure generator (300 DPI PNG + SVG)
├── portfolio_demo.py                      # Zero-external-data verification CLI summary
├── ku_sda_2027_kbo_fa_optimal_fit.md      # Editorial feature article (Korean Markdown)
├── ku_sda_2027_kbo_fa_optimal_fit.html    # Web & print-ready editorial HTML
├── ku_sda_2027_kbo_fa_optimal_fit.pdf     # 4-page headerless print magazine PDF
├── requirements.txt                       # Python dependencies
├── LICENSE                                # MIT License
└── outputs/
    ├── fa_optimal_fit_verified.json       # Single-source-of-truth verified metrics JSON
    ├── data/                              # 8 exported UTF-8-SIG analysis CSVs (see table below)
    ├── figures/                           # 4 publication figures (PNG 300 DPI + SVG)
    └── media/                             # 16:9 CC BY-SA 4.0 hero photograph
```

| File (`outputs/data/`) | Rows | Description |
| :--- | :---: | :--- |
| `unsigned_fa_14_valuation_3d.csv` | 14 | Full 3D-adjusted 2027 WAR, NPV fair value, A/B/C compensation cost & external ceilings |
| `hong_changki_4yr_3d_profile.csv` | 4 | Hong Chang-ki 2023–2026 `O-Swing%`, `Whiff%`, `Z-Contact%`, `BB%`, `K%` trajectory |
| `bullpen_fa_4_3d_profile.csv` | 15 | 4 unsigned bullpen FAs' multi-year ERA, FIP, `Stuff+`, `Location+`, `Pitching+` |
| `team_2027_positional_gaps.csv` | 10 | 10-team pre-signing 2027 positional WAR (`C/IF/OF/SP/RP`) post-Koo Ja-wook & Won Tae-in |
| `optimal_fit_matrix_10x8.csv` | 80 | Complete 10×8 club-player fit matrix (`ΔWAR`, `ΔTop5%p`, `ΔChamp%p`, `Fit Score`) |
| `optimal_destinations_summary.csv` | 8 | Per-player #1 overall destination vs #1 external Plan B destination |
| `global_equilibrium_assignment.csv` | 8 | Simultaneous Hungarian linear assignment market-clearing equilibrium |
| `monte_carlo_2027_scenarios.csv` | 5 | 10,000-run 2027 Monte Carlo simulation outputs for 5 flagship club FA packages |

---

## Quickstart & Reproducibility

### 1. Instant Verification & Chart Regeneration (No External Raw Files Required)

```bash
pip install -r requirements.txt
python3 portfolio_demo.py
python3 generate_fa_fit_charts.py
```

### 2. Full Raw-Data Pipeline Reproduction

```bash
python3 compute_fa_optimal_fit.py \
  --statiz-dir /path/to/statiz_tables \
  --pbp-dir /path/to/hf_kbo_pbp \
  --stuff-csv /path/to/kbo_stuff_location_pitching_plus_2023_2026.csv \
  --out-dir outputs
```

---

## Data Sources, Attribution & License

- **KBO 3D Pitch Tracking (2023–2026):** `slothman3878/kbo_playbyplay` on Hugging Face (`CC-BY-4.0`).
- **KBO Season Records & Official FA Grades:** Statiz (2023–2026) and official KBO FA grade disclosures as of December 6, 2026, used strictly for non-commercial sports analytics research.
- **Hero Photograph:** Incheon SSG Landers Field (`20240504 IncheonSSGLandersField.jpg`), Wikimedia Commons (`CC BY-SA 4.0`).
- **Code & Editorial License:** Released under the [MIT License](LICENSE).

**Author**: Changmin Heo (`허창민`, KU-SDA)
