"""
Logistics Performance, Delivery Reliability & Transportation Cost Analysis
A comprehensive Streamlit analytics application using reproducible synthetic shipment data.
Run: streamlit run app.py
"""
from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Logistics Performance Intelligence",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- Configuration -----------------------------
st.markdown("""
<style>
    .main-header {font-size:2.15rem;font-weight:800;letter-spacing:-.03em;}
    .sub-header {color:#64748b;font-size:1rem;margin-top:-.6rem;}
    div[data-testid="stMetric"] {background:rgba(100,116,139,.07);padding:14px 16px;border-radius:12px;}
    .insight {background:rgba(14,165,233,.08);border-left:4px solid #0ea5e9;padding:12px 15px;border-radius:8px;}
</style>
""", unsafe_allow_html=True)

REGIONS = ["North", "South", "East", "West", "Central"]
ORIGINS = ["Delhi", "Mumbai", "Chennai", "Kolkata", "Bengaluru", "Hyderabad"]
DESTINATIONS = ["Jaipur", "Pune", "Kochi", "Bhubaneswar", "Ahmedabad", "Lucknow",
                "Indore", "Guwahati", "Nagpur", "Coimbatore", "Patna", "Surat",
                "Visakhapatnam", "Dehradun", "Raipur", "Mysuru"]
MODE_PARAMS = {
    "Truck": (1.00, 1.00, 0.75),
    "Rail": (0.72, 1.35, 0.58),
    "Air": (3.80, 0.35, 0.96),
    "Road Express": (1.45, 0.72, 0.91),
}
VEHICLES = {
    "Mini Truck": 1500, "Medium Truck": 5000, "Heavy Truck": 12000,
    "Container": 24000, "Rail Wagon": 60000, "Air Cargo": 8000,
}
DELAY_REASONS = ["None", "Traffic", "Weather", "Vehicle Breakdown", "Loading Delay",
                 "Documentation", "Route Congestion", "Supplier Delay"]
REGION_MAP = {
    "Jaipur":"North","Lucknow":"North","Dehradun":"North",
    "Pune":"West","Ahmedabad":"West","Surat":"West",
    "Kochi":"South","Coimbatore":"South","Mysuru":"South","Visakhapatnam":"South",
    "Bhubaneswar":"East","Guwahati":"East","Patna":"East",
    "Indore":"Central","Nagpur":"Central","Raipur":"Central",
}

