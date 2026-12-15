import html
from openpyxl import load_workbook


def level_of(score):
    # Project rule: 1-2 = Low, 3-4 = Medium, 6-9 = High
    if score <= 2:
        return "Low"
    if score <= 4:
        return "Medium"
    return "High"


def sort_key(risk):
    # Higher score first, then higher impact first.
    return (-risk["score"], -risk["impact"])


def build_matrix(risks, likelihood_key, impact_key):
    # grid[(likelihood, impact)] holds the list of risk IDs in that cell
    grid = {}
    for likelihood in (1, 2, 3):
        for impact in (1, 2, 3):
            grid[(likelihood, impact)] = []
    for risk in risks:
        cell = (risk[likelihood_key], risk[impact_key])
        grid[cell].append(risk["id"])
    return grid


workbook = load_workbook("MADHOUSE-Risk-Workbook.xlsx", data_only=True)
sheet = workbook["Risk management and treatment"]
rows = list(sheet.iter_rows(values_only=True))

risks = []
for row in rows[1:]:
    if not row[0]:
        continue
    risk = {
        "id": row[0],
        "asset": row[1],
        "threat": row[3],
        "likelihood": row[5],
        "impact": row[6],
        "res_likelihood": row[11],
        "res_impact": row[12],
        "owner": row[18],
        "date": row[19],
        "vuln": row[4],
        "controls": row[10],
        "why": row[17],
        "csf": row[21],
    }
    risk["score"] = risk["likelihood"] * risk["impact"]
    risk["level"] = level_of(risk["score"])
    risk["res_score"] = risk["res_likelihood"] * risk["res_impact"]
    risk["res_level"] = level_of(risk["res_score"])
    risks.append(risk)

risks.sort(key=sort_key)

# ---- Step 12: read the other sheets for the Overview tab ----
profile = {}
for row in workbook["University Profile"].iter_rows(min_row=2, values_only=True):
    if row[1]:
        profile[str(row[1]).strip()] = row[2]

assets = []
for row in workbook["Asset Inventory"].iter_rows(min_row=2, values_only=True):
    if row[0]:
        assets.append({"id": row[0], "name": row[1], "hosting": row[5], "importance": row[10]})

threat_ids = []
for row in workbook["Threat Register"].iter_rows(min_row=2, values_only=True):
    if row[0]:
        threat_ids.append(row[0])

# Edit this list as your work progresses. Status can be: Done, Draft or Not started.
DELIVERABLES = [
    ("1", "System boundary, assumptions and asset inventory", "Draft", "Boundary diagram, University Profile document, Asset Inventory sheet"),
    ("2", "Threat and vulnerability register", "Draft", "Threat Register sheet"),
    ("3", "Risk matrix and prioritized risk register", "Draft", "Risk Matrix sheet, Risk register sheet, Risks tab"),
    ("4", "Risk treatment plan with owners and target dates", "Draft", "Risk register sheet (TR01 and onwards)"),
    ("5", "Mapping of controls to NIST CSF 2.0", "Draft", "Mapping column; still to be verified against the official NIST document"),
    ("6a", "Technical report", "Not started", ""),
    ("6b", "Presentation", "Not started", ""),
    ("6c", "Demo video (5 to 8 minutes)", "Not started", ""),
    ("+", "Data-flow diagram", "Not started", "Required by the master plan"),
    ("+", "Dashboard (extra credit)", "Draft", "This page"),
    ("+", "Business impact analysis (extra credit)", "Draft", "Business Impact Analysis sheet"),
    ("+", "Tabletop incident scenario (extra credit)", "Draft", "Scenario written; the exercise has not been run yet"),
]
STATUS_COLORS = {"Done": "#81c784", "Draft": "#ffd54f", "Not started": "#cfd8dc"}

levels = ["High", "Medium", "Low"]
inherent_counts = {}
residual_counts = {}
for name in levels:
    inherent_counts[name] = 0
    residual_counts[name] = 0

for risk in risks:
    inherent_counts[risk["level"]] = inherent_counts[risk["level"]] + 1
    residual_counts[risk["res_level"]] = residual_counts[risk["res_level"]] + 1

inherent_matrix = build_matrix(risks, "likelihood", "impact")
residual_matrix = build_matrix(risks, "res_likelihood", "res_impact")

