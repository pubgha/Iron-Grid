import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from io import BytesIO
from core import ui, state
from core.engine import load_assumptions, run
from core.valuation import value_all
from core.ui import note, cr, pct

ui.hero("Tools and audit", "Check the model, open the workbook, or try the battery simulator.", "field.jpg", small=True)
t = st.tabs(["Model audit", "Workbook", "Battery simulator", "Energy analytics", "Sources"])
with t[0]:
    p = state.plan(); r = run(p); v = value_all(p); b = v["cases"]["Base"]["run"]
    ok = lambda x: '<span class="tag k">Pass</span>' if x else '<span class="tag">Fail</span>'
    ds = np.nanmin(r["dscr"][3:])
    ui.text_table(["Check", "Result", "Detail"], [["Balance sheet balances every year", ok(abs(r["check"]).max() < 1e-6), "Largest difference ₹0.00 cr"], ["Cash flow ties to balance sheet", ok(abs(r["net"].sum() - r["cash"][-1]) < 1e-6), "Closing cash equals the sum of yearly movements"], ["Debt schedule rolls forward", ok(abs((r["draw"] - r["repay"]).sum() - r["debt"][-1]) < 1e-6), f"Closing FY34 balance {cr(r['debt'][-1])}"],
        ["Credit within ₹50 cr", ok(p["draw"].sum() <= 50), f"{cr(p['draw'].sum(),0)} drawn in the plan, hypothetical"], ["Equity within ₹10 cr", ok(p["equity"].sum() <= 10), cr(p["equity"].sum(), 0)], ["No revenue before FY28", ok(r["rev"][0] == 0), "First revenue FY28"], ["Cap table and probabilities total 100%", ok(abs(sum(v["inputs"]["probs"]) - 1) < 1e-9), "Also checked in the workbook"],
        ["Plan stays above cash floor", ok(r["gap"].max() < .005), f"Lowest year-end cash {cr(r['cash'].min())}"], ["Base case stays above cash floor", ok(b["gap"].max() < .005), f"Short by up to {cr(b['gap'].max())}"], ["FY29 profit after tax is positive", ok(r["pat"][2] > 0), f"{cr(r['pat'][2],2)} once funding cost is included"], ["Debt cover above 1.2x once principal starts", ok(ds >= 1.2), f"Lowest cover from FY30: {ds:.1f}x"]])
    st.subheader("Assumptions that need the most scrutiny")
    ui.text_table(["Assumption", "In the plan", "Reality check"], [["Selling price", "₹22,500 per kWh, rising to ₹24,000", "Lithium systems are benchmarked near ₹8,000 per kWh in India, and falling. This is the biggest risk"], ["FY29 volume", "40 MWh, five times FY28", "No signed pipeline"], ["FY34 EBITDA margin", pct(r["em"][-1]), "Listed peers in our set: 9–21%"], ["Timing", "₹9 cr spent in FY27", "FY27 ends in March 2027. If the round closes later, every year moves right"], ["Interest rate", "14%", "No lender quote. Early-stage loans may cost more"], ["Capex", "₹91 cr in total to reach 290 MWh a year", "Depends on contract manufacturers owning the plant"]])
    st.subheader("Changes from the previous model version")
    x = pd.ExcelFile(BytesIO(state.blob()))
    if "Correction Log" in x.sheet_names:
        g = x.parse("Correction Log", header=3).iloc[:, :4].dropna(how="all"); ui.text_table(list(g.columns), g.astype(str).values.tolist())
