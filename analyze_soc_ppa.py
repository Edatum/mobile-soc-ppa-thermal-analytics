import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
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


def add_watermark(fig):
    fig.subplots_adjust(top=min(fig.subplotpars.top, 0.90))
    fig.text(0.995, 0.985, "EdoAnalytics", ha="right", va="top", fontsize=8, color=muted, alpha=0.9)


def p_display(p_val):
    return "< 0.001" if p_val < 0.001 else f"{p_val:.3f}"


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

# I compare TSMC vs Samsung foundries and run a 1000-iteration permutation test.
# The p-value uses (count + 1) / (n_perm + 1) so a zero-exceedance result is never stored as 0.0.
rng = np.random.default_rng(42)
N_PERM = 1000


def perm_test_diff(values, group_mask, n_iter=N_PERM, stat="mean"):
    reducer = np.mean if stat == "mean" else np.median
    obs = float(reducer(values[group_mask]) - reducer(values[~group_mask]))
    diffs = np.empty(n_iter)
    n1 = int(group_mask.sum())
    for i in range(n_iter):
        perm = rng.permutation(values)
        diffs[i] = reducer(perm[:n1]) - reducer(perm[n1:])
    count = int(np.sum(np.abs(diffs) >= abs(obs)))
    p_val = float((count + 1) / (n_iter + 1))
    return obs, p_val, count


tsmc_mask = (df["foundry"] == "TSMC").values
obs_multi, p_multi, c_multi = perm_test_diff(df["gb6_multi"].values, tsmc_mask, stat="mean")
obs_batt, p_batt, c_batt = perm_test_diff(df["battery_score"].values, tsmc_mask, stat="mean")
snl_valid = df.dropna(subset=["snl_score"])
obs_snl, p_snl, c_snl = perm_test_diff(snl_valid["snl_score"].values, (snl_valid["foundry"] == "TSMC").values, stat="mean")

obs_multi_med, p_multi_med, c_multi_med = perm_test_diff(df["gb6_multi"].values, tsmc_mask, stat="median")
obs_batt_med, p_batt_med, c_batt_med = perm_test_diff(df["battery_score"].values, tsmc_mask, stat="median")
obs_snl_med, p_snl_med, c_snl_med = perm_test_diff(
    snl_valid["snl_score"].values, (snl_valid["foundry"] == "TSMC").values, stat="median"
)

foundry_summary = {}
for f_name, grp in df.groupby("foundry"):
    foundry_summary[f_name] = {
        "n": int(len(grp)),
        "tdp_n": int(grp["tdp_w"].notna().sum()),
        "median_gb6_multi": round(float(grp["gb6_multi"].median()), 1),
        "mean_gb6_multi": round(float(grp["gb6_multi"].mean()), 1),
        "median_gb6_single": round(float(grp["gb6_single"].median()), 1),
        "median_battery_score": round(float(grp["battery_score"].median()), 1),
        "mean_battery_score": round(float(grp["battery_score"].mean()), 2),
        "median_snl": round(float(grp["snl_score"].dropna().median()), 1) if grp["snl_score"].notna().any() else None,
        "median_multi_per_w": round(float(grp["gb6_multi_per_w"].dropna().median()), 1) if grp["gb6_multi_per_w"].notna().any() else None,
        "vendors": grp["vendor"].value_counts().to_dict(),
    }

