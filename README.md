# Logistics Performance Intelligence

A comprehensive Streamlit application for exploring delivery reliability, transportation cost, vehicle utilization, route performance and operational scenarios using synthetic shipment data.

## Repository title
**Logistics Performance, Delivery Reliability & Transportation Cost Analysis**

## Repository description
**A Streamlit-based logistics analytics dashboard that generates synthetic shipment data and visualizes on-time delivery, delay drivers, transportation costs, vehicle utilization, carrier and regional performance, route-level risks, scenario analysis, and AI-assisted improvement recommendations.**

## Features

- Reproducible synthetic dataset generator (1,000–3,000 shipment records).
- CSV upload support for operational datasets matching the required schema.
- Global filters for dispatch dates, region, mode, carrier, origin, destination and delay reason.
- Executive KPI cards: on-time delivery, average delay, average shipment cost, weighted cost/km and average vehicle utilization.
- Interactive Plotly visualizations:
  - Monthly on-time delivery trend and mode mix.
  - Regional delivery performance and delay distributions.
  - Distance vs cost, weight vs cost and cost-per-km distributions.
  - Delay-reason counts, carrier performance and mode/region heatmap.
  - Vehicle utilization distribution and utilization/cost relationships.
  - Regional cost-versus-reliability and route portfolio analysis.
- Route and destination exception tables.
- Scenario lab for freight-rate changes, road-to-rail shift and delay reduction.
- AI-assisted recommendations using an optional OpenAI API key, with a rule-based fallback.
- Shipment-level explorer and CSV downloads.
- Metric definitions and assumptions.

## Quick start

### 1. Create and activate a virtual environment

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the application
```bash
streamlit run app.py
```
Streamlit will display a local URL, usually `http://localhost:8501`.

## Optional GenAI recommendations

The application works without an API key. Without one, it produces transparent rule-based recommendations from the current filtered KPIs.

To enable OpenAI-powered recommendations, set an environment variable before starting Streamlit:

**Windows PowerShell**
```powershell
$env:OPENAI_API_KEY="your-api-key"
$env:OPENAI_MODEL="gpt-4o-mini"
streamlit run app.py
```

**macOS / Linux**
```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_MODEL="gpt-4o-mini"
streamlit run app.py
```

Do not commit API keys or place them in source code. The model name can be changed using `OPENAI_MODEL` if your account has access to another compatible model.

## CSV data schema

Uploaded CSV files should include these columns (spelling and punctuation matter):

| Column | Description |
|---|---|
| Shipment ID | Unique shipment identifier |
| Origin | Dispatch warehouse or distribution centre |
| Destination | Customer or receiving location |
| Dispatch Date | Shipment dispatch date |
| Promised Delivery Date | Committed delivery date |
| Actual Delivery Date | Actual delivery date |
| Distance (km) | Distance travelled in kilometres |
| Transport Mode | Truck, rail, air, road express, etc. |
| Vehicle Type | Vehicle category |
| Shipment Weight (kg) | Shipment weight in kilograms |
| Transportation Cost (₹) | Shipment transportation cost in INR |
| Delay Reason | Recorded reason; use `None` for on-time shipments |
| Customer Region | Destination region |
| Vehicle Capacity (kg) | Rated vehicle capacity in kilograms |
| Carrier | Optional carrier name; defaults to `Unspecified` if absent |

Dates should be parseable by pandas. Numeric fields should contain numbers, not formatted currency strings. The app derives delay, on-time status, utilization and unit-cost measures.

## Metric definitions

- **On-time delivery %:** deliveries on or before promise date / total deliveries.
- **Average delay:** mean days late among delayed shipments only.
- **Weighted cost per km:** total transportation spend / total kilometres.
- **Cost per kg:** shipment cost / shipment weight.
- **Vehicle utilization:** shipment weight / rated vehicle capacity.

## Scenario model caveats

The scenario lab is deliberately a simple educational what-if model. It assumes a proportional road-to-rail spend shift and a uniform freight-rate change. It does not optimize network flows, check rail availability, model transshipment, capacity constraints, service windows, inventory effects, emissions or shipment-specific eligibility. Treat results as directional hypotheses for further validation.

## Synthetic data caveats

The default dataset is simulated, not observed company performance. Its patterns are illustrative and should not be presented as factual performance. For real management decisions, validate definitions, data completeness, route distances, cost allocation, carrier attribution and delay reason coding.

## Suggested GitHub topics

`streamlit` `logistics` `supply-chain` `operations-analytics` `data-visualization` `plotly` `python` `synthetic-data` `transportation`

## Suggested project structure

```text
logistics-performance-analysis/
├── app.py
├── requirements.txt
├── README.md
└── Logistics_Project_Problem_Statement.docx
```

## Future enhancements

- Add geocoded origins/destinations and an interactive route map.
- Add carrier contract, fuel surcharge and accessorial cost breakdowns.
- Add predictive late-delivery risk scoring with time-aware validation.
- Add vehicle capacity and service-window constraints to the scenario model.
- Implement a formal vehicle routing / mode assignment optimization model.
- Add user authentication, role-based access and deployment configuration.