COLORS = {"High": "#e57373", "Medium": "#ffd54f", "Low": "#81c784"}


# ---- Step 6: summary cards ----
def make_card(number, label, color, action):
    return ('<div class="card click" title="Click to filter the register" onclick="' + action +
            '" style="border-top:5px solid ' + color + '">'
            '<div class="number">' + str(number) + '</div>'
            '<div class="label">' + label + '</div></div>')


# ---- Step 7: matrices, bars and the top-10 table ----
def matrix_html(grid, title, mode):
    names = {1: "Low", 2: "Medium", 3: "High"}
    out = '<div class="box"><h3>' + title + '</h3><table class="matrix">'
    out = out + '<tr><th></th><th colspan="3">Impact</th></tr>'
    out = out + '<tr><th>Likelihood</th>'
    for impact in (1, 2, 3):
        out = out + '<th>' + str(impact) + ' ' + names[impact] + '</th>'
    out = out + '</tr>'
    for likelihood in (3, 2, 1):
        out = out + '<tr><th>' + str(likelihood) + ' ' + names[likelihood] + '</th>'
        for impact in (1, 2, 3):
            score = likelihood * impact
            ids = ", ".join(grid[(likelihood, impact)])
            color = COLORS[level_of(score)]
            click = ""
            if ids != "":
                click = (' class="click" title="Click to show these risks in the register" onclick="pickCell(\'' +
                         mode + '\',' + str(likelihood) + ',' + str(impact) + ')"')
            out = out + ('<td' + click + ' style="background:' + color + '"><b>' + str(score) +
                         '</b><br><span class="ids">' + ids + '</span></td>')
        out = out + '</tr>'
    return out + '</table></div>'


def bars_html(inherent_counts, residual_counts, total):
    out = '<div class="box"><h3>Inherent vs residual</h3>'
    for name in levels:
        out = out + '<div class="barrow"><span class="barlabel">' + name + '</span>'
        for label, counts in (("Inherent", inherent_counts), ("Residual", residual_counts)):
            width = 100.0 * counts[name] / total
            out = out + ('<div class="bartrack"><div class="bar" style="width:' + str(round(width, 1)) +
                         '%;background:' + COLORS[name] + '"></div><span class="barnum">' +
                         label + ': ' + str(counts[name]) + '</span></div>')
        out = out + '</div>'
    return out + '</div>'


def badge(level, score):
    return ('<span class="badge" style="background:' + COLORS[level] + '">' +
            level + ' (' + str(score) + ')</span>')


def top_table_html(risks, count):
    out = ('<table class="reg"><tr><th>Rank</th><th>Risk</th><th>Asset</th><th>Threat</th>'
           '<th>Inherent</th><th>Residual (expected)</th></tr>')
    rank = 1
    for risk in risks[:count]:
        out = out + ('<tr class="risk" title="Click to open this risk in the register" onclick="openRisk(\'' +
                     risk["id"] + '\')"><td>' + str(rank) + '</td><td><b>' + risk["id"] + '</b></td><td>' +
                     risk["asset"] + '</td><td>' + html.escape(str(risk["threat"])) + '</td><td>' +
                     badge(risk["level"], risk["score"]) + '</td><td>' +
                     badge(risk["res_level"], risk["res_score"]) + '</td></tr>')
        rank = rank + 1
    return out + '</table>'


# ---- Step 8: full register with filter and search ----
def date_text(value):
    if value is None:
        return ""
    return value.strftime("%d %b %Y")


