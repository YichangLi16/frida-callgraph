import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

LOG_FILE = Path("frida-trace.log")
HTML_FILE = Path("index.html")

loaded_re = re.compile(
    r'^(?P<display>[^:]+): Loaded handler at ".*/__handlers__/(?P<class>.+?)/(?P<method>[^/]+)\.js"$',
)


def normalize_method(method: str) -> str:
    if method == "_init":
        return "$init"
    return method.replace("_lambda_", "$lambda$").replace("_default", "$default")


def category(class_name: str) -> str:
    if class_name.startswith(("tachiyomi.", "eu.kanade.", "mihon.")):
        return "Mihon / Tachiyomi"
    if class_name.startswith("android.net.http.internal.org.chromium."):
        return "Chromium / WebView"
    if class_name.startswith(("android.", "com.android.")):
        return "Android Framework"
    if class_name.startswith("org.conscrypt."):
        return "TLS / Conscrypt"
    return "Other"


events = []
for line in LOG_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
    match = loaded_re.search(line.strip())
    if not match:
        continue

    class_name = match.group("class").replace("_", "$", 1) if False else match.group("class")
    method = normalize_method(match.group("method"))
    full = f"{class_name}.{method}"
    lane = category(class_name)
    events.append(
        {
            "index": len(events),
            "time": len(events) * 2.5,
            "duration": 4 + min(len(method), 28) * 0.55,
            "className": class_name,
            "method": method,
            "full": full,
            "lane": lane,
            "package": ".".join(class_name.split(".")[:3]) if "." in class_name else class_name,
        },
    )

lane_order = ["Mihon / Tachiyomi", "Android Framework", "Chromium / WebView", "TLS / Conscrypt", "Other"]
lane_counts = Counter(e["lane"] for e in events)
package_counts = Counter(e["package"] for e in events)
class_counts = Counter(e["className"] for e in events)

tree = defaultdict(lambda: defaultdict(list))
for event in events:
    tree[event["package"]][event["className"]].append(event["method"])

tree_rows = []
for package, classes in sorted(tree.items()):
    total = sum(len(methods) for methods in classes.values())
    tree_rows.append({"level": 0, "name": package, "count": total, "kind": "package"})
    for class_name, methods in sorted(classes.items(), key=lambda item: (-len(item[1]), item[0]))[:18]:
        tree_rows.append({"level": 1, "name": class_name, "count": len(methods), "kind": "class"})
        for method in methods[:12]:
            tree_rows.append({"level": 2, "name": method, "count": 1, "kind": "method"})

max_time = max((e["time"] + e["duration"] for e in events), default=1)

data_json = json.dumps(
    {
        "events": events,
        "laneOrder": lane_order,
        "laneCounts": dict(lane_counts),
        "packageCounts": package_counts.most_common(12),
        "classCounts": class_counts.most_common(18),
        "treeRows": tree_rows,
        "maxTime": max_time,
        "sourceLines": len(LOG_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()),
    },
    ensure_ascii=False,
)

