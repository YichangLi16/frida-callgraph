import re
from collections import Counter

log_file = "frida-trace.log"
html_file = "callgraph.html"

method_re = re.compile(r"^([A-Za-z0-9_.$]+):")

edges = Counter()
last = None

with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
    for line in f:
        m = method_re.search(line.strip())
        if not m:
            continue
        method = m.group(1)
        if last and last != method:
            edges[(last, method)] += 1
        last = method

nodes = sorted(set(n for e in edges for n in e))

node_js = ",\n".join(
    f'{{ id: "{n}", label: "{n.split(".")[-1]}", title: "{n}" }}'
    for n in nodes
)

edge_js = ",\n".join(
    f'{{ from: "{a}", to: "{b}", label: "{c}" }}'
    for (a, b), c in edges.items()
)

html = f"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Frida Method Call Graph</title>
  <script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
  <style>
    body {{ margin: 0; font-family: Arial, sans-serif; }}
    #graph {{ width: 100vw; height: 100vh; }}
  </style>
</head>
<body>
  <div id="graph"></div>
  <script>
    const nodes = new vis.DataSet([{node_js}]);
    const edges = new vis.DataSet([{edge_js}]);
    new vis.Network(document.getElementById("graph"), {{nodes, edges}}, {{
      nodes: {{ shape: "box", font: {{ size: 14 }} }},
      edges: {{ arrows: "to", smooth: true }},
      physics: {{ stabilization: true }}
    }});
  </script>
</body>
</html>
"""

with open(html_file, "w", encoding="utf-8") as f:
    f.write(html)

print("generated:", html_file)
print("nodes:", len(nodes))
print("edges:", len(edges))
