"""Consistency checks on the risk workbook. These test the data, not any security control.
Run from the repository root: python tests/check_consistency.py"""
import sys
from datetime import date
from pathlib import Path
from openpyxl import load_workbook

wb = load_workbook(Path(__file__).resolve().parents[1] / "05-Risk-Assessment" / "risk-dashboard" / "MADHOUSE-Risk-Workbook.xlsx", data_only=True)

def rows(name):
    values = list(wb[name].values)
    head = [str(h).strip() for h in values[0]]
    return [dict(zip(head, r)) for r in values[1:] if r[0]]

assets = {a["Asset ID"]: a for a in rows("Asset Inventory")}
threats = {t["Threat ID"]: t for t in rows("Threat Register")}
risks = rows("Risk management and treatment")
L, I = "Likelihood (1–3)", "Impact (1–3)"
level = lambda s: "High" if s >= 6 else "Medium" if s >= 3 else "Low"
rank = {"Low": 1, "Medium": 2, "High": 3}
target = lambda s: date(2027, 1, 31) if s == 9 else date(2027, 3, 31) if s == 6 else date(2027, 6, 30)
failed = 0

def check(name, results):
    global failed
    ok = sum(results)
    good = bool(results) and ok == len(results)
    failed += not good
    print(f"{'PASS' if good else 'FAIL'}  {ok:>2}/{len(results):<2}  {name}")

check("Inherent score and level", [r["Inherent Risk Score"] == r[L] * r[I] and r["Inherent Risk Level"] == level(r[L] * r[I]) for r in risks])
check("Residual score and level", [r["Residual Risk Score"] == r["Residual Likelihood"] * r["Residual Impact"] and r["Residual Risk Level"] == level(r["Residual Risk Score"]) for r in risks])
check("Residual not above inherent", [r["Residual Risk Score"] <= r["Inherent Risk Score"] for r in risks])
check("Risk matches its threat (asset, L, I)", [(t := threats.get(r["Threat ID"])) is not None and t["Asset ID"] == r["Asset ID"] and t[L] == r[L] and t[I] == r[I] for r in risks])
check("Risk asset matches inventory", [r["Asset ID"] in assets and assets[r["Asset ID"]]["Asset Name"] == r["Asset Name"] for r in risks])
check("Importance is highest CIA rating", [a["Asset Importance"] == max((a["Confidentiality"], a["Integrity"], a["Availability"]), key=rank.get) for a in assets.values()])
check("High risks are not accepted", [r["Treatment Option"] not in (None, "", "Accept") for r in risks if r["Inherent Risk Level"] == "High"])
check("Target date follows AS08", [r["Target Date"] is not None and r["Target Date"].date() == target(r["Inherent Risk Score"]) for r in risks])
check("Control and CSF 2.0 mapping present", [bool(r["Proposed Controls"] and r["NIST CSF 2.0 Mapping"]) for r in risks])
count = lambda key: tuple(sum(r[key] == v for r in risks) for v in ("High", "Medium", "Low"))
check("Totals match the report (23; 17/6/0; 0/15/8)", [(len(risks), count("Inherent Risk Level"), count("Residual Risk Level")) == (23, (17, 6, 0), (0, 15, 8))])
sys.exit(1 if failed else 0)
