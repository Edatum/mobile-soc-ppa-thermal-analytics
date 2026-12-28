import json
import os
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import LeaveOneOut, KFold, cross_val_predict
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import r2_score, mean_absolute_error, root_mean_squared_error

# I set fixed paths so every output stays inside the project folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
base_dir = BASE_DIR
charts_dir = os.path.join(base_dir, "charts")
os.makedirs(charts_dir, exist_ok=True)

# I load the verified public dataset without modifying the source file
df = pd.read_csv(os.path.join(base_dir, "mobile_soc_ppa_dataset.csv"))

# I configure the blue-only BI chart theme to match Eduardo's light-gray template
navy = "#0F2944"
blue = "#0078D4"
mid_blue = "#005A9E"
cyan = "#3BBBD0"
slate = "#4B6070"
muted = "#758D99"
grid_c = "#D1DCE3"
soft_bg = "#F4F7FA"

font_candidates = [
    "/usr/share/fonts/truetype/ibm-plex/IBMPlexSans-Regular.ttf",
    "/usr/share/fonts/truetype/ibm-plex/IBMPlexSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
for fp in font_candidates:
    if os.path.exists(fp):
        font_manager.fontManager.addfont(fp)

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["IBM Plex Sans", "Liberation Sans", "DejaVu Sans"]
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["axes.edgecolor"] = grid_c
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.color"] = grid_c
plt.rcParams["grid.linestyle"] = "--"
plt.rcParams["grid.alpha"] = 0.6
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["text.color"] = navy
plt.rcParams["axes.labelcolor"] = slate
plt.rcParams["xtick.color"] = slate
plt.rcParams["ytick.color"] = slate

# I audit data quality and missingness before computing any derived metric
audit = {
    "total_socs": int(len(df)),
    "duplicate_slugs": int(df["soc_slug"].duplicated().sum()),
    "vendors": df["vendor"].value_counts().to_dict(),
    "foundries": df["foundry"].value_counts().to_dict(),
    "process_nodes": {str(int(k)): int(v) for k, v in df["process_nm"].value_counts().sort_index().items()},
    "years": {str(int(k)): int(v) for k, v in df["release_year"].value_counts().sort_index().items()},
    "non_null_counts": {col: int(df[col].notna().sum()) for col in [
        "gb6_single", "gb6_multi", "wle_score", "snl_score", "snl_stability_pct",
        "tdp_w", "gpu_gflops", "battery_score", "peak_cpu_power_w", "die_area_mm2"
    ]},
}

# I calculate efficiency metrics only on rows that have verified denominators
df["gb6_multi_per_w"] = df["gb6_multi"] / df["tdp_w"]
df["gb6_single_per_w"] = df["gb6_single"] / df["tdp_w"]
df["gflops_per_w"] = df["gpu_gflops"] / df["tdp_w"]
df["sustained_snl"] = df["snl_score"] * (df["snl_stability_pct"] / 100.0)
df["is_tsmc"] = (df["foundry"] == "TSMC").astype(int)
df["is_custom_or_all_big"] = df["arch_type"].isin(["Custom Apple Silicon", "Custom Oryon (All-Big)", "Arm All-Big-Core"]).astype(int)

# I track Qualcomm's five flagship generations from Samsung 4nm to TSMC 3nm Oryon
snap_order = [
    "qualcomm-snapdragon-8-gen-1",
    "qualcomm-snapdragon-8-gen-2",
    "qualcomm-snapdragon-8-gen-3",
    "qualcomm-snapdragon-8-gen-4",
    "qualcomm-snapdragon-8-elite-2",
]
snap_labels = ["8 Gen 1\n(2021, S4nm)", "8 Gen 2\n(2022, T4nm)", "8 Gen 3\n(2023, T4nm)", "8 Elite\n(2024, T3nm)", "8 Elite Gen 5\n(2025, T3nm)"]
snap_df = df.set_index("soc_slug").loc[snap_order].reset_index()

snap_gains = {
    "gb6_single_total_pct": round((snap_df.iloc[-1]["gb6_single"] / snap_df.iloc[0]["gb6_single"] - 1) * 100, 1),
    "gb6_multi_total_pct": round((snap_df.iloc[-1]["gb6_multi"] / snap_df.iloc[0]["gb6_multi"] - 1) * 100, 1),
    "wle_total_pct": round((snap_df.iloc[-1]["wle_score"] / snap_df.iloc[0]["wle_score"] - 1) * 100, 1),
    "snl_total_pct": round((snap_df.iloc[-1]["snl_score"] / snap_df.iloc[0]["snl_score"] - 1) * 100, 1),
    "s4_to_t4_multi_pct": round((snap_df.iloc[1]["gb6_multi"] / snap_df.iloc[0]["gb6_multi"] - 1) * 100, 1),
    "s4_to_t4_wle_pct": round((snap_df.iloc[1]["wle_score"] / snap_df.iloc[0]["wle_score"] - 1) * 100, 1),
    "oryon_jump_multi_pct": round((snap_df.iloc[3]["gb6_multi"] / snap_df.iloc[2]["gb6_multi"] - 1) * 100, 1),
    "oryon_jump_single_pct": round((snap_df.iloc[3]["gb6_single"] / snap_df.iloc[2]["gb6_single"] - 1) * 100, 1),
}

# I compare TSMC vs Samsung foundries and run a 1000-iteration permutation test
rng = np.random.default_rng(42)
def perm_test_diff(values, group_mask, n_iter=1000):
    obs = values[group_mask].mean() - values[~group_mask].mean()
    diffs = np.empty(n_iter)
    n1 = int(group_mask.sum())
    for i in range(n_iter):
        perm = rng.permutation(values)
        diffs[i] = perm[:n1].mean() - perm[n1:].mean()
    p_val = float((np.abs(diffs) >= abs(obs)).mean())
    return float(obs), p_val

tsmc_mask = (df["foundry"] == "TSMC").values
obs_multi, p_multi = perm_test_diff(df["gb6_multi"].values, tsmc_mask)
obs_batt, p_batt = perm_test_diff(df["battery_score"].values, tsmc_mask)
snl_valid = df.dropna(subset=["snl_score"])
obs_snl, p_snl = perm_test_diff(snl_valid["snl_score"].values, (snl_valid["foundry"] == "TSMC").values)

foundry_summary = {}
for f_name, grp in df.groupby("foundry"):
    foundry_summary[f_name] = {
        "n": int(len(grp)),
        "median_gb6_multi": round(float(grp["gb6_multi"].median()), 1),
        "mean_gb6_multi": round(float(grp["gb6_multi"].mean()), 1),
        "median_gb6_single": round(float(grp["gb6_single"].median()), 1),
        "median_battery_score": round(float(grp["battery_score"].median()), 1),
        "mean_battery_score": round(float(grp["battery_score"].mean()), 2),
        "median_snl": round(float(grp["snl_score"].dropna().median()), 1) if grp["snl_score"].notna().any() else None,
        "median_multi_per_w": round(float(grp["gb6_multi_per_w"].dropna().median()), 1) if grp["gb6_multi_per_w"].notna().any() else None,
    }

node_summary = {}
for node, grp in df.groupby("process_nm"):
    node_summary[f"{int(node)}nm"] = {
        "n": int(len(grp)),
        "median_gb6_multi": round(float(grp["gb6_multi"].median()), 1),
        "median_gb6_single": round(float(grp["gb6_single"].median()), 1),
        "median_snl": round(float(grp["snl_score"].dropna().median()), 1) if grp["snl_score"].notna().any() else None,
        "median_battery": round(float(grp["battery_score"].median()), 1),
        "median_multi_per_w": round(float(grp["gb6_multi_per_w"].dropna().median()), 1) if grp["gb6_multi_per_w"].notna().any() else None,
    }

# I compute the exact Pareto frontier for GPU peak score vs thermal stability
def get_pareto_front(sub_df, x_col, y_col):
    pts = sub_df[[x_col, y_col, "soc_name", "vendor"]].dropna().sort_values(x_col, ascending=False)
    frontier = []
    max_y = -1e9
    for _, row in pts.iterrows():
        if row[y_col] >= max_y:
            frontier.append(row)
            max_y = row[y_col]
    return pd.DataFrame(frontier).sort_values(x_col)

gpu_pareto_df = df.dropna(subset=["snl_score", "snl_stability_pct"]).copy()
gpu_frontier = get_pareto_front(gpu_pareto_df, "snl_score", "snl_stability_pct")

cpu_pareto_df = df.dropna(subset=["gb6_multi", "battery_score"]).copy()
cpu_frontier = get_pareto_front(cpu_pareto_df, "gb6_multi", "battery_score")

# I train and compare three pre-silicon regression models using LOOCV and 5-fold CV
features = ["release_year", "process_nm", "is_tsmc", "clock_mhz", "cores", "is_custom_or_all_big"]
X = df[features].values
y = df["gb6_multi"].values

models = {
    "OLS Linear": Pipeline([("sc", StandardScaler()), ("m", LinearRegression())]),
    "Ridge (alpha=1.0)": Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))]),
    "Random Forest": RandomForestRegressor(n_estimators=200, max_depth=3, min_samples_leaf=2, random_state=42),
}