@st.cache_data(show_spinner=False)
def generate_data(n: int = 1800, seed: int = 42, start: date = date(2025, 1, 1)) -> pd.DataFrame:
    """Create a deterministic synthetic dataset with realistic operational relationships."""
    rng = np.random.default_rng(seed)
    dispatch = pd.to_datetime(start) + pd.to_timedelta(rng.integers(0, 540, n), unit="D")
    origins = rng.choice(ORIGINS, n)
    destinations = rng.choice(DESTINATIONS, n)
    modes = rng.choice(list(MODE_PARAMS), n, p=[.48, .22, .10, .20])
    vehicle_types, capacities, weights, distances = [], [], [], []
    for mode in modes:
        if mode == "Rail":
            v = "Rail Wagon"
        elif mode == "Air":
            v = "Air Cargo"
        else:
            v = rng.choice(["Mini Truck","Medium Truck","Heavy Truck","Container"], p=[.20,.35,.30,.15])
        vehicle_types.append(v)
        capacities.append(VEHICLES[v])
        distances.append(float(np.clip(rng.normal(780, 390), 90, 2600)))
    capacities = np.array(capacities)
    weights = np.array([rng.uniform(.15, .98)*c for c in capacities])
    utilization = weights / capacities
    base_days = np.array(distances) / np.array([MODE_PARAMS[m][1] for m in modes]) / 520 * 1.8
    promised_days = np.maximum(1, np.ceil(base_days + rng.uniform(.5, 2.2, n))).astype(int)
    risk = np.array([{"Truck":.22,"Rail":.27,"Air":.09,"Road Express":.13}[m] for m in modes])
    congestion = rng.random(n) < .13
    breakdown = rng.random(n) < .045
    weather = rng.random(n) < .065
    late_prob = np.clip(risk + congestion*.22 + breakdown*.42 + weather*.20 + (utilization>.92)*.08, .03, .85)
    is_late = rng.random(n) < late_prob
    delay_days = np.where(is_late, rng.integers(1, 7, n) + congestion*1.2 + breakdown*1.5 + weather*.8, 0)
    actual_days = promised_days + delay_days
    promised = dispatch + pd.to_timedelta(promised_days, unit="D")
    actual = dispatch + pd.to_timedelta(actual_days, unit="D")
    reasons = []
    for i in range(n):
        if not is_late[i]:
            reasons.append("None")
        elif breakdown[i]:
            reasons.append("Vehicle Breakdown")
        elif weather[i]:
            reasons.append("Weather")
        elif congestion[i]:
            reasons.append("Traffic" if rng.random()<.6 else "Route Congestion")
        else:
            reasons.append(rng.choice(["Loading Delay","Documentation","Supplier Delay"]))
    mode_rate = np.array([MODE_PARAMS[m][0] for m in modes])
    cost = (np.array(distances)*mode_rate*(.75 + weights/5000*.22)
            + rng.normal(0, 95, n) + 250)
    cost = np.maximum(cost, 180)
    carriers = rng.choice(["Apex Logistics","BlueDart Freight","National Cargo","SwiftMove","TransIndia"], n)
    regions = [REGION_MAP[d] for d in destinations]
    df = pd.DataFrame({
        "Shipment ID":[f"SHP-{i+1:05d}" for i in range(n)],
        "Origin":origins, "Destination":destinations,
        "Dispatch Date":dispatch, "Promised Delivery Date":promised,
        "Actual Delivery Date":actual, "Distance (km)":np.round(distances,1),
        "Transport Mode":modes, "Vehicle Type":vehicle_types,
        "Shipment Weight (kg)":np.round(weights,1),
        "Transportation Cost (₹)":np.round(cost,2),
        "Delay Reason":reasons, "Customer Region":regions,
        "Vehicle Capacity (kg)":capacities,
        "Carrier":carriers,
    })
    df["Delivery Delay (days)"] = (df["Actual Delivery Date"]-df["Promised Delivery Date"]).dt.days.clip(lower=0)
    df["On Time"] = df["Actual Delivery Date"] <= df["Promised Delivery Date"]
    df["Vehicle Utilization (%)"] = (df["Shipment Weight (kg)"]/df["Vehicle Capacity (kg)"]*100).clip(0,100)
    df["Cost per km (₹)"] = df["Transportation Cost (₹)"]/df["Distance (km)"]
    df["Cost per kg (₹)"] = df["Transportation Cost (₹)"]/df["Shipment Weight (kg)"]
    df["Dispatch Month"] = df["Dispatch Date"].dt.to_period("M").astype(str)
    df["Delivery Status"] = np.where(df["On Time"], "On time", "Delayed")
    return df

def money(x):
    return f"₹{x:,.0f}"

def metric_delta(current, previous, suffix=""):
    if pd.isna(previous) or previous == 0:
        return None
    return f"{(current-previous)/abs(previous)*100:+.1f}%{suffix}"