samsung_grp = df[df["foundry"] == "Samsung"]
foundry_composition = {
    "Samsung": {
        "n": int(len(samsung_grp)),
        "google_tensor": int((samsung_grp["vendor"] == "Google").sum()),
        "samsung_exynos": int((samsung_grp["vendor"] == "Samsung").sum()),
        "qualcomm_snapdragon": int((samsung_grp["vendor"] == "Qualcomm").sum()),
        "chips": samsung_grp["soc_name"].tolist(),
        "note": "Samsung Foundry group mixes 3 Google Tensor, 3 Samsung Exynos, and 1 Qualcomm Snapdragon chip, so vendor and foundry are confounded.",
    },
    "TSMC": {
        "n": int((df["foundry"] == "TSMC").sum()),
        "vendors": df.loc[df["foundry"] == "TSMC", "vendor"].value_counts().to_dict(),
    },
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

node_4_to_3_multi_pct = round((node_summary["3nm"]["median_gb6_multi"] / node_summary["4nm"]["median_gb6_multi"] - 1) * 100, 1)
node_4_to_3_eff_pct = round((node_summary["3nm"]["median_multi_per_w"] / node_summary["4nm"]["median_multi_per_w"] - 1) * 100, 1)
foundry_median_eff_pct = round(
    (foundry_summary["TSMC"]["median_multi_per_w"] / foundry_summary["Samsung"]["median_multi_per_w"] - 1) * 100, 1
)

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

sustained_rank_df = df.dropna(subset=["sustained_snl"]).sort_values("sustained_snl", ascending=False).copy()
sustained_rank_df["sustained_snl"] = sustained_rank_df["sustained_snl"].round(1)
sustained_gpu_ranking = sustained_rank_df[
    ["soc_name", "vendor", "snl_score", "snl_stability_pct", "sustained_snl"]
].to_dict(orient="records")
for i, row in enumerate(sustained_gpu_ranking, 1):
    row["rank"] = i
    row["snl_score"] = float(row["snl_score"])
    row["snl_stability_pct"] = float(row["snl_stability_pct"])
    row["sustained_snl"] = float(row["sustained_snl"])

sustained_excluded = df.loc[
    df["snl_score"].notna() & df["snl_stability_pct"].isna(),
    ["soc_name", "vendor", "snl_score"],
].to_dict(orient="records")
tdp_excluded = df.loc[df["tdp_w"].isna(), ["soc_name", "vendor", "foundry", "release_year"]].to_dict(orient="records")

android_rank = sustained_rank_df[sustained_rank_df["vendor"] != "Apple"]
sustained_gpu_highlights = {
    "overall_leader": sustained_gpu_ranking[0]["soc_name"],
    "overall_leader_score": sustained_gpu_ranking[0]["sustained_snl"],
    "android_leader": android_rank.iloc[0]["soc_name"],
    "android_leader_score": float(android_rank.iloc[0]["sustained_snl"]),
    "android_runner_up": android_rank.iloc[1]["soc_name"],
    "android_runner_up_score": float(android_rank.iloc[1]["sustained_snl"]),
    "ranked_n": int(len(sustained_gpu_ranking)),
    "excluded_n": int(len(sustained_excluded)),
}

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

# Clock-only Ridge baseline for comparison against the full feature set
X_clock = df[["clock_mhz"]].values
clock_pipe = Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))])
clock_preds = cross_val_predict(clock_pipe, X_clock, y, cv=loo)
clock_only_baseline = {
    "features": ["clock_mhz"],
    "loocv_r2": round(float(r2_score(y, clock_preds)), 4),
    "loocv_mae": round(float(mean_absolute_error(y, clock_preds)), 1),
    "loocv_rmse": round(float(root_mean_squared_error(y, clock_preds)), 1),
}

# I test temporal generalization by training on 2021-2024 SoCs and predicting 2025 SoCs
train_mask = df["release_year"] <= 2024
test_mask = df["release_year"] == 2025
ridge_temp = Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))])
ridge_temp.fit(X[train_mask], y[train_mask])
temp_preds = ridge_temp.predict(X[test_mask])
temporal_rows = []
test_df = df.loc[test_mask].copy()
for (_, row), pred in zip(test_df.iterrows(), temp_preds):
    actual = float(row["gb6_multi"])
    predicted = float(pred)
    temporal_rows.append({
        "soc_name": row["soc_name"],
        "vendor": row["vendor"],
        "actual_gb6_multi": int(actual),
        "predicted_gb6_multi": round(predicted, 1),
        "error": round(predicted - actual, 1),
        "abs_error": round(abs(predicted - actual), 1),
    })
