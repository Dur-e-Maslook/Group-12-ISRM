"""Run this to check that the dashboard can read your workbook: python test_data.py"""
import data_loader

assets = data_loader.load_assets()
threats = data_loader.load_threats()
risks = data_loader.load_risks()
nist = data_loader.load_nist(risks)

print("Assets:", len(assets))
print("Threats:", len(threats))
print("Risks:", len(risks))
print("Risk levels now:", risks["level"].value_counts().to_dict())
print("Risk levels after treatment:", risks["res_level"].value_counts().to_dict())
print("Treatments with an ID:", int(risks["treatment_id"].notna().sum()))
print("NIST mappings:", len(nist), "| functions used:", sorted(nist["function"].unique()))
print()
print("Top 3 risks:")
print(risks[["rank", "risk_id", "asset_id", "score", "level", "res_score", "res_level"]].head(3).to_string(index=False))
print()
problems = data_loader.check_data(assets, threats, risks)
if problems:
    print("PROBLEMS FOUND:")
    for p in problems:
        print(" -", p)
else:
    print("DATA CHECK PASSED: the sheets are consistent.")