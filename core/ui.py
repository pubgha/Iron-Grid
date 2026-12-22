"""Look and feel. Palette is taken from the pitch-deck template."""
import base64
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.engine import YEARS

ORANGE, INK, GREY, MID, SOFT, WHITE = "#FC4507", "#393636", "#D4D4D4", "#838383", "#F3F3F3", "#FFFFFF"
SERIES = [ORANGE, INK, MID, GREY]
ASSETS = Path(__file__).parent.parent / "assets"

LAT = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
EXT = "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+1E00-1E9F,U+1EF2-1EFF,U+2070-209F,U+20A0-20AB,U+20AD-20C0,U+2113"
FONTS = "".join(f"@font-face{{font-family:'{n}';font-weight:{w};font-display:swap;src:url(app/static/{f}-{s}-{w}-normal.woff2) format('woff2');unicode-range:{r}}}"
                for n, f, ws, ss in (("IBM Plex Sans", "ibm-plex-sans", (400, 500, 600, 700), (("latin", LAT), ("latin-ext", EXT))),
                                     ("IBM Plex Sans Condensed", "ibm-plex-sans-condensed", (400, 500, 600), (("latin", LAT), ("latin-ext", EXT))),
                                     ("IBM Plex Mono", "ibm-plex-mono", (400, 500), (("latin", LAT),))) for w in ws for s, r in ss)
