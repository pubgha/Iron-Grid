import plotly.graph_objects as go
import streamlit as st
from core import ui, state
from core.engine import run, YEARS
from core.ui import html, img, cr, pct

p = state.active(); r = run(p); v = state.valuation(p)
ui.hero("Powering the hours beyond sunshine", "IronGrid is developing iron-air batteries to hold Indian solar power for 16 to 100 hours. We are raising ₹10 crore to prove it works.",
        "factory.jpg", caption="Reference image of a third-party iron-air factory, not an IronGrid facility.")
state.banner()

html(f"""<div class="cards c3">
<div class="card"><span class="tag k">Received</span><div class="n" style="margin-top:12px">Founder money only</div><p>No outside equity, grants or debt to date. The amount founders have put in is not stated in the model.</p></div>
<div class="card x"><span class="tag k">Proposed</span><div class="n" style="margin-top:12px">{cr(v['raise_amt'],0)} equity</div><p>At {cr(v['pre'],0)} pre-money, {cr(v['post'],0)} post-money, for {pct(v['stake'],1)} of the company. Not yet raised.</p></div>
<div class="card"><span class="tag g">Exploring</span><div class="n" style="margin-top:12px">₹50 cr private credit</div><p>A separate facility, drawn in stages against orders. No lender has committed. It is not equity.</p></div></div>""")

st.write("")
c1, c2 = st.columns([1.1, 1], gap="large")
with c1:
    ui.heading("The sun sets. Demand does not.")
    html("""<div class="t"><p>India's grid plan needs battery storage to grow from 35 GWh in FY27 to 236 GWh by FY32. About 10 GWh was running in September 2026.</p>
    <p>Most of what is being built stores two to four hours. That covers an evening peak. It does not cover a cloudy day, a still week in the monsoon, or a factory that wants clean power all night.</p>
    <p><b>Where IronGrid fits.</b> The plan does not split out long-duration storage, so we do not claim the whole figure. FY34 deliveries of 290 MWh would be about 0.1% of the FY32 requirement.</p></div>""")
with c2:
    f = ui.bars({"Battery storage": [34.72, 208.25, 236.22]}, "Battery storage India needs, GWh", x=["FY27", "FY30", "FY32"], y="GWh", h=390)
    f.update_traces(text=["35", "208", "236"], textposition="outside", cliponaxis=False)
    ui.show(f)
    st.caption("Central Electricity Authority, National Electricity Plan, via Energy-Storage.news. Operating capacity: JMK Research, October 2026.")

html(f"""<div class="bleed grey" style="margin-top:24px"><div class="in"><div class="two"><div><img src="{img('modules.jpg')}" alt="Racks of battery modules in a plant"><p class="cap">Reference image of third-party iron-air modules.</p></div>
<div class="t"><div class="hd"><h2>Batteries that breathe and rust</h2></div><p>An iron-air cell takes in oxygen and turns iron into rust to release power. Put power back in and the rust becomes iron again.</p>
<p>The ingredients are iron, water and air. None is scarce, and the water-based electrolyte does not catch fire the way lithium cells can. The price is a larger footprint and more energy lost in each cycle.</p></div></div></div></div>""")
st.write("")
a, b = st.columns([1.1, 1], gap="large")
with a:
    mode = st.segmented_control("See the reaction", ["Discharging", "Charging"], default="Discharging", key="rx") or "Discharging"
    dis = mode == "Discharging"
    ions = "".join(f'<g class="ion" style="--dx:{-150 if dis else 150}px;animation-delay:{i*.65}s"><circle cx="{430 if dis else 270}" cy="{95+i*38}" r="15" fill="#fff" stroke="#393636" stroke-width="1.5"/><text x="{430 if dis else 270}" y="{99.5+i*38}" text-anchor="middle" font-size="12" fill="#393636">OH⁻</text></g>' for i in range(4))
    html(f"""<svg viewBox="0 0 600 300" style="width:100%" role="img" aria-label="Iron-air cell while {mode.lower()}"><g font-family="IBM Plex Sans,Arial">
    <rect x="30" y="50" width="540" height="210" fill="#F3F3F3"/><rect x="30" y="50" width="{90 if dis else 150}" height="210" fill="#838383"/><rect x="{120 if dis else 180}" y="50" width="{90 if dis else 30}" height="210" fill="#FC4507"/><rect x="490" y="50" width="80" height="210" fill="#D4D4D4"/>
    <line x1="350" y1="50" x2="350" y2="260" stroke="#393636" stroke-dasharray="6 6"/>{ions}
    <text x="{75 if dis else 105}" y="160" text-anchor="middle" font-size="18" font-weight="600" fill="#fff">Iron</text><text x="{165 if dis else 195}" y="160" text-anchor="middle" font-size="{18 if dis else 11}" font-weight="600" fill="#fff">Rust</text>
    <text x="530" y="152" text-anchor="middle" font-size="16" font-weight="600" fill="#393636">Air</text><text x="530" y="174" text-anchor="middle" font-size="14" fill="#393636">O₂ {'in' if dis else 'out'}</text>
    <text x="30" y="36" font-size="15" fill="#393636">Iron electrode (−)</text><text x="570" y="36" text-anchor="end" font-size="15" fill="#393636">Air electrode (+)</text>
    <text x="300" y="286" text-anchor="middle" font-size="15" fill="#393636">{'Iron + oxygen + water → rust + electricity' if dis else 'Rust + electricity → iron + oxygen + water'}</text></g></svg>""")
