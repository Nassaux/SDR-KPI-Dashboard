# SDR Performance Dashboard (Power BI)

Short Power BI project to monitor SDR team performance and pipeline.

## Pages

### SDR Performance
- KPIs: number of opportunities, pipeline value, SDR conversion rate, top opportunity  
- Visuals: opportunities per SDR, opportunities per SDR & product, SDR conversion rate, lead status by SDR

### Opportunity Details
- Cumulative opportunities over time (line chart by `date_status_changed`)  
- Opportunity value by product and detailed opportunity table

### Campaign Overview
- Opportunities and pipeline value per campaign  
- Conversion rate per campaign and overall lead status

## Data Model

- Single fact table with SDR activities and opportunities  
- `date_status_changed` stored as `Date`  
- Core measures:
  - `Converted To Opportunity` (opportunity count)
  - `Opps Cumulative` (running total over `date_status_changed`)

## Usage

- Audience: SDR managers and SDRs  
- Cadence: daily monitoring and weekly sales meetings  
- Slicers: campaign, product, SDR, region, lead status, date, and opportunity value for focused analysis
