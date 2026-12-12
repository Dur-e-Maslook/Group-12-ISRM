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

page = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>MAD HOUSE University - Risk Dashboard</title>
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
  .badge { padding: 2px 7px; border-radius: 10px; font-size: 12px; white-space: nowrap; }
</style>
</head>
<body>
<h1>MAD HOUSE University: Risk Dashboard</h1>
<div class="sub">Source: MADHOUSE-Risk-Workbook.xlsx. Scores are calculated as Likelihood x Impact.</div>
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
<script>
var cellMode = "";
var cellL = 0;
var cellI = 0;
var resLevel = "";
var sortCol = "";
var sortAsc = true;

function resetAll() {
  document.getElementById("level").value = "";
  document.getElementById("search").value = "";
  cellMode = "";
  resLevel = "";
  applyFilter();
}

function pickLevel(mode, level) {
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
  cellMode = mode;
  cellL = l;
  cellI = i;
  applyFilter();
  document.getElementById("register-title").scrollIntoView();
}

function openRisk(id) {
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
</script>
</body>
</html>"""

page = page.replace("__CARDS__", cards)
page = page.replace("__MATRICES__", matrices)
page = page.replace("__BARS__", bars)
page = page.replace("__TOP__", top_table)
page = page.replace("__ALL__", full_register)

with open("risk_dashboard.html", "w", encoding="utf-8") as f:
    f.write(page)

print("Dashboard written to risk_dashboard.html")