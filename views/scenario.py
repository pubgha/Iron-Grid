import numpy as np
import plotly.graph_objects as go
import streamlit as st
from core import ui, state
from core.engine import run, flex, credit_needed, YEARS
from core.valuation import value_all
from core.ui import cr, pct, note

ui.hero("Scenarios", "Move any driver. Statements, cash, credit cover and valuation all respond.", "factory.jpg", small=True)
D = state.default_levers(); lv = state.levers()
PRE = {"Management plan": {}, "Base case": dict(volume=30.0, price=21375, fixed=90), "Bear case": dict(volume=14.0, price=18000, fixed=60), "Lithium-level price": dict(price=8000), "No private credit": dict(debt=0.0), "Half the growth": dict(growth=-30)}


def preset(n):
    x = {**D, **PRE[n]}; st.session_state.lv = x
    for k, v in x.items(): st.session_state["w_" + k] = v


c = st.columns(len(PRE))
for col, n in zip(c, PRE): col.button(n, on_click=preset, args=(n,), width="stretch")
SPEC = [("Operations", [("price", "FY29 selling price (₹/kWh)", 6000, 27000, 125), ("volume", "FY29 capacity delivered (MWh)", 5.0, 80.0, 1.0), ("cost", "FY29 manufacturing cost (₹/kWh)", 4000, 22000, 250), ("margin", "Gross margin adjustment (points)", -15.0, 15.0, .5), ("growth", "Yearly growth adjustment from FY30 (points)", -60, 30, 5), ("fixed", "Fixed costs (% of plan)", 50, 150, 5)]),
        ("Funding", [("equity", "Equity raised (₹ crore)", 0.0, 10.0, .5), ("debt", "Credit drawn (₹ crore)", 0.0, 50.0, 1.0), ("rate", "Interest rate (%)", 8.0, 24.0, .5)]),
        ("Valuation", [("wacc", "WACC (%)", 15.0, 45.0, .5), ("g", "Terminal growth (%)", 0.0, 7.0, .5), ("x_rev", "Exit EV / Revenue, Base (x)", .3, 3.0, .02), ("x_ebitda", "Exit EV / EBITDA, Base (x)", 2.0, 15.0, .1)])]
L, R = st.columns([1, 2.1], gap="large")
with L:
    st.session_state.setdefault("w_live", st.session_state.get("live", False))
    st.session_state.live = st.toggle("Use this scenario on every page", key="w_live")
    for title, items in SPEC:
        st.subheader(title)
        for k, lab, lo, hi, step in items:
            st.session_state.setdefault("w_" + k, type(step)(lv[k]) if isinstance(step, float) else int(lv[k]))
            lv[k] = st.slider(lab, lo, hi, step=step, key="w_" + k, format="%d" if isinstance(step, int) else "%.0f" if step == 1.0 else "%.2f" if step < .1 else "%.1f")
    st.caption("Price, capacity and cost changes carry through every year in proportion.")
p0, p = state.plan(), state.apply(lv)
r0, r = run(p0), run(p); v0, v = value_all(p0, **state.val_inputs(D)), value_all(p, **state.val_inputs(lv))
dl = lambda a, b, f: None if abs(a - b) < 1e-6 else f(a - b)
with R:
    sg = lambda x: ("+" if x > 0 else "-") + f"₹{abs(x):,.1f} cr"
    first = lambda q: next((y for y, x in zip(YEARS, q["pat"]) if x > 0), "None")
    c = st.columns(4)
    c[0].metric("FY29 EBITDA", cr(r["ebitda"][2]), dl(r["ebitda"][2], r0["ebitda"][2], sg)); c[1].metric("FY34 revenue", cr(r["rev"][-1], 0), dl(r["rev"][-1], r0["rev"][-1], sg)); c[2].metric("FY34 PAT", cr(r["pat"][-1], 0), dl(r["pat"][-1], r0["pat"][-1], sg)); c[3].metric("First profitable year", first(r))
    c = st.columns(4)
    c[0].metric("Weighted pre-money", cr(v["weighted"]), dl(v["weighted"], v0["weighted"], sg)); c[1].metric("DCF, this scenario", cr(max(0, v["table"]["DCF"][2])), dl(v["table"]["DCF"][2], v0["table"]["DCF"][2], sg))
    g = r["gap"].max(); c[2].metric("Largest cash shortfall", cr(g) if g > .005 else "None"); c[3].metric("Base multiple", f"{v['cases']['Base']['moic']:.1f}x", dl(v["cases"]["Base"]["moic"], v0["cases"]["Base"]["moic"], lambda x: f"{x:+.1f}x"))
    if r["gp"][2] < 0: note("<b>Every kWh loses money.</b> The price is below the cost of making it. No amount of funding fixes this; cost per kWh has to fall first.", True)
    elif g > .005:
        n = credit_needed(p); msg = f"About {cr(n)} of credit, on the same schedule, would cover it." + (" That is above the ₹50 crore ceiling." if n > 50 else "") if np.isfinite(n) else "More credit on the same schedule does not fix it, because repayments start before cash arrives."
        note(f"<b>Short of cash by up to {cr(g)}.</b> {msg} The valuation treats the gap as debt someone provides, so read it with care.", True)
    else: note("Cash stays above the ₹1 crore floor in every year of this scenario, if the equity and credit are actually secured.")
    a, b = st.columns(2, gap="medium")
    two = [ui.ORANGE, ui.MID]
    with a:
        ui.show(ui.lines({"This scenario": r["rev"], "Management plan": r0["rev"]}, "Revenue", colors=two, h=300), "s1"); ui.show(ui.lines({"This scenario": r["cash"], "Management plan": r0["cash"]}, "Year-end cash", colors=two, h=300), "s2")
    with b:
        ui.show(ui.lines({"This scenario": r["ebitda"], "Management plan": r0["ebitda"]}, "EBITDA", colors=two, h=300), "s3")
        d = np.clip(r["dscr"], -3, 8); f = ui.bars({"Cover": d}, "Debt service cover, times", y="Times", h=300); f.add_hline(y=1.2, line_dash="dash", line_color=ui.INK); ui.show(f, "s4")