temporal_eval = {
    "train_n": int(train_mask.sum()),
    "test_n": int(test_mask.sum()),
    "test_r2": round(float(r2_score(y[test_mask], temp_preds)), 4),
    "test_mae": round(float(mean_absolute_error(y[test_mask], temp_preds)), 1),
    "per_chip": temporal_rows,
}

# I fit Ridge on full data to inspect standardized coefficients
ridge_full = Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))])
ridge_full.fit(X, y)
coef_map = {feat: round(float(c), 1) for feat, c in zip(features, ridge_full.named_steps["m"].coef_)}

# LOOCV coefficient stability: refit Ridge on each leave-one-out training fold
loo_coef_rows = []
for train_idx, _ in loo.split(X):
    fold_pipe = Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))])
    fold_pipe.fit(X[train_idx], y[train_idx])
    loo_coef_rows.append(fold_pipe.named_steps["m"].coef_)
loo_coef_arr = np.vstack(loo_coef_rows)
ridge_loocv_coef_stability = {}
for i, feat in enumerate(features):
    vals = loo_coef_arr[:, i]
    ridge_loocv_coef_stability[feat] = {
        "full_fit": coef_map[feat],
        "loocv_min": round(float(vals.min()), 1),
        "loocv_max": round(float(vals.max()), 1),
        "loocv_range": round(float(vals.max() - vals.min()), 1),
        "loocv_std": round(float(vals.std(ddof=0)), 1),
        "sign_flips": bool((vals.min() < 0 < vals.max()) or (vals.max() < 0 < vals.min()) or (np.any(vals < 0) and np.any(vals > 0))),
    }

# I save all verified results to JSON so the notebook, slides, and Notion stay 100% consistent
def perm_block(obs, p_val, count, digits):
    return {
        "diff": round(obs, digits),
        "p": round(p_val, 6),
        "p_display": p_display(p_val),
        "exceedances": count,
        "n_perm": N_PERM,
    }

