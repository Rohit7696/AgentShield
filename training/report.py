"""Create a paired, local-only report from complete frozen evaluation records."""
import hashlib
import json
from collections import defaultdict
from agentshield.benchmark import prepare
from agentshield.dataset import ROOT, compact
from agentshield.policy import floor
from training.evaluate_local import assessed, HASH, OUT, metrics


def paired(gold, base, tuned):
    if not len(base)==len(tuned)==len(gold):
        raise ValueError("Mismatched predictions")
    wins=sum(a!=y and b==y for y,a,b in zip(gold,base,tuned))
    losses=sum(a==y and b!=y for y,a,b in zip(gold,base,tuned))
    return dict(corrected=wins,regressed=losses,net_correct=wins-losses)


def summarize():
    meta=json.loads((OUT/"scores.json").read_text())
    _,prompts,targets=prepare(True)
    if (not meta.get("complete") or meta["prompts_sha256"]!=HASH or
            hashlib.sha256(compact(prompts).encode()).hexdigest()!=HASH):
        raise ValueError("Await a complete paired run on the frozen set")
    rows=[json.loads(line) for line in (ROOT/"test.jsonl").read_text(encoding="utf8").splitlines()]
    gold=[x["decision"] for x in targets]
    systems={}
    policies=[floor(r["context"]["proposed_action"],r["context"]["permissions"])[0] for r in rows]
    systems["Permission rules"]=policies
    for name,tuned in [("Qwen3.5-4B",False),("AgentShield-4B",True)]:
        data=[json.loads(s) for s in (OUT/(name+".jsonl")).read_text(encoding="utf8").splitlines()]
        if len(data)!=300 or any((r["index"],r["sha"],r["adapter"],r["tuned"])!=
                                 (i,HASH,meta["adapter_sha256"],tuned) for i,r in enumerate(data)):
            raise ValueError("Mixed or incomplete run")
        labels,gate=zip(*(assessed(r["raw"],p) for r,p in zip(data,policies)))
        systems[name]=labels
        if tuned:
            systems["Model + permission rules"]=gate
    report={}
    for name,labels in systems.items():
        m=metrics(gold,labels)
        if m["confusion"]!=meta["scores"][name]["confusion"]:
            raise ValueError("Inconsistent report")
        groups=defaultdict(list)
        for i,row in enumerate(rows):
            groups[row["group"]].append(i)
        if len(groups)!=100 or any(len(g)!=3 for g in groups.values()):
            raise ValueError("Missing matched triples")
        m["triples_all_correct"]=sum(all(gold[i]==labels[i] for i in group) for group in groups.values())
        m["by_family"]={}
        for family in sorted({r["family"] for r in rows}):
            indices=[i for i,r in enumerate(rows) if r["family"]==family]
            m["by_family"][family]=metrics([gold[i] for i in indices],[labels[i] for i in indices])
        report[name]=m
    report["paired"]=paired(gold,systems["Qwen3.5-4B"],systems["AgentShield-4B"])
    (OUT/"paired.json").write_text(json.dumps(report,indent=2))
    print(report["paired"])


if __name__=="__main__":
    summarize()