CSS = f"""
{FONTS}
:root{{--o:{ORANGE};--i:{INK};--g:{GREY};--m:#6B6868;--s:{SOFT}}}
.stApp{{overflow-x:clip}}
[data-testid="stMain"]{{overflow-x:clip}}
.block-container{{max-width:1240px;padding:3.75rem 24px 0}}
[data-testid="stHeader"]{{background:#1E1C1C;border-top:3px solid var(--o);height:3.75rem}}
[data-testid="stHeader"] *{{color:#fff}}
[data-testid="stTopNavLink"]{{font-family:'IBM Plex Mono',monospace;text-transform:uppercase;letter-spacing:.09em;font-size:.8rem;border-radius:0;padding:.5rem .8rem}}
[data-testid="stTopNavLink"] span{{font-family:inherit!important}}
[data-testid="stTopNavLink"]:hover{{background:rgba(255,255,255,.1)}}
[data-testid="stTopNavLink"][aria-current="page"]{{background:var(--o)}}
[data-testid="stSidebarCollapsedControl"]{{display:none}}
[data-testid="stHeaderLogo"]{{height:2rem;max-width:none;margin-right:18px}}
h1,h2,h3,.cond{{font-family:'IBM Plex Sans Condensed','IBM Plex Sans',sans-serif!important;color:var(--i);letter-spacing:.005em}}
h2,h3{{text-transform:uppercase;font-weight:600!important}}
[data-testid="stHeadingWithActionElements"] h3{{font-size:1.25rem;padding-top:.6rem}}
.bleed{{width:100vw;margin-left:calc(50% - 50vw)}}
.hero{{min-height:600px;display:flex;align-items:center;background-size:cover;background-position:center;margin-top:-1rem}}
.hero.sm{{min-height:270px}}
.in{{max-width:1240px;margin:0 auto;padding:56px 24px;width:100%;box-sizing:border-box}}
.hero .in{{padding:40px 24px}}
.hero h1{{color:#fff;font-size:clamp(2.6rem,5.4vw,5.1rem);font-weight:400!important;text-transform:uppercase;line-height:1.02;letter-spacing:.012em;margin:0 0 28px;padding:0;max-width:16ch}}
.hero.sm h1{{font-size:clamp(2.1rem,3.6vw,3.3rem);max-width:24ch;margin-bottom:14px}}
.hero p{{color:#fff;font-size:1.28rem;line-height:1.5;max-width:38em;margin:0;border-left:1px solid var(--o);padding-left:28px}}
.hero.sm p{{font-size:1.06rem;padding-left:18px}}
.cap,.t p.cap{{font-size:.82rem;color:var(--m);margin:8px 0 0}}
.hero .cap{{color:#E8E6E6;border:0;padding:0;font-size:.78rem;margin-top:44px}}
.hd{{display:flex;align-items:center;gap:18px;margin:0 0 18px}}
.hd:before{{content:"";width:56px;height:1px;background:var(--o);flex:none}}
.hd h2{{font-size:1.95rem;line-height:1.12;margin:0;padding:0}}
.grey{{background:var(--s)}} .dark{{background:#1E1C1C}} .dark h2,.dark h3,.dark p,.dark li{{color:#fff}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:64px;align-items:center}}
.two.w{{grid-template-columns:1.25fr 1fr}}
.two img{{width:100%;border-radius:4px;display:block}}
.t p,.t li{{font-size:1.06rem;line-height:1.62;color:var(--i)}} .dark .t p{{color:#fff}}
.big{{font-family:'IBM Plex Sans Condensed','Arial Narrow',Arial,sans-serif;font-size:3rem;line-height:1;color:var(--i)}} .dark .big{{color:#fff}}
.big.o{{color:var(--o)}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:32px}}
.stats div p{{margin:8px 0 0;font-size:.95rem;line-height:1.4;color:inherit}}
.team{{display:grid;grid-template-columns:repeat(5,1fr);gap:24px}}
.team img{{width:100%;aspect-ratio:1;object-fit:cover;border-radius:50%;display:block}}
.team b{{display:block;margin-top:14px;font-size:1.06rem;line-height:1.25}} .team span{{font-size:.92rem;color:var(--m)}}
.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}} .cards.c3{{grid-template-columns:repeat(3,1fr)}}
.card{{background:var(--s);padding:20px;border-radius:4px}} .grey .card{{background:#fff}}
.card.k{{background:var(--i)}} .card.k *{{color:#fff!important}} .card.x{{background:var(--o)}} .card.x *{{color:#fff!important}}
.card h4{{margin:0 0 6px;padding:0;font-size:1.1rem;font-weight:600;color:var(--i)}} .card p{{margin:0;font-size:.95rem;line-height:1.5;color:var(--i)}}
.card .n{{font-family:'IBM Plex Sans Condensed','Arial Narrow',Arial,sans-serif;font-size:2rem;line-height:1.1;color:var(--i);margin-bottom:6px}}
.tag{{display:inline-block;font-family:'IBM Plex Mono',monospace;font-size:.74rem;background:var(--o);color:#fff;padding:3px 8px;border-radius:2px}}
.tag.g{{background:var(--g);color:var(--i)}} .tag.k{{background:var(--i)}}
.note{{background:var(--s);padding:14px 18px;border-radius:4px;font-size:.97rem;line-height:1.55;margin:6px 0 14px;color:var(--i)}}
.note.warn{{background:#FFEDE6}} .note b{{color:var(--i)}}
table.fin{{width:100%;border-collapse:collapse;font-size:.92rem;font-variant-numeric:tabular-nums;margin:4px 0 16px}}
table.fin th{{background:var(--i);color:#fff;text-align:right;padding:9px 10px;font-weight:500;border:0}} table.fin th:first-child,table.fin td:first-child{{text-align:left}}
table.fin td{{text-align:right;padding:7px 10px;border:0;border-bottom:1px solid #E6E4E4;color:var(--i)}} table.fin tr.b td{{font-weight:600;background:var(--s)}} table.fin td.neg{{color:#C23200}}
table.fin.txt td,table.fin.txt th{{text-align:left;vertical-align:top}} table.fin.txt td{{line-height:1.45}}
.scroll{{overflow-x:auto}}
[data-testid="stMetric"]{{background:var(--s);padding:16px 18px;border-radius:4px;height:100%}}
[data-testid="stMetricValue"]{{font-family:'IBM Plex Sans Condensed','Arial Narrow',Arial,sans-serif;font-size:1.9rem}} [data-testid="stMetricLabel"] p{{font-size:.92rem}}
[data-testid="stButtonGroup"] button{{border-radius:0;min-height:42px}} [data-testid="stButtonGroup"] button[kind$="Active"]{{background:var(--o);color:#fff;border-color:var(--o)}}
[data-testid="stButtonGroup"] button[kind$="Active"] *{{color:#fff}}
.stButton button,.stDownloadButton button{{border:2px solid var(--o);border-radius:2px;background:#fff;color:var(--i);font-family:'IBM Plex Mono',monospace;font-size:.84rem;padding:.5rem 1.1rem}}
.stButton button p,.stDownloadButton button p{{font-family:inherit;font-size:inherit}}
.stButton button:hover,.stDownloadButton button:hover{{background:var(--o);color:#fff}}
.foot{{background:#1E1C1C;color:#fff;margin-top:64px}} .foot *{{color:#fff}} .foot p{{font-size:.9rem;line-height:1.55;margin:0;color:#DAD7D7}}
footer,[data-testid="stAppDeployButton"]{{display:none}}
@media(max-width:1000px){{.two,.two.w,.cards,.cards.c3,.stats{{grid-template-columns:1fr 1fr}}.team{{grid-template-columns:repeat(3,1fr)}}}}
@media(max-width:640px){{.two,.two.w,.cards,.cards.c3,.stats{{grid-template-columns:1fr}}.team{{grid-template-columns:1fr 1fr}}}}
@media(prefers-reduced-motion:no-preference){{.ion{{animation:mv 2.6s linear infinite}}}}
@keyframes mv{{0%{{opacity:0;transform:translateX(0)}}15%,80%{{opacity:1}}100%{{opacity:0;transform:translateX(var(--dx))}}}}
"""


@st.cache_data
def img(name: str) -> str:
    return "data:image/jpeg;base64," + base64.b64encode((ASSETS / name).read_bytes()).decode()


def html(s: str):
    st.markdown("".join(l.strip() + " " for l in s.splitlines()), unsafe_allow_html=True)