summary = {
    "audit": audit,
    "snapdragon_trajectory": snap_df[["soc_name", "release_year", "foundry", "process_nm", "gb6_single", "gb6_multi", "wle_score", "snl_score", "tdp_w", "battery_score"]].to_dict(orient="records"),
    "snap_gains": snap_gains,
    "foundry_summary": foundry_summary,
    "foundry_composition": foundry_composition,
    "permutation_tests": {
        "formula": "(count + 1) / (n_perm + 1)",
        "n_perm": N_PERM,
        "mean": {
            "gb6_multi": perm_block(obs_multi, p_multi, c_multi, 1),
            "battery_score": perm_block(obs_batt, p_batt, c_batt, 2),
            "snl_score": perm_block(obs_snl, p_snl, c_snl, 1),
        },
        "median": {
            "gb6_multi": perm_block(obs_multi_med, p_multi_med, c_multi_med, 1),
            "battery_score": perm_block(obs_batt_med, p_batt_med, c_batt_med, 2),
            "snl_score": perm_block(obs_snl_med, p_snl_med, c_snl_med, 1),
        },
        # Backward-compatible aliases for the mean tests used on chart 2 panel B
        "gb6_multi_diff": round(obs_multi, 1),
        "gb6_multi_p": round(p_multi, 6),
        "gb6_multi_p_display": p_display(p_multi),
        "battery_diff": round(obs_batt, 2),
        "battery_p": round(p_batt, 6),
        "battery_p_display": p_display(p_batt),
        "snl_diff": round(obs_snl, 1),
        "snl_p": round(p_snl, 6),
        "snl_p_display": p_display(p_snl),
        "gb6_multi_median_diff": round(obs_multi_med, 1),
        "gb6_multi_median_p": round(p_multi_med, 6),
        "gb6_multi_median_p_display": p_display(p_multi_med),
    },
    "node_summary": node_summary,
    "node_scaling": {
        "multi_4nm_to_3nm_pct": node_4_to_3_multi_pct,
        "eff_4nm_to_3nm_pct": node_4_to_3_eff_pct,
        "foundry_median_pts_per_w_pct": foundry_median_eff_pct,
    },
    "gpu_pareto_frontier": gpu_frontier[["soc_name", "vendor", "snl_score", "snl_stability_pct"]].to_dict(orient="records"),
    "cpu_pareto_frontier": cpu_frontier[["soc_name", "vendor", "gb6_multi", "battery_score"]].to_dict(orient="records"),
    "sustained_gpu_ranking": sustained_gpu_ranking,
    "sustained_gpu_highlights": sustained_gpu_highlights,
    "sustained_gpu_excluded": sustained_excluded,
    "tdp_efficiency_excluded": tdp_excluded,
    "top_efficiency_per_w": df.dropna(subset=["gb6_multi_per_w"]).sort_values("gb6_multi_per_w", ascending=False)[
        ["soc_name", "vendor", "foundry", "process_nm", "tdp_w", "gb6_multi", "gb6_multi_per_w"]
    ].head(10).round(1).to_dict(orient="records"),
    "model_results": model_results,
    "clock_only_baseline": clock_only_baseline,
    "temporal_eval": temporal_eval,
    "ridge_std_coefs": coef_map,
    "ridge_loocv_coef_stability": ridge_loocv_coef_stability,
    "feature_notes": {
        "release_year": "Generational proxy for design era, not a pre-silicon design knob.",
        "clock_mhz": "Published peak CPU clock.",
        "is_tsmc": "Foundry indicator. LOOCV folds can move this coefficient because foundry is confounded with vendor and node.",
        "process_nm": "Process node in nanometers. Smaller values indicate newer nodes; LOOCV range should be read with the foundry caveat.",
    },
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
add_watermark(fig)
plt.savefig(os.path.join(charts_dir, "chart1_snapdragon_trajectory.png"), dpi=300)
plt.close()

# Chart 2: Process Node Scaling & Foundry Gap (2-panel blue BI chart)
# Panel B plots means so the bars match the mean-difference permutation test.
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.6), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0]})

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
f_multi = [foundry_summary[f]["mean_gb6_multi"] for f in f_names]
f_ns = [foundry_summary[f]["n"] for f in f_names]
bars_f = ax2.bar(f_names, f_multi, width=0.46, color=[blue, slate], zorder=3)
for bar, n_cnt, f in zip(bars_f, f_ns, f_names):
    h = bar.get_height()
    batt_m = foundry_summary[f]["mean_battery_score"]
    ax2.text(bar.get_x() + bar.get_width()/2, h + 220, f"{h:,.0f} pts\n(n={n_cnt}, Batt {batt_m:.1f})", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=navy)
ax2.set_ylim(0, 11200)
ax2.set_ylabel("Mean Geekbench 6 Multi-Core", fontsize=9.5, fontweight="bold")
ax2.set_title(f"B. Foundry Gap (mean perm. p = {p_display(p_multi)})", fontsize=11, fontweight="bold", loc="left", pad=10)
ax2.text(0.5, 0.90, f"TSMC mean +{int(round(obs_multi)):,} pts\nmedian gap {int(round(obs_multi_med)):,} (p = {p_display(p_multi_med)})",
         transform=ax2.transAxes, ha="center", va="top", fontsize=8.2, fontweight="bold", color=mid_blue,
         bbox=dict(boxstyle="round,pad=0.35", facecolor="#E6F2FB", edgecolor=mid_blue, lw=0.8))

plt.tight_layout(w_pad=2.2)
add_watermark(fig)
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
add_watermark(fig)
plt.savefig(os.path.join(charts_dir, "chart3_gpu_thermal_pareto.png"), dpi=300)
plt.close()

