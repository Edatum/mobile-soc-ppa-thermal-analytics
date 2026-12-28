import json
import os
import nbformat as nbf
from nbclient import NotebookClient

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE_DIR, "analysis_summary.json")) as f:
    S = json.load(f)

g = S["snap_gains"]
fs = S["foundry_summary"]
pt = S["permutation_tests"]
ns = S["node_summary"]
sc = S["node_scaling"]
hl = S["sustained_gpu_highlights"]
ridge = S["model_results"]["Ridge (alpha=1.0)"]
ols = S["model_results"]["OLS Linear"]
rf = S["model_results"]["Random Forest"]
clock = S["clock_only_baseline"]
temp = S["temporal_eval"]
coef = S["ridge_std_coefs"]
stab = S["ridge_loocv_coef_stability"]
eff = S["top_efficiency_per_w"]
excl_gpu = ", ".join(r["soc_name"] for r in S["sustained_gpu_excluded"])
excl_tdp = ", ".join(r["soc_name"] for r in S["tdp_efficiency_excluded"])

nb = nbf.v4.new_notebook()
nb.metadata["kernelspec"] = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3",
}

def md(text):
    return nbf.v4.new_markdown_cell(text.strip())

def code(text):
    return nbf.v4.new_code_cell(text.strip())

nb.cells = [
    md("""
# Mobile SoC PPA and Thermal Efficiency Analytics

**Author:** Eduardo Santos Flores  
**Brand:** EdoAnalytics  
**Focus:** Qualcomm System-on-Chip (SoC) Data Analytics Portfolio  

In this notebook I compare 26 commercially shipped mobile processors released from 2021 to 2025 across Qualcomm, Apple, MediaTek, Samsung, and Google. I built this dataset from verified public benchmark pages on NanoReview along with Geekerwan power measurements reported by Notebookcheck and public die shot reports. Every number in this notebook comes directly from the CSV file and no missing value was invented.

I organize the work in five stages following a structured analytics process. First I run a data radiograph and quality audit. Next I track Qualcomm Snapdragon generational gains from 2021 to 2025. Then I test process node and foundry effects with a permutation test. After that I map the GPU thermal stability Pareto frontier, rank sustained Steel Nomad Light scores, and rank CPU efficiency per published TDP proxy. Finally I train and validate pre-silicon regression models using leave-one-out cross-validation and a 2025 temporal holdout.
"""),
    code("""
import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import Image, display

# I load the verified dataset and the precomputed summary without modifying the raw CSV
base_dir = os.getcwd()
csv_path = os.path.join(base_dir, "mobile_soc_ppa_dataset.csv")
if not os.path.exists(csv_path):
    raise FileNotFoundError("Start this notebook from the repository root so the CSV and charts resolve.")
df = pd.read_csv(csv_path)
with open(os.path.join(base_dir, "analysis_summary.json")) as f:
    summary = json.load(f)

print(f"Loaded {len(df)} SoCs and {df.shape[1]} columns.")
df[["vendor", "soc_name", "release_year", "foundry", "process_nm", "gb6_single", "gb6_multi", "snl_score", "snl_stability_pct", "tdp_w"]].head(10)
"""),
    md("""
## Phase 1. Data Radiograph and Quality Audit

Before calculating any ratio or fitting a model, I inspect completeness, duplicates, and sample sizes by vendor, foundry, and process node. Keeping missing values explicit matters because not every chip has a published TDP, 3DMark Wild Life Extreme run, Steel Nomad Light stability, or confirmed die area.
"""),
    code("""
# I check missing counts and verify there are no duplicate chip slugs
audit = summary["audit"]
print("Duplicate slugs:", audit["duplicate_slugs"])
print("By vendor:", audit["vendors"])
print("By foundry:", audit["foundries"])
print("By process node (nm):", audit["process_nodes"])

coverage = pd.DataFrame([
    {"metric": k, "verified_socs": v, "coverage_pct": round(v / audit["total_socs"] * 100, 1)}
    for k, v in audit["non_null_counts"].items()
])
coverage
"""),
    md(f"""
**Conclusion.** All 26 processors have complete Geekbench 6 single-core, Geekbench 6 multi-core, foundry, process node, clock, and battery efficiency scores. Twenty processors have verified published TDP values and 20 have paired 3DMark Steel Nomad Light peak and thermal stability scores. Four chips have a Steel Nomad Light peak score but no stability percentage: {excl_gpu}. Six recent chips have no published TDP: {excl_tdp}. Verified die area is only publicly confirmed for 2 chips in this collection, so I report die area as a documented limitation instead of guessing missing values.
"""),
    md("""
## Phase 2. Qualcomm Snapdragon Generational PPA Trajectory (2021 to 2025)

Here I track five flagship Snapdragon generations from Snapdragon 8 Gen 1 on Samsung 4nm through Snapdragon 8 Elite Gen 5 on TSMC 3nm with custom Oryon cores. This isolates both the foundry switch in 2022 and the custom CPU architecture jump in 2024.
"""),
    code("""
# I display the five-generation Snapdragon table and the generational chart
snap_tbl = pd.DataFrame(summary["snapdragon_trajectory"])
display(snap_tbl)
print("Total 4-year gains (%):", summary["snap_gains"])
display(Image(filename=os.path.join(base_dir, "charts/chart1_snapdragon_trajectory.png"), width=780))
"""),
    md(f"""
**Conclusion.** Between Snapdragon 8 Gen 1 in 2021 and Snapdragon 8 Elite Gen 5 in 2025, Qualcomm increased Geekbench 6 multi-core performance by {g['gb6_multi_total_pct']}% from 4,188 to 11,047 points and boosted 3DMark Wild Life Extreme by {g['wle_total_pct']}% from 2,255 to 6,490 points. Moving from Samsung 4nm to TSMC 4nm on Snapdragon 8 Gen 2 coincided with a {g['s4_to_t4_multi_pct']}% multi-core gain and a {g['s4_to_t4_wle_pct']}% GPU jump in one year. Switching to custom Oryon cores on TSMC 3nm with Snapdragon 8 Elite coincided with another {g['oryon_jump_multi_pct']}% multi-core jump in a single generation. Those generation-to-generation changes mix architecture, node, and foundry, so they are observed trajectory facts rather than isolated foundry effects.
"""),
    md("""
## Phase 3. Process Node Scaling and Foundry Comparison

Next I compare 5nm, 4nm, and 3nm processors alongside TSMC versus Samsung manufacturing. Because 26 chips is a small sample, I run a 1,000-iteration permutation test with a fixed seed. Chart 2 panel B plots mean multi-core scores, so the reported test is the mean-difference permutation test. I also report the median gap and the median permutation p-value. The p-value formula is `(count + 1) / (n_perm + 1)`.
"""),
    code("""
# I inspect node medians, foundry means and medians, and permutation test p-values
print("Node summary:")
display(pd.DataFrame(summary["node_summary"]).T)
print("Foundry summary:")
display(pd.DataFrame(summary["foundry_summary"]).T)
print("Foundry composition:")
print(summary["foundry_composition"]["Samsung"]["note"])
print("Permutation tests (1,000 shuffles):")
display(pd.json_normalize(summary["permutation_tests"], sep="_"))
display(Image(filename=os.path.join(base_dir, "charts/chart2_foundry_node_ppa.png"), width=780))
"""),
    md(f"""
**Conclusion.** Moving from 4nm to 3nm raised median Geekbench 6 multi-core performance by {sc['multi_4nm_to_3nm_pct']}% from {ns['4nm']['median_gb6_multi']:,.0f} to {ns['3nm']['median_gb6_multi']:,.0f} points and raised median multi-core points per published TDP proxy by {sc['eff_4nm_to_3nm_pct']}% from {ns['4nm']['median_multi_per_w']:,.0f} to {ns['3nm']['median_multi_per_w']:,.1f} pts/W. Across all 26 chips, TSMC processors average {fs['TSMC']['mean_gb6_multi']:,.1f} multi-core points versus {fs['Samsung']['mean_gb6_multi']:,.1f} for Samsung Foundry processors, a mean gap of {pt['gb6_multi_diff']:,.1f} with permutation p = {pt['gb6_multi_p_display']}. The median gap is {pt['gb6_multi_median_diff']:,.1f} points ({fs['TSMC']['median_gb6_multi']:,.0f} vs {fs['Samsung']['median_gb6_multi']:,.0f}) with median permutation p = {pt['gb6_multi_median_p_display']}. Mean battery score is {pt['battery_diff']} points higher on TSMC chips (p {pt['battery_p_display']}). That battery score is a NanoReview composite, not a leakage or thermal-headroom measurement. The Samsung Foundry group has n = 7 and mixes 3 Tensor, 3 Exynos, and 1 Snapdragon chip, so vendor and foundry are confounded. Nine of ten 3nm chips come from TSMC, so node generation and foundry also move together. TDP coverage is 15 TSMC chips versus 5 Samsung Foundry chips.
"""),
    md("""
## Phase 4. GPU Thermal Pareto Frontier, Sustained GPU Ranking, and CPU Efficiency

Peak benchmark scores do not tell the whole story in a fanless smartphone because heat forces clock throttling. I map the Pareto frontier between 3DMark Steel Nomad Light peak score and thermal stability percentage, rank sustained SNL as `snl_score * snl_stability_pct / 100`, and then rank all 20 processors with verified published TDP by Geekbench 6 multi-core points per published TDP proxy. Chart 4 also plots the CPU Pareto frontier of multi-core score versus NanoReview battery score.
"""),
    code("""
# I list the Pareto frontier chips, the sustained GPU ranking, and both efficiency charts
print("GPU Thermal Pareto Frontier (n=20 verified SoCs):")
display(pd.DataFrame(summary["gpu_pareto_frontier"]))
display(Image(filename=os.path.join(base_dir, "charts/chart3_gpu_thermal_pareto.png"), width=780))

print("Sustained GPU ranking (sustained_snl = snl_score * snl_stability_pct / 100):")
display(pd.DataFrame(summary["sustained_gpu_ranking"]))
print("Excluded from sustained GPU ranking:", [r["soc_name"] for r in summary["sustained_gpu_excluded"]])

print("CPU Pareto frontier (multi-core vs battery score):")
display(pd.DataFrame(summary["cpu_pareto_frontier"]))
print("Top 10 CPU Multi-Core per Published TDP Proxy:")
display(pd.DataFrame(summary["top_efficiency_per_w"]))
print("Excluded from TDP efficiency ranking:", [r["soc_name"] for r in summary["tdp_efficiency_excluded"]])
display(Image(filename=os.path.join(base_dir, "charts/chart4_cpu_efficiency_pareto.png"), width=860))
"""),
    md(f"""
**Conclusion.** Four Qualcomm processors sit on the GPU peak versus thermal stability Pareto frontier, spanning Snapdragon 7 Plus Gen 3 at 98% stability up to Snapdragon 8 Elite Gen 5 at 2,737 peak score and 67% stability. Sustained SNL ranking uses 20 chips with both peak score and stability. Apple A19 Pro ranks first overall at {hl['overall_leader_score']:,.1f}. Snapdragon 8 Elite Gen 5 ranks first among Android chips at {hl['android_leader_score']:,.1f}, ahead of Dimensity 9500 at {hl['android_runner_up_score']:,.1f}. Dimensity 9500 still holds the highest peak score, 3,119, at 57% stability. Four chips are excluded from the sustained ranking because `snl_stability_pct` is missing: {excl_gpu}. In CPU points per published TDP proxy, Snapdragon 8 Elite Gen 5 ranks first at {eff[0]['gb6_multi_per_w']:,.1f} pts/W at 8 W published TDP, followed by Snapdragon 8 Elite at {eff[1]['gb6_multi_per_w']:,.1f} pts/W. Six chips are excluded from that ranking because `tdp_w` is missing: {excl_tdp}. The CPU Pareto frontier on multi-core versus battery score contains Apple A18 Pro, Apple A19 Pro, and Snapdragon 8 Elite Gen 5.
"""),
    md("""
## Phase 5. Pre-Silicon Predictive Modeling and Validation

To test how well public design-era specifications line up with final multi-core performance, I train OLS, Ridge, and Random Forest regressors. Those inputs are release year, process node, foundry, peak CPU clock, core count, and whether the CPU uses a custom or all-big-core design. Release year is a generational proxy, not a pre-silicon design knob. I evaluate with leave-one-out cross-validation, 20-seed 5-fold CV, a clock-only Ridge baseline, and a temporal split that trains on 2021 to 2024 chips and predicts the 7 chips released in 2025.
"""),
    code("""
# I review cross-validation metrics, the clock-only baseline, temporal holdout errors, and coefficient stability
print("Model comparison (LOOCV and 20-seed 5-fold CV):")
display(pd.DataFrame(summary["model_results"]).T)
print("Clock-only Ridge LOOCV baseline:", summary["clock_only_baseline"])
print("Temporal holdout (train 2021-2024, test 2025):")
print({k: summary["temporal_eval"][k] for k in ["train_n", "test_n", "test_r2", "test_mae"]})
display(pd.DataFrame(summary["temporal_eval"]["per_chip"]))
print("Standardized Ridge coefficients (pts per 1 SD):", summary["ridge_std_coefs"])
print("LOOCV coefficient stability ranges:")
display(pd.DataFrame(summary["ridge_loocv_coef_stability"]).T)
display(Image(filename=os.path.join(base_dir, "charts/chart5_model_validation.png"), width=780))
"""),
    md(f"""
**Conclusion.** Ridge regression is the most accurate of the three full-feature models, with an LOOCV R2 of {ridge['loocv_r2']} and MAE of {ridge['loocv_mae']} points, ahead of OLS at {ols['loocv_r2']} and Random Forest at {rf['loocv_r2']}. A clock-only Ridge baseline reaches LOOCV R2 {clock['loocv_r2']} and MAE {clock['loocv_mae']}, so the extra public features improve on clock alone. On the unseen 2025 temporal holdout of 7 chips, Ridge holds an R2 of {temp['test_r2']} and MAE of {temp['test_mae']} points. Per-chip holdout errors are stored in `analysis_summary.json`. The largest standardized Ridge coefficients are custom or all-big-core architecture at {coef['is_custom_or_all_big']:+.1f} points per standard deviation and peak CPU clock at {coef['clock_mhz']:+.1f}. Release year contributes {coef['release_year']:+.1f} as a generational proxy. LOOCV refits keep the TSMC coefficient between {stab['is_tsmc']['loocv_min']} and {stab['is_tsmc']['loocv_max']}, and the process-node coefficient between {stab['process_nm']['loocv_min']} and {stab['process_nm']['loocv_max']}, so those two weights are less stable than clock.

## General Conclusions and Honest Limitations

1. **Qualcomm leads Android sustained GPU output and multi-core points per published TDP proxy.** Snapdragon 8 Elite Gen 5 delivers {eff[0]['gb6_multi_per_w']:,.1f} multi-core pts/W at 8 W published TDP and {hl['android_leader_score']:,.1f} sustained Steel Nomad Light points, ahead of Dimensity 9500 at {hl['android_runner_up_score']:,.1f}. Apple A19 Pro ranks first overall on sustained SNL at {hl['overall_leader_score']:,.1f}.
2. **Peak single-core efficiency remains Apple's strongest observed advantage.** Independent Geekerwan tests reported by Notebookcheck show Apple A18 Pro draws about 12.0 W in peak Geekbench 6 multi-core versus 16.5 W for Snapdragon 8 Elite and over 18 W for Dimensity 9400, so lowering peak voltage and power ceilings is a testable engineering hypothesis for future Oryon generations.
3. **Honest limitations.** Sample size is 26 processors across 5 years, benchmark scores reflect commercial host phones with different cooling chambers, published TDP values come from NanoReview specs rather than uniform lab silicon power probes, foundry comparisons are confounded with vendor mix, and confirmed public die areas exist for only 2 chips in this dataset. Any product decision should pair these public benchmarks with internal pre-silicon power simulations and controlled thermal chamber runs.
"""),
]

nb_path = os.path.join(BASE_DIR, "mobile_soc_ppa_analytics.ipynb")
with open(nb_path, "w") as f:
    nbf.write(nb, f)

client = NotebookClient(nb, timeout=180, kernel_name="python3")
client.execute()
with open(nb_path, "w") as f:
    nbf.write(nb, f)

print("NOTEBOOK_EXECUTED_OK", len(nb.cells), "cells")
