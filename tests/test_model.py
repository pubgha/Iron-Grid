"""Run with: python -m pytest tests -q   (portal engine must equal the workbook)"""
import sys
from pathlib import Path
import numpy as np, openpyxl
ROOT = Path(__file__).parent.parent; sys.path.insert(0, str(ROOT))
from core.engine import load_assumptions, run, flex
from core.valuation import value_all, CASES, METHODS
F = ROOT / "data" / "IronGrid_Integrated_Model.xlsx"
wb = openpyxl.load_workbook(F, data_only=True); p = load_assumptions(F.read_bytes()); r = run(p); v = value_all(p)
row = lambda s, n: np.array([wb[s].cell(n, c).value for c in range(2, 10)], float)

def test_statements():
    for s, n, k in [("Income Statement", 5, "rev"), ("Income Statement", 13, "ebitda"), ("Income Statement", 16, "interest"), ("Income Statement", 19, "pat"),
                    ("Cash Flow", 8, "ocf"), ("Cash Flow", 15, "cash"), ("Balance Sheet", 11, "assets"), ("Balance Sheet", 16, "liab"),
                    ("Debt Schedule", 8, "debt"), ("Debt Schedule", 7, "repay"), ("DCF Valuation", 10, "fcff")]:
        assert np.allclose(row(s, n), r[k], atol=1e-6), (s, k)

def test_balance_and_caps():
    assert np.abs(r["check"]).max() < 1e-9 and r["gap"].max() < 1e-9
    assert p["draw"].sum() <= 50 and p["equity"].sum() <= 10

def test_valuation_matches_workbook():
    z = wb["Valuation Summary"]
    for i, m in enumerate(METHODS, 5):
        assert np.allclose([z.cell(i, c).value for c in (2, 3, 4)], v["table"][m], atol=1e-6), m
    assert abs(z["F11"].value - v["weighted"]) < 1e-6 and abs(z["B20"].value - v["stake"]) < 1e-9
    assert abs(z["B21"].value - v["cases"]["Base"]["irr"]) < 1e-9 and abs(z["B22"].value - v["moic"]) < 1e-6

def test_balances_under_stress():
    for k in (dict(price=.36), dict(volume=2), dict(debt=0, equity=0), dict(growth_pp=-40, margin_pp=10, rate=.24), *CASES.values()):
        assert np.abs(run(flex(p, **k))["check"]).max() < 1e-8

def test_weights_and_probabilities():
    assert abs(sum(v["weights"].values()) - 1) < 1e-12 and abs(sum(v["inputs"]["probs"]) - 1) < 1e-12
