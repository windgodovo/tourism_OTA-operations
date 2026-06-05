from pathlib import Path
import pandas as pd


def load_data() -> pd.DataFrame:
    base = Path(__file__).resolve().parent.parent
    return pd.read_csv(base / "excel" / "A_company_revenue_template.csv")


def add_base_metrics(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["occupancy"] = out["room_nights"] / out["available_room_nights"]
    out["cvr"] = out["bookings"] / out["clicks"]
    out["adr"] = out["room_revenue"] / out["room_nights"]
    out["revpar"] = out["room_revenue"] / out["available_room_nights"]
    out["channel_cost_ratio"] = (out["channel_commission"] + out["marketing_subsidy"]) / out["room_revenue"]
    out["net_revenue"] = out["room_revenue"] - out["channel_commission"] - out["marketing_subsidy"] - out["variable_cost"]
    out["net_margin"] = out["net_revenue"] / out["room_revenue"]
    return out


def classify_demand_level(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    high_revpar = out["revpar"].quantile(0.67)
    low_revpar = out["revpar"].quantile(0.33)

    def mapper(row: pd.Series) -> str:
        if row["occupancy"] >= 0.80 or row["revpar"] >= high_revpar:
            return "hot"
        if row["occupancy"] <= 0.60 or row["revpar"] <= low_revpar:
            return "offpeak"
        return "normal"

    out["demand_level"] = out.apply(mapper, axis=1)
    return out


def build_channel_policy(df: pd.DataFrame) -> tuple[pd.DataFrame, set[str]]:
    channel_perf = (
        df.groupby("channel", as_index=False)
        .agg(net_margin=("net_margin", "mean"), cvr=("cvr", "mean"))
        .sort_values(["net_margin", "cvr"], ascending=False)
        .reset_index(drop=True)
    )

    # Top channels are treated as high-value channels for inventory priority.
    top_n = max(1, int(len(channel_perf) * 0.4))
    high_value_channels = set(channel_perf.head(top_n)["channel"].tolist())
    return channel_perf, high_value_channels


def apply_strategy(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    channel_perf, high_value_channels = build_channel_policy(out)

    out["price_adj_pct"] = 0.0
    out.loc[out["demand_level"] == "hot", "price_adj_pct"] = 0.06
    out.loc[out["demand_level"] == "offpeak", "price_adj_pct"] = -0.04

    out["recommended_adr"] = out["adr"] * (1 + out["price_adj_pct"])

    # Targeted promotion: only offpeak rows get promotion boost, and it prefers high-value channels.
    out["promo_multiplier"] = 1.0
    offpeak_mask = out["demand_level"] == "offpeak"
    high_value_mask = out["channel"].isin(high_value_channels)

    out.loc[offpeak_mask & high_value_mask, "promo_multiplier"] = 1.20
    out.loc[offpeak_mask & ~high_value_mask, "promo_multiplier"] = 0.95
    out["recommended_marketing_subsidy"] = out["marketing_subsidy"] * out["promo_multiplier"]

    # Inventory allocation: preserve more inventory for high-value channels on hot demand.
    out["inventory_weight"] = 1.0
    out.loc[out["channel"].isin(high_value_channels), "inventory_weight"] += 0.15
    out.loc[~out["channel"].isin(high_value_channels), "inventory_weight"] -= 0.10

    out.loc[out["demand_level"] == "hot", "inventory_weight"] += 0.10
    out.loc[out["demand_level"] == "offpeak", "inventory_weight"] -= 0.05
    out["inventory_weight"] = out["inventory_weight"].clip(0.70, 1.40)

    out["strategy_note"] = out.apply(
        lambda r: (
            "hot: raise price + protect high-value inventory"
            if r["demand_level"] == "hot"
            else "offpeak: targeted promo only, avoid full-time discount"
            if r["demand_level"] == "offpeak"
            else "normal: keep baseline strategy"
        ),
        axis=1,
    )

    selected = out[
        [
            "week",
            "city",
            "hotel_id",
            "room_type",
            "channel",
            "demand_level",
            "adr",
            "recommended_adr",
            "marketing_subsidy",
            "recommended_marketing_subsidy",
            "inventory_weight",
            "strategy_note",
        ]
    ].copy()

    # Print policy summary for interview narration.
    print("=== Channel policy ranking (for inventory priority) ===")
    print(channel_perf)
    print()

    return selected


def main() -> None:
    df = load_data()
    df = add_base_metrics(df)
    df = classify_demand_level(df)
    plan = apply_strategy(df)

    print("=== A-company Strategy Plan Preview ===")
    print(plan)

    out_dir = Path(__file__).resolve().parent.parent / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "A_company_strategy_plan.csv"
    plan.to_csv(out_file, index=False)
    print(f"\nSaved: {out_file}")


if __name__ == "__main__":
    main()
