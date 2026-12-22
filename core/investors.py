"""Tracxn export parsing and the investor-fit score.

The score is an analytical estimate built only from fields in the export. It is
not an indication of interest or commitment from any investor.
"""
from io import BytesIO
import re
import warnings
import pandas as pd

warnings.filterwarnings("ignore", message="Workbook contains no default style")
WEIGHTS = {"Sector": 30, "Portfolio": 25, "Stage": 20, "Instrument": 15, "Geography": 10}
DIRECT = r"long.duration|zinc-air|iron-air|flow battery|sodium"          # closest technologies
STORAGE = r"energy storage|battery technology|battery storage|BESS|battery cell|battery materials|lithium"
ENERGY = r"hydrogen|fuel cell|power electronics|solar|electroly"
SHORT = {"Investor Name": "Investor"}


def _s(x): return "" if pd.isna(x) else re.sub(r"\s*\n\s*", " ", str(x)).strip()


def _counts(text):
    return {k.strip(): int(v) for k, v in re.findall(r"([^,()]+(?:, [A-Z][^,()]*(?= and ))?[^,()]*)\((\d+)\)", _s(text))}


def parse(blob: bytes):
    x = pd.ExcelFile(BytesIO(blob))
    need = {"Investment Summary 1.1", "Investor 2.1", "2.2", "Matching Portfolio 3.1"}
    if not need <= set(x.sheet_names):
        raise ValueError("This does not look like the Tracxn investor export: missing " + ", ".join(sorted(need - set(x.sheet_names))))
    summ, prof = x.parse("Investment Summary 1.1", header=5), x.parse("Investor 2.1", header=5)
    team, port = x.parse("2.2", header=5), x.parse("Matching Portfolio 3.1", header=6)
    return summ, prof, team, port


def match_portfolio(port):
    out = {}
    for _, r in port.iterrows():
        blurb = _s(r["Overview"]) + " " + _s(r.get("Business Models"))
        o = _s(r["Overview"])
        cls = 5 if re.search(DIRECT, o, re.I) or _s(r["Company Name"]) == "MEINE Electric" else 4 if re.search(STORAGE, o, re.I) else 3 if re.search(ENERGY, blurb, re.I) else 2
        for inv in str(r["Institutional Investors"]).split(","):
            out.setdefault(inv.strip().lower(), []).append((cls, _s(r["Company Name"]), o))
    return out


def score_all(summ, prof, port) -> pd.DataFrame:
    held = match_portfolio(port)
    m = summ.merge(prof, on="Investor Name", suffixes=("", "_p"))
    rows = []
    for _, r in m.iterrows():
        n = _s(r["Investor Name"])
        sect, stage = _counts(r["Sectors of Investments - Overall"]), _counts(r["Stages of Entry - Overall"])
        total = float(r["Portfolio Count - Overall"] or 1)
        green = max(sect.get("Energy Tech", 0), sect.get("Environment Tech", 0))
        share = green / (total + 6)  # shrink tiny portfolios: one deal is not a thesis
        co = sorted(held.get(n.lower(), []), reverse=True)
        s_sector = min(5, 1 + share * 8) if green else 0
        s_port = min(5, (co[0][0] if co else 1) + 0.25 * max(0, len(co) - 1))
        st_tot = sum(stage.values()) or 1
        s_stage = 5 * stage.get("Seed", 0) / st_tot
        feed, country = _s(r["Feed Name"]), _s(r["Country"])
        grant = "Accelerators" in feed and "Venture" not in feed
        debt = "Private Debt" in feed
        s_inst = 4.5 if debt else 3 if grant or "Angel" in feed else 5 if "Venture" in feed else 3
        s_geo = 5 if "India" in country else 3
        pts = {"Sector": s_sector, "Portfolio": s_port, "Stage": s_stage, "Instrument": s_inst, "Geography": s_geo}
        rows.append({"Investor": n, "Fit score": round(sum(pts[k] / 5 * w for k, w in WEIGHTS.items())), **{k: round(v, 1) for k, v in pts.items()},
                     "Type": feed, "Country": country.split(",")[0].strip(), "State": _s(r["State"]).split(",")[0], "City": _s(r["City"]).split(",")[0],
                     "Entry stage": ", ".join(stage), "Sectors": ", ".join(list(sect)[:8]), "Portfolio size": int(total), "Energy or climate deals": green,
                     "Storage and energy holdings": ", ".join(c[1] for c in co), "Overview": _s(r["Overview"]), "Website": _s(r["Website"]),
                     "Investor email": _s(r["Emails"]).split(" ")[0].strip(","), "LinkedIn": _s(r["LinkedIn"]), "Private debt": debt})
    return pd.DataFrame(rows).sort_values("Fit score", ascending=False, ignore_index=True)


def team_for(team, name):
    t = team[team["Investor Name"].astype(str).str.strip() == name][["Team Member(s)", "Designation", "Location", "Emails", "Link to profiles"]].copy()
    for c in t: t[c] = t[c].map(_s)
    t["Link to profiles"] = t["Link to profiles"].str.split(",").str[0]
    t["Emails"] = t["Emails"].replace("-", "")
    rank = t["Designation"].str.contains(r"managing partner|general partner|founder|partner|head of invest|principal", case=False)
    t = t[rank | t["Designation"].str.contains("invest|director", case=False)].assign(_r=~rank[rank | t["Designation"].str.contains("invest|director", case=False)]).sort_values("_r").drop(columns="_r")
    return t.rename(columns={"Team Member(s)": "Name", "Emails": "Email", "Link to profiles": "LinkedIn"}).reset_index(drop=True)
