# 구자욱 308억 · 원태인 195억 그 다음, 지금 미계약 FA는 어디로 가야 최적인가

[English README](README.md) · [매거진 전문 (Markdown)](ku_sda_2027_kbo_fa_optimal_fit.md) · [인쇄용 PDF (4p)](ku_sda_2027_kbo_fa_optimal_fit.pdf)

> **2027 KBO 미계약 FA 적정 몸값 & 10개 구단 최적 매칭 연구 (2026년 12월 6일 기준)** — 구자욱(SSG 8년 308억)과 원태인(삼성 4년 195억) 계약 직후 시장에 남은 미계약 핵심 FA 14인을 대상으로 **882,837구 3D 트래킹**, 자체 ML `Stuff+`/`Location+`/`Pitching+`, **A·B·C 등급별 FA 보상 부담**, **헝가리안 최적 배정 알고리즘**, 그리고 **10,000회 2027 몬테카를로 시뮬레이션**을 결합해 적정 몸값과 구단별 최적 행선지를 도출했습니다.

![인천 SSG 랜더스필드 전경](outputs/media/hero_kbo_fa_optimal_fit_16x9.jpg)

---

## 핵심 결론

- **미계약 시장 실질 1순위 = 박동원(LG·C·B등급)**: 2026년 BABIP `.268` 불운에도 볼넷률 `13.1%` 커리어하이 + ABS 프레이밍 감점 소멸 → 2027 예상 `3.81 WAR`, 3년 적정 몸값 **86.9억 원**(타구단 영입 상한선 **68.4억 원**).
- **홍창기(LG·OF·A등급) 3D 정밀 진단**: 볼 스윙률(`O-Swing% 14.7%`) 기준 선구안은 KBO 1위 유지, 하지만 존 컨택률(`Z-Contact% 92.5% → 86.8%`) 급락 경고 + A등급 보상 부담(`27.0억`) 탓에 타구단 영입 상한선 **55.3억 원**(원소속 적정 몸값 82.3억).
- **진짜 머니볼 저평가 알짜 3인 vs 오버페이 주의**: **권희동(NC·B, +2.35 WAR 저평가)** · **박치국(두산·B·만 29세, Pitching+ 105.4)** · **김민수(KT·B, Pitching+ 110.8)** · **김호령(KIA·C등급 보상선수 0)**은 저평가 알짜 FA. 반면 **한승혁(Pitching+ 90.6)**, **KT A등급 외야 2인(김민혁·배정대)**, **최재훈(만 38세·ABS 경고)**은 오버페이 주의 매물.
- **헝가리안 리그 전체 최적 배정**: 박동원·홍창기(**LG 잔류**), 박상원(**한화 잔류**), 권희동(**NC 잔류**), 정수빈(**두산 잔류**) + 김호령(**롯데 이적**), 김민수(**NC 이적**), 박치국(**키움 이적** / 가을야구 경쟁팀 플랜B: NC·한화).
- **2027 10,000회 몬테카를로**: **LG**(박동원+홍창기 잔류, 5강 `42.5% → 73.2%`), **롯데**(박동원+권희동+김호령, 5강 `31.6% → 63.2%`), **삼성**(구자욱 공백에 박동원+김호령, **우승 `14.2% → 21.7%`**), **NC**(5강 `33.5% → 56.1%`), **한화**(불펜 3인 재건, 5강 `30.0% → 49.9%`).

---

## 주요 시각화

1. **[그림 1 — 결과 vs 3D 과정 정밀 진단](outputs/figures/fig1_fa_3d_mispricing_audit.png)**
2. **[그림 2 — 10개 구단 2027 포지션 공백 & FA 보상 부담](outputs/figures/fig2_team_2027_positional_gaps.png)**
3. **[그림 3 — 10×8 최적 매칭 지도 & 헝가리안 최적 배정](outputs/figures/fig3_optimal_fit_matrix_and_equilibrium.png)**
4. **[그림 4 — 5개 구단 2027 시즌 10,000회 몬테카를로 시뮬레이션](outputs/figures/fig4_2027_monte_carlo_scenarios.png)**

---

## 저장소 구조 및 공개 데이터 사전

`outputs/data/`에 분석 결과 **CSV 8종과 검증 JSON(`fa_optimal_fit_verified.json`)**이 포함되어 있어, 외부 원천 데이터 없이도 클론 직후 요약 검증과 차트 4종 재현이 가능합니다.

| 파일 (`outputs/data/`) | 행 수 | 내용 |
| :--- | :---: | :--- |
| `unsigned_fa_14_valuation_3d.csv` | 14 | 미계약 핵심 FA 14인 3D 보정 2027 예상 WAR · 적정 몸값 · 등급별 FA 보상 부담 · 타구단 상한선 |
| `hong_changki_4yr_3d_profile.csv` | 4 | 홍창기 2023–2026 볼 스윙률(`O-Swing%`)·헛스윙률·존 컨택률(`Z-Contact%`) 4년 궤적 |
| `bullpen_fa_4_3d_profile.csv` | 15 | 미계약 불펜 4인방 다년 ERA·FIP·`Stuff+`·`Location+`·`Pitching+` 추이 |
| `team_2027_positional_gaps.csv` | 10 | 구자욱 이적·원태인 잔류 반영 10개 구단 2027 포지션별(`C/IF/OF/SP/RP`) WAR 공백 |
| `optimal_fit_matrix_10x8.csv` | 80 | 10개 구단 × 핵심 FA 8인 전체 80개 조합 적합도 매트릭스 (`ΔWAR`, `5강 상승`, `Fit Score`) |
| `optimal_destinations_summary.csv` | 8 | 선수별 종합 1순위 구단 및 외부 이적 플랜 B 1순위 요약 |
| `global_equilibrium_assignment.csv` | 8 | 헝가리안 최적 배정 알고리즘 리그 전체 동시 균형 결과 (5명 잔류 · 3명 이적) |
| `monte_carlo_2027_scenarios.csv` | 5 | 5개 핵심 구단 최적 FA 패키지 10,000회 2027 몬테카를로 시뮬레이션 결과 |

### 바로 실행하기 (외부 원천 데이터 불필요)

```bash
pip install -r requirements.txt
python3 portfolio_demo.py            # 핵심 적정 몸값·헝가리안 배정·시뮬레이션 요약 출력
python3 generate_fa_fit_charts.py    # 본문 차트 4종(PNG·SVG) 즉시 재현
```

---

## 출처 및 라이선스

- **KBO 3D 투구 트래킹:** Hugging Face `slothman3878/kbo_playbyplay` (`CC-BY-4.0`)
- **시즌 기록 및 FA 등급:** Statiz (2023–2026) 및 2026년 12월 6일 기준 KBO 공식 FA 등급·체결 현황 (비상업적 스포츠 데이터 연구 목적)
- **대표 사진:** 인천 SSG 랜더스필드, Wikimedia Commons (`CC BY-SA 4.0`)
- **코드 및 원고 라이선스:** [MIT License](LICENSE)

**작성**: 허창민 (KU-SDA)
