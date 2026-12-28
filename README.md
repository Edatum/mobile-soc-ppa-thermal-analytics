# Mobile SoC PPA & Thermal Efficiency Analytics (Qualcomm Snapdragon vs. Competitors)

A benchmark-driven comparison of 26 commercial mobile processors (2021-2025) across performance, power efficiency, and thermal stability.

**Decision this analysis enables:** where Snapdragon flagships lead or trail competitors on performance, efficiency per watt, and GPU thermal stability, and which gap is worth testing as the next engineering priority.

**[View Visual Case Study in Notion](https://app.notion.com/p/443713db351081278c1fee90e7d33c2b)** · **[Full EdoAnalytics Portfolio](https://app.notion.com/p/43a713db3510814eb1dae7df923ae284)**

---

## Headline KPIs

| KPI | Definition | Calculation base | Verified value | Source |
| --- | --- | --- | --- | --- |
| Snapdragon multi-core gain | Change in Geekbench 6 multi-core score from Snapdragon 8 Gen 1 (2021) to Snapdragon 8 Elite Gen 5 (2025) | 5 flagship generations, public benchmark scores | **4,188 → 11,047 (+163.8%)** | [analysis_summary.json](analysis_summary.json) → snapdragon_trajectory |
| Snapdragon GPU gain | Change in 3DMark Wild Life Extreme score over the same generations | Same 5 flagship generations | **2,255 → 6,490 (+187.8%)** | analysis_summary.json → snapdragon_trajectory |
| Multi-core performance per watt | Geekbench 6 multi-core score divided by published TDP | 20 of 26 SoCs with a verified TDP | **1,380.9 points/W**, Snapdragon 8 Elite Gen 5 at 8 W TDP (rank 1) | analysis_summary.json → top_efficiency_per_w |
| Pre-silicon regression accuracy | Leave-one-out CV R² of a Ridge regression predicting Geekbench 6 multi-core | 26 SoCs | **0.8958** (MAE 507.3) | analysis_summary.json → model_results |

## Business and Engineering Problem

Mobile SoC competitiveness depends on Power, Performance, and Area (PPA) and on sustained thermal behavior. This project measures how Snapdragon flagships improved across five generations, how foundry and process node relate to performance, which chips sit on the GPU thermal-stability and CPU efficiency frontiers, and whether public specifications support a simple pre-silicon performance estimate.

**Data.** [mobile_soc_ppa_dataset.csv](mobile_soc_ppa_dataset.csv) covers 26 commercially shipped mobile SoCs from 2021 to 2025 with no duplicate records: 9 Qualcomm Snapdragon, 5 Apple, 5 MediaTek, 4 Google Tensor, and 3 Samsung Exynos; 19 TSMC and 7 Samsung Foundry chips. Sources are per-SoC NanoReview pages, Geekerwan power measurements reported by Notebookcheck, and public die-area reports, all listed in [sources.md](sources.md). No missing value was imputed.

## Observed Findings

- Snapdragon 8 Elite Gen 5 ranks first in multi-core points per watt, followed by Snapdragon 8 Elite Gen 4 (1,160.9 points/W).
- TSMC-built chips have a higher median Geekbench 6 multi-core score than Samsung Foundry chips: 6,649 (n = 19) vs. 4,431 (n = 7). This is an observed association across a small sample, not evidence that the foundry causes the difference.
- On the GPU Pareto frontier, Snapdragon 8 Elite Gen 5 reaches a Steel Nomad Light score of 2,737 at 67% stability, while MediaTek Dimensity 9500 reaches the highest score, 3,119, at 57% stability.
- The Ridge model keeps R² 0.7698 (MAE 721.0) on a temporal holdout of 7 chips released in 2025 after training on 19 earlier chips.
- Geekerwan lab tests reported by Notebookcheck show Apple A18 Pro at about 12.0 W peak multi-core power versus about 16.5 W for Snapdragon 8 Elite.

![Snapdragon flagship PPA trajectory, +164% CPU and +188% GPU in 4 years](charts/chart1_snapdragon_trajectory.png)

![CPU multi-core performance per sustained watt for 20 SoCs with verified TDP](charts/chart4_cpu_efficiency_pareto.png)

## Scope, Assumptions & Limitations (What This Analysis Does Not Say)

**Observed facts.** All KPI values come from analysis_summary.json, which is reproduced exactly by re-running [analyze_soc_ppa.py](analyze_soc_ppa.py) on the included CSV.

**Assumptions and analyst criteria.**
- TDP values are published specifications used as a proxy for sustained power; they are not measured power-rail data.
- Pareto frontiers and efficiency rankings depend on the benchmark chosen (Geekbench 6, Steel Nomad Light).

**What the data does not contain.**
- Bare-silicon measurements: public scores come from commercial phones with different cooling designs.
- Confirmed die area for most chips: only 2 public die areas were confirmed, and an unverified rumor was left blank.
- Internal pre-silicon power simulations or PVT corner data.

**Method caveats.**
- The sample is small (26 processors, 7 Samsung Foundry chips), so foundry comparisons are directional.
- The regression estimates benchmark performance from public specifications; it does not model power or area directly.

**Hypotheses to test, not guaranteed outcomes.** Reducing peak multi-core power on Snapdragon's custom cores to close the gap with Apple is a hypothesis to validate with internal power measurements, not a conclusion proven by public benchmarks.

## Repository Structure

~~~text
mobile-soc-ppa-thermal-analytics/
├── README.md
├── mobile_soc_ppa_analytics.ipynb              # Executed analysis notebook with outputs
├── analyze_soc_ppa.py                          # Audit, trajectory, foundry tests, Pareto, modeling, charts
├── build_notebook.py                           # Rebuilds and executes the notebook
├── build_deck.py                               # Rebuilds the PowerPoint deck (needs an external template, see below)
├── mobile_soc_ppa_dataset.csv                  # Verified 26-SoC dataset
├── analysis_summary.json                       # All reported metrics
├── sources.md                                  # Per-SoC source audit trail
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
jupyter notebook mobile_soc_ppa_analytics.ipynb
~~~

The script locates the dataset and charts/ relative to its own folder. The notebook uses paths relative to the repository root, so start Jupyter from that folder. build_deck.py loads a slide template that is not included in this repository; the finished deck is provided as PPTX and PDF.

## Data Source Attribution

Benchmark and specification data from NanoReview (https://nanoreview.net/en/soc-list/rating), power measurements by Geekerwan as reported by Notebookcheck, and public die-area reports. See [sources.md](sources.md) for every per-SoC URL. Used for educational portfolio purposes.

---

**Eduardo Santos Flores** · EdoAnalytics · [LinkedIn](https://www.linkedin.com/in/biengineer) · [Notion Portfolio](https://app.notion.com/p/43a713db3510814eb1dae7df923ae284)