with b:
    ui.text_table(["", "Iron-air", "Lithium-ion"], [["Hours of storage", "<b>16–100</b> (IronGrid target)", "2–4 typical"], ["Energy returned per cycle", "Lower, to be measured", "High"], ["Footprint", "Larger", "Smaller"],
                  ["Main materials", "Iron, water, air", "Lithium, graphite, copper"], ["Best use", "Overnight and multi-day supply", "Evening peak, fast response"], ["System cost in India", "₹16,000/kWh in the plan, unproven", "About ₹8,000/kWh benchmark"]])
    st.caption("The 16–100 hour range is a development target. No independent test result exists yet. Benchmark: CTUIL, reported by JMK Research, October 2026.")

ui.heading("How the business earns")
html("<div class='cards c3'>" + "".join(f'<div class="card"><h4>{t}</h4><p>{x}</p></div>' for t, x in (
    ("Sell systems", f"Containerised storage sold per kWh. The plan assumes ₹{p['price'][2]:,.0f} per kWh in FY29, in projects of about 10 MWh."),
    ("Install and commission", "Delivered through contract manufacturing and included in the unit cost, which keeps early capex low."),
    ("Service", "Annual service income at 2% of equipment sales in the model. Small now, steadier later."))) + "</div>")
st.write("")
c1, c2 = st.columns([1.2, 1], gap="large")
with c1:
    d = p["deliveries"][2] * 1000 / 1e7
    steps = [("Price and<br>service", r["rev"][2]), ("Make and<br>install", -r["cogs"][2]), ("Sales and<br>warranty", -(r["sm"][2] + r["warranty"][2])), ("People, R&D,<br>other", -(r["emp"][2] + r["rd"][2] + r["other"][2]))]
    f = go.Figure(go.Waterfall(x=[s[0] for s in steps] + ["EBITDA"], y=[s[1] / d for s in steps] + [0], measure=["relative"] * 4 + ["total"], connector_line_color=ui.GREY,
        increasing_marker_color=ui.INK, decreasing_marker_color=ui.MID, totals_marker_color=ui.ORANGE, text=[f"{abs(s[1]/d):,.0f}" for s in steps] + [f"{r['ebitda'][2]/d:,.0f}"], textposition="outside", cliponaxis=False))
    ui.show(ui.style(f, 360, "FY29 economics of one kWh sold, ₹", "₹ per kWh", False))