# Chart 4: published TDP proxy ranking plus the CPU Pareto frontier from analysis_summary.json
eff_df = df.dropna(subset=["gb6_multi_per_w"]).sort_values("gb6_multi_per_w", ascending=True).copy()
fig, (ax_eff, ax_par) = plt.subplots(1, 2, figsize=(10.8, 6.4), dpi=300, gridspec_kw={"width_ratios": [1.18, 1.0]})
y_pos = np.arange(len(eff_df))
bar_cols = [blue if v == "Qualcomm" else (navy if v == "Apple" else (cyan if v == "MediaTek" else muted)) for v in eff_df["vendor"]]
bars_e = ax_eff.barh(y_pos, eff_df["gb6_multi_per_w"], height=0.68, color=bar_cols, zorder=3)

clean_soc = [s.replace("Qualcomm ", "").replace("MediaTek ", "").replace("Samsung ", "").replace("Google ", "").replace(" (Gen 4)", "") for s in eff_df["soc_name"]]
ax_eff.set_yticks(y_pos)
ax_eff.set_yticklabels(clean_soc, fontsize=8.0, fontweight="bold")
for bar, tdp_val in zip(bars_e, eff_df["tdp_w"]):
    w_val = bar.get_width()
    ax_eff.text(w_val + 16, bar.get_y() + bar.get_height()/2, f"{w_val:.0f} pts/W ({tdp_val:g}W)", va="center", ha="left", fontsize=7.4, color=navy, fontweight="bold")

ax_eff.set_xlim(0, 1980)
ax_eff.set_xlabel("GB6 Multi-Core Points per Published TDP Proxy", fontsize=8.8, fontweight="bold")
ax_eff.set_title(f"A. Efficiency vs Published TDP Proxy (n={len(eff_df)})", fontsize=10.5, fontweight="bold", loc="left", pad=10)
legend_el = [
    Patch(facecolor=blue, label="Qualcomm"),
    Patch(facecolor=navy, label="Apple"),
    Patch(facecolor=cyan, label="MediaTek"),
    Patch(facecolor=muted, label="Samsung / Google"),
]
ax_eff.legend(handles=legend_el, frameon=False, loc="lower right", fontsize=7.6)

ax_par.plot(cpu_frontier["gb6_multi"], cpu_frontier["battery_score"], color=mid_blue, lw=2.0, ls="--", zorder=2, label="Pareto Frontier")
for v, st in vendor_style.items():
    sub = cpu_pareto_df[cpu_pareto_df["vendor"] == v]
    if len(sub) > 0:
        ax_par.scatter(sub["gb6_multi"], sub["battery_score"], c=st["color"], marker=st["marker"], s=st["size"] - 10,
                       edgecolors="#FFFFFF", linewidths=0.9, zorder=4, label=v)
cpu_label_offsets = {
    "Apple A18 Pro": (-8, 8, "right"),
    "Apple A19 Pro": (-8, -12, "right"),
    "Qualcomm Snapdragon 8 Elite Gen 5": (8, -12, "left"),
}
cpu_short = {
    "Apple A18 Pro": "A18 Pro",
    "Apple A19 Pro": "A19 Pro",
    "Qualcomm Snapdragon 8 Elite Gen 5": "SD 8 Elite Gen 5",
}
for _, row in cpu_frontier.iterrows():
    nm = row["soc_name"]
    dx, dy, ha = cpu_label_offsets.get(nm, (8, 6, "left"))
    ax_par.annotate(cpu_short.get(nm, nm), (row["gb6_multi"], row["battery_score"]),
                    xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8.4, fontweight="bold",
                    color=blue if row["vendor"] == "Qualcomm" else navy)
