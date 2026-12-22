"""Shared state: one set of levers drives every page."""
from pathlib import Path
import streamlit as st
from core.engine import load_assumptions, run, flex
from core.valuation import value_all, DEFAULTS, CASES
from core.ui import note

DATA = Path(__file__).parent.parent / "data" / "IronGrid_Integrated_Model.xlsx"


@st.cache_data
def _load(blob): return load_assumptions(blob)


def blob() -> bytes: return st.session_state.get("model_blob") or DATA.read_bytes()


def plan() -> dict: return _load(blob())


def default_levers() -> dict:
    p = plan()
    return dict(price=int(p["price"][2]), volume=float(p["deliveries"][2]), cost=int(p["unit_cost"][2]), margin=0.0, growth=0, fixed=100,
                equity=float(p["equity"].sum()), debt=float(p["draw"].sum()), rate=float(p["rate"][0] * 100), wacc=p["wacc"] * 100, g=p["g"] * 100,
                x_rev=1.26, x_ebitda=6.6)


def levers() -> dict:
    if "lv" not in st.session_state: st.session_state.lv = default_levers()
    return st.session_state.lv


def apply(lv: dict) -> dict:
    p = plan()
    return flex(p, price=lv["price"] / p["price"][2], volume=lv["volume"] / p["deliveries"][2], cost=lv["cost"] / p["unit_cost"][2], fixed=lv["fixed"] / 100,
                growth_pp=lv["growth"], margin_pp=lv["margin"], equity=lv["equity"], debt=lv["debt"], rate=lv["rate"] / 100)


def val_inputs(lv: dict) -> dict:
    d = default_levers()
    o = dict(wacc=lv["wacc"] / 100, g=lv["g"] / 100, pre=st.session_state.get("pre", DEFAULTS["pre"]))
    if lv["x_rev"] != d["x_rev"]: o["x_rev"] = lv["x_rev"]
    if lv["x_ebitda"] != d["x_ebitda"]: o["x_ebitda"] = lv["x_ebitda"]
    return o


def is_live() -> bool: return bool(st.session_state.get("live")) and levers() != default_levers()


def active() -> dict:
    """Assumptions in force on this page: the plan, or the scenario if it is switched on."""
    return apply(levers()) if is_live() else plan()


def valuation(p=None) -> dict:
    lv = levers() if is_live() else default_levers()
    return value_all(p or active(), **val_inputs(lv))


def banner():
    if is_live(): note("<b>Your scenario is on.</b> Figures on this page use the settings from the Scenario page, not the management plan. Switch it off there.", True)


def case_params(name: str) -> dict:
    p = active()
    return p if name == "Management plan" else flex(p, **CASES[name.split()[0]])
