"""Generate the synthetic SDR lead log used by the dashboards.

All data is fictitious: companies, contacts, SDRs, campaigns and products are invented.
The column names follow the original Power BI model (`Data` table) so the same
measures work on either version, with a few extra columns for the deeper analysis.

    python src/generate_data.py      # writes data/sdr_leads.csv
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_LEADS = 2400
YEAR_START = pd.Timestamp("2025-01-01")
SNAPSHOT = pd.Timestamp("2026-01-15")  # date the export was "taken"

SDRS = {
    # name: (share of leads, skill multiplier, median days to accept a lead)
    "Claire Robert": (0.19, 1.25, 0.6),
    "Luc Richard": (0.20, 1.05, 0.8),
    "Jean Dubois": (0.24, 1.12, 0.9),
    "Pierre Bernard": (0.20, 0.95, 1.0),
    "Marie Martin": (0.17, 1.00, 3.2),  # slow to pick up leads
}

CAMPAIGNS = {
    # name: (active months, base conversion, mean deal value EUR, products and weights)
    "AI Advantage Launch": (
        range(2, 8), 0.13, 26_000, {"Vertex AI Engine": 0.55, "Quantum Analytics Pro": 0.45}),
    "Project Velocity 2026": (
        range(9, 13), 0.21, 24_000, {"Nimbus CRM Suite": 0.6, "Pulse ERP Core": 0.4}),
    "Enterprise Growth Sprint": (
        range(1, 13), 0.095, 62_000, {"Pulse ERP Core": 0.7, "Quantum Analytics Pro": 0.3}),
}

REGIONS = {
    "Île-de-France": (0.30, 1.25),
    "Auvergne-Rhône-Alpes": (0.20, 1.0),
    "Occitanie": (0.18, 0.95),
    "Nouvelle-Aquitaine": (0.17, 0.95),
    "Provence-Alpes-Côte d'Azur": (0.15, 0.9),
}

INDUSTRIES = ["Manufacturing", "Retail", "Financial Services", "Healthcare", "Logistics", "Energy", "Software"]
SIZES = {"SMB (<250)": (0.45, 0.6), "Mid-market (250-2,500)": (0.40, 1.0), "Enterprise (2,500+)": (0.15, 2.2)}
PREFIX = ["Nova", "Helio", "Hexa", "Lumi", "Fin", "Orion", "Blue", "Green", "Data", "Terra", "Quanta",
          "Veri", "Cobalt", "Altus", "Zenith", "Arca", "Sola", "Kairo", "Mira", "Vela"]
SUFFIX = ["Tech", "Corp", "Soft", "Systems", "Labs", "Group", "Industries", "Logistics", "Retail", "Energie"]
FIRST = ["Camille", "Julie", "Marie", "Sophie", "Léa", "Chloé", "Pierre", "Jean", "Antoine", "Lucas",
         "Hugo", "Thomas", "Nicolas", "Emma", "Inès", "Louis", "Manon", "Paul", "Sarah", "Maxime"]
LAST = ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard", "Petit", "Durand", "Leroy", "Moreau",
        "Simon", "Laurent", "Lefebvre", "Michel", "Garcia", "David", "Bertrand", "Roux", "Vincent", "Fournier"]
REJECTIONS = ["No budget", "Bad timing", "Not a fit", "Already using a competitor", "Wrong contact / bad data"]


def _pick(rng, options: dict, n: int, idx: int = 0):
    names = list(options)
    p = np.array([options[k][idx] if isinstance(options[k], tuple) else options[k] for k in names], float)
    return rng.choice(names, size=n, p=p / p.sum())


def _companies(rng) -> pd.DataFrame:
    names = sorted({f"{a}{b}" for a in PREFIX for b in SUFFIX})
    names = list(rng.choice(names, size=180, replace=False))
    return pd.DataFrame({
        "company_name": names,
        "industry": rng.choice(INDUSTRIES, size=len(names)),
        "company_size": _pick(rng, SIZES, len(names)),
        "region": _pick(rng, REGIONS, len(names)),
    })


def generate(n: int = N_LEADS, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    companies = _companies(rng)

    # Campaign volume share and launch timing
    camp = rng.choice(list(CAMPAIGNS), size=n, p=[0.48, 0.22, 0.30])
    month = np.array([rng.choice(list(CAMPAIGNS[c][0])) for c in camp])
    # Summer slowdown: fewer leads worked in August
    keep_aug = (month != 8) | (rng.uniform(size=n) < 0.45)
    month = np.where(keep_aug, month, rng.choice([7, 9], size=n))
    day = rng.integers(0, 28, size=n)
    distributed = pd.to_datetime([YEAR_START + pd.DateOffset(months=int(m) - 1, days=int(d))
                                  for m, d in zip(month, day)])

    sdr = _pick(rng, SDRS, n)
    # Jean Dubois carries most of the AI Advantage volume (campaign mix effect)
    jd = (camp == "AI Advantage Launch") & (rng.uniform(size=n) < 0.22)
    sdr = np.where(jd, "Jean Dubois", sdr)

    comp = companies.sample(n, replace=True, random_state=seed).reset_index(drop=True)
    # Enterprise campaign targets bigger accounts
    ent = camp == "Enterprise Growth Sprint"
    big = companies[companies.company_size != "SMB (<250)"]
    comp.loc[ent] = big.sample(int(ent.sum()), replace=True, random_state=seed + 1).to_numpy()

    # Speed to lead: days between distribution and acceptance
    med = np.array([SDRS[s][2] for s in sdr])
    accept_days = np.round(rng.lognormal(np.log(med), 0.7)).astype(int)
    accept_days = np.where(distributed.month == 8, accept_days + rng.integers(1, 4, n), accept_days)
    accepted = distributed + pd.to_timedelta(accept_days, unit="D")

    # Conversion probability
    base = np.array([CAMPAIGNS[c][1] for c in camp])
    skill = np.array([SDRS[s][1] for s in sdr])
    speed = np.select([accept_days <= 1, accept_days <= 3], [1.3, 1.0], 0.55)
    size_fit = comp.company_size.map({"SMB (<250)": 0.85, "Mid-market (250-2,500)": 1.15, "Enterprise (2,500+)": 1.0})
    p_conv = np.clip(base * skill * speed * size_fit.to_numpy(), 0, 0.6)

    # Wrong-contact rejections: the Enterprise list has poor contact data
    p_bad = np.where(ent, 0.16, 0.04)
    u = rng.uniform(size=n)
    outcome = np.where(u < p_conv, "Converted to Opportunity",
                       np.where(u < p_conv + p_bad, "bad_data",
                                np.where(u < p_conv + p_bad + 0.42, "Rejected", "open")))

    # Time to a decision; some leads are never worked to a decision (stalled)
    resolve_days = rng.gamma(2.0, 14.0, n).round().astype(int) + 3
    status_changed = accepted + pd.to_timedelta(resolve_days, unit="D")
    stalled = (outcome == "open") | (status_changed > SNAPSHOT)

    status = np.where(stalled, "In Progress", np.where(outcome == "bad_data", "Rejected", outcome))
    reason = np.where(outcome == "bad_data", "Wrong contact / bad data",
                      rng.choice(REJECTIONS[:4], size=n, p=[0.32, 0.30, 0.23, 0.15]))
    reason = np.where(status == "Rejected", reason, None)

    # Opportunities: product and value
    product = np.array([rng.choice(list(CAMPAIGNS[c][3]), p=list(CAMPAIGNS[c][3].values())) for c in camp])
    mean_val = np.array([CAMPAIGNS[c][2] for c in camp])
    size_val = comp.company_size.map({k: v[1] for k, v in SIZES.items()}).to_numpy()
    reg_val = comp.region.map({k: v[1] for k, v in REGIONS.items()}).to_numpy()
    value = rng.lognormal(np.log(mean_val * size_val * reg_val) - 0.3, 0.6)
    value = (np.clip(value, 2_000, 400_000) / 1_000).round() * 1_000
    is_opp = status == "Converted to Opportunity"

    first = rng.choice(FIRST, n)
    last = rng.choice(LAST, n)
    domain = comp.company_name.str.lower() + ".example"

    df = pd.DataFrame({
        "lead_id": [f"L{i:05d}" for i in range(1, n + 1)],
        "company_name": comp.company_name,
        "industry": comp.industry,
        "company_size": comp.company_size,
        "lead_first_name": first,
        "lead_last_name": last,
        "email_address": [f"{f.lower()}.{l.lower()}@{d}" for f, l, d in zip(first, last, domain)],
        "country": "France",
        "region": comp.region,
        "sdr_name": sdr,
        "campaign_name": camp,
        "lead_created_date": distributed - pd.to_timedelta(rng.integers(0, 4, n), unit="D"),
        "date_distributed": distributed,
        "date_accepted": accepted,
        "days_to_accept": accept_days,
        "date_status_changed": pd.Series(status_changed).where(status != "In Progress"),
        "lead_status": status,
        "rejection_reason": reason,
        "opportunity_product": np.where(is_opp, product, None),
        "opportunity_value": pd.array(np.where(is_opp, value, np.nan), dtype="Int64"),
    })
    return df.sort_values("date_distributed").reset_index(drop=True)


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "data" / "sdr_leads.csv"
    out.parent.mkdir(exist_ok=True)
    df = generate()
    for col in ("lead_created_date", "date_distributed", "date_accepted", "date_status_changed"):
        df[col] = df[col].dt.strftime("%Y-%m-%d")
    df.to_csv(out, index=False)
    print(f"{len(df)} leads -> {out}")
    print(df.lead_status.value_counts().to_string())