def filtered_data(df):
    st.sidebar.header("🔎 Analysis filters")
    min_d, max_d = df["Dispatch Date"].min().date(), df["Dispatch Date"].max().date()
    date_range = st.sidebar.date_input("Dispatch date range", (min_d, max_d), min_value=min_d, max_value=max_d)
    if isinstance(date_range, tuple) and len(date_range)==2:
        df = df[df["Dispatch Date"].dt.date.between(date_range[0], date_range[1])]
    elif isinstance(date_range, tuple) and len(date_range)==1:
        df = df[df["Dispatch Date"].dt.date >= date_range[0]]
    for col, label in [("Customer Region","Region"),("Transport Mode","Transport mode"),
                       ("Carrier","Carrier"),("Origin","Origin"),("Destination","Destination"),
                       ("Delay Reason","Delay reason")]:
        opts = sorted(df[col].dropna().unique().tolist())
        selected = st.sidebar.multiselect(label, opts, default=opts, key=f"filter_{col}")
        if selected:
            df = df[df[col].isin(selected)]
    st.sidebar.caption(f"{len(df):,} shipments match the filters.")
    return df

def make_download(df):
    return df.to_csv(index=False).encode("utf-8")

# ----------------------------- Header & data -----------------------------
st.markdown('<div class="main-header">🚚 Logistics Performance Intelligence</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Delivery reliability • transportation economics • fleet utilization • operational scenarios</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Data settings")
    n_records = st.slider("Synthetic shipment records", 1000, 3000, 1800, 100)
    seed = st.number_input("Random seed", min_value=1, max_value=999999, value=42)
    st.caption("Synthetic data is generated locally. No external dataset is required.")
    uploaded = st.file_uploader("Or upload shipment CSV", type=["csv"], help="CSV should contain the required shipment fields.")
    regenerate = st.button("Regenerate synthetic data", use_container_width=True)

if regenerate:
    st.cache_data.clear()

base = generate_data(int(n_records), int(seed))
required_cols = ["Shipment ID","Origin","Destination","Dispatch Date","Promised Delivery Date",
                 "Actual Delivery Date","Distance (km)","Transport Mode","Vehicle Type",
                 "Shipment Weight (kg)","Transportation Cost (₹)","Delay Reason",
                 "Customer Region","Vehicle Capacity (kg)"]
if uploaded is not None:
    try:
        user_df = pd.read_csv(uploaded)
        missing = [c for c in required_cols if c not in user_df.columns]
        if missing:
            st.sidebar.error("Missing required columns: " + ", ".join(missing))
        else:
            base = user_df.copy()
            for c in ["Dispatch Date","Promised Delivery Date","Actual Delivery Date"]:
                base[c] = pd.to_datetime(base[c], errors="coerce")
            numeric = ["Distance (km)","Shipment Weight (kg)","Transportation Cost (₹)","Vehicle Capacity (kg)"]
            for c in numeric:
                base[c] = pd.to_numeric(base[c], errors="coerce")
            base = base.dropna(subset=required_cols)
            base["Delivery Delay (days)"] = (base["Actual Delivery Date"]-base["Promised Delivery Date"]).dt.days.clip(lower=0)
            base["On Time"] = base["Actual Delivery Date"] <= base["Promised Delivery Date"]
            base["Vehicle Utilization (%)"] = base["Shipment Weight (kg)"]/base["Vehicle Capacity (kg)"]*100
            base["Cost per km (₹)"] = base["Transportation Cost (₹)"]/base["Distance (km)"].replace(0,np.nan)
            base["Cost per kg (₹)"] = base["Transportation Cost (₹)"]/base["Shipment Weight (kg)"].replace(0,np.nan)
            base["Dispatch Month"] = base["Dispatch Date"].dt.to_period("M").astype(str)
            base["Delivery Status"] = np.where(base["On Time"],"On time","Delayed")
            if "Carrier" not in base: base["Carrier"] = "Unspecified"
    except Exception as e:
        st.sidebar.error(f"Could not read CSV: {e}")

df = filtered_data(base)
if df.empty:
    st.warning("No shipments match the selected filters. Widen the filters to continue.")
    st.stop()

# ----------------------------- KPI strip -----------------------------
total = len(df)
otd = df["On Time"].mean()*100
late = df.loc[~df["On Time"], "Delivery Delay (days)"]
avg_delay = late.mean() if len(late) else 0
avg_cost = df["Transportation Cost (₹)"].mean()
cost_km = df["Transportation Cost (₹)"].sum()/df["Distance (km)"].sum()
util = df["Vehicle Utilization (%)"].mean()
c1,c2,c3,c4,c5,c6 = st.columns(6)
c1.metric("Shipments", f"{total:,}")
c2.metric("On-time delivery", f"{otd:.1f}%")
c3.metric("Avg delay (late only)", f"{avg_delay:.2f} days")
c4.metric("Avg shipment cost", money(avg_cost))
c5.metric("Cost per km", f"₹{cost_km:,.2f}")
c6.metric("Avg vehicle utilization", f"{util:.1f}%")

tabs = st.tabs(["📊 Executive overview","⏱️ Delivery reliability","💰 Cost analytics",
                "🚛 Fleet & capacity","🗺️ Routes & regions","🧪 Scenario lab",
                "🤖 AI recommendations","📁 Data explorer","📘 Definitions"])

# ----------------------------- Executive overview -----------------------------
with tabs[0]:
    st.subheader("Executive performance dashboard")
    a,b = st.columns([1.5,1])
    monthly = df.groupby("Dispatch Month", as_index=False).agg(
        Shipments=("Shipment ID","count"), On_time_pct=("On Time",lambda x:x.mean()*100),
        Avg_cost=("Transportation Cost (₹)","mean"), Avg_delay=("Delivery Delay (days)","mean"))
    with a:
        fig = px.line(monthly, x="Dispatch Month", y="On_time_pct", markers=True,
                      title="Monthly on-time delivery trend", labels={"On_time_pct":"On-time delivery (%)"})
        fig.add_hline(y=95, line_dash="dash", annotation_text="Illustrative 95% target")
        st.plotly_chart(fig, use_container_width=True)
    with b:
        mode_mix = df["Transport Mode"].value_counts().rename_axis("Mode").reset_index(name="Shipments")
        st.plotly_chart(px.pie(mode_mix, names="Mode", values="Shipments", hole=.48,
                               title="Shipment mix by transport mode"), use_container_width=True)
    x,y,z = st.columns(3)
    with x:
        st.plotly_chart(px.bar(df.groupby("Customer Region",as_index=False)["On Time"].mean().assign(
            OTD=lambda x:x["On Time"]*100), x="Customer Region", y="OTD",
            title="On-time delivery by region", labels={"OTD":"On-time (%)"}), use_container_width=True)
    with y:
        st.plotly_chart(px.box(df, x="Transport Mode", y="Delivery Delay (days)",
                               color="Transport Mode", title="Delay distribution by mode"), use_container_width=True)
    with z:
        st.plotly_chart(px.scatter(df, x="Distance (km)", y="Transportation Cost (₹)",
                                   color="Transport Mode", size="Shipment Weight (kg)",
                                   hover_data=["Shipment ID","Origin","Destination"],
                                   title="Distance vs transportation cost"), use_container_width=True)
    worst = df.groupby(["Origin","Destination"],as_index=False).agg(
        Shipments=("Shipment ID","count"), OTD=("On Time",lambda x:x.mean()*100),
        Avg_delay=("Delivery Delay (days)","mean"), Avg_cost=("Transportation Cost (₹)","mean"))
    worst = worst[worst["Shipments"]>=3].sort_values(["OTD","Shipments"]).head(8)
    st.markdown("**Routes requiring management attention**")
    st.dataframe(worst.style.format({"OTD":"{:.1f}%","Avg_delay":"{:.2f}","Avg_cost":"₹{:,.0f}"}), use_container_width=True, hide_index=True)

# ----------------------------- Delivery reliability -----------------------------
with tabs[1]:
    st.subheader("Delivery reliability & delay drivers")
    a,b = st.columns(2)
    with a:
        st.plotly_chart(px.histogram(df, x="Delivery Delay (days)", color="Delivery Status",
            nbins=15, title="Distribution of delivery delay (days)", barmode="overlay"), use_container_width=True)
    with b:
        reason = df[df["Delay Reason"]!="None"].groupby("Delay Reason",as_index=False).agg(
            Shipments=("Shipment ID","count"), Mean_delay=("Delivery Delay (days)","mean"))
        reason = reason.sort_values("Shipments",ascending=False)
        st.plotly_chart(px.bar(reason, x="Shipments", y="Delay Reason", orientation="h",
            color="Mean_delay", title="Late shipment count and mean delay",
            color_continuous_scale="Reds"), use_container_width=True)
    c,d = st.columns(2)
    with c:
        st.plotly_chart(px.density_heatmap(df, x="Customer Region", y="Transport Mode",
            z="On Time", histfunc="avg", title="On-time delivery heatmap",
            labels={"z":"On-time rate"}), use_container_width=True)
    with d:
        carrier = df.groupby("Carrier",as_index=False).agg(
            OTD=("On Time",lambda x:x.mean()*100), Shipments=("Shipment ID","count"))
        st.plotly_chart(px.bar(carrier.sort_values("OTD"), x="Carrier", y="OTD",
            color="Shipments", title="Carrier on-time performance",
            labels={"OTD":"On-time delivery (%)"}), use_container_width=True)
    st.markdown("**Delay exposure by route**")
    route = df.groupby(["Origin","Destination"],as_index=False).agg(
        Shipments=("Shipment ID","count"), Delayed=("On Time",lambda x:(~x).sum()),
        Avg_delay=("Delivery Delay (days)","mean"))
    route["Delay rate (%)"] = route["Delayed"]/route["Shipments"]*100
    route = route[route["Shipments"]>=3].sort_values("Delay rate (%)",ascending=False).head(15)
    st.dataframe(route, use_container_width=True, hide_index=True)

# ----------------------------- Cost analytics -----------------------------
with tabs[2]:
    st.subheader("Transportation cost and unit economics")
    a,b = st.columns(2)
    with a:
        mode_cost = df.groupby("Transport Mode",as_index=False).agg(
            Avg_cost=("Transportation Cost (₹)","mean"), Cost_km=("Cost per km (₹)","mean"),
            Cost_kg=("Cost per kg (₹)","mean"))
        st.plotly_chart(px.bar(mode_cost, x="Transport Mode", y="Avg_cost", color="Transport Mode",
            title="Average shipment cost by mode", labels={"Avg_cost":"₹ per shipment"}), use_container_width=True)
    with b:
        st.plotly_chart(px.box(df, x="Transport Mode", y="Cost per km (₹)", color="Transport Mode",
            title="Cost per kilometre distribution"), use_container_width=True)
    c,d = st.columns(2)
    with c:
        st.plotly_chart(px.scatter(df, x="Shipment Weight (kg)", y="Transportation Cost (₹)",
            color="Transport Mode", trendline="ols", hover_data=["Shipment ID","Destination"],
            title="Shipment weight vs cost"), use_container_width=True)
    with d:
        region_cost = df.groupby("Customer Region",as_index=False).agg(
            Cost=("Transportation Cost (₹)","sum"), Shipments=("Shipment ID","count"))
        st.plotly_chart(px.treemap(region_cost, path=["Customer Region"], values="Cost",
            color="Shipments", title="Total transportation spend by region"), use_container_width=True)
    st.markdown("**Cost efficiency by route**")
    route_cost = df.groupby(["Origin","Destination"],as_index=False).agg(
        Shipments=("Shipment ID","count"), Distance=("Distance (km)","mean"),
        Cost=("Transportation Cost (₹)","mean"), Cost_km=("Cost per km (₹)","mean"))
    st.dataframe(route_cost.sort_values("Cost_km",ascending=False).head(20),
                 use_container_width=True, hide_index=True)

# ----------------------------- Fleet utilization -----------------------------
with tabs[3]:
    st.subheader("Vehicle utilization & capacity")
    a,b = st.columns(2)
    with a:
        st.plotly_chart(px.histogram(df, x="Vehicle Utilization (%)", color="Vehicle Type",
            nbins=20, title="Vehicle utilization distribution"), use_container_width=True)
    with b:
        veh = df.groupby("Vehicle Type",as_index=False).agg(
            Utilization=("Vehicle Utilization (%)","mean"), Shipments=("Shipment ID","count"),
            Weight=("Shipment Weight (kg)","mean"))
        st.plotly_chart(px.bar(veh, x="Vehicle Type", y="Utilization", color="Shipments",
            title="Average utilization by vehicle type", labels={"Utilization":"Utilization (%)"}), use_container_width=True)
    c,d = st.columns(2)
    with c:
        st.plotly_chart(px.scatter(df, x="Vehicle Utilization (%)", y="Cost per kg (₹)",
            color="Transport Mode", size="Shipment Weight (kg)",
            title="Utilization vs cost per kg"), use_container_width=True)
    with d:
        st.plotly_chart(px.box(df, x="Delivery Status", y="Vehicle Utilization (%)",
            color="Delivery Status", title="Utilization: on-time vs delayed shipments"), use_container_width=True)
    low = df[df["Vehicle Utilization (%)"]<50]
    high = df[df["Vehicle Utilization (%)"]>90]
    st.info(f"{len(low):,} shipments ({len(low)/len(df)*100:.1f}%) used less than 50% of stated capacity; "
            f"{len(high):,} shipments ({len(high)/len(df)*100:.1f}%) exceeded 90% utilization.")

# ----------------------------- Routes & regions -----------------------------
with tabs[4]:
    st.subheader("Geographic and route performance")
    region = df.groupby("Customer Region",as_index=False).agg(
        Shipments=("Shipment ID","count"), OTD=("On Time",lambda x:x.mean()*100),
        Spend=("Transportation Cost (₹)","sum"), Avg_delay=("Delivery Delay (days)","mean"))
    st.plotly_chart(px.scatter(region, x="Spend", y="OTD", size="Shipments",
        color="Customer Region", hover_data=["Avg_delay"],
        title="Regional cost vs delivery reliability",
        labels={"Spend":"Total spend (₹)","OTD":"On-time delivery (%)"}), use_container_width=True)
    route = df.groupby(["Origin","Destination"],as_index=False).agg(
        Shipments=("Shipment ID","count"), OTD=("On Time",lambda x:x.mean()*100),
        Avg_delay=("Delivery Delay (days)","mean"), Cost_km=("Cost per km (₹)","mean"))
    route = route[route["Shipments"]>=2]
    if not route.empty:
        fig = px.scatter(route, x="Avg_delay", y="Cost_km", size="Shipments",
            color="OTD", hover_name="Origin", hover_data=["Destination","Shipments"],
            color_continuous_scale="RdYlGn_r", title="Route portfolio: delay vs cost/km",
            labels={"Avg_delay":"Average delay (days)","Cost_km":"Cost per km (₹)","OTD":"On-time (%)"})
        st.plotly_chart(fig, use_container_width=True)
    st.caption("This synthetic dataset does not contain latitude/longitude. Charts compare route pairs rather than drawing a geographic map.")

# ----------------------------- Scenario lab -----------------------------
with tabs[5]:
    st.subheader("Scenario analysis: cost and delivery-time trade-offs")
    st.write("Model a hypothetical shift in mode mix, freight rates and delay reduction. The estimates are directional, not a dispatch optimizer.")
    s1,s2,s3 = st.columns(3)
    with s1:
        rate_change = st.slider("Transportation rate change", -30, 40, -5, 1, format="%d%%")
    with s2:
        delay_reduction = st.slider("Delay reduction from process changes", 0, 80, 20, 5, format="%d%%")
    with s3:
        mode_shift = st.slider("Share of eligible road volume shifted to rail", 0, 50, 10, 5, format="%d%%")
    baseline_cost = df["Transportation Cost (₹)"].sum()
    baseline_delay = df["Delivery Delay (days)"].mean()
    road_mask = df["Transport Mode"].isin(["Truck","Road Express"])
    shifted_share = mode_shift/100
    rail_factor = MODE_PARAMS["Rail"][0] / np.mean([MODE_PARAMS["Truck"][0],MODE_PARAMS["Road Express"][0]])
    estimated_saving = baseline_cost * (rate_change/100) * -1
    mode_saving = df.loc[road_mask,"Transportation Cost (₹)"].sum()*shifted_share*(1-rail_factor)
    scenario_cost = baseline_cost*(1+rate_change/100)-mode_saving
    scenario_delay = baseline_delay*(1-delay_reduction/100) + shifted_share*0.15
    sc1,sc2,sc3 = st.columns(3)
    sc1.metric("Baseline spend", money(baseline_cost))
    sc2.metric("Scenario spend", money(scenario_cost), delta=f"{(scenario_cost/baseline_cost-1)*100:+.1f}%")
    sc3.metric("Scenario avg delay", f"{scenario_delay:.2f} days", delta=f"{scenario_delay-baseline_delay:+.2f} days")
    compare = pd.DataFrame({"Scenario":["Baseline","Scenario"],"Spend (₹)":[baseline_cost,scenario_cost],
                            "Average delay (days)":[baseline_delay,scenario_delay]})
    p,q = st.columns(2)
    with p:
        st.plotly_chart(px.bar(compare,x="Scenario",y="Spend (₹)",title="Estimated total transportation spend"),use_container_width=True)
    with q:
        st.plotly_chart(px.bar(compare,x="Scenario",y="Average delay (days)",title="Estimated average delay"),use_container_width=True)
    st.warning("Assumptions: the rail shift applies to a proportional share of road-mode spend and does not model capacity, network feasibility, transfer cost, service-level constraints or shipment-specific eligibility. Validate with operational data before decisions.")

# ----------------------------- AI recommendations -----------------------------
with tabs[6]:
    st.subheader("AI-assisted logistics improvement plan")
    st.write("Generate recommendations from the current filtered KPI summary. An OpenAI API key is optional; a rule-based analysis is always available.")
    summary = {
        "shipments":int(total), "on_time_delivery_pct":round(otd,2),
        "average_delay_days_late_only":round(float(avg_delay),2),
        "average_cost_per_shipment_inr":round(float(avg_cost),2),
        "weighted_cost_per_km_inr":round(float(cost_km),2),
        "average_vehicle_utilization_pct":round(float(util),2),
        "late_reasons":df.loc[df["Delay Reason"]!="None","Delay Reason"].value_counts().head(5).to_dict(),
        "weak_regions":df.groupby("Customer Region")["On Time"].mean().mul(100).round(1).nsmallest(3).to_dict(),
        "expensive_modes":df.groupby("Transport Mode")["Cost per km (₹)"].mean().round(2).sort_values(ascending=False).to_dict(),
    }
    def rule_recommendations(s):
        rec=[]
        if s["on_time_delivery_pct"]<95:
            rec.append("Create a service-recovery plan for late-prone lanes: set route-level on-time targets, review missed promised dates weekly, and introduce exception alerts before the delivery deadline.")
        else:
            rec.append("Protect the strong service level with control charts and early-warning alerts; avoid cost reductions that compromise high-performing lanes.")
        if s["late_reasons"]:
            top=max(s["late_reasons"],key=s["late_reasons"].get)
            rec.append(f"Prioritize root-cause work on {top}, the most frequent recorded delay reason. Validate it with dispatch timestamps and carrier exception codes, then assign an accountable owner.")
        if s["average_vehicle_utilization_pct"]<70:
            rec.append("Improve load consolidation and dispatch planning: combine compatible orders, use multi-stop planning where service windows permit, and track utilization by vehicle class.")
        elif s["average_vehicle_utilization_pct"]>90:
            rec.append("Review high-utilization loads for overload risk, handling damage and schedule fragility; add capacity buffers on time-critical routes.")
        if s["weighted_cost_per_km_inr"]>25:
            rec.append("Audit high-cost lanes and fuel/accessorial surcharges. Benchmark carrier bids on a cost-per-km and cost-per-kg basis, controlling for mode, distance and weight.")
        rec.append("Run a monthly lane scorecard combining on-time delivery, cost per km, cost per kg, volume and delay causes; pilot one intervention per priority lane and measure before/after results.")
        return rec
    if st.button("Generate improvement recommendations", type="primary"):
        recommendations = rule_recommendations(summary)
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=api_key)
                prompt = ("You are a logistics operations consultant. Based only on the KPI summary below, "
                          "write 5 prioritized, practical recommendations. For each provide evidence, action, "
                          "owner role, KPI to monitor and implementation horizon. Flag assumptions; do not invent facts. "
                          f"\nKPI summary: {summary}")
                response = client.chat.completions.create(
                    model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),
                    messages=[{"role":"user","content":prompt}],
                    temperature=0.3,
                )
                st.markdown(response.choices[0].message.content)
                st.caption("AI-generated recommendations; validate before operational use.")
            except Exception as e:
                st.error(f"AI request failed; showing transparent rule-based recommendations instead. Details: {e}")
                for i,r in enumerate(recommendations,1): st.markdown(f"{i}. {r}")
        else:
            st.info("OPENAI_API_KEY is not configured. Showing transparent rule-based recommendations.")
            for i,r in enumerate(recommendations,1): st.markdown(f"{i}. {r}")
    with st.expander("View KPI context sent to the recommendation engine"):
        st.json(summary)

