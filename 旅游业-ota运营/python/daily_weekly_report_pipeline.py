from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

import pandas as pd


def safe_div(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    out = numerator / denominator.replace({0: pd.NA})
    return out.astype("Float64").fillna(0.0)


def normalize_week_to_date(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "report_date" in out.columns:
        out["report_date"] = pd.to_datetime(out["report_date"], errors="coerce")
        return out

    if "date" in out.columns:
        out["report_date"] = pd.to_datetime(out["date"], errors="coerce")
        return out

    if "stay_date" in out.columns:
        out["report_date"] = pd.to_datetime(out["stay_date"], errors="coerce")
        return out

    # Weekly-only sources are mapped to the Monday of each ISO week for daily-like tables.
    if "week" in out.columns:
        out["report_date"] = pd.to_datetime(out["week"] + "-1", format="%G-W%V-%u", errors="coerce")
        return out

    out["report_date"] = pd.NaT
    return out


def load_and_concat(files: Iterable[Path]) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for file in files:
        frames.append(pd.read_csv(file))
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def discover_sources(source_dir: Path, pattern: str, fallback: Path) -> list[Path]:
    files = sorted(source_dir.glob(pattern)) if source_dir.exists() else []
    if files:
        return files
    return [fallback]


def prepare_a(df: pd.DataFrame) -> pd.DataFrame:
    out = normalize_week_to_date(df)

    numeric_cols = [
        "impressions",
        "clicks",
        "bookings",
        "cancelled_bookings",
        "room_nights",
        "available_room_nights",
        "room_revenue",
        "channel_commission",
        "marketing_subsidy",
        "variable_cost",
        "complaints",
    ]
    for col in numeric_cols:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0.0)

    out["ctr"] = safe_div(out["clicks"], out["impressions"])
    out["cvr"] = safe_div(out["bookings"], out["clicks"])
    out["cancel_rate"] = safe_div(out["cancelled_bookings"], out["bookings"])
    out["occupancy"] = safe_div(out["room_nights"], out["available_room_nights"])
    out["adr"] = safe_div(out["room_revenue"], out["room_nights"])
    out["revpar"] = safe_div(out["room_revenue"], out["available_room_nights"])
    out["channel_cost_ratio"] = safe_div(
        out["channel_commission"] + out["marketing_subsidy"], out["room_revenue"]
    )
    out["net_revenue"] = (
        out["room_revenue"] - out["channel_commission"] - out["marketing_subsidy"] - out["variable_cost"]
    )
    out["net_margin"] = safe_div(out["net_revenue"], out["room_revenue"])
    out["source_type"] = "A"
    return out


def prepare_b(df: pd.DataFrame) -> pd.DataFrame:
    out = normalize_week_to_date(df)

    numeric_cols = [
        "impressions",
        "clicks",
        "orders",
        "verified_orders",
        "cancel_rate",
        "complaint_rate",
        "gmv",
        "commission_cost",
        "subsidy_cost",
        "other_cost",
    ]
    for col in numeric_cols:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0.0)

    out["ctr"] = safe_div(out["clicks"], out["impressions"])
    out["order_cvr"] = safe_div(out["orders"], out["clicks"])
    out["verify_rate"] = safe_div(out["verified_orders"], out["orders"])
    out["channel_cost_ratio"] = safe_div(
        out["commission_cost"] + out["subsidy_cost"] + out["other_cost"], out["gmv"]
    )
    out["net_revenue"] = out["gmv"] - out["commission_cost"] - out["subsidy_cost"] - out["other_cost"]
    out["net_margin"] = safe_div(out["net_revenue"], out["gmv"])
    out["source_type"] = "B"
    return out


def make_daily_summary_a(df: pd.DataFrame) -> pd.DataFrame:
    group_cols = ["report_date", "city", "channel"]
    return (
        df.groupby(group_cols, as_index=False)
        .agg(
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            bookings=("bookings", "sum"),
            room_revenue=("room_revenue", "sum"),
            net_revenue=("net_revenue", "sum"),
            complaints=("complaints", "sum"),
            ctr=("ctr", "mean"),
            cvr=("cvr", "mean"),
            occupancy=("occupancy", "mean"),
            revpar=("revpar", "mean"),
            net_margin=("net_margin", "mean"),
            cancel_rate=("cancel_rate", "mean"),
        )
        .sort_values(["report_date", "city", "channel"])
    )


