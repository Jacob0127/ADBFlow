#!/usr/bin/env python3
"""Fail on any dangling vector/rule/file reference in the v0.4.1 crosswalk."""
from __future__ import annotations
import importlib, json, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/"src"))
def main():
    cw=json.loads((ROOT/"docs/phase1/r3-akey011/crosswalk-v0.4.1.json").read_text(encoding="utf-8"))
    vectors=json.loads((ROOT/"tests/r3_akey011/vectors-v0.4.1.json").read_text(encoding="utf-8")); idset={v["id"] for v in vectors["vectors"]}; errors=[]; resolved=0
    def expand(ref):
        m=re.compile(r"^(V041-[A-Z0-9]+)-(\d+)\.\.(\d+)$").fullmatch(ref)
        return [ref] if not m else [f"{m.group(1)}-{int(n):03d}" for n in range(int(m.group(2)),int(m.group(3))+1)]
    def symbol(name):
        mod,attr=name.split(".",1)
        if mod=="schema": return attr in json.loads((ROOT/"docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.1.schema.json").read_text(encoding="utf-8"))["$defs"]
        module=importlib.import_module("adbflow.r3_akey011."+mod); return callable(getattr(module,attr,None))
    rows=cw["resolutions"]+cw["v03_gap_crosswalk"]
    for row in rows:
        owner=row.get("id")
        for ref in row["vector_refs"]:
            for vid in expand(ref):
                resolved+=1
                if vid not in idset: errors.append(f"{owner}: missing vector {vid}")
        for name in row["rule_symbols"]:
            if not symbol(name): errors.append(f"{owner}: missing rule symbol {name}")
        for spath in row.get("schema_paths",[]):
            if spath.startswith("schema.") and not symbol(spath): errors.append(f"{owner}: missing schema {spath}")
    for ob in cw["gap09_obligations"]:
        for rel in ob["implementation_paths"]:
            if not (ROOT/rel).exists(): errors.append(f"{ob['id']}: missing file {rel}")
    result={"scope":"CROSSWALK_DANGLING_RESOLVER","vectors_resolved":resolved,"symbols_checked":sum(len(r["rule_symbols"])+len(r.get("schema_paths",[])) for r in rows),"errors":errors,"rc":0 if not errors else 1}
    print(json.dumps(result)); return result["rc"]
if __name__=="__main__": raise SystemExit(main())