with R:
    st.caption("The weighted pre-money applies the Bear, Base and Bull haircuts to the plan you set here. Precedent rounds and the scorecard, 40% of the weight, are market evidence and do not move with the sliders.")
    st.subheader("What moves the answer most")
    c1, c2 = st.columns([1, 1.15], gap="medium")
with c1:
    T = [(n, value_all(flex(p, **{k: lo}), **state.val_inputs(lv))["weighted"], value_all(flex(p, **{k: hi}), **state.val_inputs(lv))["weighted"]) for n, k, lo, hi in (("Price −10% / +10%", "price", .9, 1.1), ("Unit cost +10% / −10%", "cost", 1.1, .9), ("Volume −10% / +10%", "volume", .9, 1.1), ("Fixed cost +10% / −10%", "fixed", 1.1, .9), ("Capex +10% / −10%", "capex", 1.1, .9))]
    T.sort(key=lambda x: abs(x[2] - x[1])); f = go.Figure()
    f.add_bar(y=[t[0] for t in T], x=[t[1] - v["weighted"] for t in T], orientation="h", marker=dict(color=ui.MID, cornerradius=3), name="Worse", hovertemplate="%{x:+.1f}<extra></extra>"); f.add_bar(y=[t[0] for t in T], x=[t[2] - v["weighted"] for t in T], orientation="h", marker=dict(color=ui.ORANGE, cornerradius=3), name="Better", hovertemplate="%{x:+.1f}<extra></extra>")
    ui.style(f, 380, f"Change in weighted pre-money from {cr(v['weighted'])}", ""); f.update_layout(barmode="overlay", hovermode="closest"); f.update_xaxes(title="₹ crore", zeroline=True, zerolinecolor=ui.INK); ui.show(f, "to")
with c2:
    vol, cost = [20, 30, 40, 50, 60, 70], [10000, 12000, 14000, 16000, 18000, 20000]
    b0 = r["dep"][2] + r["interest"][2]; fx = p["emp"][2] + p["rd"][2] + p["other"][2]; pc = p["sm"][2] + p["warranty"][2]
    def pat(vv, cc):
        rv = vv * 1000 * p["price"][2] / 1e7 * 1.02; x = rv * (1 - pc) - vv * 1000 * cc / 1e7 - fx - b0; return x - max(0, x) * p["tax"][2]
    Z = [[pat(a_, b_) for b_ in cost] for a_ in vol]; m = max(abs(np.min(Z)), abs(np.max(Z)))
    f = go.Figure(go.Heatmap(z=Z, x=[f"{q//1000}k" for q in cost], y=[f"{q} MWh" for q in vol], zmin=-m, zmax=m, colorscale=[[0, "#8C8888"], [.5, "#FAFAFA"], [1, ui.ORANGE]], text=[[f"{q:.1f}" for q in row] for row in Z], texttemplate="%{text}", showscale=False, xgap=2, ygap=2))
    ui.style(f, 380, "FY29 profit after tax, ₹ crore", "", False); f.update_layout(hovermode="closest"); f.update_xaxes(title="Unit cost, ₹ per kWh", type="category"); f.update_yaxes(type="category"); ui.show(f, "h2")