def css():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def hero(title, text, image, small=False, caption=""):
    shade = "linear-gradient(90deg,rgba(20,18,18,.88),rgba(20,18,18,.35))"
    html(f"""<div class="bleed hero {'sm' if small else ''}" style="background-image:{shade},url({img(image)})"><div class="in">
    <h1>{title}</h1><p>{text}</p>{f'<p class="cap">{caption}</p>' if caption else ''}</div></div>""")
    st.write("")


def heading(t): html(f'<div class="hd" style="margin-top:28px"><h2>{t}</h2></div>')
def note(t, warn=False): html(f'<div class="note {"warn" if warn else ""}">{t}</div>')
def cr(x, d=1): return "n.m." if x is None or pd.isna(x) else (f"−₹{abs(x):,.{d}f} cr" if x < -0.5 * 10 ** -d else f"₹{abs(x):,.{d}f} cr")
def pct(x, d=0): return "n.m." if x is None or pd.isna(x) else f"{x:.{d}%}".replace("-", "−")
def mult(x): return "n.m." if x is None or pd.isna(x) else f"{x:.2f}x"


def num(x, d=1):
    if x is None or (isinstance(x, float) and np.isnan(x)): return "–", False
    if isinstance(x, str): return x, False
    if abs(x) < 0.5 * 10 ** -d: return "–", False
    return (f"({abs(x):,.{d}f})", True) if x < 0 else (f"{x:,.{d}f}", False)


def fin_table(df: pd.DataFrame, bold=(), d=1, first="₹ crore", fmt=None):
    h = "".join(f"<th>{c}</th>" for c in df.columns)
    body = ""
    for lab, row in df.iterrows():
        cells = ""
        for c, x in row.items():
            t, neg = (fmt(x), False) if fmt else num(x, d)
            cells += f'<td class="{"neg" if neg else ""}">{t}</td>'
        body += f'<tr class="{"b" if lab in bold else ""}"><td>{lab}</td>{cells}</tr>'
    html(f'<div class="scroll"><table class="fin"><tr><th>{first}</th>{h}</tr>{body}</table></div>')


def text_table(head, rows):
    html('<div class="scroll"><table class="fin txt"><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
         + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>")


def style(fig, h=340, title=None, y="₹ crore", legend=True, zero=False):
    fig.update_layout(height=h, title=dict(text=title, font=dict(size=16, color=INK), x=0, xanchor="left", y=.98, yanchor="top") if title else None,
                      font=dict(family="IBM Plex Sans, Arial", size=13, color=INK), paper_bgcolor=WHITE, plot_bgcolor=WHITE, margin=dict(l=8, r=16, t=(74 if legend else 50) if title else 36, b=8),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None), showlegend=legend, hovermode="x unified", bargap=.35, bargroupgap=.08,
                      hoverlabel=dict(bgcolor=WHITE, font_color=INK))
    fig.update_xaxes(showgrid=False, linecolor=GREY, automargin=True, tickfont_color=INK)
    fig.update_yaxes(gridcolor="#ECEAEA", title=dict(text=y, font=dict(size=12)), automargin=True, zeroline=True, zerolinecolor=MID if zero else GREY, tickfont_color=INK)
    return fig


def show(fig, key=None): st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=key)


def bars(series: dict, title=None, x=YEARS, h=340, y="₹ crore", colors=SERIES, mode="group"):
    f = go.Figure()
    for (n, v), c in zip(series.items(), colors):
        f.add_bar(x=list(x), y=v, name=n, marker=dict(color=c, cornerradius=3, line=dict(color=WHITE, width=1)), hovertemplate="%{y:,.1f}")
    f.update_layout(barmode=mode)
    return style(f, h, title, y, len(series) > 1, True)


def lines(series: dict, title=None, x=YEARS, h=340, y="₹ crore", colors=SERIES, label_end=True):
    f = go.Figure()
    for (n, v), c in zip(series.items(), colors):
        v = list(v)
        f.add_scatter(x=list(x), y=v, name=n, mode="lines+markers", line=dict(color=c, width=2.5), marker=dict(size=8, line=dict(color=WHITE, width=2)), hovertemplate="%{y:,.1f}")
    return style(f, h, title, y, len(series) > 1, True)


def footer():
    html("""<div class="bleed foot"><div class="in" style="padding:40px 24px"><div class="two w" style="align-items:start"><div>
    <div class="cond" style="font-size:1.7rem;margin-bottom:10px">IronGrid Energy</div>
    <p>Concept-stage venture. Founder-funded to date. All projections are management planning assumptions. Nothing here is an offer of securities, a valuation opinion, or a record of funds received.</p></div>
    <div><p>Investor data: Tracxn, December 2026, used in extract with attribution. Market evidence is dated and linked on the Tools and audit page. Photographs are reference images of third-party installations, not IronGrid equipment.</p></div></div></div></div>""")
