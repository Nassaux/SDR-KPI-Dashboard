"""Compute the headline findings from the lead log.

Used by the dashboard builder (Analysis page text) and printed for the README.

    python src/findings.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = pd.Timestamp("2026-01-15")
CONVERTED = "Converted to Opportunity"


def load() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data" / "sdr_leads.csv",
                     parse_dates=["lead_created_date", "date_distributed", "date_accepted", "date_status_changed"])
    df["converted"] = df["lead_status"].eq(CONVERTED)
    return df


def speed_bucket(days: pd.Series) -> pd.Series:
    return pd.cut(days, [-1, 1, 3, 7, 999], labels=["Same / next day", "2-3 days", "4-7 days", "8+ days"])


def compute(df: pd.DataFrame) -> dict:
    team = df["converted"].mean()
    by_campaign = df.groupby("campaign_name").agg(
        leads=("lead_id", "size"), conv=("converted", "mean"),
        pipeline=("opportunity_value", "sum"), avg_value=("opportunity_value", "mean"))
    by_campaign["pipeline_per_lead"] = by_campaign["pipeline"] / by_campaign["leads"]

    speed = df.groupby(speed_bucket(df["days_to_accept"]), observed=True)["converted"].agg(["mean", "size"])

    rates = df.groupby("campaign_name")["converted"].mean()
    df = df.assign(expected=df["campaign_name"].map(rates))
    sdr = df.groupby("sdr_name").agg(leads=("lead_id", "size"), actual=("converted", "mean"),
                                     expected=("expected", "mean"), days=("days_to_accept", "mean"))
    sdr["gap_pp"] = (sdr["actual"] - sdr["expected"]) * 100

    mm = df[df["sdr_name"] == "Marie Martin"]
    mm_fast = mm.loc[mm["days_to_accept"] <= 1, "converted"].mean()

    open_ = df[df["lead_status"] == "In Progress"]
    age = (SNAPSHOT - open_["date_distributed"]).dt.days
    rej = df[df["lead_status"] == "Rejected"]
    bad = rej["rejection_reason"].eq("Wrong contact / bad data").groupby(rej["campaign_name"]).mean()

    return {
        "leads": len(df), "opps": int(df["converted"].sum()), "team_conv": team,
        "pipeline": df["opportunity_value"].sum(),
        "by_campaign": by_campaign, "speed": speed, "sdr": sdr, "mm_fast": mm_fast,
        "open": len(open_), "stale": int((age > 90).sum()), "bad_by_campaign": bad,
    }


def findings_text(f: dict) -> list[str]:
    c, s, sdr = f["by_campaign"], f["speed"], f["sdr"]
    ent, vel = c.loc["Enterprise Growth Sprint"], c.loc["Project Velocity 2026"]
    ai = c.loc["AI Advantage Launch"]
    mm = sdr.loc["Marie Martin"]
    cr = sdr.loc["Claire Robert"]
    fast, slow = s.loc["Same / next day", "mean"], s.loc["8+ days", "mean"]
    bad = f["bad_by_campaign"]
    return [
        f"<b>Speed to lead is the biggest lever.</b> Leads accepted the same or next day convert at {fast:.0%}, "
        f"against {slow:.0%} once they wait 8+ days.",
        f"<b>Marie Martin's gap is a speed problem, not a skill problem.</b> She converts {mm.actual:.1%} vs "
        f"{mm.expected:.1%} expected for her campaign mix, but takes {mm.days:.1f} days on average to accept a lead. "
        f"On the leads she picks up within a day she converts {f['mm_fast']:.0%}, in line with the team.",
        f"<b>Claire Robert beats her mix-adjusted benchmark by {cr.gap_pp:+.1f} pts</b>: her approach is worth "
        f"sharing with the team.",
        f"<b>Conversion rate alone ranks campaigns wrongly.</b> Project Velocity converts best ({vel.conv:.0%}), but "
        f"Enterprise Growth Sprint brings €{ent.pipeline_per_lead:,.0f} of pipeline per lead vs "
        f"€{vel.pipeline_per_lead:,.0f} and €{ai.pipeline_per_lead:,.0f}, thanks to deal sizes about 3x larger.",
        f"<b>The Enterprise list has a data quality problem.</b> {bad['Enterprise Growth Sprint']:.0%} of its "
        f"rejections are wrong contacts or bad data, vs {bad.drop('Enterprise Growth Sprint').max():.0%} at most "
        f"elsewhere. Fixing the list before the next wave is cheaper than more SDR hours.",
        f"<b>The open pipeline is mostly stale.</b> {f['stale']} of {f['open']} leads still \"In Progress\" were "
        f"distributed 90+ days ago. A disqualification rule would clean up the funnel and the forecast.",
    ]


if __name__ == "__main__":
    f = compute(load())
    print(f"{f['leads']} leads, {f['opps']} opportunities, conversion {f['team_conv']:.1%}, "
          f"pipeline €{f['pipeline']:,.0f}\n")
    print(f["by_campaign"].round(3).to_string(), "\n")
    print(f["speed"].round(3).to_string(), "\n")
    print(f["sdr"].round(3).to_string(), "\n")
    import re
    for line in findings_text(f):
        print("-", re.sub("<[^>]+>", "", line))