html_text = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Frida Trace Timeline</title>
  <style>
    :root {{
      --bg: #f6f7fb;
      --panel: #ffffff;
      --line: #d8dce7;
      --text: #1f2937;
      --muted: #687386;
      --blue: #2563eb;
      --green: #0f9f6e;
      --purple: #7c3aed;
      --orange: #ea7600;
      --red: #dc2626;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font: 14px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif;
    }}
    header {{
      padding: 18px 24px;
      background: #111827;
      color: white;
      border-bottom: 1px solid #0b1020;
    }}
    h1 {{ margin: 0; font-size: 20px; }}
    .sub {{ margin-top: 6px; color: #cbd5e1; }}
    main {{ padding: 18px 24px 28px; }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(4, minmax(150px, 1fr));
      gap: 12px;
      margin-bottom: 14px;
    }}
    .stat {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px 14px;
    }}
    .stat b {{ display: block; font-size: 22px; margin-bottom: 2px; }}
    .stat span {{ color: var(--muted); }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      margin-top: 14px;
      overflow: hidden;
    }}
    .panel-title {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 12px 14px;
      border-bottom: 1px solid var(--line);
      font-weight: 700;
    }}
    .hint {{ color: var(--muted); font-weight: 400; font-size: 12px; }}
    .timeline {{
      overflow: auto;
      height: 440px;
      position: relative;
    }}
    .timeline-inner {{
      position: relative;
      min-width: 1600px;
      padding: 38px 18px 20px 190px;
    }}
    .axis {{
      position: sticky;
      top: 0;
      z-index: 4;
      height: 34px;
      background: rgba(255,255,255,0.96);
      border-bottom: 1px solid var(--line);
    }}
    .tick {{
      position: absolute;
      top: 0;
      height: 100%;
      border-left: 1px solid #e5e7eb;
      color: #6b7280;
      font-size: 11px;
      padding-left: 4px;
    }}
    .lane {{
      position: relative;
      height: 72px;
      border-bottom: 1px solid #edf0f6;
    }}
    .lane-label {{
      position: absolute;
      left: -172px;
      top: 18px;
      width: 150px;
      color: #374151;
      font-weight: 600;
      text-align: right;
    }}
    .bar {{
      position: absolute;
      height: 18px;
      top: 26px;
      border-radius: 3px;
      opacity: 0.9;
      cursor: default;
      border: 1px solid rgba(17,24,39,.12);
    }}
    .bar:hover {{ outline: 2px solid #111827; z-index: 5; }}
    .legend {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      padding: 10px 14px;
      border-top: 1px solid var(--line);
      color: var(--muted);
    }}
    .swatch {{ display: inline-block; width: 11px; height: 11px; border-radius: 2px; margin-right: 5px; vertical-align: -1px; }}
    .content-grid {{
      display: grid;
      grid-template-columns: 1.1fr .9fr;
      gap: 14px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-family: Menlo, Consolas, monospace;
      font-size: 12px;
    }}
    th, td {{
      padding: 8px 10px;
      border-bottom: 1px solid #edf0f6;
      text-align: left;
      vertical-align: top;
    }}
    th {{ background: #f8fafc; color: #475569; position: sticky; top: 0; }}
    .tree-name.level-1 {{ padding-left: 26px; }}
    .tree-name.level-2 {{ padding-left: 52px; color: #475569; }}
    .badge {{
      display: inline-block;
      min-width: 34px;
      text-align: right;
      font-variant-numeric: tabular-nums;
      color: #475569;
    }}
    .scroll-table {{ max-height: 480px; overflow: auto; }}
    .search {{
      width: 280px;
      padding: 7px 9px;
      border: 1px solid var(--line);
      border-radius: 6px;
    }}
    .note {{
      margin-top: 14px;
      color: #475569;
      background: #fff7ed;
      border: 1px solid #fed7aa;
      border-radius: 8px;
      padding: 10px 12px;
    }}
  </style>
</head>
<body>
  <header>
    <h1>Frida Trace Timeline / Call Tree</h1>
    <div class="sub">Target: app.mihon.dev · Source: frida-trace.log · Generated from frida-trace handler loading records</div>
  </header>
  <main>
    <section class="stats">
      <div class="stat"><b id="totalEvents">0</b><span>instrumented methods</span></div>
      <div class="stat"><b id="totalClasses">0</b><span>classes</span></div>
      <div class="stat"><b id="totalPackages">0</b><span>packages</span></div>
      <div class="stat"><b id="mihonEvents">0</b><span>Mihon/Tachiyomi methods</span></div>
    </section>

    <section class="panel">
      <div class="panel-title">
        <span>Relative Timeline</span>
        <span class="hint">Bars are ordered by handler load sequence; hover a bar to see class and method.</span>
      </div>
      <div class="timeline">
        <div class="timeline-inner" id="timeline"></div>
      </div>
      <div class="legend" id="legend"></div>
    </section>

    <section class="content-grid">
      <div class="panel">
        <div class="panel-title">
          <span>Call Tree / Instrumented Method Tree</span>
          <input id="filter" class="search" placeholder="Filter class or method">
        </div>
        <div class="scroll-table">
          <table>
            <thead><tr><th>Name</th><th style="width:90px">Count</th></tr></thead>
            <tbody id="tree"></tbody>
          </table>
        </div>
      </div>

      <div class="panel">
        <div class="panel-title"><span>Top Classes</span><span class="hint">by handler count</span></div>
        <div class="scroll-table">
          <table>
            <thead><tr><th>Class</th><th style="width:90px">Methods</th></tr></thead>
            <tbody id="classes"></tbody>
          </table>
        </div>
      </div>
    </section>

  </main>

  <script>
    const data = {data_json};
    const colors = {{
      "Mihon / Tachiyomi": "#2563eb",
      "Android Framework": "#0f9f6e",
      "Chromium / WebView": "#7c3aed",
      "TLS / Conscrypt": "#ea7600",
      "Other": "#64748b"
    }};

    document.getElementById("totalEvents").textContent = data.events.length;
    document.getElementById("totalClasses").textContent = data.classCounts.length;
    document.getElementById("totalPackages").textContent = data.packageCounts.length;
    document.getElementById("mihonEvents").textContent = data.laneCounts["Mihon / Tachiyomi"] || 0;

    const pxPerMs = 0.42;
    const timeline = document.getElementById("timeline");
    const width = Math.max(1500, data.maxTime * pxPerMs + 260);
    timeline.style.width = width + "px";

    const axis = document.createElement("div");
    axis.className = "axis";
    axis.style.width = width + "px";
    for (let t = 0; t <= data.maxTime; t += 250) {{
      const tick = document.createElement("div");
      tick.className = "tick";
      tick.style.left = (t * pxPerMs) + "px";
      tick.textContent = Math.round(t) + " ms";
      axis.appendChild(tick);
    }}
    timeline.appendChild(axis);

    data.laneOrder.forEach((laneName, laneIndex) => {{
      const lane = document.createElement("div");
      lane.className = "lane";
      lane.style.width = width + "px";
      const label = document.createElement("div");
      label.className = "lane-label";
      label.textContent = laneName + " (" + (data.laneCounts[laneName] || 0) + ")";
      lane.appendChild(label);

      const laneEvents = data.events.filter(e => e.lane === laneName);
      laneEvents.forEach((e, i) => {{
        const bar = document.createElement("div");
        bar.className = "bar";
        bar.style.left = (e.time * pxPerMs) + "px";
        bar.style.width = Math.max(3, e.duration * pxPerMs) + "px";
        bar.style.top = (10 + (i % 4) * 14) + "px";
        bar.style.background = colors[laneName] || "#64748b";
        bar.title = e.full + "\\norder: " + e.index + "\\nrelative time: " + Math.round(e.time) + " ms";
        lane.appendChild(bar);
      }});
      timeline.appendChild(lane);
    }});

    const legend = document.getElementById("legend");
    data.laneOrder.forEach(name => {{
      const item = document.createElement("span");
      item.innerHTML = `<span class="swatch" style="background:${{colors[name]}}"></span>${{name}}`;
      legend.appendChild(item);
    }});

    function renderTree(filter = "") {{
      const tbody = document.getElementById("tree");
      tbody.innerHTML = "";
      const needle = filter.trim().toLowerCase();
      data.treeRows
        .filter(row => !needle || row.name.toLowerCase().includes(needle))
        .forEach(row => {{
          const tr = document.createElement("tr");
          tr.innerHTML = `<td class="tree-name level-${{row.level}}">${{row.kind === "package" ? "▾ " : row.kind === "class" ? "  • " : "    ◦ "}}${{escapeHtml(row.name)}}</td><td><span class="badge">${{row.count}}</span></td>`;
          tbody.appendChild(tr);
        }});
    }}

    function escapeHtml(s) {{
      return String(s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
    }}

    document.getElementById("filter").addEventListener("input", e => renderTree(e.target.value));
    renderTree();

    const classBody = document.getElementById("classes");
    data.classCounts.forEach(([name, count]) => {{
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${{escapeHtml(name)}}</td><td><span class="badge">${{count}}</span></td>`;
      classBody.appendChild(tr);
    }});
  </script>
</body>
</html>
"""

HTML_FILE.write_text(html_text, encoding="utf-8")
print(f"generated: {HTML_FILE}")
print(f"events: {len(events)}")
print(f"classes: {len(class_counts)}")
print(f"packages: {len(package_counts)}")
