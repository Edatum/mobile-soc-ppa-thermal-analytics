import json
import nbformat as nbf
from nbclient import NotebookClient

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
**Focus:** Qualcomm System-on-Chip (SoC) Data Analytics Portfolio  

In this notebook I compare 26 commercially shipped mobile processors released from 2021 to 2025 across Qualcomm, Apple, MediaTek, Samsung, and Google. I built this dataset from verified public benchmark pages on NanoReview along with Geekerwan power measurements reported by Notebookcheck and public die shot reports. Every number in this notebook comes directly from the CSV file and no missing value was invented.

I organize the work in five stages following a structured analytics process. First I run a data radiograph and quality audit. Next I track Qualcomm Snapdragon generational gains from 2021 to 2025. Then I test process node and foundry effects with a permutation test. After that I map the GPU thermal stability Pareto frontier and CPU efficiency per watt. Finally I train and validate pre-silicon regression models using leave-one-out cross-validation and a 2025 temporal holdout.
"""),
    code("""
import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import Image, display

# I load the verified dataset and the precomputed summary without modifying the raw CSV
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
base_dir = BASE_DIR
df = pd.read_csv(os.path.join(base_dir, "mobile_soc_ppa_dataset.csv"))
with open(os.path.join(base_dir, "analysis_summary.json")) as f:
    summary = json.load(f)

print(f"Loaded {len(df)} SoCs and {df.shape[1]} columns.")
df[["vendor", "soc_name", "release_year", "foundry", "process_nm", "gb6_single", "gb6_multi", "snl_score", "snl_stability_pct", "tdp_w"]].head(10)
"""),
    md("""
## Phase 1. Data Radiograph and Quality Audit