loo = LeaveOneOut()
model_results = {}
loo_preds = {}
for name, pipe in models.items():
    preds = cross_val_predict(pipe, X, y, cv=loo)
    loo_preds[name] = preds
    # I also run 20-seed 5-fold CV to verify stability across splits
    seed_r2s = []
    for sd in range(20):
        kf = KFold(n_splits=5, shuffle=True, random_state=sd)
        p5 = cross_val_predict(pipe, X, y, cv=kf)
        seed_r2s.append(r2_score(y, p5))
    model_results[name] = {
        "loocv_r2": round(float(r2_score(y, preds)), 4),
        "loocv_mae": round(float(mean_absolute_error(y, preds)), 1),
        "loocv_rmse": round(float(root_mean_squared_error(y, preds)), 1),
        "cv5_20seed_r2_mean": round(float(np.mean(seed_r2s)), 4),
        "cv5_20seed_r2_min": round(float(np.min(seed_r2s)), 4),
    }

# I test temporal generalization by training on 2021-2024 SoCs and predicting 2025 SoCs
train_mask = df["release_year"] <= 2024
test_mask = df["release_year"] == 2025
ridge_temp = Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))])
ridge_temp.fit(X[train_mask], y[train_mask])
temp_preds = ridge_temp.predict(X[test_mask])
temporal_eval = {
    "train_n": int(train_mask.sum()),
    "test_n": int(test_mask.sum()),
    "test_r2": round(float(r2_score(y[test_mask], temp_preds)), 4),
    "test_mae": round(float(mean_absolute_error(y[test_mask], temp_preds)), 1),
}

