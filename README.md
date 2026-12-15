# SDR Performance Dashboard: Power BI report + Python analysis

**Which campaigns and SDRs create pipeline, and where do leads stall?**

This is the kind of reporting I built for sales management as an SDR and lead generation champion at VMware: weekly SDR performance, campaign execution and pipeline against target. It comes in two versions:

1. **Power BI report** (3 pages): the original build, with DAX measures and slicers.
2. **Python rebuild, live in the browser:** the same pages, measures and look, plus an **Analysis** page that goes past the KPIs to explain *why* the numbers look the way they do.

**▶ [Open the live dashboard](https://nassaux.github.io/SDR-KPI-Dashboard/)** (filters work, no login)

> All data is fictitious: companies, contacts, SDRs, campaigns and products are invented.

![Python dashboard: Campaign Overview](images/python_campaign_overview.png)

## Key findings

From the Analysis page (2,400 synthetic leads, 2025):

1. **Speed to lead is the biggest lever.** Leads accepted the same or next day convert at 18%. Once they wait 8+ days, that drops to 2%.
2. **One SDR's gap is a speed problem, not a skill problem.** Marie Martin converts 11.2% against 16.3% expected for her campaign mix, but takes 4.2 days on average to accept a lead. On leads she picks up within a day, she converts at 19%, in line with the team. The fix is coaching on speed (or routing), not on the pitch.
3. **Benchmark SDRs on their campaign mix, not the team average.** Each SDR is compared with what the team converts on the same mix of campaigns, so nobody is penalised for working harder lists. Claire Robert beats her benchmark by 4.8 points, so her approach is worth sharing.
4. **Conversion rate alone ranks campaigns wrongly.** Project Velocity converts best (22%), but Enterprise Growth Sprint creates €9.3K of pipeline per lead vs €5.4K and €4.1K, because its deals are about 3x larger.
5. **The Enterprise target list has a data-quality problem.** 27% of its rejections are wrong contacts or bad data, vs 9% at most for the other campaigns. Fixing the list before the next wave costs less than more SDR hours.
6. **The open pipeline is mostly stale.** 676 of the 851 leads still "In Progress" were distributed more than 90 days ago. A disqualification rule would clean up both the funnel and the forecast.

![Python dashboard: Analysis page](images/python_analysis.png)

## Power BI version

The original report (PDF export: [`powerbi/SDR Dashboard PowerBI.pdf`](powerbi/SDR%20Dashboard%20PowerBI.pdf)). It runs on a smaller, earlier version of the dataset (200 leads), so its numbers differ from the Python version.

| Campaign Overview | Opportunity Details | SDR Performance |
|---|---|---|
| ![](images/powerbi_campaign_overview.png) | ![](images/powerbi_opportunity_details.png) | ![](images/powerbi_sdr_performance.png) |

- **Audience:** SDR managers and SDRs. **Cadence:** daily monitoring and weekly sales meetings.
- **Slicers** on every page: campaign, product, SDR, region, lead status, opportunity value.
- **Gauges** track opportunities and pipeline against target; the **funnel** shows where leads sit.

### DAX measures

```DAX
Leads Distributed        = CALCULATE ( COUNT ( Data[date_distributed] ) )
Converted To Opportunity = CALCULATE ( COUNT ( Data[campaign_name] ), Data[lead_status] = "Converted to Opportunity" )
SDR Conversion Rate      = [Converted To Opportunity] / [Leads Distributed]
Avg. Opportunity Value   = AVERAGE ( Data[opportunity_value] )
Top Opportunity          = MAX ( Data[opportunity_value] )
Target Amount Opps       = 48
Target Pipeline          = 1170000

Opps Cumulative =
CALCULATE (
    [Converted To Opportunity],
    FILTER ( ALL ( Data[date_status_changed] ), Data[date_status_changed] <= MAX ( Data[date_status_changed] ) )
)
```

The Python version uses exactly the same definitions, with yearly targets scaled to the bigger dataset (480 opportunities, €18M pipeline).

## Python version: how it's built

```text
├── data/sdr_leads.csv          # 2,400 synthetic leads (same columns as the Power BI model, plus a few)
├── src/generate_data.py        # builds the synthetic dataset
├── src/findings.py             # computes the key findings above
├── src/build_dashboard.py      # writes docs/index.html (the live dashboard)
├── docs/index.html             # self-contained page, hosted on GitHub Pages
├── powerbi/                    # Power BI export
└── images/                     # screenshots used in this README
```

- **One static page:** the data is embedded and every filter runs in the browser, so it's hosted for free on GitHub Pages with no server.
- **Same look as Power BI:** default Power BI palette, gauges with a target marker, donut, funnel and card visuals, and the slicer panel on the left.
- **Analysis page:** speed-to-lead conversion, SDR conversion against a campaign-mix benchmark, pipeline per lead by campaign, rejection reasons, ageing of open leads, and pipeline pacing against target. Every chart follows the filters.

```bash
pip install -r requirements.txt
python src/generate_data.py      # data/sdr_leads.csv
python src/findings.py           # prints the findings
python src/build_dashboard.py    # docs/index.html
```

### Data dictionary

| Column | Meaning |
|---|---|
| `lead_id`, `company_name`, `industry`, `company_size`, `region`, `country` | Lead and account attributes |
| `lead_first_name`, `lead_last_name`, `email_address` | Contact (fictitious, `.example` domains) |
| `sdr_name`, `campaign_name` | Who worked the lead, and which campaign it came from |
| `lead_created_date`, `date_distributed`, `date_accepted`, `days_to_accept` | Lead timeline and speed to lead |
| `date_status_changed`, `lead_status`, `rejection_reason` | Outcome: In Progress, Rejected or Converted to Opportunity |
| `opportunity_product`, `opportunity_value` | Filled for converted leads only (EUR) |

**Tools:** Power BI (DAX), Python (pandas, NumPy), Plotly.js, GitHub Pages