Before calculating any ratio or fitting a model, I inspect completeness, duplicates, and sample sizes by vendor, foundry, and process node. Keeping missing values explicit matters because not every chip has a published sustained TDP, 3DMark Wild Life Extreme run, or confirmed die area.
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
    md("""
**Conclusion.** All 26 processors have complete Geekbench 6 single-core, Geekbench 6 multi-core, foundry, process node, clock, and battery efficiency scores. Twenty processors have verified sustained TDP values and 20 have paired 3DMark Steel Nomad Light peak and thermal stability scores. Verified die area is only publicly confirmed for 2 chips in this collection, so I report die area as a documented limitation instead of guessing missing values.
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
    md("""
**Conclusion.** Between Snapdragon 8 Gen 1 in 2021 and Snapdragon 8 Elite Gen 5 in 2025, Qualcomm increased Geekbench 6 multi-core performance by 163.8% from 4,188 to 11,047 points and boosted 3DMark Wild Life Extreme by 187.8% from 2,255 to 6,490 points. Moving from Samsung 4nm to TSMC 4nm on Snapdragon 8 Gen 2 delivered a 26.8% multi-core gain and a 62.6% GPU jump in one year. Switching to custom Oryon cores on TSMC 3nm with Snapdragon 8 Elite added another 42.6% multi-core leap in a single generation.
"""),
    md("""
## Phase 3. Process Node Scaling and Foundry Comparison

Next I compare 5nm, 4nm, and 3nm processors alongside TSMC versus Samsung manufacturing. Because 26 chips is a small sample, I run a 1,000-iteration permutation test with a fixed seed to check whether the foundry gap is statistically real or could happen by chance.
"""),
    code("""
# I inspect node medians, foundry medians, and permutation test p-values
print("Node summary:")
display(pd.DataFrame(summary["node_summary"]).T)
print("Foundry summary:")
display(pd.DataFrame(summary["foundry_summary"]).T)
print("Permutation tests (1,000 shuffles):", summary["permutation_tests"])
display(Image(filename=os.path.join(base_dir, "charts/chart2_foundry_node_ppa.png"), width=780))
"""),
    md("""
**Conclusion.** Moving from 4nm to 3nm raised median Geekbench 6 multi-core performance by 76.5% from 5,112 to 9,021 points and raised median multi-core points per sustained watt by 35.2% from 802 to 1,085 pts/W. Across all 26 chips, TSMC processors average 2,228 more multi-core points than Samsung Foundry processors with a permutation p-value of 0.023, and 4.8 more battery efficiency points with a p-value below 0.001. Part of this gap also reflects newer 3nm designs concentrated at TSMC, so foundry and generation move together.
"""),
    md("""
## Phase 4. GPU Thermal Pareto Frontier and CPU Efficiency per Watt

Peak benchmark scores do not tell the whole story in a fanless smartphone because heat forces clock throttling. I map the Pareto frontier between 3DMark Steel Nomad Light peak score and thermal stability percentage, and then rank all 20 processors with verified TDP by Geekbench 6 multi-core points per sustained watt.
"""),
    code("""
# I list the Pareto frontier chips and display both efficiency charts
print("GPU Thermal Pareto Frontier (n=20 verified SoCs):")
display(pd.DataFrame(summary["gpu_pareto_frontier"]))
display(Image(filename=os.path.join(base_dir, "charts/chart3_gpu_thermal_pareto.png"), width=780))

print("Top 10 CPU Multi-Core per Sustained Watt:")
display(pd.DataFrame(summary["top_efficiency_per_w"]))
display(Image(filename=os.path.join(base_dir, "charts/chart4_cpu_efficiency_pareto.png"), width=780))
"""),
    md("""
**Conclusion.** Four Qualcomm processors sit on the GPU peak versus thermal stability Pareto frontier, spanning Snapdragon 7 Plus Gen 3 at 98% stability up to Snapdragon 8 Elite Gen 5 at 2,737 peak score and 67% stability. MediaTek Dimensity 9500 hits a higher peak score of 3,119, but its 57% thermal stability yields a sustained score of 1,778 compared to 1,834 for Snapdragon 8 Elite Gen 5. In CPU points per sustained watt, Snapdragon 8 Elite Gen 5 ranks first at 1,381 pts/W at 8 W TDP, followed by Snapdragon 8 Elite at 1,161 pts/W.
"""),
    md("""
## Phase 5. Pre-Silicon Predictive Modeling and Validation

To test how well pre-silicon design choices explain final multi-core performance, I train OLS, Ridge, and Random Forest regressors using only variables known before silicon testing. Those inputs are release year, process node, foundry, peak CPU clock, core count, and whether the CPU uses a custom or all-big-core design. I evaluate with leave-one-out cross-validation, 20-seed 5-fold CV, and a temporal split that trains on 2021 to 2024 chips and predicts the 7 chips released in 2025.
"""),
    code("""
# I review cross-validation metrics, temporal holdout accuracy, and standardized Ridge effects
print("Model comparison (LOOCV and 20-seed 5-fold CV):")
display(pd.DataFrame(summary["model_results"]).T)
print("Temporal holdout (train 2021-2024, test 2025):", summary["temporal_eval"])
print("Standardized Ridge coefficients (pts per 1 SD):", summary["ridge_std_coefs"])
display(Image(filename=os.path.join(base_dir, "charts/chart5_model_validation.png"), width=780))
"""),
    md("""
**Conclusion.** Ridge regression is the most accurate and parsimonious model with an LOOCV R2 of 0.896 and MAE of 507 points, outperforming Random Forest at 0.828 R2. On the unseen 2025 temporal holdout of 7 chips, Ridge holds an R2 of 0.770 and MAE of 721 points. The strongest pre-silicon performance drivers are adopting a custom or all-big-core CPU architecture at +959 points per standard deviation and peak CPU clock speed at +903 points per standard deviation.

## General Conclusions and Honest Limitations

1. **Qualcomm leads sustained multi-core efficiency per watt and sustained flagship GPU output.** Snapdragon 8 Elite Gen 5 delivers 1,381 multi-core pts/W at 8 W TDP and 1,834 sustained Steel Nomad Light points, beating Dimensity 9500 on sustained graphics despite a lower peak score.
2. **Peak single-core efficiency remains Apple's strongest moat.** Independent Geekerwan tests reported by Notebookcheck show Apple A18 Pro draws about 12.0 W in peak Geekbench 6 multi-core versus 16.5 W for Snapdragon 8 Elite and over 18 W for Dimensity 9400, so lowering peak voltage and power ceilings is the clearest engineering priority for future Oryon generations.
3. **Honest limitations.** Sample size is 26 processors across 5 years, benchmark scores reflect commercial host phones with different cooling chambers, sustained TDP values come from NanoReview specs rather than uniform lab silicon power probes, and confirmed public die areas exist for only 2 chips in this dataset. Any product decision should pair these public benchmarks with internal pre-silicon power simulations and controlled thermal chamber runs.
"""),
]

nb_path = os.path.join(BASE_DIR, "mobile_soc_ppa_analytics.ipynb")
with open(nb_path, "w") as f:
    nbf.write(nb, f)

client = NotebookClient(nb, timeout=120, kernel_name="python3")
client.execute()
with open(nb_path, "w") as f:
    nbf.write(nb, f)

print("NOTEBOOK_EXECUTED_OK", len(nb.cells), "cells")
