from pathlib import Path
import hashlib
import pandas as pd

'''
A/B测试 ：对比新旧两种策略

'''

def load_b_data() -> pd.DataFrame:
    script_dir = Path(__file__).resolve().parent
    data_path = script_dir.parent / "excel" / "B_company_revenue_template.csv"
    df = pd.read_csv(data_path)
    return df


def add_kpis(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["ctr"] = out["clicks"] / out["impressions"]
    out["order_cvr"] = out["orders"] / out["clicks"]
    out["verify_rate"] = out["verified_orders"] / out["orders"]
    out["channel_cost_ratio"] = (
        out["commission_cost"] + out["subsidy_cost"] + out["other_cost"]
    ) / out["gmv"]
    out["net_revenue"] = (
        out["gmv"] - out["commission_cost"] - out["subsidy_cost"] - out["other_cost"]
    )
    out["net_margin"] = out["net_revenue"] / out["gmv"]
    return out


def build_strata(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    city_base = out.groupby("city", as_index=False)["order_cvr"].mean()
    city_base = city_base.rename(columns={"order_cvr": "city_base_cvr"})
    out = out.merge(city_base, on="city", how="left")

    out["base_cvr_bucket"] = pd.qcut(
        out["city_base_cvr"],
        q=3,
        duplicates="drop",
    ).astype(str)
    out["stratum"] = out["city_tier"].astype(str) + "_" + out["base_cvr_bucket"]
    return out


def assign_hash_group(df: pd.DataFrame, exp_id: str = "exp_b_001") -> pd.DataFrame:
    out = df.copy()

    def mapper(row: pd.Series) -> str:
        entity = f"{row['city']}_{row['channel']}_{row['campaign']}"
        key = f"{entity}_{row['stratum']}_{exp_id}"
        h = int(hashlib.md5(key.encode()).hexdigest(), 16)
        return "B" if h % 2 == 0 else "A"

    out["group"] = out.apply(mapper, axis=1)
    return out


def build_strategy_params(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    #评估渠道价值
    channel_perf = (
        out.groupby("channel", as_index=False)
        .agg(net_margin=("net_margin", "mean"), order_cvr=("order_cvr", "mean"))
        .sort_values(["net_margin", "order_cvr"], ascending=False)
        .reset_index(drop=True)
    )
    top_n = max(1, int(len(channel_perf) * 0.4))
    high_value_channels = set(channel_perf.head(top_n)["channel"].tolist())

    # Baseline params (A group / old strategy).
    out["subsidy_multiplier"] = 1.00
    out["ranking_weight"] = 1.00
    out["channel_penalty"] = 0.00
    out["price_adjust_pct"] = 0.00

    # B group receives refined strategy.
    b_mask = out["group"] == "B"
    high_channel_mask = out["channel"].isin(high_value_channels)
    hot_city_mask = out["city_tier"].astype(str).eq("T1")

    out.loc[b_mask & high_channel_mask, "subsidy_multiplier"] = 1.15
    out.loc[b_mask & ~high_channel_mask, "subsidy_multiplier"] = 1.05

    out.loc[b_mask & high_channel_mask, "ranking_weight"] = 1.15
    out.loc[b_mask & ~high_channel_mask, "ranking_weight"] = 0.96

    out.loc[b_mask & ~high_channel_mask, "channel_penalty"] = 0.06
    out.loc[b_mask & high_channel_mask, "channel_penalty"] = 0.00

    out.loc[b_mask & hot_city_mask, "price_adjust_pct"] = 0.03
    out.loc[b_mask & ~hot_city_mask, "price_adjust_pct"] = 0.01

    return out


def simulate_post_strategy_metrics(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    # Use stable unit price proxy to avoid division edge cases.
    unit_price = (out["gmv"] / out["orders"].replace(0, pd.NA)).fillna(out["gmv"].median())

    cvr_lift_from_subsidy = (out["subsidy_multiplier"] - 1.0) * 0.25
    rank_lift = (out["ranking_weight"] - 1.0) * 0.20
    order_factor = (1.0 + cvr_lift_from_subsidy + rank_lift - out["channel_penalty"]).clip(0.70, 1.50)

    out["expected_orders"] = out["orders"] * order_factor
    out["expected_gmv"] = out["expected_orders"] * unit_price * (1.0 + out["price_adjust_pct"])
    out["expected_subsidy_cost"] = out["subsidy_cost"] * out["subsidy_multiplier"]

    out["expected_net_revenue"] = (
        out["expected_gmv"]
        - out["commission_cost"]
        - out["expected_subsidy_cost"]
        - out["other_cost"]
    )
    out["expected_net_margin"] = out["expected_net_revenue"] / out["expected_gmv"].replace(0, pd.NA)
    out["expected_order_cvr"] = out["expected_orders"] / out["clicks"].replace(0, pd.NA)

    # Replace metrics used by downstream evaluation so the existing pipeline remains unchanged.
    out["gmv"] = out["expected_gmv"]
    out["net_margin"] = out["expected_net_margin"].fillna(0.0)
    out["order_cvr"] = out["expected_order_cvr"].fillna(0.0)

    return out


def stratified_weighted_delta(df: pd.DataFrame, metric: str) -> tuple[pd.DataFrame, float]:
    rows = []
    for stratum, g in df.groupby("stratum"):
        a_vals = g.loc[g["group"] == "A", metric]
        b_vals = g.loc[g["group"] == "B", metric]
        if len(a_vals) == 0 or len(b_vals) == 0:
            continue

        mean_a = a_vals.mean()
        mean_b = b_vals.mean()
        delta = mean_b - mean_a
        n_l = len(g)
        rows.append(
            {
                "stratum": stratum,
                "mean_A": mean_a,
                "mean_B": mean_b,
                "delta_l": delta,
                "n_l": n_l,
            }
        )

    summary = pd.DataFrame(rows)
    if summary.empty:
        return summary, 0.0

    summary["w_l"] = summary["n_l"] / summary["n_l"].sum()
    summary["w_l_delta_l"] = summary["w_l"] * summary["delta_l"]
    overall_delta = float(summary["w_l_delta_l"].sum())
    return summary.sort_values("stratum").reset_index(drop=True), overall_delta


def decision_board(df: pd.DataFrame) -> pd.DataFrame:
    grouped = df.groupby("group", as_index=False).agg(
        rev_proxy=("gmv", "mean"),
        net_margin=("net_margin", "mean"),
        cancel_rate=("cancel_rate", "mean"),
        complaint_rate=("complaint_rate", "mean"),
    )
    return grouped


def main() -> None:
    raw = load_b_data()
    kpi = add_kpis(raw)
    stratified = build_strata(kpi)
    assigned = assign_hash_group(stratified)
    strategy_df = build_strategy_params(assigned)
    simulated = simulate_post_strategy_metrics(strategy_df)

    print("=== Step 1: 数据与KPI预览 ===")
    print(simulated[["week", "city", "channel", "campaign", "order_cvr", "net_margin"]])
    print()

    print("=== Step 2: 分层与分组预览 ===")
    print(simulated[["city", "city_tier", "stratum", "group"]])
    print()

    print("=== Step 3: A/B策略参数预览 ===")
    print(
        simulated[
            [
                "city",
                "channel",
                "group",
                "subsidy_multiplier",
                "ranking_weight",
                "channel_penalty",
                "price_adjust_pct",
            ]
        ]
    )
    print()

    print("=== Step 4: 分层加权效果（net_margin） ===")
    layer_table, overall_delta = stratified_weighted_delta(simulated, "net_margin")
    print(layer_table)
    print(f"Overall Delta (B - A): {overall_delta:.6f}")
    print()

    print("=== Step 5: 决策看板（A vs B） ===")
    board = decision_board(simulated)
    print(board)
    print()

    if len(board) == 2:
        a = board.loc[board["group"] == "A"].iloc[0]
        b = board.loc[board["group"] == "B"].iloc[0]

        # Simple decision logic based on net margin uplift and risk metrics.
        go = (
            b["net_margin"] >= a["net_margin"]
            and b["cancel_rate"] <= a["cancel_rate"] + 0.01
            and b["complaint_rate"] <= a["complaint_rate"] + 0.002
        )
        print("=== Step 6: 建议 ===")
        print("建议扩量" if go else "建议继续灰度/回滚")


if __name__ == "__main__":
    main()
