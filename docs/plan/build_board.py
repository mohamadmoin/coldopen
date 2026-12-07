"""Build board.html from plan_data.json (source of truth) + board_template.html."""
import json, pathlib
here = pathlib.Path(__file__).parent
plan = json.loads((here / "plan_data.json").read_text(encoding="utf-8"))
ids = [t["id"] for t in plan["tasks"]]
assert len(ids) == len(set(ids)), "duplicate task id"
known = set(ids) | {"none"}
for t in plan["tasks"]:
    for d in t["dep"].split(", "):
        assert d in known, f"{t['id']} depends on unknown {d}"
safe = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
html = (here / "board_template.html").read_text(encoding="utf-8").replace("/*__PLAN__*/null", safe(plan))
(here / "board.html").write_text(html, encoding="utf-8")
print("board.html", len(html) // 1024, "KB; tasks", ids, "; decisions", len(plan["decisions"]), "; stages", len(plan["map"]))