def full_register_html(risks):
    out = ('<table class="reg" id="register"><tr>'
           '<th class="sort" onclick="sortBy(\'rank\', true)">Rank</th>'
           '<th class="sort" onclick="sortBy(\'id\', false)">Risk</th>'
           '<th class="sort" onclick="sortBy(\'asset\', false)">Asset</th>'
           '<th class="sort" onclick="sortBy(\'threat\', false)">Threat</th>'
           '<th class="sort" onclick="sortBy(\'score\', true)">Inherent</th>'
           '<th class="sort" onclick="sortBy(\'res\', true)">Residual (expected)</th>'
           '<th class="sort" onclick="sortBy(\'owner\', false)">Owner</th>'
           '<th class="sort" onclick="sortBy(\'date\', true)">Target date</th></tr>')
    rank = 1
    for risk in risks:
        date_number = "0"
        if risk["date"] is not None:
            date_number = risk["date"].strftime("%Y%m%d")
        out = out + ('<tr class="risk" data-id="' + risk["id"] + '" data-rank="' + str(rank) +
                     '" data-score="' + str(risk["score"]) + '" data-res="' + str(risk["res_score"]) +
                     '" data-asset="' + risk["asset"] + '" data-threat="' + html.escape(str(risk["threat"])) +
                     '" data-owner="' + html.escape(str(risk["owner"])) + '" data-date="' + date_number +
                     '" data-rlevel="' + risk["res_level"] +
                     '" data-level="' + risk["level"] + '" data-l="' + str(risk["likelihood"]) +
                     '" data-i="' + str(risk["impact"]) + '" data-rl="' + str(risk["res_likelihood"]) +
                     '" data-ri="' + str(risk["res_impact"]) + '" onclick="toggleDetail(this)">'
                     '<td>' + str(rank) + '</td><td><b>' + risk["id"] +
                     '</b></td><td>' + risk["asset"] + '</td><td>' + html.escape(str(risk["threat"])) +
                     '</td><td>' + badge(risk["level"], risk["score"]) + '</td><td>' +
                     badge(risk["res_level"], risk["res_score"]) + '</td><td>' +
                     html.escape(str(risk["owner"])) + '</td><td>' + date_text(risk["date"]) + '</td></tr>')
        out = out + ('<tr class="detail" style="display:none"><td colspan="8">'
                     '<b>Vulnerability:</b> ' + html.escape(str(risk["vuln"])) + '<br>'
                     '<b>Proposed controls:</b> ' + html.escape(str(risk["controls"])) + '<br>'
                     '<b>Why these scores:</b> ' + html.escape(str(risk["why"])) + '<br>'
                     '<b>NIST CSF 2.0:</b> ' + html.escape(str(risk["csf"])) + '</td></tr>')
        rank = rank + 1
    return out + '</table>'


# ---- Step 12: Overview tab ----
def count_by(items, key):
    counts = {}
    for item in items:
        value = item[key]
        counts[value] = counts.get(value, 0) + 1
    return counts


def plain_card(number, label, color):
    return ('<div class="card" style="border-top:5px solid ' + color + '">'
            '<div class="number">' + str(number) + '</div><div class="label">' + label + '</div></div>')


def check_line(ok, text):
    mark = "OK" if ok else "PROBLEM"
    color = "#81c784" if ok else "#e57373"
    return ('<div class="checkline"><span class="badge" style="background:' + color + '">' + mark +
            '</span> ' + html.escape(text) + '</div>')