with c2:
    html("""<div class="t" style="padding-top:18px"><p><b>Target customers:</b> renewable developers with round-the-clock supply contracts, commercial and industrial sites, and utilities testing long-duration storage.</p>
    <p><b>Status:</b> no orders, letters of intent or pilots are signed. The model's volumes are planning assumptions.</p></div>""")
    ui.note("<b>The hard question is price.</b> The plan sells at ₹22,500 per kWh. Lithium systems in India are benchmarked near ₹8,000. IronGrid must show that long duration is worth the gap, or bring cost down sharply.", True)

ui.heading("Who else is doing this")
ui.text_table(["Company", "Technology", "Where they are", "What it means for IronGrid"], [
    ["MEINE Electric, India", "Iron-air, 16–24 h", "₹6.7 cr pre-seed in January 2026. Pilot under way at NTPC Simhadri", "Direct competitor with a head start. IronGrid is not first in India"],
    ["Form Energy, USA", "Iron-air, 100 h", "US$750 mn raised in August 2026. About 80 GWh backlog reported", "Proves demand abroad. Could enter or license into India"],
    ["Ore Energy, Netherlands", "Iron-air, 100 h", "US$43 mn Series A in August 2026", "Building its first factory"],
    ["Sthyr, Arkle, Delectrik, India", "Zinc-air and vanadium flow", "Seed-funded, early pilots", "Competing for the same pilot sites and investors"],
    ["Lithium integrators", "Lithium-ion, 2–4 h", "Winning almost all Indian tenders", "Sets the price IronGrid will be compared with"],
    ["ESS Tech, USA", "Iron flow, up to 20 h", "Ceased operations and filed for liquidation in November 2026", "A warning: cheap materials alone do not make a business"]])

ui.heading("Roadmap: each stage unlocks the next")
html(f"""<div class="cards"><div class="card k"><div class="n">FY27</div><h4>Prove the cell</h4><p>Independent performance and safety tests. No revenue.</p></div>
<div class="card k"><div class="n">FY28</div><h4>First paid pilots</h4><p>{p['deliveries'][1]:.0f} MWh. Revenue begins. Signed scope and payment terms.</p></div>
<div class="card k"><div class="n">FY29</div><h4>Repeat it</h4><p>{p['deliveries'][2]:.0f} MWh, about four projects. Known yield, bill of materials and warranty cost.</p></div>
<div class="card x"><div class="n">FY30–34</div><h4>Scale on orders</h4><p>{p['deliveries'][3]:.0f} to {p['deliveries'][7]:.0f} MWh a year, only against contracts and customer acceptance.</p></div></div>""")
st.caption("Stages are management targets. FY29's jump from 8 to 40 MWh is steep and needs a signed pipeline first.")

ui.heading("Headline numbers")
c = st.columns(5)
for col, (l, x, h) in zip(c, [("FY29 revenue", cr(r["rev"][2]), None), ("FY29 EBITDA", cr(r["ebitda"][2]), None), ("FY29 PAT", cr(r["pat"][2]), "After interest on the credit needed to fund the plan"),
                              ("FY34 revenue", cr(r["rev"][7], 0), None), ("Lowest year-end cash", cr(r["cash"].min()), "Includes proposed equity and hypothetical credit")]): col.metric(l, x, help=h)
c1, c2 = st.columns(2, gap="large")
with c1: ui.show(ui.bars({"Revenue": r["rev"]}, "Revenue", h=300))
with c2: ui.show(ui.bars({"EBITDA": r["ebitda"]}, "EBITDA", h=300, colors=[ui.INK]))
st.caption("Management plan. FY27 is the first model year.")

team = [("Dilshan Singh Manhas", "dilshan"), ("Aviral Jain", "aviral"), ("Trisha Goel", "trisha"), ("Sathvik Sachdeva", "sathvik"), ("Deev Shah", "deev")]
html('<div class="bleed grey" style="margin-top:36px"><div class="in"><div class="hd"><h2>The founding team</h2></div><div class="team">'
     + "".join(f'<div><img src="{img(k + ".jpg")}" alt="{n}"><b>{n}</b><span>Co-founder</span></div>' for n, k in team) + "</div></div></div>")