def make_daily_summary_b(df: pd.DataFrame) -> pd.DataFrame:
    group_cols = ["report_date", "city", "channel"]
    return (
        df.groupby(group_cols, as_index=False)
        .agg(
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            orders=("orders", "sum"),
            verified_orders=("verified_orders", "sum"),
            gmv=("gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            ctr=("ctr", "mean"),
            order_cvr=("order_cvr", "mean"),
            verify_rate=("verify_rate", "mean"),
            net_margin=("net_margin", "mean"),
            cancel_rate=("cancel_rate", "mean"),
            complaint_rate=("complaint_rate", "mean"),
        )
        .sort_values(["report_date", "city", "channel"])
    )


def make_weekly_summary_a(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(["week", "channel"], as_index=False)
        .agg(
            room_revenue=("room_revenue", "sum"),
            net_revenue=("net_revenue", "sum"),
            bookings=("bookings", "sum"),
            ctr=("ctr", "mean"),
            cvr=("cvr", "mean"),
            revpar=("revpar", "mean"),
            net_margin=("net_margin", "mean"),
            cancel_rate=("cancel_rate", "mean"),
        )
        .sort_values(["week", "channel"])
    )


def make_weekly_summary_b(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(["week", "channel"], as_index=False)
        .agg(
            gmv=("gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            orders=("orders", "sum"),
            verified_orders=("verified_orders", "sum"),
            ctr=("ctr", "mean"),
            order_cvr=("order_cvr", "mean"),
            verify_rate=("verify_rate", "mean"),
            net_margin=("net_margin", "mean"),
            cancel_rate=("cancel_rate", "mean"),
            complaint_rate=("complaint_rate", "mean"),
        )
        .sort_values(["week", "channel"])
    )


def make_alerts_a(df: pd.DataFrame, cancel_threshold: float = 0.12) -> pd.DataFrame:
    cols = [
        "report_date",
        "week",
        "city",
        "hotel_id",
        "room_type",
        "channel",
        "cancel_rate",
        "net_margin",
        "complaints",
    ]
    out = df.loc[(df["cancel_rate"] >= cancel_threshold) | (df["net_margin"] < 0), cols].copy()
    out["alert_reason"] = out.apply(
        lambda r: "cancel_rate_high" if r["cancel_rate"] >= cancel_threshold else "net_margin_negative", axis=1
    )
    return out.sort_values(["report_date", "city", "channel"])


def make_alerts_b(
    df: pd.DataFrame, cancel_threshold: float = 0.12, complaint_threshold: float = 0.025
) -> pd.DataFrame:
    cols = [
        "report_date",
        "week",
        "city",
        "city_tier",
        "channel",
        "campaign",
        "cancel_rate",
        "complaint_rate",
        "net_margin",
    ]
    out = df.loc[
        (df["cancel_rate"] >= cancel_threshold)
        | (df["complaint_rate"] >= complaint_threshold)
        | (df["net_margin"] < 0),
        cols,
    ].copy()

    def reason(row: pd.Series) -> str:
        if row["cancel_rate"] >= cancel_threshold:
            return "cancel_rate_high"
        if row["complaint_rate"] >= complaint_threshold:
            return "complaint_rate_high"
        return "net_margin_negative"

    out["alert_reason"] = out.apply(reason, axis=1)
    return out.sort_values(["report_date", "city", "channel"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily/weekly report generation pipeline")
    parser.add_argument("--source-dir", default="", help="Optional raw data directory exported by RPA")
    parser.add_argument("--output-dir", default="", help="Optional output directory")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    pack_dir = script_dir.parent

    source_dir = Path(args.source_dir).resolve() if args.source_dir else pack_dir / "excel"
    output_dir = Path(args.output_dir).resolve() if args.output_dir else pack_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    a_fallback = pack_dir / "excel" / "A_company_revenue_template.csv"
    b_fallback = pack_dir / "excel" / "B_company_revenue_template.csv"

    a_files = discover_sources(source_dir, "A_company_revenue*.csv", a_fallback)
    b_files = discover_sources(source_dir, "B_company_revenue*.csv", b_fallback)

    raw_a = load_and_concat(a_files)
    raw_b = load_and_concat(b_files)

    data_quality = pd.DataFrame(
        {
            "dataset": ["A", "B"],
            "source_files": [";".join(str(p.name) for p in a_files), ";".join(str(p.name) for p in b_files)],
            "rows": [len(raw_a), len(raw_b)],
            "missing_report_date": [int(normalize_week_to_date(raw_a)["report_date"].isna().sum()), int(normalize_week_to_date(raw_b)["report_date"].isna().sum())],
        }
    )

    a = prepare_a(raw_a)
    b = prepare_b(raw_b)

    daily_a = make_daily_summary_a(a)
    daily_b = make_daily_summary_b(b)
    weekly_a = make_weekly_summary_a(a)
    weekly_b = make_weekly_summary_b(b)

    alerts_a = make_alerts_a(a)
    alerts_b = make_alerts_b(b)

    a.to_csv(output_dir / "A_daily_detail_table.csv", index=False)
    b.to_csv(output_dir / "B_daily_detail_table.csv", index=False)
    daily_a.to_csv(output_dir / "A_daily_summary_table.csv", index=False)
    daily_b.to_csv(output_dir / "B_daily_summary_table.csv", index=False)
    weekly_a.to_csv(output_dir / "A_weekly_summary_table.csv", index=False)
    weekly_b.to_csv(output_dir / "B_weekly_summary_table.csv", index=False)
    alerts_a.to_csv(output_dir / "A_alert_table.csv", index=False)
    alerts_b.to_csv(output_dir / "B_alert_table.csv", index=False)
    data_quality.to_csv(output_dir / "report_data_quality_table.csv", index=False)

    print("Report pipeline completed.")
    print(f"Output directory: {output_dir}")
    print("Generated tables:")
    print("  - A_daily_detail_table.csv")
    print("  - B_daily_detail_table.csv")
    print("  - A_daily_summary_table.csv")
    print("  - B_daily_summary_table.csv")
    print("  - A_weekly_summary_table.csv")
    print("  - B_weekly_summary_table.csv")
    print("  - A_alert_table.csv")
    print("  - B_alert_table.csv")
    print("  - report_data_quality_table.csv")


if __name__ == "__main__":
    main()
