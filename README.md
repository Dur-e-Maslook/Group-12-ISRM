# Group 12: Information Security Risk Management for a Simulated University IT Environment

**University (fictional):** MAD HOUSE University
**Course:** Information Security, Semester Project

## Group Members
| Member | Main Responsibility |
|---|---|
| Dur e Maslook (Group Leader) | Threats, vulnerabilities, existing controls |
| Anam Nadeem | Scope, asset inventory, documentation coordination |
| Mustafa Shakir | Risk scoring, prioritization, treatment planning |

All members review and understand the whole project.

## Methodology
- Risk assessment guidance: NIST SP 800-30 Rev. 1
- Control mapping: NIST Cybersecurity Framework 2.0
- Qualitative 3x3 matrix. Risk Score = Likelihood x Impact

## ID Convention
| Item | Format | Example |
|---|---|---|
| Asset | A## | A01 |
| Threat scenario | T## | T01 |
| Vulnerability | V## | V01 |
| Existing control | EC## | EC01 |
| Risk | R## | R01 |
| Treatment | TR## | TR01 |
| Assumption | AS## | AS01 |

## Folder Structure
- 00-Project-Management: where to find the assumptions
- 01-Project-Scope: university profile and boundary
- 02-Asset-Inventory: asset inventory
- 03-System-Diagrams: network and boundary diagrams
- 04-Threat-Analysis: threat and vulnerability register
- 05-Risk-Assessment: workbook, dashboard and data loader
- 06-Risk-Treatment: treatment plan and residual risk
- 07-Framework-Mapping: NIST CSF 2.0 mapping
- 08-Technical-Report: report (PDF and Word)
- 09-Presentation: slides
- 10-Demonstration: demo video link
- tests: consistency checks

## Setup and Run
Requirements: Python 3 and a web browser. From the repository root:

```bash
pip install -r requirements.txt
cd 05-Risk-Assessment/risk-dashboard
python dashboard.py
python check.py
```

`dashboard.py` rewrites `risk_dashboard.html`; open that file in a browser.

Data loader check:

```bash
cd ../risk-app
python test_data.py
```

## Tests
From the repository root:

```bash
python tests/check_consistency.py
```

The saved output is in `tests/results.txt`. These checks test the risk data, not any security control.

All data in this project is fictional. No real systems are tested, and the proposed controls have not been implemented or verified.
