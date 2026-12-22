import hmac
from pathlib import Path
import pandas as pd
import streamlit as st
from core import ui
from core.investors import parse, score_all, team_for, WEIGHTS
from core.ui import note, html

ui.hero("Investors", "A ranked list of who to approach, why, and with which instrument.", "modules.jpg", small=True)

try: code = st.secrets.get("team_passcode")
except Exception: code = None
if code and not st.session_state.get("team_ok"):
    note("This page is for the IronGrid deal team. Investors should not see who else is being approached.")
    t = st.text_input("Team passcode", type="password")
    if t and hmac.compare_digest(t, str(code)): st.session_state.team_ok = True; st.rerun()
    elif t: st.error("That passcode does not match. Ask the team member who set it up.")
    st.stop()


@st.cache_data
def shortlist():
    d = pd.read_csv(Path(__file__).parent.parent / "data" / "investor_shortlist.csv").fillna("")
    return d


@st.cache_data(show_spinner="Reading the Tracxn export")
def full(blob):
    s, p, t, q = parse(blob)
    return score_all(s, p, q), t


S = shortlist(); NAMES = {"A": "High-priority equity", "B": "Strategic and corporate", "C": "Private credit"}
note("<b>Fit scores are our estimate, not investor interest.</b> No one on this list has been contacted or has committed. Scores weigh sector 30, storage portfolio 25, stage 20, instrument 15 and geography 10. For companies outside the Tracxn investor list, an analyst set the scores by hand.")
up = st.file_uploader("Add the full Tracxn export for this session (optional)", type=["xlsx"], help="Unlocks all 116 investors, team members and work emails. The file stays in your session and is not saved.")
if up: st.session_state.tx = up.getvalue()
DB = TEAM = None
if st.session_state.get("tx"):
    try: DB, TEAM = full(st.session_state.tx)
    except Exception as e: st.error(f"Could not read that file. {e}. Export the investor list from Tracxn again and upload the .xlsx."); st.session_state.pop("tx")

view = st.segmented_control("View", ["IronGrid Fundraising Opportunities", "Search the database", "Investor profile"], default="IronGrid Fundraising Opportunities", key="iv", label_visibility="collapsed") or "IronGrid Fundraising Opportunities"


def ranked(cat):
    d = S[S.Category == cat]
    ui.text_table(["#", "Investor", "Fit score", "Holdings or evidence", "Why they fit", "Instrument and ticket", "Check first"], [[r.Rank, (f'<a href="{r.Website}" target="_blank"><b>{r.Investor}</b></a>' if r.Website else f"<b>{r.Investor}</b>") + f"<br>{r.Location}", f"<b>{r.Score}</b>", r.Portfolio, r.Fit, r.Instrument + ("" if r.Ticket.startswith("Not") else f"<br>{r.Ticket}"), r.Conflict or "–"] for r in d.itertuples()])


if view.startswith("IronGrid"):
    t = st.tabs(["1. Equity, ₹10 crore round", "2. Strategic partners", "3. Private credit, up to ₹50 crore"])
    with t[0]:
        html("""<div class="cards c3"><div class="card x"><h4>Approach first, to lead</h4><p>Theia Ventures, Transition VC and Micelio. Strong storage fit and no long-duration holding in the export that would clash.</p></div>
        <div class="card"><h4>Know the technology best</h4><p>Speciale and Antares (Sthyr), pi and Gruhas (Arkle), Sangam (Delectrik, Indi Energy). Ask about conflicts before sharing data.</p></div>
        <div class="card"><h4>Left out on purpose</h4><p>Antler, Venture Catalysts and Singhvi Heritage. Each holds MEINE Electric, a direct iron-air competitor.</p></div></div>""")
        st.write(""); ranked("A")
        st.caption("Source: Tracxn export, December 2026. The export does not give ticket sizes, so none are shown. People and contact details are under Investor profile.")
    with t[1]:
        note("A paid pilot with a utility or industrial host would do more for valuation than any cheque this size. Start there."); ranked("B")
    with t[2]:
        note("<b>Gap in the data.</b> Only 2 of the 116 investors in the Tracxn export are tagged as private debt funds: Blue Ashva and Anicut. Caspian Debt and SIDBI appear as co-investors. The rest come from our own research.", True); ranked("C")
        st.caption("Indian venture debt averaged US$3.5 mn a deal in 2025 and mostly went to Series A and B companies (Stride Ventures report). IronGrid is earlier than that, so expect lenders to wait for the equity round and first orders.")
    st.download_button("Download the shortlist (.csv)", S.drop(columns=[c for c in S if c.startswith("s_")]).to_csv(index=False).encode("utf-8-sig"), "IronGrid_investor_shortlist.csv", "text/csv")

