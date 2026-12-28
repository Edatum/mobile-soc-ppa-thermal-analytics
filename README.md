# Mobile SoC PPA & Thermal Efficiency Analytics (Qualcomm Snapdragon vs. Competitors)

A benchmark-driven comparison of 26 commercial mobile processors (2021-2025) across performance, power efficiency, and thermal stability.

**Decision this analysis enables:** where Snapdragon flagships lead or trail competitors on performance, efficiency per published TDP proxy, and GPU thermal stability, and which gap is worth testing as the next engineering priority.

**[View Visual Case Study in Notion](https://eduardosafe.notion.site/Mobile-SoC-PPA-Thermal-Efficiency-Analytics-Qualcomm-Snapdragon-vs-Competitors-443713db351081278c1fee90e7d33c2b)** · **[Full EdoAnalytics Portfolio](https://eduardosafe.notion.site/Portfolio-Eduardo-Santos-Flores-43a713db3510814eb1dae7df923ae284)**

---

## Headline KPIs

| KPI | Definition | Calculation base | Verified value | Source |
| --- | --- | --- | --- | --- |
| Snapdragon multi-core gain | Change in Geekbench 6 multi-core score from Snapdragon 8 Gen 1 (2021) to Snapdragon 8 Elite Gen 5 (2025) | 5 flagship generations, public benchmark scores | **4,188 → 11,047 (+163.8%)** | [analysis_summary.json](analysis_summary.json) → snapdragon_trajectory |
| Snapdragon GPU gain | Change in 3DMark Wild Life Extreme score over the same generations | Same 5 flagship generations | **2,255 → 6,490 (+187.8%)** | analysis_summary.json → snapdragon_trajectory |
| Multi-core performance per published TDP proxy | Geekbench 6 multi-core score divided by published TDP | 20 of 26 SoCs with a verified TDP | **1,380.9 points/W**, Snapdragon 8 Elite Gen 5 at 8 W published TDP (rank 1) | analysis_summary.json → top_efficiency_per_w |
| Sustained GPU score | `snl_score * snl_stability_pct / 100` | 20 of 26 SoCs with both Steel Nomad Light fields | **Apple A19 Pro 1,890.1** overall; **Snapdragon 8 Elite Gen 5 1,833.8** leads Android chips | analysis_summary.json → sustained_gpu_ranking |
| Pre-silicon regression accuracy | Leave-one-out CV R² of a Ridge regression predicting Geekbench 6 multi-core | 26 SoCs | **0.8958** (MAE 507.3) | analysis_summary.json → model_results |

## Business and Engineering Problem

Mobile SoC competitiveness depends on Power, Performance, and Area (PPA) and on sustained thermal behavior. This project measures how Snapdragon flagships improved across five generations, how foundry and process node relate to performance, which chips sit on the GPU thermal-stability and CPU efficiency frontiers, and whether public specifications support a simple pre-silicon performance estimate.

**Data.** [mobile_soc_ppa_dataset.csv](mobile_soc_ppa_dataset.csv) covers 26 commercially shipped mobile SoCs from 2021 to 2025 with no duplicate records: 9 Qualcomm Snapdragon, 5 Apple, 5 MediaTek, 4 Google Tensor, and 3 Samsung Exynos; 19 TSMC and 7 Samsung Foundry chips. Sources are per-SoC NanoReview pages, Geekerwan power measurements reported by Notebookcheck, and public die-area reports, all listed in [sources.md](sources.md). No missing value was imputed. The 30-column data dictionary is in [sources.md](sources.md).

## Observed Findings

- Snapdragon 8 Elite Gen 5 ranks first in multi-core points per published TDP proxy at 1,380.9, followed by Snapdragon 8 Elite Gen 4 at 1,160.9 points/W. Six recent chips are excluded from this ranking because `tdp_w` is missing: Apple A19 Pro, Tensor G4, Tensor G5, Dimensity 9400, Snapdragon 8s Gen 4, and Exynos 2500.
- On sustained Steel Nomad Light (`sustained_snl` = peak score × stability / 100), Apple A19 Pro ranks first overall at 1,890.1. Snapdragon 8 Elite Gen 5 ranks second overall and first among Android chips at 1,833.8, ahead of Dimensity 9500 at 1,777.8. Four chips with a peak SNL score but no `snl_stability_pct` are excluded: Snapdragon 8 Gen 1, Dimensity 9200, Snapdragon 8 Elite (Gen 4), and Snapdragon 8 Gen 5.
- TSMC-built chips have a higher mean Geekbench 6 multi-core score than Samsung Foundry chips: 7,313.8 (n = 19) vs. 5,086.0 (n = 7), a mean gap of 2,227.8 with a 1,000-shuffle permutation p-value of 0.024. The median gap is 2,218.0 (6,649 vs. 4,431) with median permutation p = 0.111. This is an observed association in a small sample. The Samsung Foundry group mixes 3 Tensor, 3 Exynos, and 1 Snapdragon chip, so vendor and foundry are confounded.
- Mean NanoReview battery score is 4.77 points higher on TSMC chips (permutation p < 0.001). That score is a public composite, not a leakage or thermal-headroom measurement.
- The Ridge model keeps R² 0.7698 (MAE 721.0) on a temporal holdout of 7 chips released in 2025 after training on 19 earlier chips. A clock-only Ridge baseline reaches LOOCV R² 0.8103 (MAE 814.8), below the full Ridge model.
- Geekerwan lab tests reported by Notebookcheck show Apple A18 Pro at about 12.0 W peak multi-core power versus about 16.5 W for Snapdragon 8 Elite.

![Snapdragon flagship PPA trajectory, +164% CPU and +188% GPU in 4 years](charts/chart1_snapdragon_trajectory.png)

![CPU multi-core points per published TDP proxy and CPU Pareto frontier](charts/chart4_cpu_efficiency_pareto.png)

## Scope, Assumptions & Limitations (What This Analysis Does Not Say)

**Observed facts.** All KPI values come from analysis_summary.json, which is reproduced exactly by re-running [analyze_soc_ppa.py](analyze_soc_ppa.py) on the included CSV.

**Assumptions and analyst criteria.**
- Published TDP values are a proxy for sustained power. They are not measured power-rail data.
- Pareto frontiers and efficiency rankings depend on the benchmark chosen (Geekbench 6, Steel Nomad Light, NanoReview battery score).
- `release_year` is a generational proxy for design era. It is not a pre-silicon design knob.

**What the data does not contain.**
- Bare-silicon measurements: public scores come from commercial phones with different cooling designs.
- Confirmed die area for most chips: only 2 public die areas were confirmed, and an unverified rumor was left blank.
- Internal pre-silicon power simulations or PVT corner data.

**Method caveats.**
- The sample is small (26 processors, 7 Samsung Foundry chips), so foundry comparisons are directional.
- Chart 2 panel B plots mean multi-core scores, matching the mean permutation test. Median values and the median permutation p-value are reported beside that test.
- The permutation p-value uses `(count + 1) / (n_perm + 1)`, so a zero-exceedance result is stored as 0.000999 and displayed as `< 0.001`.
- Ridge standardized coefficients are not variance shares. LOOCV refits show wider ranges for `is_tsmc` (11.0 to 179.5) and `process_nm` (-185.3 to -16.7) than for peak clock.
- The regression estimates benchmark performance from public specifications; it does not model power or area directly.

**Hypotheses to test, not guaranteed outcomes.** Reducing peak multi-core power on Snapdragon's custom cores to close the gap with Apple is a hypothesis to validate with internal power measurements, not a conclusion proven by public benchmarks.

## Repository Structure

~~~text
mobile-soc-ppa-thermal-analytics/
├── README.md
├── mobile_soc_ppa_analytics.ipynb              # Executed analysis notebook with outputs
├── analyze_soc_ppa.py                          # Audit, trajectory, foundry tests, Pareto, modeling, charts
├── build_notebook.py                           # Rebuilds and executes the notebook
├── build_deck.py                               # Rebuilds the PowerPoint deck
├── mobile_soc_ppa_dataset.csv                  # Verified 26-SoC dataset
├── analysis_summary.json                       # All reported metrics
├── sources.md                                  # Per-SoC source audit trail and 30-column data dictionary
├── requirements.txt
├── .gitignore
├── charts/                                     # 5 BI charts (PNG)
├── Qualcomm_SoC_Mobile_PPA_Thermal_Analytics_Eduardo_Santos.pptx
└── Qualcomm_SoC_Mobile_PPA_Thermal_Analytics_Eduardo_Santos.pdf    # Executive presentation (9 slides)
~~~

## Tech Stack

Python, pandas, NumPy, scikit-learn (Ridge, Linear Regression, Random Forest, Leave-One-Out CV), Matplotlib, Jupyter Notebook, python-pptx. Executive presentation in PowerPoint and PDF.

## How to Run

~~~bash
git clone https://github.com/Edatum/mobile-soc-ppa-thermal-analytics.git
cd mobile-soc-ppa-thermal-analytics
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python analyze_soc_ppa.py        # reruns the analysis, rewrites analysis_summary.json and charts/
python build_notebook.py         # rebuilds and executes the notebook
python build_deck.py             # rebuilds the PPTX; uses a local template if present
jupyter notebook mobile_soc_ppa_analytics.ipynb
~~~

The script locates the dataset and charts/ relative to its own folder. The notebook uses paths relative to the repository root, so start Jupyter from that folder.

`build_deck.py` looks for an optional template in this order: the `EDOANALYTICS_DECK_TEMPLATE` environment variable, then `templates/bi-light-gray.pptx` inside the repository. If neither file exists, the script builds a blank 13.333 x 7.5 inch deck with the same EdoAnalytics palette. The finished deck is also provided as PPTX and PDF.

## Data Source Attribution

Benchmark and specification data from NanoReview (https://nanoreview.net/en/soc-list/rating), power measurements by Geekerwan as reported by Notebookcheck, and public die-area reports from Wccftech, Wikipedia, and Namu Wiki. See [sources.md](sources.md) for every per-SoC URL and the 30-column data dictionary. Used for educational portfolio purposes.

---

**Eduardo Santos Flores** · EdoAnalytics · [LinkedIn](https://www.linkedin.com/in/biengineer) · [Notion Portfolio](https://eduardosafe.notion.site/Portfolio-Eduardo-Santos-Flores-43a713db3510814eb1dae7df923ae284)