# I fit Ridge on full data to inspect standardized coefficients
ridge_full = Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))])
ridge_full.fit(X, y)
coef_map = {feat: round(float(c), 1) for feat, c in zip(features, ridge_full.named_steps["m"].coef_)}

# I save all verified results to JSON so the notebook, slides, and Notion stay 100% consistent
summary = {
    "audit": audit,
    "snapdragon_trajectory": snap_df[["soc_name", "release_year", "foundry", "process_nm", "gb6_single", "gb6_multi", "wle_score", "snl_score", "tdp_w", "battery_score"]].to_dict(orient="records"),
    "snap_gains": snap_gains,
    "foundry_summary": foundry_summary,
    "permutation_tests": {
        "gb6_multi_diff": round(obs_multi, 1), "gb6_multi_p": round(p_multi, 4),
        "battery_diff": round(obs_batt, 2), "battery_p": round(p_batt, 4),
        "snl_diff": round(obs_snl, 1), "snl_p": round(p_snl, 4),
    },
    "node_summary": node_summary,
    "gpu_pareto_frontier": gpu_frontier[["soc_name", "vendor", "snl_score", "snl_stability_pct"]].to_dict(orient="records"),
    "cpu_pareto_frontier": cpu_frontier[["soc_name", "vendor", "gb6_multi", "battery_score"]].to_dict(orient="records"),
    "top_efficiency_per_w": df.dropna(subset=["gb6_multi_per_w"]).sort_values("gb6_multi_per_w", ascending=False)[
        ["soc_name", "vendor", "foundry", "process_nm", "tdp_w", "gb6_multi", "gb6_multi_per_w"]
    ].head(10).round(1).to_dict(orient="records"),
    "model_results": model_results,
    "temporal_eval": temporal_eval,
    "ridge_std_coefs": coef_map,
}

