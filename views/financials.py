import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core import ui, state
from core.engine import run, frame, IS_SPEC, CF_SPEC, BS_SPEC, DEBT_SPEC, YEARS, dcf, flex
from core.valuation import EV, COMP_COLS, DEAL_COLS, METHODS, SCORECARD, BERKUS, MED_REV, MED_EBITDA, CASES, leverage_compare
from core.ui import cr, pct, mult, note

ui.hero("Financial model", "Three statements, the ₹10 crore round, the credit facility and six ways to value the company.", "field.jpg", small=True)
state.banner()
section = st.segmented_control("Section", ["Projections", "Fundraising", "Valuation"], default="Projections", key="fsec", label_visibility="collapsed") or "Projections"


def projections():
    case = st.segmented_control("Operating case", ["Management plan", "Base case", "Bear case"], default="Management plan", key="fcase",
                                help="Base: 75% of volume, 5% lower price. Bear: 35% of volume, 20% lower price.") or "Management plan"
    r = run(state.case_params(case))
    gap = r["gap"].max()
    c = st.columns(5)
    first = next((y for y, x in zip(YEARS, r["pat"]) if x > 0), "None by FY34")
    for col, (l, x, h) in zip(c, [("FY34 revenue", cr(r["rev"][-1], 0), None), ("FY34 EBITDA margin", pct(r["em"][-1]), "Listed peers in our set earn 9–21%"), ("First profitable year", first, None),
                                  ("Peak credit outstanding", cr(r["debt"].max()), "Hypothetical"), ("Largest cash shortfall", cr(gap) if gap > .005 else "None", "Below the ₹1 cr floor, after proposed equity and hypothetical credit")]):
        col.metric(l, x, help=h)
    if gap > .005: note(f"<b>This case runs out of money.</b> Even with the equity round and credit draws, it is short by up to {cr(gap)}. The company would need to slow spending or raise more.", True)
    t = st.tabs(["Charts", "Income statement", "Cash flow", "Balance sheet", "Debt schedule", "FY29 profit bridge"])
    with t[0]:
        a, b = st.columns(2, gap="large")
        with a:
            ui.show(ui.bars({"Revenue": r["rev"]}, "Revenue"), "c1")
            f = ui.lines({"Gross margin": np.where(r["rev"] > 0, r["gm"] * 100, np.nan)[1:], "EBITDA margin": np.clip(r["em"], -1.5, 1)[1:] * 100}, "Margins from FY28", x=YEARS[1:], y="% of revenue"); ui.show(f, "c2")
            ui.show(ui.bars({"Operating cash flow": r["ocf"], "Capex": -r["capex"]}, "Cash from operations and capex"), "c3")
        with b:
            ui.show(ui.lines({"EBITDA": r["ebitda"], "Profit after tax": r["pat"]}, "EBITDA and profit after tax"), "c4")
            ui.show(ui.bars({"Closing cash": r["cash"], "Credit outstanding": r["debt"]}, "Year-end cash and credit"), "c5")
            ui.show(ui.bars({"Receivables": r["ar"], "Inventory": r["inv"], "Payables": -r["ap"]}, "Working capital tied up", mode="relative", colors=[ui.ORANGE, ui.INK, ui.GREY]), "c6")
        burn = -(r["ocf"] - r["capex"])
        run_ = [f"{max(0, cs) / b_ * 12:.0f} mo" if b_ > 0.05 else "Cash generating" for cs, b_ in zip(r["cash"][:-1], burn[1:])]
        st.markdown("**Cash runway at each year end**, if no more money came in")
        ui.fin_table(pd.DataFrame([run_], index=["Runway into next year"], columns=YEARS[:-1]), first="", fmt=str)
        note("Runway is thin in every early year because the plan spends equity almost as soon as it arrives. Closing the round late, or a slow credit approval, would stop work.")
    with t[1]: ui.fin_table(frame(r, IS_SPEC), ("Total revenue", "Gross profit", "EBITDA", "Profit after tax"))
    with t[2]:
        ui.fin_table(frame(r, CF_SPEC), ("Operating cash flow", "Net change in cash", "Closing cash"))
        st.caption("Equity is the proposed round and credit is hypothetical. Neither has been received.")
    with t[3]:
        ui.fin_table(frame(r, BS_SPEC), ("Total assets", "Total liabilities and equity"))
        st.caption("Balances in every year. Opening founder capital is not included because the amount was not supplied.")
    with t[4]:
        ui.fin_table(frame(r, DEBT_SPEC), ("Closing balance", "Total debt service"))
        ui.fin_table(pd.DataFrame([r["dscr"], r["icr"]], index=["Debt service cover", "EBITDA / interest"], columns=YEARS), first="Times", fmt=lambda x: "–" if np.isnan(x) else f"{x:.1f}x".replace("-", "−"))
    with t[5]:
        i = 2
        steps = [("Revenue", r["rev"][i]), ("Cost of goods", -r["cogs"][i]), ("Employees", -r["emp"][i]), ("R&D", -r["rd"][i]), ("Other fixed", -r["other"][i]), ("Sales, warranty", -(r["sm"][i] + r["warranty"][i])), ("Depreciation", -r["dep"][i]), ("Interest", -r["interest"][i]), ("Tax", -r["tax"][i])]
        f = go.Figure(go.Waterfall(x=[s[0] for s in steps] + ["PAT"], y=[s[1] for s in steps] + [0], measure=["relative"] * len(steps) + ["total"], connector_line_color=ui.GREY, increasing_marker_color=ui.INK, decreasing_marker_color=ui.MID, totals_marker_color=ui.ORANGE,
                                   text=[f"{s[1]:.1f}" for s in steps] + [f"{r['pat'][i]:.1f}"], textposition="outside", cliponaxis=False))
        ui.show(ui.style(f, 400, "FY29: revenue to profit after tax", legend=False), "br")
        note("An earlier version showed FY29 profit of ₹2.5 cr because it left out the interest on the money needed to reach FY29. Once funding is included, <b>FY29 is EBITDA-positive but roughly break-even after tax, and FY30 is the first profitable year.</b>")


