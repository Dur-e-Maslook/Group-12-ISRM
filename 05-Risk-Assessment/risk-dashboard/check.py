from openpyxl import load_workbook


def level_of(score):
    # Project rule: 1-2 = Low, 3-4 = Medium, 6-9 = High
    if score <= 2:
        return "Low"
    if score <= 4:
        return "Medium"
    return "High"


workbook = load_workbook("MADHOUSE-Risk-Workbook.xlsx", data_only=True)

risk_rows = []
for row in workbook["Risk management and treatment"].iter_rows(min_row=2, values_only=True):
    if row[0]:
        risk_rows.append(row)

asset_ids = []
for row in workbook["Asset Inventory"].iter_rows(min_row=2, values_only=True):
    if row[0]:
        asset_ids.append(row[0])

threat_ids = []
for row in workbook["Threat Register"].iter_rows(min_row=2, values_only=True):
    if row[0]:
        threat_ids.append(row[0])

problems = []

# ---- Check 1: Python scores and levels agree with Excel ----
for row in risk_rows:
    risk_id = row[0]
    score = row[5] * row[6]
    res_score = row[11] * row[12]
    if score != row[7]:
        problems.append(risk_id + ": inherent score differs from Excel")
    if level_of(score) != row[8]:
        problems.append(risk_id + ": inherent level differs from Excel")
    if res_score != row[13]:
        problems.append(risk_id + ": residual score differs from Excel")
    if level_of(res_score) != row[14]:
        problems.append(risk_id + ": residual level differs from Excel")
print("Check 1 - scores and levels (", len(risk_rows), "risks ): done")

# ---- Check 2: Python priority rank agrees with Excel ----
def rank_key(row):
    # Higher score first, then higher impact first (same rule as the dashboard)
    return (-(row[5] * row[6]), -row[6])


ranked = sorted(risk_rows, key=rank_key)
position = 1
for row in ranked:
    if position != row[22]:
        problems.append(row[0] + ": rank " + str(position) + " in Python, " + str(row[22]) + " in Excel")
    position = position + 1
print("Check 2 - priority rank: done")

# ---- Check 3: traceability between sheets ----
used_assets = []
used_threats = []
for row in risk_rows:
    if row[1] not in asset_ids:
        problems.append(row[0] + ": asset " + str(row[1]) + " is not in the Asset Inventory")
    if row[16] not in threat_ids:
        problems.append(row[0] + ": threat " + str(row[16]) + " is not in the Threat Register")
    used_assets.append(row[1])
    used_threats.append(row[16])
for asset in asset_ids:
    if asset not in used_assets:
        problems.append(asset + ": asset has no risk")
for threat in threat_ids:
    if threat not in used_threats:
        problems.append(threat + ": threat has no risk")
print("Check 3 - traceability:", len(asset_ids), "assets,", len(threat_ids), "threats,", len(risk_rows), "risks: done")

print()
if problems:
    print("PROBLEMS FOUND:", len(problems))
    for problem in problems:
        print(" -", problem)
else:
    print("ALL CHECKS PASSED: no differences between the dashboard logic and the workbook.")