# ----------------------------- Data explorer -----------------------------
with tabs[7]:
    st.subheader("Shipment-level data explorer")
    search = st.text_input("Search shipment ID, origin or destination")
    view = df.copy()
    if search:
        mask = view[["Shipment ID","Origin","Destination"]].astype(str).apply(
            lambda col: col.str.contains(search,case=False,na=False)).any(axis=1)
        view = view[mask]
    st.dataframe(view, use_container_width=True, hide_index=True, height=480)
    st.download_button("⬇️ Download filtered data as CSV", make_download(view),
                       file_name="logistics_shipments_filtered.csv", mime="text/csv")

# ----------------------------- Definitions -----------------------------
with tabs[8]:
    st.subheader("Metric definitions & interpretation")
    definitions = [
        ("On-time delivery %","Shipments delivered on or before the promised delivery date ÷ total delivered shipments × 100."),
        ("Average delay","Mean number of days late among delayed shipments only. On-time shipments are excluded from this KPI."),
        ("Cost per km","Total transportation cost ÷ total distance travelled (weighted across shipments)."),
        ("Cost per kg","Shipment transportation cost ÷ shipment weight; useful for comparing freight economics while controlling for shipment size."),
        ("Vehicle utilization %","Shipment weight ÷ stated vehicle capacity × 100. This is a load-weight proxy, not a volumetric or cube utilization measure."),
        ("Route performance","Origin–destination pair aggregates. Low-volume routes should not be ranked without a minimum shipment threshold."),
        ("Scenario estimate","A simplified what-if calculation; it is not a validated forecast or optimization model."),
    ]
    for title,desc in definitions:
        with st.expander(title): st.write(desc)
    st.caption("Data note: generated values are synthetic and designed for educational demonstration. Replace with validated operational records before making business decisions.")
    st.download_button("⬇️ Download complete dataset as CSV", make_download(base),
                       file_name="logistics_shipments_full.csv", mime="text/csv")

st.sidebar.divider()
st.sidebar.caption("Logistics Performance Intelligence · Educational analytics prototype")