def fundraising():
    kind = st.segmented_control("Component", ["Equity: ₹10 crore", "Private credit: ₹50 crore", "Why use both"], default="Equity: ₹10 crore", key="fk") or "Equity: ₹10 crore"
    p = state.active()
    if kind.startswith("Equity"):
        note("<b>Equity being raised.</b> New shares, permanent capital, sold once. ₹10 crore is the lifetime ceiling in this plan. Nothing has been received.")
        a, b = st.columns(2, gap="large")
        amt = a.slider("Raise (₹ crore)", 5.0, 10.0, 10.0, .5)
        st.session_state.setdefault("w_pre", st.session_state.get("pre", 25.0))
        pre = b.slider("Pre-money valuation (₹ crore)", 15.0, 45.0, step=1.0, key="w_pre", help="Changes flow to the cap table and investor returns across the portal")
        st.session_state["pre"] = pre
        post = pre + amt
        c = st.columns(4)
        c[0].metric("Pre-money", cr(pre)); c[1].metric("New equity", cr(amt)); c[2].metric("Post-money", cr(post)); c[3].metric("Sold to new investors", pct(amt / post, 1))
        if pre > 30: note("Above ₹30 crore the price is higher than our evidence supports without an independent prototype result.", True)
        if amt < 9.95: note("The management plan needs the full ₹10 crore in its first year. A smaller raise leaves a cash gap unless spending is cut.", True)
        a, b = st.columns([1, 1.15], gap="large")
        with a:
            st.subheader("Use of proceeds")
            use = [("Cell and stack validation", .30), ("Pilot unit build", .25), ("Independent testing and safety", .12), ("Team", .18), ("Working capital for first pilot", .08), ("Contingency", .07)]
            f = go.Figure(go.Bar(y=[u[0] for u in use][::-1], x=[u[1] * amt for u in use][::-1], orientation="h", marker=dict(color=ui.ORANGE, cornerradius=3), text=[f"₹{u[1]*amt:.1f} cr" for u in use][::-1], textposition="outside", cliponaxis=False, hovertemplate="%{y}: ₹%{x:.2f} cr<extra></extra>"))
            ui.style(f, 320, None, "", False); f.update_xaxes(visible=False); f.update_layout(hovermode="closest", margin=dict(r=70, t=10)); ui.show(f, "use")
            st.caption("Proposed split. Needs supplier quotes and a hiring plan behind it.")
        with b:
            st.subheader("Fully diluted cap table")
            inv, esop = amt / post, .10
            ui.fin_table(pd.DataFrame({"Before round": [1 - esop / (1 - inv), esop / (1 - inv), 0, 0, 1], "After round": [1 - inv - esop, esop, inv, 0, 1]}, index=["Five co-founders, combined", "Employee option pool", "New equity investors", "Private credit lenders", "Total"]), ("Total",), first="Holder", fmt=lambda x: "–" if x == 0 else pct(x, 1))
            st.caption("Illustrative. The split between founders was not supplied. The option pool is created before the round, so founders bear it.")
        st.subheader("Suggested terms and protection for investors")
        ui.text_table(["Term", "Proposal", "Why"], [
            ["Instrument", "Compulsorily convertible preference shares", "Standard for Indian venture rounds"],
            ["Release", "₹6 cr at close, ₹4 cr when an independent lab confirms cell performance", "Investors do not fund the pilot before the chemistry works"],
            ["Liquidation preference", "1x, non-participating", "Money back first in a small sale. It ranks <b>behind</b> any private credit"],
            ["Price protection", "Broad-based weighted average", "Fair adjustment if a later round is cheaper"],
            ["Control over debt", "Investor consent for each credit draw", "The facility could reach 4.5 times the equity raised"],
            ["Information", "Monthly cash report, quarterly technical review, one board seat", "Early warning"]])
        note("If ₹4 crore is released later than the first model year, spending must be phased to match. The annual model shows both amounts in FY27.")
    elif kind.startswith("Private"):
        r = run(p)
        note("<b>Private credit being explored.</b> Borrowed money that must be repaid with interest. It buys no shares. No lender has seen or approved these terms.")
        note(f"<b>Not bankable on cash flow today.</b> Debt service cover stays below 1.0x until FY31, and draws would reach {r['debt'].max()/p['equity'].sum() if p['equity'].sum() else 0:.1f} times the equity raised. Early tranches would need purchase orders, receivables or a guarantee behind them.", True)
        ui.text_table(["Tranche", "When", "Amount", "Structure", "What must be true first"], [
            ["A", "FY28", "₹17 cr", "Venture debt or order-backed loan, supported by the startup credit guarantee (covers up to ₹20 cr per borrower)", "Independent test passed. Signed pilot orders worth at least 1.5 times the draw"],
            ["B", "FY29", "₹20 cr", "Working-capital line against receivables and inventory", "Pilot accepted by customer. 40 MWh order book. Customer advances agreed"],
            ["C", "FY30", "₹8 cr", "Secured term loan for production tooling", "Two quarters of positive EBITDA"],
            ["Undrawn", "Reserve", "₹5 cr", "Headroom within the ₹50 cr ceiling", "Use only for delays, with investor consent"]])
        st.subheader("Test the facility")
        c = st.columns(4)
        total = c[0].slider("Total drawn (₹ crore)", 0.0, 50.0, float(p["draw"].sum()), 1.0); rate = c[1].slider("Interest rate (%)", 8.0, 24.0, float(p["rate"][0] * 100), .5) / 100
        mor = c[2].slider("Repayment holiday (years)", 0, 4, int(p["moratorium"])); ten = c[3].slider("Total term (years)", 5, 10, int(p["tenor"]))
        q = flex(p, debt=total, rate=rate); q["moratorium"], q["tenor"] = mor, ten
        x = run(q)
        c = st.columns(4)
        c[0].metric("Interest to FY34", cr(x["interest"].sum())); c[1].metric("Peak balance", cr(x["debt"].max())); g = x["gap"].max(); c[2].metric("Cash shortfall", cr(g) if g > .005 else "None")
        ok = next((y for y, d in zip(YEARS, x["dscr"]) if not np.isnan(d) and d >= 1.2), "Not by FY34"); c[3].metric("Cover first above 1.2x", ok if total else "No debt")
        a, b = st.columns(2, gap="large")
        with a: ui.show(ui.bars({"Principal": x["repay"], "Interest": x["interest"]}, "What must be paid each year", mode="stack", colors=[ui.INK, ui.ORANGE]), "ds")
        with b:
            d = np.where(np.isnan(x["dscr"]), np.nan, np.clip(x["dscr"], -3, 8))
            f = ui.bars({"Cover": d}, "Debt service cover, times (capped at 8x)", y="Times"); f.add_hline(y=1.2, line_dash="dash", line_color=ui.INK, annotation_text="1.2x lender minimum", annotation_position="top left"); ui.show(f, "dc")
        ui.fin_table(frame(x, DEBT_SPEC), ("Closing balance", "Total debt service"))
        st.caption("Cover = (EBITDA − tax − working capital − capex) ÷ (principal + interest). Each draw has its own repayment holiday, then equal instalments. The 14% rate is a planning assumption.")
    else:
        L = leverage_compare(p, state.valuation(p)["pre"]); A, B = L["credit"], L["equity"]
        up = A["eps"] / B["eps"] - 1 if B["eps"] > 0 else np.nan
        note(f"On the management plan, using credit instead of selling more shares lifts FY34 profit per share by <b>{pct(up)}</b> and keeps founders at {pct(A['founders'])} instead of {pct(B['founders'])}.")
        ui.fin_table(pd.DataFrame({"₹10 cr equity + credit": [cr(A["equity"]), cr(A["debt"]), cr(A["pat"]), f"{A['shares']:.0f}", f"{A['eps']:.2f}", pct(A["founders"])], "Equity only": [cr(B["equity"]), "None", cr(B["pat"]), f"{B['shares']:.0f}", f"{B['eps']:.2f}", pct(B["founders"])]},
            index=["Equity sold", "Credit drawn", "FY34 profit after tax", "Shares (100 before round)", "FY34 profit per share unit, ₹ crore", "Existing holders after funding"]), first="Same plan, two ways to fund it", fmt=str)
        base = run(flex(p, **CASES["Base"])); bear = run(flex(p, **CASES["Bear"]))
        note(f"<b>Leverage cuts both ways.</b> In the Base case the same facility still leaves a {cr(base['gap'].max())} shortfall. In the Bear case FY34 debt net of cash is {cr(bear['debt'][-1] - bear['cash'][-1])}, more than the business is worth, and equity is wiped out. Credit should follow orders, never lead them.", True)


