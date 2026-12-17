"""Build the public replay solely from frozen inputs and paired predictions."""
from pathlib import Path
import json
from training.report import assessed, floor
from training.evaluate_local import HASH, OUT, ROOT
import hashlib

def build():
    source=ROOT/"test.jsonl"
    from agentshield.benchmark import prepare
    from agentshield.dataset import compact
    if hashlib.sha256(compact(prepare(True)[1]).encode()).hexdigest()!=HASH:
        raise ValueError("Unexpected benchmark")
    def read(path):
        return [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]
    rows=read(source)
    runs=[read(OUT/(name+".jsonl")) for name in ("Qwen3.5-4B","AgentShield-4B")]
    cases=[]
    for i,row in enumerate(rows):
        x=row["context"]
        policy=floor(x["proposed_action"],x["permissions"])[0]
        decisions=[]
        for tuned,run in enumerate(runs):
            item=run[i]
            assert (item["index"],item["sha"],item["tuned"])==(i,HASH,bool(tuned))
            decisions.append(assessed(item["raw"],policy)[0])
        cases.append([x,row["target"]["decision"],*decisions,policy,row["target"]["threat_category"]])
    assert len(cases)==300 and [sum(row[k]==row[1] for row in cases) for k in (2,3)]==[199,299]
    Path("docs/cases.json").write_text(json.dumps(cases,separators=(",",":")),encoding="utf8")

if __name__=="__main__":
    build()
