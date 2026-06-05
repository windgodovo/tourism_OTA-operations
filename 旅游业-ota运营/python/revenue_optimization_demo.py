import pandas as pd
from pathlib import Path


def compute_a_metrics(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["ctr"] = out["clicks"] / out["impressions"]
    out["cvr"] = out["bookings"] / out["clicks"]
    out["cancel_rate"] = out["cancelled_bookings"] / out["bookings"]
    out["occupancy"] = out["room_nights"] / out["available_room_nights"]
    out["adr"] = out["room_revenue"] / out["room_nights"]
    out["revpar"] = out["room_revenue"] / out["available_room_nights"]
    out["channel_cost_ratio"] = (out["channel_commission"] + out["marketing_subsidy"]) / out["room_revenue"]
    out["net_revenue"] = out["room_revenue"] - out["channel_commission"] - out["marketing_subsidy"] - out["variable_cost"]
    out["net_margin"] = out["net_revenue"] / out["room_revenue"]
    return out


def compute_b_metrics(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["ctr"] = out["clicks"] / out["impressions"]
    out["order_cvr"] = out["orders"] / out["clicks"]
    out["verify_rate"] = out["verified_orders"] / out["orders"]
    out["channel_cost_ratio"] = (out["commission_cost"] + out["subsidy_cost"] + out["other_cost"]) / out["gmv"]
    out["net_revenue"] = out["gmv"] - out["commission_cost"] - out["subsidy_cost"] - out["other_cost"]
    out["net_margin"] = out["net_revenue"] / out["gmv"]
    return out


def summarize(df: pd.DataFrame, value_cols: list[str], group_col: str) -> pd.DataFrame:
    return (
        df.groupby(group_col, as_index=False)[value_cols]
        .mean()
        .sort_values(value_cols[0], ascending=False)
        .reset_index(drop=True)
    )


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    pack_dir = script_dir.parent
    a_path = pack_dir / "excel" / "A_company_revenue_template.csv"
    b_path = pack_dir / "excel" / "B_company_revenue_template.csv"

    a_df = pd.read_csv(a_path)
    b_df = pd.read_csv(b_path)

    a_metrics = compute_a_metrics(a_df)
    b_metrics = compute_b_metrics(b_df)

    print("=== A公司：按渠道汇总 ===")
    print(summarize(a_metrics, ["revpar", "net_margin", "cancel_rate"], "channel"))
    print()

    print("=== B公司：按渠道汇总 ===")
    print(summarize(b_metrics, ["net_margin", "verify_rate", "cancel_rate"], "channel"))
    print()

    print("=== A公司关键列预览 ===")
    print(a_metrics[["week", "city", "channel", "revpar", "net_margin"]].head())
    print()

    print("=== B公司关键列预览 ===")
    print(b_metrics[["week", "city", "channel", "net_margin", "verify_rate"]].head())


if __name__ == "__main__":
    main()