elif view.startswith("Search"):
    c = st.columns([1.6, 1, 1, 1, 1])
    q = c[0].text_input("Search", placeholder="Name, holding, sector or city")
    if DB is not None:
        D = DB.drop(columns=list(WEIGHTS)).merge(S[["Investor", "Category"]], on="Investor", how="left"); D["Category"] = D["Category"].map(NAMES).fillna("Not shortlisted"); D = D.rename(columns={"Entry stage": "Stage", "Storage and energy holdings": "Portfolio", "Fit score": "Score", "State": "Region"}); D["Region"] = D["Region"].where(D["Region"] != "", "Not stated")
    else:
        D = S.copy(); D["Category"] = D["Category"].map(NAMES); D["Region"] = D["Location"].str.split(",").str[-1].str.strip()
        st.caption("Searching the shortlist of 36. Upload the Tracxn export above to search all 116 investors.")
    sectors = sorted({x.strip() for s in D["Sectors"] for x in s.split(",") if x.strip()}); stages = sorted({x.strip() for s in D["Stage"] for x in s.split(",") if x.strip()})
    fs = c[1].multiselect("Sector", sectors); fl = c[2].multiselect("Location", sorted(D["Region"].unique())); fg = c[3].multiselect("Stage", stages); fc = c[4].multiselect("Category", sorted(D["Category"].unique()))
    mn = st.slider("Minimum fit score", 0, 100, 0, 5)
    M = D["Score"] >= mn
    if q: M &= D.astype(str).apply(lambda r: q.lower() in " ".join(r).lower(), axis=1)
    if fs: M &= D["Sectors"].map(lambda s: any(x in s for x in fs))
    if fl: M &= D["Region"].isin(fl)
    if fg: M &= D["Stage"].map(lambda s: any(x in [y.strip() for y in s.split(",")] for x in fg))
    if fc: M &= D["Category"].isin(fc)
    R = D[M].sort_values("Score", ascending=False)
    st.markdown(f"**{len(R)} of {len(D)} investors**")
    if R.empty: st.info("No matches. Remove a filter or lower the minimum score.")
    else:
        cols = [x for x in ["Investor", "Score", "Category", "Region", "Stage", "Sectors", "Portfolio", "Overview", "Investor email", "Website", "LinkedIn"] if x in R]
        st.dataframe(R[cols], hide_index=True, width="stretch", height=520, column_config={"Score": st.column_config.ProgressColumn("Fit score", min_value=0, max_value=100, format="%d", width=110), "Portfolio": st.column_config.TextColumn("Storage and energy holdings"), "Website": st.column_config.LinkColumn(display_text="Open"), "LinkedIn": st.column_config.LinkColumn(display_text="Open")})
    st.caption("Source: Tracxn, December 2026, licensed for internal use. Do not republish the full list.")

else:
    names = S["Investor"].tolist() + ([n for n in DB["Investor"] if n not in set(S["Investor"])] if DB is not None else [])
    n = st.selectbox("Investor", names)
    r = S[S.Investor == n]
    if len(r):
        r = r.iloc[0]
        a, b = st.columns([1.25, 1], gap="large")
        with a:
            st.subheader(n); html(f'<span class="tag">{NAMES[r.Category]}, rank {r.Rank}</span>')
            em = r.Email or "Not in the export"
            ui.text_table(["", ""], [["Thesis", r.Thesis], ["Why they fit", r.Fit], ["Relevant holdings", r.Portfolio], ["Sectors", r.Sectors], ["Entry stage", r.Stage], ["Suggested instrument", r.Instrument], ["Ticket size", r.Ticket], ["Check first", r.Conflict or "Nothing found"], ["Location", r.Location],
                ["Website", f'<a href="{r.Website}" target="_blank">{r.Website}</a>' if r.Website else "Not verified"], ["Person to approach", f"{r.Contact}{', ' + r.Designation if r.Designation else ''}" + (f' (<a href="{r.LinkedIn}" target="_blank">LinkedIn</a>)' if r.LinkedIn else "")], ["General email", em], ["Source", r.Source]])
        with b:
            st.metric("Fit score, our estimate", f"{r.Score} / 100")
            f = ui.go.Figure(ui.go.Bar(y=list(WEIGHTS)[::-1], x=[r["s_" + k] / 5 * WEIGHTS[k] for k in WEIGHTS][::-1], orientation="h", marker=dict(color=ui.ORANGE, cornerradius=3), text=[f"{r['s_'+k]/5*WEIGHTS[k]:.0f} of {WEIGHTS[k]}" for k in WEIGHTS][::-1], textposition="outside", cliponaxis=False))
            ui.style(f, 300, "Where the score comes from", "", False); f.update_layout(hovermode="closest", margin=dict(r=70)); f.update_xaxes(visible=False); ui.show(f, "sb")
    elif DB is not None:
        x = DB[DB.Investor == n].iloc[0]; st.subheader(n); ui.text_table(["", ""], [[k, x[k]] for k in ("Overview", "Fit score", "Type", "City", "Country", "Entry stage", "Sectors", "Storage and energy holdings", "Investor email", "Website")])
    if TEAM is not None:
        T = team_for(TEAM, n)
        if len(T): st.markdown("**Team members in the export**"); st.dataframe(T, hide_index=True, width="stretch", column_config={"LinkedIn": st.column_config.LinkColumn(display_text="Open")})
    else: st.caption("Upload the Tracxn export above to see more team members and their work emails.")