with open(os.path.join(base_dir, "analysis_summary.json"), "w") as f:
    json.dump(summary, f, indent=2)

# Chart 1: Snapdragon 5-Generation Flagship PPA Trajectory (2021-2025)
fig, ax1 = plt.subplots(figsize=(9.2, 4.7), dpi=300)
x = np.arange(len(snap_df))
w = 0.36
b1 = ax1.bar(x - w/2, snap_df["gb6_multi"], width=w, color=blue, label="Geekbench 6 Multi-Core", zorder=3)
b2 = ax1.bar(x + w/2, snap_df["wle_score"], width=w, color=navy, label="3DMark Wild Life Extreme", zorder=3)

for bar in b1:
    h = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width()/2, h + 180, f"{int(h):,}", ha="center", va="bottom", fontsize=9, fontweight="bold", color=blue)
for bar in b2:
    h = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width()/2, h + 180, f"{int(h):,}", ha="center", va="bottom", fontsize=9, fontweight="bold", color=navy)

ax1.annotate("TSMC 4nm switch\n+26.8% CPU / +62.6% GPU", xy=(1, 5600), xytext=(0.55, 8600),
             fontsize=8.5, fontweight="bold", color=mid_blue, ha="center",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#E6F2FB", edgecolor=mid_blue, lw=0.8),
             arrowprops=dict(arrowstyle="->", color=mid_blue, lw=1.1))
ax1.annotate("3nm Oryon jump\n+42.6% CPU Multi-Core", xy=(3 - w/2, 10050), xytext=(2.2, 11550),
             fontsize=8.5, fontweight="bold", color=navy, ha="center",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#E6F2FB", edgecolor=navy, lw=0.8),
             arrowprops=dict(arrowstyle="->", color=navy, lw=1.1))

ax1.set_xticks(x)
ax1.set_xticklabels(snap_labels, fontsize=9, fontweight="bold")
ax1.set_ylabel("Benchmark Score (Higher is Better)", fontsize=9.5, fontweight="bold")
ax1.set_ylim(0, 12800)
ax1.set_title("Snapdragon Flagship PPA Trajectory: +164% CPU & +188% GPU in 4 Years", fontsize=12, fontweight="bold", pad=12, loc="left")
ax1.legend(frameon=False, loc="upper left", fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(charts_dir, "chart1_snapdragon_trajectory.png"), dpi=300)
plt.close()

# Chart 2: Process Node Scaling & Foundry Gap (2-panel blue BI chart)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.4), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0]})

nodes = ["5nm", "4nm", "3nm"]
node_vals = [node_summary[n]["median_gb6_multi"] for n in nodes]
node_ns = [node_summary[n]["n"] for n in nodes]
node_colors = [muted, mid_blue, blue]
bars_n = ax1.bar(nodes, node_vals, width=0.52, color=node_colors, zorder=3)
for bar, n_cnt in zip(bars_n, node_ns):
    h = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width()/2, h + 220, f"{int(round(h)):,}\n(n={n_cnt})", ha="center", va="bottom", fontsize=9, fontweight="bold", color=navy)
ax1.set_ylim(0, 11200)
ax1.set_ylabel("Median Geekbench 6 Multi-Core", fontsize=9.5, fontweight="bold")
ax1.set_title("A. Node Scaling (5nm to 3nm)", fontsize=11, fontweight="bold", loc="left", pad=10)

