"""IronGrid financial engine.

Reads the Assumptions sheet of the integrated workbook and rebuilds the three
statements, debt schedule and valuation in Python, so the portal can flex every
driver live. At default settings it must equal the workbook (see tests/).
All values are in Rs crore unless a name says otherwise.
"""
from __future__ import annotations
from copy import deepcopy
from io import BytesIO
import numpy as np
import pandas as pd

YEARS = [f"FY{y}" for y in range(27, 35)]
N = len(YEARS)
SERVICE_RATE = 0.02

# ---------------------------------------------------------------- inputs
ROWS = dict(deliveries=5, price=6, unit_cost=7, emp=8, rd=9, other=10, sm=11, warranty=12,
            capex=13, ar_days=14, inv_days=15, ap_days=16, life=17, tax=18, equity=19,
            draw=20, rate=21, min_cash=22)


def load_assumptions(blob: bytes) -> dict:
    a = pd.read_excel(BytesIO(blob), sheet_name="Assumptions", header=None)

    def row(r):
        return pd.to_numeric(a.iloc[r - 1, 2:10], errors="coerce").fillna(0).to_numpy(float)

    def cell(r, default):
        try:
            v = float(a.iloc[r - 1, 1])
            return default if np.isnan(v) else v
        except (ValueError, TypeError, IndexError):
            return default

    p = {k: row(r) for k, r in ROWS.items()}
    p["wacc"] = float(row(23)[0])
    p["g"] = float(row(24)[0])
    p["debt_cap"] = cell(31, 50.0)
    p["equity_cap"] = cell(32, 10.0)
    p["moratorium"] = int(cell(33, 2))
    p["tenor"] = int(cell(34, 7))
    return p


# ---------------------------------------------------------------- statements
def run(p: dict) -> dict:
    """Integrated income statement, cash flow, balance sheet and debt schedule."""
    d, price, uc = p["deliveries"], p["price"], p["unit_cost"]
    equip = d * 1000 * price / 1e7
    service = equip * SERVICE_RATE
    rev = equip + service
    cogs = d * 1000 * uc / 1e7
    gp = rev - cogs
    sm, war = rev * p["sm"], rev * p["warranty"]
    ebitda = gp - p["emp"] - p["rd"] - p["other"] - sm - war
    gross_fa = np.cumsum(p["capex"])
    dep = gross_fa / p["life"]
    acc_dep = np.cumsum(dep)
    ebit = ebitda - dep

    m, n = p["moratorium"], p["tenor"]
    draw = np.zeros(N)
    for i in range(N):                                   # cumulative cap on the facility
        draw[i] = min(p["draw"][i], max(0.0, p["debt_cap"] - draw[:i].sum()))
    repay = np.zeros(N)
    for k in range(N):                                   # each tranche: m years' holiday, then equal instalments
        for j in range(k + m, min(N, k + n)):
            repay[j] += draw[k] / (n - m)
    close = np.cumsum(draw - repay)
    opening = np.concatenate([[0.0], close[:-1]])
    interest = (opening + close) / 2 * p["rate"]

    pbt = ebit - interest
    tax = np.maximum(0, pbt) * p["tax"]
    pat = pbt - tax

    ar, inv, ap = rev * p["ar_days"] / 365, cogs * p["inv_days"] / 365, cogs * p["ap_days"] / 365
    nwc = ar + inv - ap
    d_nwc = -np.diff(np.concatenate([[0.0], nwc]))
    ocf = pat + dep + d_nwc
    net = ocf - p["capex"] + p["equity"] + draw - repay
    cash = np.cumsum(net)
    gap = np.maximum(0, p["min_cash"] - cash)

    share_cap = np.cumsum(p["equity"])
    retained = np.cumsum(pat)
    assets = cash + ar + inv + gross_fa - acc_dep
    liab = ap + close + share_cap + retained

    ebit_tax = np.maximum(0, ebit) * p["tax"]
    fcff = ebit - ebit_tax + dep - p["capex"] + d_nwc
    cfads = ebitda - tax + d_nwc - p["capex"]
    service_debt = repay + interest
    with np.errstate(divide="ignore", invalid="ignore"):
        dscr = np.where(service_debt > 1e-9, cfads / service_debt, np.nan)
        icr = np.where(interest > 1e-9, ebitda / interest, np.nan)
        gm = np.where(rev > 0, gp / rev, 0.0)
        em = np.where(rev > 0, ebitda / rev, np.nan)
    return dict(deliveries=d, price=price, equip=equip, service=service, rev=rev, cogs=cogs, gp=gp, gm=gm,
                emp=p["emp"], rd=p["rd"], other=p["other"], sm=sm, warranty=war, ebitda=ebitda, em=em, dep=dep,
                ebit=ebit, interest=interest, pbt=pbt, tax=tax, pat=pat, ar=ar, inv=inv, ap=ap, nwc=nwc,
                d_nwc=d_nwc, ocf=ocf, capex=p["capex"], equity=p["equity"], draw=draw, repay=repay, net=net,
                cash=cash, opening_cash=cash - net, gap=gap, gross_fa=gross_fa, acc_dep=acc_dep,
                net_fa=gross_fa - acc_dep, assets=assets, liab=liab, check=assets - liab, debt=close,
                opening_debt=opening, share_cap=share_cap, retained=retained, fcff=fcff, ebit_tax=ebit_tax,
                cfads=cfads, debt_service=service_debt, dscr=dscr, icr=icr)