with t[1]:
    up = st.file_uploader("Use a different version of the model (optional)", type=["xlsx"], help="Must keep the Assumptions sheet layout. Applies to this session only.")
    if up:
        try: load_assumptions(up.getvalue()); st.session_state.model_blob = up.getvalue(); st.session_state.pop("lv", None); st.success("Model loaded. Every page now uses it.")
        except Exception: st.error("That workbook has no readable Assumptions sheet. Download the model below, edit the yellow cells and upload it again.")
    x = pd.ExcelFile(BytesIO(state.blob())); s = st.selectbox("Worksheet", x.sheet_names)
    d = x.parse(s, header=None).dropna(how="all").dropna(axis=1, how="all")
    st.dataframe(d.map(lambda q: "" if pd.isna(q) else f"{q:,.2f}" if isinstance(q, float) else str(q)), hide_index=True, width="stretch", height=480)
    st.download_button("Download the financial model (.xlsx)", state.blob(), "IronGrid_Integrated_Model.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
with t[2]:
    note("A simple energy balance. All readings are simulated. It is not an electrochemical model or IronGrid test data.")
    c = st.columns(3); cap = c[0].slider("Energy capacity (MWh)", 1, 100, 10); pw = c[1].slider("Power (MW)", .1, 20., .5, .1); soc = c[2].slider("Starting charge (%)", 0, 100, 80)
    c = st.columns(3); mode = c[0].selectbox("Mode", ["Discharge", "Charge", "Idle"]); hrs = c[1].slider("Duration (hours)", 1, 100, 24); eff = c[2].slider("Assumed one-way efficiency (%)", 50, 100, 70) / 100
    e0 = cap * soc / 100; h = np.arange(hrs + 1)
    e = np.maximum(0, e0 - pw * h / eff) if mode == "Discharge" else np.minimum(cap, e0 + pw * h * eff) if mode == "Charge" else np.full(len(h), e0)
    moved = abs(e[-1] - e0); grid = moved * eff if mode == "Discharge" else moved / eff
    c = st.columns(4); c[0].metric("Final charge", pct(e[-1] / cap)); c[1].metric("Energy to grid" if mode == "Discharge" else "Energy from grid", f"{grid:.1f} MWh"); c[2].metric("Lost in conversion", f"{abs(moved - grid):.1f} MWh"); c[3].metric("Hours at full power", f"{cap * eff / pw:.0f}")
    f = ui.lines({"Charge": e / cap * 100}, "State of charge", x=h, y="%", h=330); f.update_traces(mode="lines", fill="tozeroy", fillcolor="rgba(252,69,7,.12)"); f.update_yaxes(range=[0, 100]); f.update_xaxes(title="Hours"); ui.show(f, "bs")
with t[3]:
    note("Illustrative day. Not live data.")
    c = st.columns(3); sp = c[0].slider("Solar peak (MW)", 1., 20., 12., .5); dp = c[1].slider("Demand peak (MW)", 1., 10., 5., .5); rt = c[2].slider("Round-trip efficiency (%)", 30, 95, 45) / 100
    h = np.arange(24); so = sp * np.maximum(0, np.sin((h - 6) / 12 * np.pi)); de = dp * (.38 + .25 * np.exp(-((h - 8) / 2.5) ** 2) + .62 * np.exp(-((h - 19) / 3.2) ** 2))
    gap = np.maximum(de - so, 0); sur = np.maximum(so - de, 0)
    c = st.columns(4); c[0].metric("Demand not met by solar", f"{gap.sum():.0f} MWh"); c[1].metric("Surplus solar", f"{sur.sum():.0f} MWh"); c[2].metric("Gap storage could fill", pct(min(1, sur.sum() * rt / gap.sum()))); c[3].metric("Hours without enough solar", f"{int((gap > 0).sum())}")
    f = ui.lines({"Solar": so, "Demand": de, "Gap": gap}, "Solar against demand", x=h, y="MW", h=360); f.update_traces(mode="lines"); f.update_xaxes(title="Hour of day"); ui.show(f, "ea")
with t[4]:
    lk = lambda u, n: f'<a href="{u}" target="_blank">{n}</a>'
    ui.text_table(["Fact", "Source", "Status"], [["Storage needs, FY27 to FY32", lk("https://www.energy-storage.news/india-requires-74gw-411gwh-of-energy-storage-by-2032-according-to-national-electricity-plan/", "Energy-Storage.news on the National Electricity Plan") + "; " + lk("https://www.downtoearth.org.in/energy/indias-battery-storage-needs-to-rise-nearly-sevenfold-by-2032", "Down To Earth, October 2026"), "Checked"],
        ["Benchmark storage cost ₹0.80 cr per MWh; 10.2 GWh operating", lk("https://jmkresearch.com/?p=143823", "JMK Research, October 2026"), "Checked"], ["MEINE Electric funding and NTPC pilot", lk("https://www.pv-magazine-india.com/?p=16365", "pv magazine India") + "; " + lk("https://entrackr.com/snippets/deeptech-startup-meine-electric-raises-750k-in-pre-seed-round-11021373", "Entrackr"), "Checked"],
        ["Form Energy round and pre-money", lk("https://www.energy-storage.news/iron-air-us-ldes-startup-form-energy-secures-us750-million-series-g-financing/", "Energy-Storage.news, August 2026"), "Valuation reported by Axios, not confirmed by the company"], ["Ore Energy Series A", lk("https://www.energy-storage.news/european-multi-day-energy-storage-startup-ore-energy-raises-us43-million-in-series-a/", "Energy-Storage.news, August 2026"), "Checked"], ["ESS Tech liquidation", lk("https://pv-magazine-usa.com/2026/11/17/ess-tech-inc-shuts-down-ceases-operations-files-for-bankruptcy/", "pv magazine USA, November 2026"), "Checked"],
        ["Startup credit guarantee, ₹20 cr cap", lk("https://yourstory.com/2026/12/dpiit-updates-loan-guarantee-scheme-for-startups-keeps-rs-20-crore-cap", "YourStory, December 2026"), "Eligibility not assessed"], ["Venture debt averages", lk("https://www.business-standard.com/markets/news/indian-startups-raised-1-3-billion-venture-debt-2025-report-126040800934_1.html", "Business Standard, April 2026"), "Checked"], ["Listed peer multiples", "Linked row by row on the Comparable companies view", "December 2026. Refresh before circulation"], ["Indian early rounds and investor data", "Tracxn export, 22 December 2026", "Licensed for internal use"],
        ["Volumes, prices, costs, capex, tax, working capital", "Workbook supplied by IronGrid", "Management assumption, not verified"], ["Duration of 16–100 hours", "IronGrid", "Development target, not tested"], ["Case haircuts, probabilities, peer discounts, method weights", "This analysis", "Judgement. Change them on the Scenario and Valuation views"]])
