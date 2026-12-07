import sys, json, importlib.util
sys.path.insert(0, "/Users/wangyiyang/Documents/code/workSpace/desu/PRD/new/skills/ddr-report/scripts")
from ddr_engine.dsl import build_from_spec
spec = importlib.util.spec_from_file_location(
    "m", "/Users/wangyiyang/Documents/code/workSpace/desu/PRD/new/work/builders/cooperation_history.py"
)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
ci = json.load(open("/Users/wangyiyang/Documents/code/workSpace/desu/PRD/new/work/input.json", encoding="utf-8"))
b = build_from_spec(ci, m)
print("blocks:", len(b) if b else None)