def valuation():
    p = state.active(); v = state.valuation(p); C = v["cases"]
    m = st.segmented_control("Method", ["Reconciliation", "DCF", "VC method", "Exit multiples", "First Chicago", "Comparable companies", "Precedent transactions", "Other methods"], default="Reconciliation", key="vm") or "Reconciliation"
    if m not in ("Reconciliation", "Comparable companies", "Precedent transactions"):
        st.caption("Bull is the management plan delivered in full. Base takes 75% of its volume at a 5% lower price. Bear takes 35% at a 20% lower price.")
    if m == "Reconciliation":
        c = st.columns(5)
        for col, (l, x) in zip(c, [("Weighted result, pre-money", cr(v["weighted"])), ("Recommended pre-money", cr(v["pre"], 0)), ("Raise", cr(v["raise_amt"], 0)), ("Post-money", cr(v["post"], 0)), ("New investors own", pct(v["stake"], 1))]): col.metric(l, x)
        f = go.Figure()
        for i, (k, n) in enumerate(METHODS.items()):
            mid = v["table"][k][1]; lo, hi = min(v["table"][k]), max(v["table"][k]); f.add_scatter(x=[lo, hi], y=[n, n], mode="lines", line=dict(color=ui.GREY, width=14), hoverinfo="skip", showlegend=False)
            f.add_scatter(x=[mid], y=[n], mode="markers+text", marker=dict(color=ui.INK, size=13, line=dict(color="white", width=2)), text=[f"{mid:.0f}"], textposition="top center", hovertemplate=f"{n}<br>Low {lo:.1f} · Base {mid:.1f} · High {hi:.1f}<extra></extra>", showlegend=False)
        f.add_vline(x=v["pre"], line_color=ui.ORANGE, line_width=2.5, annotation_text=f"Recommended {v['pre']:.0f}", annotation_font_color=ui.INK, annotation_position="top")
        ui.style(f, 400, "Pre-money value by method, ₹ crore (bar: low to high, dot: Base)", "", False); f.update_layout(hovermode="closest"); f.update_yaxes(autorange="reversed"); ui.show(f, "ff")
        W = v["weights"]
        why = {"DCF": "Low. Terminal value is most of the answer, and the plan is unproven", "VC": "Solid. This is how seed investors price a round", "FC": "High. It is the only exit method that counts failure. Base shows the probability-weighted result", "CCA": "Very low. Peers are mature or lithium-based", "PTA": "Highest. Real prices for the closest companies at the closest stage", "OTH": "Low. Sense-check. Bear is Berkus, Base is Scorecard, Bull is risk-adjusted NPV"}
        ui.text_table(["Method", "Bear", "Base", "Bull", "Weight", "Why this weight"], [[METHODS[k], *(f"{x:.1f}" if x else "Nil" for x in v["table"][k]), pct(W[k]), why[k]] for k in METHODS] + [["<b>Weighted Base</b>", "", f"<b>{v['weighted']:.1f}</b>", "", "100%", "Rounded to ₹25 cr for the proposal"]])
        a, b = st.columns(2, gap="large")
        with a:
            st.subheader("What we recommend")
            ui.text_table(["Item", "Value"], [["Fair range today", "₹20–30 cr pre-money"], ["Proposed round", f"{cr(v['raise_amt'],0)} at {cr(v['pre'],0)} pre-money"], ["Post-money", cr(v["post"], 0)], ["Dilution", pct(v["stake"], 1)], ["Upper limit", "₹30 cr, only with independent prototype data"], ["Next round, hypothetical", f"{cr(2*v['post'],0)} pre-money would double this round's price. Not part of the ₹10 cr plan"]])
        with b:
            st.subheader("What investors could earn")
            ui.text_table(["Case", "Probability", "Money multiple", "Annual return"], [[n, pct(x["prob"]), f"{x['moic']:.1f}x", "Total loss" if x["moic"] == 0 else pct(x["irr"])] for n, x in C.items()] + [["<b>Weighted</b>", "100%", f"<b>{v['moic']:.1f}x</b>", ""]])
            st.caption("Seven-year hold to FY34, after 25% later dilution. Estimates, not promises. The weighted figure is carried by the good outcomes.")
        note("<b>Downside protection.</b> Staged release, 1x liquidation preference, investor consent on each credit draw. In the Bear case lenders are owed more than the business is worth, so the preference pays nothing. The real protection is stopping at the validation gate.", True)
        note("This is a model output, not a registered valuer's report. Indian company and tax law may require one before shares are issued.")
    elif m == "DCF":
        case = st.segmented_control("Case", list(C), default="Bull", key="dcase") or "Bull"; x = C[case]; d = x["dcf"]; r = x["run"]; I = v["inputs"]
        c = st.columns(5)
        for col, (l, y) in zip(c, [("Forecast years, PV", cr(d["sum_pv"])), ("Terminal value, PV", cr(d["pv_tv"])), ("Enterprise value", cr(d["ev"])), ("Net debt today", "None recorded"), ("Equity value", cr(max(0, d["ev"])))]): col.metric(l, y)
        ui.fin_table(pd.DataFrame([r["ebit"], -r["ebit_tax"], r["dep"], -r["capex"], r["d_nwc"], r["fcff"], d["pv"]], index=["EBIT", "Tax on EBIT", "Depreciation", "Capex", "Working capital", "Free cash flow to the firm", "Present value"], columns=YEARS), ("Free cash flow to the firm",))
        a, b = st.columns([1, 1.2], gap="large")
        with a:
            st.subheader("Discount rate build-up")
            ui.text_table(["Item", "Value"], [["Risk-free rate", "6.8%"], ["Beta × India equity risk premium", "1.6 × 7.5%"], ["Size and illiquidity", "3.0%"], ["Concept-stage premium", "8.0%"], ["<b>Cost of equity</b>", "<b>29.8%</b>"], ["Cost of debt after tax", "10.5% (14% before tax)"], ["Target debt share", "25%"], ["<b>WACC in use</b>", f"<b>{pct(I['wacc'],1)}</b>"], ["Terminal growth in use", pct(I["g"], 1)]])
        with b:
            ws, gs = [.20, .225, .25, .275, .30, .35], [.02, .03, .04, .05, .06]
            Z = [[max(0, dcf(r["fcff"], w, g)["ev"]) for g in gs] for w in ws]
            f = go.Figure(go.Heatmap(z=Z, x=[pct(g) for g in gs], y=[pct(w, 1) for w in ws], colorscale=[[0, "#FFF1EB"], [1, ui.ORANGE]], text=[[f"{q:.0f}" for q in row] for row in Z], texttemplate="%{text}", showscale=False, xgap=2, ygap=2, hovertemplate="WACC %{y}, growth %{x}: ₹%{z:.1f} cr<extra></extra>"))
            ui.style(f, 400, "Equity value: WACC against terminal growth, ₹ crore", "WACC", False); f.update_layout(hovermode="closest"); f.update_xaxes(title="Terminal growth", type="category"); f.update_yaxes(type="category", autorange="reversed"); ui.show(f, "dh")
        vols, prs = [.5, .6, .7, .8, .9, 1.0], [.85, .90, .95, 1.0, 1.05]
        Z = [[max(0, dcf(run(flex(p, volume=vv, price=pp))["fcff"], I["wacc"], I["g"])["ev"]) for pp in prs] for vv in vols]
        f = go.Figure(go.Heatmap(z=Z, x=[pct(q) for q in prs], y=[pct(q) for q in vols], colorscale=[[0, "#FFF1EB"], [1, ui.ORANGE]], text=[["Nil" if q == 0 else f"{q:.0f}" for q in row] for row in Z], texttemplate="%{text}", showscale=False, xgap=2, ygap=2))
        ui.style(f, 360, "The same DCF if volume or price falls short of plan, ₹ crore", "Volume, % of plan", False); f.update_layout(hovermode="closest"); f.update_xaxes(title="Price, % of plan", type="category"); f.update_yaxes(type="category"); ui.show(f, "dh2")
        note("A DCF assumes the business survives to earn these cash flows. That is why it carries only a 10% weight. Future cash and debt are not netted against today's value.")
    elif m in ("VC method", "Exit multiples"):
        if m == "VC method":
            ui.fin_table(pd.DataFrame({n: [cr(x["run"]["rev"][-1], 0), cr(x["run"]["ebitda"][-1], 0), cr(x["exit"]["ev"], 0), cr(x["net_debt"][-1], 0), cr(x["exit"]["equity"], 0), pct(v["inputs"]["irr"]), "7 years", pct(v["inputs"]["retention"]), cr(x["vc_post"]), cr(x["vc_pre"]) if x["vc_pre"] > 0 else "Nil", f"{x['moic']:.1f}x", "Total loss" if x["moic"] == 0 else pct(x["irr"])] for n, x in C.items()},
                index=["FY34 revenue", "FY34 EBITDA", "Exit enterprise value", "Net debt (negative is cash)", "Exit equity value", "Return investors require", "Holding period", "Kept after later dilution", "Value today, post-money", "Implied pre-money", "Investor multiple at proposed price", "Investor annual return at proposed price"]), ("Exit equity value", "Implied pre-money"), first="FY34 exit", fmt=str)
            irrs = [.35, .40, .45, .50, .55, .60, .70]
            f = ui.lines({n: [max(0, C[n]["exit"]["equity"] / (1 + i) ** 7 * v["inputs"]["retention"] - v["raise_amt"]) for i in irrs] for n in ("Bull", "Base")}, "Implied pre-money at different required returns", x=[pct(i) for i in irrs], colors=[ui.INK, ui.ORANGE]); f.update_xaxes(title="Required annual return"); ui.show(f, "vi")
            note("FY34 is the exit year because it is the last year modelled and gives a seven-year hold. A 50% required return is typical of seed-stage hardware and is a judgement.")
        else:
            ui.fin_table(pd.DataFrame({n: [mult(x["x_rev"]), mult(x["x_ebitda"]), cr(x["exit"]["by_rev"], 0), cr(x["exit"]["by_ebitda"], 0), cr(x["exit"]["ev"], 0), cr(x["exit"]["equity"], 0)] for n, x in C.items()}, index=["EV / Revenue", "EV / EBITDA", "Enterprise value by revenue", "Enterprise value by EBITDA", "Used: the lower of the two", "Equity value after net debt"]), ("Used: the lower of the two",), first="FY34 exit", fmt=str)
            xs, es = [.5, .75, 1.0, 1.25, 1.5, 2.0, 3.0], ["Base", "Bull"]
            f = ui.bars({n: [max(0, min(C[n]["run"]["rev"][-1] * q, 1e9) - C[n]["net_debt"][-1]) for q in xs] for n in es}, "Exit equity at different EV / Revenue multiples", x=[f"{q}x" for q in xs], colors=[ui.ORANGE, ui.INK]); ui.show(f, "em")
            note(f"An earlier version used 3.0x revenue and 12x EBITDA without a source. Listed peers trade at a median of {MED_REV:.2f}x and {MED_EBITDA:.1f}x. The Base case takes 35% off those.")
    elif m == "First Chicago":
        a, b, c = st.columns(3)
        pb = a.slider("Bear probability (%)", 0, 100, 45); pm = b.slider("Base probability (%)", 0, 100 - pb, min(40, 100 - pb)) if pb < 100 else 0; pu = 100 - pb - pm; c.metric("Bull probability (fills to 100%)", f"{pu}%")
        lv = state.levers() if state.is_live() else state.default_levers()
        from core.valuation import value_all
        w = value_all(p, **{**state.val_inputs(lv), "probs": (pb / 100, pm / 100, pu / 100)}); D = w["cases"]
        ui.fin_table(pd.DataFrame({n: [pct(x["prob"]), cr(x["run"]["rev"][-1], 0), cr(x["run"]["ebitda"][-1], 0), pct(x["run"]["em"][-1]), cr(x["exit"]["ev"], 0), cr(x["exit"]["equity"], 0), f"{x['moic']:.1f}x", cr(x["fc_post"])] for n, x in D.items()}, index=["Probability", "FY34 revenue", "FY34 EBITDA", "EBITDA margin", "Exit enterprise value", "Exit equity value", "Investor multiple", "Value today, post-money"]), ("Value today, post-money",), first="Case", fmt=str)
        c = st.columns(3); c[0].metric("Weighted post-money", cr(w["fc_post"])); c[1].metric("Less new money", cr(w["raise_amt"])); c[2].metric("Implied pre-money", cr(max(0, w["fc_pre"])))
        ui.show(ui.bars({"Contribution": [x["fc_post"] * x["prob"] for x in D.values()]}, "What each case adds to today's value", x=list(D), h=300), "fc")
        note("The discount rate is 40%, lower than the VC method's 50%, because failure is already counted in the probabilities.")
    elif m == "Comparable companies":
        T = pd.DataFrame(EV["comps"], columns=COMP_COLS)
        ui.text_table(["Company", "Business and technology", "Scale", "Market cap", "EV", "EV/Revenue", "EV/EBITDA", "Growth", "EBITDA margin", "Source"], [[f"<b>{x[0]}</b><br>{x[1]}", f"{x[2]}. {x[3]}", x[4], f"₹{x[5]:,.0f} cr", f"₹{x[6]:,.0f} cr", mult(x[7]), mult(x[8]) if x[8] else "n.m.", x[9], pct(x[10], 1) if x[10] else "n.m.", f'<a href="{x[12]}" target="_blank">{x[11]}</a>'] for x in EV["comps"]])
        st.caption("n.m.: not meaningful, because EBITDA is negative or distorted. Growth marked “not captured” was not in the sources we checked.")
        a, b = st.columns([1.2, 1], gap="large")
        with a:
            s = T.sort_values("EV/Revenue"); f = go.Figure(go.Bar(y=s["Company"], x=s["EV/Revenue"], orientation="h", marker=dict(color=ui.INK, cornerradius=3), text=[f"{q:.2f}x" for q in s["EV/Revenue"]], textposition="outside", cliponaxis=False))
            f.add_vline(x=v["adj"][0], line_color=ui.ORANGE, line_width=2.5, annotation_text=f"IronGrid Base {v['adj'][0]:.2f}x", annotation_position="bottom right"); ui.style(f, 340, "EV / Revenue, December 2026", "", False); f.update_layout(hovermode="closest"); f.update_xaxes(visible=False); ui.show(f, "cc")
        with b:
            st.subheader("How we adjust")
            ui.fin_table(pd.DataFrame([[MED_REV, MED_EBITDA], [-.15, -.15], [-.12, -.12], [-.08, -.08], [v["adj"][0], v["adj"][1]]], index=["Peer median", "Smaller, single product", "Unproven iron-air technology", "Private, hard to sell", "Used for IronGrid"], columns=["EV/Revenue", "EV/EBITDA"]), ("Used for IronGrid",), first="", fmt=lambda x: mult(x) if x > 0 else pct(x))
        ui.text_table(["Case", "FY30 revenue", "Multiple", "Net debt FY30", "Implied pre-money today"], [[n, cr(x["run"]["rev"][3]), mult(x["x_rev"]), cr(x["net_debt"][3]), cr(x["cca_pre"]) if x["cca_pre"] > 0 else "Nil"] for n, x in C.items()])
        note("Applied to FY30, the first year of scale, and discounted four years at 50%. ESS Tech, the closest listed technology, went into liquidation in November 2026 and is left out of the median. Including failed peers would lower it. US dollars converted at ₹95.5.")
    elif m == "Precedent transactions":
        T = pd.DataFrame(EV["deals"], columns=DEAL_COLS); T["Used"] = T["Used"].map({1: "Yes", 0: "Context only"}); T["Equity value (₹ cr)"] = T["Equity value (₹ cr)"].astype(float)
        ui.text_table(["Target", "Acquirer or investor", "Date and type", "Deal value", "Equity or enterprise value", "Why it happened", "Source"], [[f"<b>{x[0]}</b>" + ("<br><span class='tag'>In range</span>" if x[10] else ""), x[1], f"{x[2]}<br>{x[3]}", x[4], (f"₹{x[5]:.1f} cr. " if x[5] else "") + x[6], x[8], x[9]] for x in EV["deals"]])
        st.caption("Revenue multiples are undisclosed or not meaningful for every deal here. Deals without the tag are context only and do not enter the range.")
        u = T[T["Used"] == "Yes"].sort_values("Equity value (₹ cr)")
        f = go.Figure(go.Bar(y=u["Target"], x=u["Equity value (₹ cr)"], orientation="h", marker=dict(color=ui.INK, cornerradius=3), text=[f"₹{q:.0f} cr" for q in u["Equity value (₹ cr)"]], textposition="outside", cliponaxis=False)); f.add_vline(x=v["post"], line_color=ui.ORANGE, line_width=2.5, annotation_text=f"IronGrid proposed {v['post']:.0f}", annotation_position="bottom right")
        ui.style(f, 320, "Equity value after early rounds, Indian new-chemistry storage companies", "", False); f.update_layout(hovermode="closest"); f.update_xaxes(visible=False); ui.show(f, "pt")
        t = v["table"]["PTA"]; q = v["quart"]
        ui.text_table(["", "Lower quarter", "Median", "Upper quarter"], [["Peer value after round", *(cr(q[n]) for n in q)], ["Less 15%: peers had lab prototypes", *(cr(q[n] * .85) for n in q)], ["<b>IronGrid pre-money, less the raise</b>", *(f"<b>{cr(x)}</b>" for x in t)]])
        note("Five rounds is a small sample. Tracxn does not say whether values are before or after the round; we treat them as after. Undisclosed values are marked, never estimated. Source for Indian rounds: Tracxn, December 2026.")
    else:
        a, b = st.columns(2, gap="large")
        with a:
            st.subheader(f"Scorecard: {cr(v['scorecard'])}"); ui.text_table(["Factor", "Weight", "Score", "Basis"], [[n, pct(w), pct(s), t] for n, w, s, t in SCORECARD])
        with b:
            st.subheader(f"Berkus: {cr(v['berkus'])}"); ui.text_table(["Factor", "Max, ₹ cr", "Credit", "Basis"], [[n, x, pct(s), t] for n, x, s, t in BERKUS])
        st.subheader("Risk-adjusted net present value"); g = v["inputs"]["gates"]
        ui.text_table(["Case", "DCF if it works", "After stage risk"], [[n, cr(x["dcf"]["ev"]), cr(x["rnpv"])] for n, x in C.items()])
        st.caption(f"Chance of passing each gate: prototype {pct(g[0])}, paid pilot {pct(g[1])}, commercial scale {pct(g[2])}. Together {pct(v['cum'][-1])}. Judgements.")
        ui.text_table(["Method", "Fit for IronGrid today", "Why"], [["Scorecard", "Useful", "Built for companies with no revenue. Compares with real seed prices"], ["Berkus", "Useful as a floor", "Credits only what exists now. Shows how much rests on the prototype"], ["Risk-adjusted NPV", "Useful", "Prices the technical gates directly"], ["Replacement cost", "Not used", "No record of what has been spent"], ["Asset-based", "Not used", "No asset register or opening balance sheet"]])


{"Projections": projections, "Fundraising": fundraising, "Valuation": valuation}[section]()