def frame(r: dict, spec: list[tuple[str, str, int]]) -> pd.DataFrame:
    """spec = (label, key, sign) -> statement table with years as columns."""
    return pd.DataFrame({y: [r[k][i] * s for _, k, s in spec] for i, y in enumerate(YEARS)},
                        index=[l for l, _, _ in spec])


IS_SPEC = [("Equipment revenue", "equip", 1), ("Service revenue", "service", 1), ("Total revenue", "rev", 1),
           ("Cost of goods sold", "cogs", -1), ("Gross profit", "gp", 1), ("Employee cost", "emp", -1),
           ("R&D and validation", "rd", -1), ("Other fixed operating cost", "other", -1),
           ("Sales and marketing", "sm", -1), ("Warranty reserve", "warranty", -1), ("EBITDA", "ebitda", 1),
           ("Depreciation", "dep", -1), ("EBIT", "ebit", 1), ("Interest expense", "interest", -1),
           ("Profit before tax", "pbt", 1), ("Tax", "tax", -1), ("Profit after tax", "pat", 1)]
CF_SPEC = [("Profit after tax", "pat", 1), ("Add back depreciation", "dep", 1),
           ("Change in working capital", "d_nwc", 1), ("Operating cash flow", "ocf", 1), ("Capex", "capex", -1),
           ("Equity proceeds (assumed)", "equity", 1), ("Private credit drawn (assumed)", "draw", 1),
           ("Principal repaid", "repay", -1), ("Net change in cash", "net", 1),
           ("Opening cash", "opening_cash", 1), ("Closing cash", "cash", 1)]
BS_SPEC = [("Cash", "cash", 1), ("Receivables", "ar", 1), ("Inventory", "inv", 1),
           ("Net fixed assets", "net_fa", 1), ("Total assets", "assets", 1), ("Payables", "ap", 1),
           ("Private credit outstanding", "debt", 1), ("Share capital", "share_cap", 1),
           ("Retained earnings", "retained", 1), ("Total liabilities and equity", "liab", 1),
           ("Balance check (must be zero)", "check", 1)]
DEBT_SPEC = [("Opening balance", "opening_debt", 1), ("Drawdown", "draw", 1), ("Principal repaid", "repay", -1),
             ("Closing balance", "debt", 1), ("Interest", "interest", 1), ("Total debt service", "debt_service", 1),
             ("Cash available for debt service", "cfads", 1)]


# ---------------------------------------------------------------- scenario levers
def flex(p: dict, price=1.0, volume=1.0, cost=1.0, fixed=1.0, capex=1.0, growth_pp=0.0, margin_pp=0.0,
         equity=None, debt=None, rate=None) -> dict:
    """Return a copy of the assumptions with the scenario levers applied.

    growth_pp : percentage points added to each year's volume growth from FY30.
    margin_pp : percentage points added to equipment gross margin (through unit cost).
    equity    : total equity raised, spread in the workbook's proportions.
    debt      : total credit drawn, spread in the workbook's proportions.
    """
    q = deepcopy(p)
    q["price"] = p["price"] * price
    q["unit_cost"] = p["unit_cost"] * cost
    vol = p["deliveries"] * volume
    if growth_pp:
        g = [vol[i] / vol[i - 1] - 1 if vol[i - 1] > 0 else 0 for i in range(1, N)]
        for i in range(3, N):
            vol[i] = vol[i - 1] * max(0.0, 1 + g[i - 1] + growth_pp / 100)
    q["deliveries"] = vol
    if margin_pp:
        q["unit_cost"] = np.maximum(0, q["unit_cost"] - q["price"] * margin_pp / 100)
    for k in ("emp", "rd", "other"):
        q[k] = p[k] * fixed
    q["capex"] = p["capex"] * capex
    if equity is not None:
        base = p["equity"].sum()
        q["equity"] = p["equity"] * equity / base if base else np.r_[equity, np.zeros(N - 1)]
    if debt is not None:
        base = p["draw"].sum()
        q["draw"] = p["draw"] * debt / base if base else p["draw"]
    if rate is not None:
        q["rate"] = np.full(N, float(rate))
    return q


def credit_needed(p: dict) -> float:
    """Smallest total credit (same phasing) that keeps cash at or above the floor; inf if > Rs 400 cr."""
    q = flex(p); q["debt_cap"] = 1e9
    ok = lambda x: run(flex(q, debt=x))["gap"].max() < 1e-6
    if ok(0.0): return 0.0
    if not ok(400.0): return float("inf")
    lo, hi = 0.0, 400.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    return hi


# ---------------------------------------------------------------- valuation


def dcf(fcff, wacc, g):
    f = np.asarray(fcff, float)
    t = np.arange(1, len(f) + 1)
    df = 1 / (1 + wacc) ** t
    pv = f * df
    tv = max(0.0, f[-1]) * (1 + g) / (wacc - g) if wacc > g else np.nan
    pvtv = tv * df[-1]
    return dict(df=df, pv=pv, sum_pv=pv.sum(), tv=tv, pv_tv=pvtv, ev=pv.sum() + pvtv,
                tv_share=pvtv / (pv.sum() + pvtv) if pv.sum() + pvtv > 0 else np.nan)


def exit_value(rev, ebitda, x_rev, x_ebitda, net_debt):
    by_rev = rev * x_rev
    by_ebitda = max(0.0, ebitda) * x_ebitda
    ev = min(by_rev, by_ebitda) if ebitda > 0 else by_rev
    return dict(by_rev=by_rev, by_ebitda=by_ebitda, ev=ev, equity=max(0.0, ev - net_debt))