def overview_html(cards):
    out = '<h2>The university</h2>'
    users = int(profile["Students"]) + int(profile["Faculty Members"]) + int(profile["Administrative Staff"]) + int(profile["IT Administrators"])
    out = out + plain_card(profile["Students"], "Students", "#607d8b")
    out = out + plain_card(profile["Faculty Members"], "Faculty members", "#607d8b")
    out = out + plain_card(profile["Administrative Staff"], "Administrative staff", "#607d8b")
    out = out + plain_card(profile["IT Administrators"], "IT administrators", "#607d8b")
    out = out + plain_card(users, "Individual accounts", "#607d8b")
    out = out + plain_card(profile["Number of Laboratories"], "Computer laboratories", "#607d8b")
    out = out + ('<div class="sub">Hosting model: ' + html.escape(str(profile["Hosting Model"])) +
                 '. Network segments: ' + html.escape(str(profile["Wi-Fi Networks"])) + '.</div>')

    hosting = count_by(assets, "hosting")
    importance = count_by(assets, "importance")
    owners = sorted(set(str(r["owner"]) for r in risks))
    treatments = 0
    for r in risks:
        if str(r["controls"]).startswith("TR"):
            treatments = treatments + 1

    out = out + '<h2>The project in numbers</h2>'
    out = out + plain_card(len(assets), "Assets", "#607d8b")
    out = out + plain_card(hosting.get("Cloud", 0), "Cloud-hosted assets", "#64b5f6")
    out = out + plain_card(hosting.get("On-Campus", 0), "On-campus assets", "#64b5f6")
    out = out + plain_card(len(threat_ids), "Threat scenarios", "#607d8b")
    out = out + plain_card(len(risks), "Risks", "#607d8b")
    out = out + plain_card(treatments, "Treatments", "#607d8b")
    out = out + plain_card(len(owners), "Risk owners", "#607d8b")
    out = out + '<div class="sub">Risk owners: ' + html.escape(", ".join(owners)) + '.</div>'

    out = out + '<h2>Assets by importance</h2>'
    for name in levels:
        out = out + plain_card(importance.get(name, 0), name + " importance", COLORS[name])

    out = out + '<h2>Risk snapshot</h2><div class="sub">Click a card to open those risks in the Risks tab.</div>' + cards

    used_assets = [r["asset"] for r in risks]
    asset_ids = [a["id"] for a in assets]
    no_risk = [a for a in asset_ids if a not in used_assets]
    bad_asset = [r["id"] for r in risks if r["asset"] not in asset_ids]
    out = out + '<h2>Consistency checks</h2>'
    out = out + check_line(len(no_risk) == 0, "Every asset has at least one risk" + ("" if not no_risk else ": " + ", ".join(no_risk)))
    out = out + check_line(len(bad_asset) == 0, "Every risk points to an asset in the inventory" + ("" if not bad_asset else ": " + ", ".join(bad_asset)))
    out = out + check_line(len(threat_ids) == len(risks), "Threat scenarios (" + str(len(threat_ids)) + ") and risks (" + str(len(risks)) + ") match in number")
    out = out + '<div class="sub">The full checks are in check.py.</div>'

    out = out + '<h2>Deliverables progress</h2>'
    out = out + '<div class="sub">Edit the DELIVERABLES list in dashboard.py to update this table.</div>'
    out = out + '<table class="reg"><tr><th>No.</th><th>Deliverable</th><th>Status</th><th>Where</th></tr>'
    for number, name, status, where in DELIVERABLES:
        out = out + ('<tr><td>' + number + '</td><td>' + html.escape(name) + '</td><td><span class="badge" style="background:' +
                     STATUS_COLORS[status] + '">' + status + '</span></td><td>' + html.escape(where) + '</td></tr>')
    return out + '</table>'


cards = make_card(len(risks), "Total risks", "#607d8b", "resetAll()")
for name in levels:
    cards = cards + make_card(inherent_counts[name], name + " now (inherent)", COLORS[name],
                              "pickLevel('inh','" + name + "')")
for name in levels:
    cards = cards + make_card(residual_counts[name], name + " after treatment (expected)", COLORS[name],
                              "pickLevel('res','" + name + "')")

matrices = (matrix_html(inherent_matrix, "Inherent risk matrix", "inh") +
            matrix_html(residual_matrix, "Residual risk matrix (expected)", "res"))
bars = bars_html(inherent_counts, residual_counts, len(risks))
top_table = top_table_html(risks, 10)
full_register = full_register_html(risks)
overview = overview_html(cards)

page = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>MAD HOUSE University - Project Dashboard</title>
<style>
  body { font-family: Arial, sans-serif; background: #f4f6f8; margin: 0; padding: 20px; }
  h1 { margin: 0 0 4px 0; }
  h2 { margin: 26px 0 10px 0; }
  h3 { margin: 0 0 10px 0; font-size: 15px; }
  .sub { color: #555; font-size: 13px; margin-bottom: 16px; }
  .card { display: inline-block; width: 150px; background: white; padding: 12px;
          margin: 0 10px 10px 0; border-radius: 6px; vertical-align: top; }
  .number { font-size: 30px; font-weight: bold; }
  .label { font-size: 12px; color: #555; }
  .box { display: inline-block; vertical-align: top; background: white; border-radius: 6px;
         padding: 14px; margin: 0 14px 14px 0; }
  table { border-collapse: collapse; font-size: 13px; }
  .matrix td, .matrix th { border: 1px solid #999; padding: 8px; text-align: center;
                           width: 105px; height: 58px; }
  .matrix th { background: #eceff1; height: auto; }
  .ids { font-size: 11px; }
  .barrow { margin-bottom: 12px; width: 330px; }
  .barlabel { display: block; font-weight: bold; font-size: 13px; margin-bottom: 3px; }
  .bartrack { background: #eceff1; height: 20px; margin-bottom: 3px; position: relative; }
  .bar { height: 20px; }
  .barnum { position: absolute; left: 6px; top: 3px; font-size: 11px; }
  .reg { background: white; width: 100%; }
  .reg th { background: #37474f; color: white; text-align: left; padding: 8px; }
  .reg td { border-bottom: 1px solid #ddd; padding: 7px; vertical-align: top; }
  .filters { margin-bottom: 10px; font-size: 13px; }
  select, input { padding: 5px; font-size: 13px; }
  .note { font-size: 12px; color: #555; margin-top: 14px; }
  .card.click { cursor: pointer; }
  .card.click:hover { outline: 3px solid #37474f; }
  .reg th.sort { cursor: pointer; }
  .reg th.sort:hover { background: #546e7a; }
  .matrix td.click { cursor: pointer; }
  .matrix td.click:hover { outline: 3px solid #37474f; }
  .reg tr.risk { cursor: pointer; }
  .reg tr.risk:hover { background: #eef3f7; }
  .detail td { background: #fafafa; font-size: 12px; line-height: 1.6; padding: 10px 14px; }
  .nav { margin: 6px 0 4px 0; }
  .nav button { padding: 9px 18px; border: 0; background: #cfd8dc; margin-right: 4px; cursor: pointer; font-size: 14px; }
  .nav button.active { background: #37474f; color: white; }
  .checkline { margin-bottom: 6px; font-size: 14px; }
  .badge { padding: 2px 7px; border-radius: 10px; font-size: 12px; white-space: nowrap; }
</style>
</head>
<body>
<h1>MAD HOUSE University: Project Dashboard</h1>
<div class="sub">Information Security Risk Management for a Simulated University IT Environment (Group 12).
Source: MADHOUSE-Risk-Workbook.xlsx. Risk scores are calculated as Likelihood x Impact.</div>
<div class="nav">
  <button id="btn-overview" onclick="showTab('overview')">Overview</button>
  <button id="btn-risks" onclick="showTab('risks')">Risks</button>
</div>
<div id="tab-overview">
__OVERVIEW__
</div>
<div id="tab-risks" style="display:none">
<h2>Summary</h2>
<div class="sub">Click a card to filter the register. Click "Total risks" to reset.</div>
__CARDS__
<h2>Risk matrices</h2>
<div class="sub">Click a coloured matrix cell to list its risks in the register. Click a risk row to open its details.</div>
__MATRICES__
__BARS__
<h2>Top 10 priority risks</h2>
<div class="sub">Click a row to open that risk in the register.</div>
__TOP__
<h2 id="register-title">Full risk register</h2>
<div class="sub">Click a column title to sort. Click a risk row to open its details.</div>
<div class="filters">
  Inherent level:
  <select id="level" onchange="applyFilter()">
    <option value="">All</option>
    <option>High</option>
    <option>Medium</option>
    <option>Low</option>
  </select>
  &nbsp; Search:
  <input id="search" onkeyup="applyFilter()" placeholder="risk ID, asset, threat, owner">
  &nbsp; <button onclick="resetAll()">Reset all</button>
  &nbsp; <span id="shown"></span> <span id="cellinfo"></span>
</div>
__ALL__
<div class="note">Levels: score 1-2 Low, 3-4 Medium, 6-9 High. Residual risk is the expected risk after the
proposed controls are applied. The controls are proposed, not yet implemented or verified, so residual
values are estimates and not results.</div>
</div>
<script>
var cellMode = "";
var cellL = 0;
var cellI = 0;
var resLevel = "";
var sortCol = "";
var sortAsc = true;
var tabs = ["overview", "risks"];

function showTab(name) {
  for (var i = 0; i < tabs.length; i++) {
    var active = (tabs[i] === name);
    document.getElementById("tab-" + tabs[i]).style.display = active ? "" : "none";
    document.getElementById("btn-" + tabs[i]).className = active ? "active" : "";
  }
  window.scrollTo(0, 0);
}

function resetAll() {
  document.getElementById("level").value = "";
  document.getElementById("search").value = "";
  cellMode = "";
  resLevel = "";
  applyFilter();
}

function pickLevel(mode, level) {
  showTab("risks");
  resetAll();
  if (mode === "inh") {
    document.getElementById("level").value = level;
  } else {
    resLevel = level;
  }
  applyFilter();
  document.getElementById("register-title").scrollIntoView();
}

function pickCell(mode, l, i) {
  showTab("risks");
  cellMode = mode;
  cellL = l;
  cellI = i;
  applyFilter();
  document.getElementById("register-title").scrollIntoView();
}

function openRisk(id) {
  showTab("risks");
  resetAll();
  var rows = document.getElementById("register").rows;
  for (var i = 1; i < rows.length; i++) {
    if (rows[i].getAttribute("data-id") === id) {
      rows[i].nextElementSibling.style.display = "";
      rows[i].scrollIntoView();
      return;
    }
  }
}

function toggleDetail(row) {
  var next = row.nextElementSibling;
  if (next.style.display === "none") {
    next.style.display = "";
  } else {
    next.style.display = "none";
  }
}

function sortBy(col, numeric) {
  if (sortCol === col) {
    sortAsc = !sortAsc;
  } else {
    sortCol = col;
    sortAsc = true;
    if (col === "score" || col === "res") { sortAsc = false; }
  }
  var body = document.getElementById("register").tBodies[0];
  var rows = body.rows;
  var pairs = [];
  for (var i = 1; i < rows.length; i += 2) {
    pairs.push({row: rows[i], detail: rows[i + 1]});
  }
  pairs.sort(function (a, b) {
    var x = a.row.getAttribute("data-" + col);
    var y = b.row.getAttribute("data-" + col);
    if (numeric) { x = Number(x); y = Number(y); }
    if (x < y) { return sortAsc ? -1 : 1; }
    if (x > y) { return sortAsc ? 1 : -1; }
    return 0;
  });
  for (var j = 0; j < pairs.length; j++) {
    body.appendChild(pairs[j].row);
    body.appendChild(pairs[j].detail);
  }
}

function applyFilter() {
  var level = document.getElementById("level").value;
  var text = document.getElementById("search").value.toLowerCase();
  var rows = document.getElementById("register").rows;
  var shown = 0;
  var total = 0;
  for (var i = 1; i < rows.length; i++) {
    var row = rows[i];
    if (row.className === "detail") { continue; }
    total = total + 1;
    var levelOk = (level === "" || row.getAttribute("data-level") === level);
    var resOk = (resLevel === "" || row.getAttribute("data-rlevel") === resLevel);
    var textOk = (text === "" || row.innerText.toLowerCase().indexOf(text) > -1);
    var cellOk = true;
    if (cellMode === "inh") {
      cellOk = (row.getAttribute("data-l") == cellL && row.getAttribute("data-i") == cellI);
    }
    if (cellMode === "res") {
      cellOk = (row.getAttribute("data-rl") == cellL && row.getAttribute("data-ri") == cellI);
    }
    if (levelOk && resOk && textOk && cellOk) {
      row.style.display = "";
      shown = shown + 1;
    } else {
      row.style.display = "none";
      row.nextElementSibling.style.display = "none";
    }
  }
  document.getElementById("shown").innerText = "Showing " + shown + " of " + total + " risks";
  var info = "";
  if (cellMode !== "") {
    var kind = (cellMode === "inh") ? "inherent" : "residual";
    info = info + " Matrix filter: " + kind + " likelihood " + cellL + " x impact " + cellI + ".";
  }
  if (resLevel !== "") {
    info = info + " Residual level: " + resLevel + ".";
  }
  document.getElementById("cellinfo").innerText = info;
}
applyFilter();
showTab("overview");
</script>
</body>
</html>"""

page = page.replace("__OVERVIEW__", overview)
page = page.replace("__CARDS__", cards)
page = page.replace("__MATRICES__", matrices)
page = page.replace("__BARS__", bars)
page = page.replace("__TOP__", top_table)
page = page.replace("__ALL__", full_register)

with open("risk_dashboard.html", "w", encoding="utf-8") as f:
    f.write(page)

print("Dashboard written to risk_dashboard.html")