ax_par.set_xlabel("Geekbench 6 Multi-Core", fontsize=8.8, fontweight="bold")
ax_par.set_ylabel("NanoReview Battery Score", fontsize=8.8, fontweight="bold")
ax_par.set_title("B. CPU Pareto: Multi-Core vs Battery Score", fontsize=10.5, fontweight="bold", loc="left", pad=10)
ax_par.legend(frameon=True, facecolor="#FFFFFF", edgecolor=grid_c, loc="lower left", fontsize=7.4, ncol=2)
ax_par.set_ylim(84.5, 98.5)

plt.tight_layout(w_pad=2.0)
add_watermark(fig)
plt.savefig(os.path.join(charts_dir, "chart4_cpu_efficiency_pareto.png"), dpi=300)
plt.close()

# Chart 5: Pre-Silicon Regression Validation (Actual vs LOOCV Predicted + Feature Importance)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.5), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0]})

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

# Standardized feature effects with LOOCV min-max ranges
feat_labels = {
    "clock_mhz": "Peak CPU Clock (MHz)",
    "release_year": "Release Year (gen. proxy)",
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
for i, (feat, v) in enumerate(coef_items):
    lo = ridge_loocv_coef_stability[feat]["loocv_min"]
    hi = ridge_loocv_coef_stability[feat]["loocv_max"]
    ax2.plot([lo, hi], [i, i], color=navy, lw=1.3, zorder=4)
    ax2.plot([lo, lo], [i - 0.12, i + 0.12], color=navy, lw=1.1, zorder=4)
    ax2.plot([hi, hi], [i - 0.12, i + 0.12], color=navy, lw=1.1, zorder=4)
ax2.axvline(0, color=navy, lw=1.0)
for i, (feat, v) in enumerate(coef_items):
    lo = ridge_loocv_coef_stability[feat]["loocv_min"]
    hi = ridge_loocv_coef_stability[feat]["loocv_max"]
    if v >= 0:
        ax2.text(hi + 28, i, f"{v:+.0f}", va="center", ha="left", fontsize=8.3, fontweight="bold", color=navy)
    else:
        ax2.text(lo - 28, i, f"{v:+.0f}", va="center", ha="right", fontsize=8.3, fontweight="bold", color=navy)
ax2.set_yticks(y_f)
ax2.set_yticklabels(f_labs, fontsize=8.5, fontweight="bold")
ax2.set_xlim(-780, 1580)
ax2.set_xlabel("Std. Coefficient on Multi-Core Score (pts / 1 SD)", fontsize=9, fontweight="bold")
ax2.set_title("B. Standardized Ridge Coefficients", fontsize=10.5, fontweight="bold", loc="left", pad=10)

plt.tight_layout(w_pad=2.0)
add_watermark(fig)
plt.savefig(os.path.join(charts_dir, "chart5_model_validation.png"), dpi=300)
plt.close()

print("ANALYSIS_COMPLETE")
print(json.dumps({
    "total_socs": audit["total_socs"],
    "snap_gains": snap_gains,
    "foundry_summary": foundry_summary,
    "permutation_tests": summary["permutation_tests"],
    "node_summary": node_summary,
    "node_scaling": summary["node_scaling"],
    "gpu_pareto_n": len(gpu_pareto_df),
    "gpu_frontier": [r["soc_name"] for r in summary["gpu_pareto_frontier"]],
    "sustained_gpu_highlights": sustained_gpu_highlights,
    "sustained_gpu_excluded": [r["soc_name"] for r in sustained_excluded],
    "tdp_efficiency_excluded": [r["soc_name"] for r in tdp_excluded],
    "top3_eff": summary["top_efficiency_per_w"][:4],
    "cpu_pareto_frontier": summary["cpu_pareto_frontier"],
    "model_results": model_results,
    "clock_only_baseline": clock_only_baseline,
    "temporal_eval": temporal_eval,
    "ridge_std_coefs": coef_map,
    "ridge_loocv_coef_stability": ridge_loocv_coef_stability,
}, indent=2))