f_names = ["TSMC", "Samsung"]
f_multi = [foundry_summary[f]["median_gb6_multi"] for f in f_names]
f_ns = [foundry_summary[f]["n"] for f in f_names]
bars_f = ax2.bar(f_names, f_multi, width=0.46, color=[blue, slate], zorder=3)
for bar, n_cnt, f in zip(bars_f, f_ns, f_names):
    h = bar.get_height()
    batt_m = foundry_summary[f]["median_battery_score"]
    ax2.text(bar.get_x() + bar.get_width()/2, h + 220, f"{int(round(h)):,} pts\n(n={n_cnt}, Batt {batt_m:.0f})", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=navy)
ax2.set_ylim(0, 11200)
ax2.set_title(f"B. Foundry Gap (Perm. p = {p_multi:.3f})", fontsize=11, fontweight="bold", loc="left", pad=10)
ax2.text(0.5, 0.88, f"TSMC avg +{int(round(obs_multi)):,} pts\n& +{obs_batt:.1f} battery score", transform=ax2.transAxes,
         ha="center", va="top", fontsize=8.5, fontweight="bold", color=mid_blue,
         bbox=dict(boxstyle="round,pad=0.35", facecolor="#E6F2FB", edgecolor=mid_blue, lw=0.8))

plt.tight_layout(w_pad=2.2)
plt.savefig(os.path.join(charts_dir, "chart2_foundry_node_ppa.png"), dpi=300)
plt.close()

# Chart 3: GPU Peak Performance vs Thermal Stability Pareto Frontier (3DMark Steel Nomad Light)
fig, ax = plt.subplots(figsize=(9.2, 4.8), dpi=300)
vendor_style = {
    "Qualcomm": {"color": blue, "marker": "o", "size": 95},
    "Apple": {"color": navy, "marker": "s", "size": 90},
    "MediaTek": {"color": cyan, "marker": "^", "size": 95},
    "Samsung": {"color": slate, "marker": "D", "size": 80},
    "Google": {"color": muted, "marker": "v", "size": 80},
}

# I plot the Pareto frontier line first so points sit cleanly on top
ax.plot(gpu_frontier["snl_score"], gpu_frontier["snl_stability_pct"], color=mid_blue, lw=2.0, ls="--", zorder=2, label="Pareto Frontier")
ax.fill_between(gpu_frontier["snl_score"], 45, gpu_frontier["snl_stability_pct"], color="#E6F2FB", alpha=0.45, zorder=1)

for v, st in vendor_style.items():
    sub = gpu_pareto_df[gpu_pareto_df["vendor"] == v]
    if len(sub) > 0:
        ax.scatter(sub["snl_score"], sub["snl_stability_pct"], c=st["color"], marker=st["marker"], s=st["size"], edgecolors="#FFFFFF", linewidths=0.9, zorder=4, label=v)

# I place non-overlapping labels on key chips using explicit offsets
label_offsets = {
    "MediaTek Dimensity 9500": (-12, -16, "right"),
    "Qualcomm Snapdragon 8 Elite Gen 5": (10, 8, "left"),
    "Apple A19 Pro": (10, 10, "left"),
    "MediaTek Dimensity 9400": (10, -14, "left"),
    "Samsung Exynos 2500": (10, -14, "left"),
    "Qualcomm Snapdragon 8 Gen 3": (-10, 10, "right"),
    "Qualcomm Snapdragon 8s Gen 4": (10, 8, "left"),
    "Apple A18 Pro": (-10, 10, "right"),
    "Qualcomm Snapdragon 8s Gen 3": (10, 6, "left"),
    "Qualcomm Snapdragon 7 Plus Gen 3": (12, -4, "left"),
    "Google Tensor G5": (14, -4, "left"),
    "Qualcomm Snapdragon 8 Gen 2": (10, -12, "left"),
}
short_names = {
    "MediaTek Dimensity 9500": "Dimensity 9500",
    "Qualcomm Snapdragon 8 Elite Gen 5": "SD 8 Elite Gen 5",
    "Apple A19 Pro": "Apple A19 Pro",
    "MediaTek Dimensity 9400": "Dimensity 9400",
    "Samsung Exynos 2500": "Exynos 2500",
    "Qualcomm Snapdragon 8 Gen 3": "SD 8 Gen 3",
    "Qualcomm Snapdragon 8s Gen 4": "SD 8s Gen 4",
    "Apple A18 Pro": "Apple A18 Pro",
    "Qualcomm Snapdragon 8s Gen 3": "SD 8s Gen 3",
    "Qualcomm Snapdragon 7 Plus Gen 3": "SD 7+ Gen 3",
    "Google Tensor G5": "Tensor G5",
    "Qualcomm Snapdragon 8 Gen 2": "SD 8 Gen 2",
}
for _, row in gpu_pareto_df.iterrows():
    nm = row["soc_name"]
    if nm in label_offsets:
        dx, dy, ha = label_offsets[nm]
        is_q = row["vendor"] == "Qualcomm"
        ax.annotate(short_names[nm], (row["snl_score"], row["snl_stability_pct"]),
                    xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8.3,
                    fontweight="bold" if is_q or nm in gpu_frontier["soc_name"].values else "normal",
                    color=blue if is_q else navy)

