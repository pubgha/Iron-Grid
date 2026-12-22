"""Six valuation methods on one set of operating cases. Mirrors the workbook."""
from __future__ import annotations
import json
from pathlib import Path
from statistics import median
import numpy as np
from core.engine import run, flex, dcf, exit_value, N

EV = json.loads((Path(__file__).parent.parent / "data" / "market_evidence.json").read_text(encoding="utf-8"))
COMP_COLS = ["Company", "Country", "Segment", "Technology", "Manufacturing scale", "Market cap (₹ cr)", "Enterprise value (₹ cr)",
             "EV/Revenue", "EV/EBITDA", "Revenue growth", "EBITDA margin", "As of", "Source", "Note"]
DEAL_COLS = ["Target", "Acquirer or investor", "Date", "Type", "Transaction value", "Equity value (₹ cr)", "Valuation basis",
             "Multiple", "Strategic rationale", "Source", "Used"]
MED_REV = median(c[7] for c in EV["comps"])
MED_EBITDA = median(c[8] for c in EV["comps"] if c[8])
POSTS = np.array([d[5] for d in EV["deals"] if d[10]], float)

CASES = {
    "Bear": dict(volume=.35, price=.80, cost=1.0, fixed=.60, capex=.50),
    "Base": dict(volume=.75, price=.95, cost=1.0, fixed=.90, capex=.90),
    "Bull": dict(volume=1.0, price=1.0, cost=1.0, fixed=1.0, capex=1.0),
}
DEFAULTS = dict(wacc=.25, g=.04, irr=.50, fc_rate=.40, hold=7, retention=.75, discount=.35, stage_discount=.15,
                pre=25.0, probs=(.45, .40, .15), gates=(.60, .65, .70),
                x_rev=None, x_ebitda=None,          # Base exit multiples; None = adjusted peer median
                weights=dict(DCF=.10, VC=.20, FC=.25, CCA=.05, PTA=.35, OTH=.05))
METHODS = {"DCF": "DCF (success-conditional)", "VC": "VC / exit multiple", "FC": "First Chicago", "CCA": "Comparable companies",
           "PTA": "Precedent rounds", "OTH": "Scorecard, Berkus, rNPV"}
SCORECARD = [("Team", .30, .80, "Five co-founders; technical and manufacturing record not documented"), ("Market size", .25, 1.30, "236 GWh battery storage need by FY32 (CEA)"),
             ("Technology and product", .15, .60, "No documented prototype"), ("Competition", .10, .60, "MEINE has an NTPC pilot; Form Energy is at scale"),
             ("Sales and partnerships", .10, .50, "No orders or letters of intent"), ("Capital need", .05, .50, "Large follow-on credit need"), ("Other", .05, 1.0, "Neutral")]
BERKUS = [("Sound idea", 5, .8, "Clear need, proven abroad"), ("Prototype", 5, .1, "Not documented"), ("Quality team", 5, .5, "Complete founding team"),
          ("Strategic relationships", 5, 0, "None documented"), ("Rollout or sales", 5, 0, "None")]


