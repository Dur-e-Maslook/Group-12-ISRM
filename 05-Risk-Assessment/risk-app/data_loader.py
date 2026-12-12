"""Reads the Excel workbook and turns it into tidy tables (pandas DataFrames).
Every number the dashboard shows is calculated here from the workbook, never typed in by hand."""
import re
import pandas as pd

import config
from risk_rules import calculate_score, level_of

ASSET_COLUMNS = ["asset_id", "name", "category", "data_handled", "purpose", "hosting", "owner",
                 "confidentiality", "integrity", "availability", "importance"]
THREAT_COLUMNS = ["threat_id", "asset_id", "asset_name", "threat", "vulnerability", "consequence",
                  "existing_controls", "recommended_controls", "risk_id", "likelihood", "impact"]
RISK_COLUMNS = ["risk_id", "asset_id", "asset_name", "threat", "vulnerability", "likelihood", "impact",
                "excel_score", "excel_level", "strategy", "controls", "res_likelihood", "res_impact",
                "excel_res_score", "excel_res_level", "status", "threat_id", "rationale", "owner",
                "target_date", "feasibility", "nist_mapping", "excel_rank"]


def read_sheet(sheet_name, column_names):
    """Read one sheet and give its columns short, clear names (by position)."""
    table = pd.read_excel(config.WORKBOOK_FILE, sheet_name=sheet_name)
    if len(table.columns) != len(column_names):
        raise ValueError("Sheet '" + sheet_name + "' has " + str(len(table.columns)) +
                         " columns but the dashboard expects " + str(len(column_names)))
    table.columns = column_names
    return table.dropna(how="all")


def load_assets():
    return read_sheet(config.SHEET_ASSETS, ASSET_COLUMNS)


def load_threats():
    return read_sheet(config.SHEET_THREATS, THREAT_COLUMNS)


def load_risks():
    """Risk register with scores and levels recalculated from likelihood and impact."""
    risks = read_sheet(config.SHEET_RISKS, RISK_COLUMNS)
    risks["score"] = [calculate_score(l, i) for l, i in zip(risks["likelihood"], risks["impact"])]
    risks["level"] = [level_of(s) for s in risks["score"]]
    risks["res_score"] = [calculate_score(l, i) for l, i in zip(risks["res_likelihood"], risks["res_impact"])]
    risks["res_level"] = [level_of(s) for s in risks["res_score"]]
    # Treatment ID and plain control text come from text such as "TR01: Enforce MFA; ..."
    parts = risks["controls"].astype(str).str.extract(r"^(TR\d+):\s*(.*)$", flags=re.DOTALL)
    risks["treatment_id"] = parts[0]
    risks["control_text"] = parts[1].fillna(risks["controls"].astype(str))
    # Priority: higher score first, then higher impact, then the order in the sheet
    order = risks.sort_values(["score", "impact"], ascending=[False, False], kind="stable")
    risks["rank"] = 0
    risks.loc[order.index, "rank"] = range(1, len(order) + 1)
    return risks.sort_values("rank")


def load_nist(risks):
    """One row per (risk, NIST CSF 2.0 category). Text like 'PR.AA Identity Management, ...; DE.CM ...'."""
    rows = []
    for _, risk in risks.iterrows():
        for item in str(risk["nist_mapping"]).split(";"):
            item = item.strip()
            match = re.match(r"^([A-Z]{2})\.([A-Z]{2})\s+(.*)$", item)
            if not match:
                continue
            rows.append({
                "risk_id": risk["risk_id"],
                "treatment_id": risk["treatment_id"],
                "control": risk["control_text"],
                "function_code": match.group(1),
                "function": config.NIST_FUNCTIONS.get(match.group(1), match.group(1)),
                "category_code": match.group(1) + "." + match.group(2),
                "category": match.group(3),
            })
    return pd.DataFrame(rows)


def check_data(assets, threats, risks):
    """Consistency checks between the sheets. Returns a list of problems (empty list = all good)."""
    problems = []
    asset_ids = set(assets["asset_id"])
    threat_ids = set(threats["threat_id"])
    for _, risk in risks.iterrows():
        if risk["asset_id"] not in asset_ids:
            problems.append(risk["risk_id"] + ": asset " + str(risk["asset_id"]) + " is not in the Asset Inventory")
        if risk["threat_id"] not in threat_ids:
            problems.append(risk["risk_id"] + ": threat " + str(risk["threat_id"]) + " is not in the Threat Register")
        if risk["score"] != risk["excel_score"]:
            problems.append(risk["risk_id"] + ": Excel score differs from Likelihood x Impact")
        if risk["res_score"] != risk["excel_res_score"]:
            problems.append(risk["risk_id"] + ": Excel residual score differs from Likelihood x Impact")
    for asset_id in asset_ids - set(risks["asset_id"]):
        problems.append(asset_id + ": asset has no risk")
    for threat_id in threat_ids - set(risks["threat_id"]):
        problems.append(threat_id + ": threat has no risk")
    return problems