ax.set_xlabel("3DMark Steel Nomad Light Peak Score (Higher = Faster GPU)", fontsize=9.5, fontweight="bold")
ax.set_ylabel("Thermal Stability % (Higher = Less Throttling)", fontsize=9.5, fontweight="bold")
ax.set_xlim(550, 3350)
ax.set_ylim(48, 104)
ax.set_title(f"GPU Peak vs. Thermal Stability Pareto Frontier (n={len(gpu_pareto_df)} Verified SoCs)", fontsize=11.5, fontweight="bold", loc="left", pad=10)
ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor=grid_c, loc="lower left", ncol=3, fontsize=8.2)
plt.tight_layout()
plt.savefig(os.path.join(charts_dir, "chart3_gpu_thermal_pareto.png"), dpi=300)
plt.close()

# Chart 4: CPU Multi-Core Efficiency per Watt of Sustained TDP (pts/W)
eff_df = df.dropna(subset=["gb6_multi_per_w"]).sort_values("gb6_multi_per_w", ascending=True).copy()
fig, ax = plt.subplots(figsize=(9.2, 5.2), dpi=300)
y_pos = np.arange(len(eff_df))
bar_cols = [blue if v == "Qualcomm" else (navy if v == "Apple" else (cyan if v == "MediaTek" else muted)) for v in eff_df["vendor"]]
bars_e = ax.barh(y_pos, eff_df["gb6_multi_per_w"], height=0.68, color=bar_cols, zorder=3)

clean_soc = [s.replace("Qualcomm ", "").replace("MediaTek ", "").replace("Samsung ", "").replace("Google ", "").replace(" (Gen 4)", "") for s in eff_df["soc_name"]]
ax.set_yticks(y_pos)
ax.set_yticklabels(clean_soc, fontsize=8.3, fontweight="bold")
for bar, tdp_val in zip(bars_e, eff_df["tdp_w"]):
    w_val = bar.get_width()
    ax.text(w_val + 18, bar.get_y() + bar.get_height()/2, f"{w_val:.0f} pts/W ({tdp_val:g}W)", va="center", ha="left", fontsize=8, color=navy, fontweight="bold")

ax.set_xlim(0, 1680)
ax.set_xlabel("Geekbench 6 Multi-Core Points per Watt of Sustained TDP", fontsize=9.5, fontweight="bold")
ax.set_title(f"CPU Multi-Core Performance per Sustained Watt (n={len(eff_df)} SoCs with Verified TDP)", fontsize=11.5, fontweight="bold", loc="left", pad=10)
from matplotlib.patches import Patch
legend_el = [
    Patch(facecolor=blue, label="Qualcomm"),
    Patch(facecolor=navy, label="Apple"),
    Patch(facecolor=cyan, label="MediaTek"),
    Patch(facecolor=muted, label="Samsung / Google"),
]
ax.legend(handles=legend_el, frameon=False, loc="lower right", fontsize=8.5)
plt.tight_layout()
plt.savefig(os.path.join(charts_dir, "chart4_cpu_efficiency_pareto.png"), dpi=300)
plt.close()