def value_all(p: dict, **over) -> dict:
    v = {**DEFAULTS, **over}
    raise_amt = float(p["equity"].sum())
    adj_rev, adj_eb = MED_REV * (1 - v["discount"]), MED_EBITDA * (1 - v["discount"])
    base_rev, base_eb = v["x_rev"] or adj_rev, v["x_ebitda"] or adj_eb
    k_rev, k_eb = base_rev / adj_rev, base_eb / adj_eb          # Bear and Bull move with the Base multiple
    mult = {"Bear": (.6 * k_rev, 5 * k_eb), "Base": (base_rev, base_eb), "Bull": (MED_REV * k_rev, MED_EBITDA * k_eb)}
    stake = raise_amt / (v["pre"] + raise_amt) if raise_amt else 0.0
    P = dict(zip(CASES, v["probs"]))
    cum = np.cumprod((1.0,) + tuple(v["gates"]))
    cases = {}
    for name, k in CASES.items():
        r = run(flex(p, **k))
        d = dcf(r["fcff"], v["wacc"], v["g"])
        nd = r["debt"] - r["cash"]
        xr, xe = mult[name]
        e = exit_value(r["rev"][-1], r["ebitda"][-1], xr, xe, nd[-1])
        post = e["equity"] / (1 + v["irr"]) ** v["hold"] * v["retention"]
        fc_post = e["equity"] / (1 + v["fc_rate"]) ** v["hold"] * v["retention"]
        cca_post = (r["rev"][3] * xr - nd[3]) / (1 + v["irr"]) ** 4 * v["retention"]
        proceeds = max(e["equity"] * stake * v["retention"], min(e["equity"], raise_amt))
        moic = proceeds / raise_amt if raise_amt else np.nan
        rnpv = (d["pv"][:3] * cum[:3]).sum() + (d["ev"] - d["pv"][:3].sum()) * cum[3]
        cases[name] = dict(run=r, dcf=d, net_debt=nd, x_rev=xr, x_ebitda=xe, exit=e, vc_post=post, vc_pre=post - raise_amt,
                           fc_post=fc_post, cca_pre=cca_post - raise_amt, proceeds=proceeds, moic=moic,
                           irr=moic ** (1 / v["hold"]) - 1 if moic and moic > 0 else -1.0, rnpv=rnpv, prob=P[name])
    fc_post = sum(c["fc_post"] * c["prob"] for c in cases.values())
    q = {n: np.percentile(POSTS, x) for n, x in zip(CASES, (25, 50, 75))}
    score_factor = sum(w * s for _, w, s, _ in SCORECARD)
    berkus = sum(m * c for _, m, c, _ in BERKUS)
    scorecard = score_factor * (np.median(POSTS) - 10)
    z = lambda x: max(0.0, float(x))
    table = {
        "DCF": [z(cases[n]["dcf"]["ev"]) for n in CASES],
        "VC": [z(cases[n]["vc_pre"]) for n in CASES],
        "FC": [z(cases["Bear"]["fc_post"] - raise_amt), z(fc_post - raise_amt), z(cases["Bull"]["fc_post"] - raise_amt)],
        "CCA": [z(cases[n]["cca_pre"]) for n in CASES],
        "PTA": [z(q[n] * (1 - v["stage_discount"]) - raise_amt) for n in CASES],
        "OTH": [berkus, scorecard, z(cases["Bull"]["rnpv"])],
    }
    w = v["weights"]
    return dict(cases=cases, table=table, weighted=sum(table[m][1] * w[m] for m in w), weights=w, fc_post=fc_post, fc_pre=fc_post - raise_amt,
                quart=q, stake=stake, raise_amt=raise_amt, pre=v["pre"], post=v["pre"] + raise_amt, moic=sum(c["moic"] * c["prob"] for c in cases.values()),
                score_factor=score_factor, scorecard=scorecard, berkus=berkus, inputs=v, adj=(adj_rev, adj_eb), cum=cum)


def leverage_compare(p: dict, pre: float) -> dict:
    """Same operating plan funded with credit, or with equity only at the same price."""
    r = run(p)
    eq = float(p["equity"].sum())
    allq = flex(p, debt=0.0)
    need = float(run(allq)["gap"].max())
    extra = np.zeros(N); extra[0] = need
    allq["equity"] = p["equity"] + extra
    r2 = run(allq)
    s1, s2 = 100 * (1 + eq / pre), 100 * (1 + (eq + need) / pre)      # 100 shares before the round
    return dict(credit=dict(equity=eq, debt=float(p["draw"].sum()), pat=r["pat"][-1], shares=s1, eps=r["pat"][-1] / s1, founders=100 / s1, gap=float(r["gap"].max())),
                equity=dict(equity=eq + need, debt=0.0, pat=r2["pat"][-1], shares=s2, eps=r2["pat"][-1] / s2, founders=100 / s2, gap=float(r2["gap"].max())))
