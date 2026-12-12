"""Settings used by every part of the dashboard. Change names or colours here, in one place."""

UNIVERSITY_NAME = "MAD HOUSE University"
WORKBOOK_FILE = "MADHOUSE-Risk-Workbook.xlsx"

# Names of the Excel sheets the dashboard reads
SHEET_ASSETS = "Asset Inventory"
SHEET_THREATS = "Threat Register"
SHEET_RISKS = "Risk management and treatment"

# Risk levels, in the order we show them, and one colour for each (used everywhere)
LEVELS = ["High", "Medium", "Low"]
LEVEL_COLORS = {"High": "#d9534f", "Medium": "#f0ad4e", "Low": "#5cb85c"}

# The six NIST CSF 2.0 functions: code -> name
NIST_FUNCTIONS = {
    "GV": "Govern",
    "ID": "Identify",
    "PR": "Protect",
    "DE": "Detect",
    "RS": "Respond",
    "RC": "Recover",
}