# Chart 5: Pre-Silicon Regression Validation (Actual vs LOOCV Predicted + Feature Importance)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.4), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0]})

best_preds = loo_preds["Ridge (alpha=1.0)"]
q_mask = (df["vendor"] == "Qualcomm").values
ax1.scatter(y[~q_mask], best_preds[~q_mask], c=muted, s=65, edgecolors="#FFFFFF", lw=0.8, zorder=3, label="Competitors")
ax1.scatter(y[q_mask], best_preds[q_mask], c=blue, s=80, edgecolors="#FFFFFF", lw=0.8, zorder=4, label="Qualcomm Snapdragon")
lims = [3200, 11800]
ax1.plot(lims, lims, color=navy, ls="--", lw=1.4, zorder=2, label="Perfect Fit")
ax1.set_xlim(lims)
ax1.set_ylim(lims)
ax1.set_xlabel("Actual Geekbench 6 Multi-Core", fontsize=9.2, fontweight="bold")
ax1.set_ylabel("LOOCV Predicted Score", fontsize=9.2, fontweight="bold")
r2_val = model_results["Ridge (alpha=1.0)"]["loocv_r2"]
mae_val = model_results["Ridge (alpha=1.0)"]["loocv_mae"]
ax1.set_title(f"A. Ridge LOOCV (R2 = {r2_val:.3f}, MAE = {mae_val:.0f})", fontsize=10.5, fontweight="bold", loc="left", pad=10)
ax1.legend(frameon=False, loc="upper left", fontsize=8.3)

# Standardized feature effects
feat_labels = {
    "clock_mhz": "Peak CPU Clock (MHz)",
    "release_year": "Release Year",
    "is_custom_or_all_big": "Custom / All-Big-Core",
    "is_tsmc": "TSMC Foundry",
    "cores": "CPU Core Count",
    "process_nm": "Process Node (nm)",
}
coef_items = sorted(coef_map.items(), key=lambda kv: abs(kv[1]))
f_labs = [feat_labels[k] for k, _ in coef_items]
f_vals = [v for _, v in coef_items]
f_cols = [blue if v >= 0 else slate for v in f_vals]
y_f = np.arange(len(f_labs))
ax2.barh(y_f, f_vals, height=0.58, color=f_cols, zorder=3)
ax2.axvline(0, color=navy, lw=1.0)
for i, v in enumerate(f_vals):
    offset = 35 if v >= 0 else -35
    ha = "left" if v >= 0 else "right"
    ax2.text(v + offset, i, f"{v:+.0f}", va="center", ha=ha, fontsize=8.3, fontweight="bold", color=navy)
ax2.set_yticks(y_f)
ax2.set_yticklabels(f_labs, fontsize=8.5, fontweight="bold")
ax2.set_xlim(-650, 1450)
ax2.set_xlabel("Std. Effect on Multi-Core Score (pts / 1 SD)", fontsize=9, fontweight="bold")
ax2.set_title("B. Pre-Silicon Design Drivers", fontsize=10.5, fontweight="bold", loc="left", pad=10)

plt.tight_layout(w_pad=2.0)
plt.savefig(os.path.join(charts_dir, "chart5_model_validation.png"), dpi=300)
plt.close()

print("ANALYSIS_COMPLETE")
print(json.dumps({
    "total_socs": audit["total_socs"],
    "snap_gains": snap_gains,
    "foundry_summary": foundry_summary,
    "permutation_tests": summary["permutation_tests"],
    "node_summary": node_summary,
    "gpu_pareto_n": len(gpu_pareto_df),
    "gpu_frontier": [r["soc_name"] for r in summary["gpu_pareto_frontier"]],
    "top3_eff": summary["top_efficiency_per_w"][:4],
    "model_results": model_results,
    "temporal_eval": temporal_eval,
    "ridge_std_coefs": coef_map,
}, indent=2))
