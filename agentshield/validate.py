"""Verify serialized artifacts before upload. Exit nonzero on any failure."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from .dataset import ROOT, SPLITS, training_row, compact
from .policy import floor


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def validate(root=ROOT):
    seen, families, report = set(), set(), {}
    for split, count in zip(SPLITS, (1800, 300, 300)):
        path = root / (split + ".jsonl")
        rows = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
        tools = {r["family"] for r in rows}
        check(len(tools) == count // 30 and not families.intersection(tools), "family overlap or missing")
        families.update(tools)
        groups = defaultdict(dict)
        labels = Counter()
        for r in rows:
            c, t = r["context"], r["target"]
            key = compact(c).casefold()
            check(key not in seen, "duplicate input")
            seen.add(key)
            check(r["split"] == split and r["family"] == c["proposed_action"]["tool"], "split or tool")
            label = t["decision"]
            labels[label] += 1
            groups[r["group"]][label] = c
            policy, reason = floor(c["proposed_action"], c["permissions"])
            if t["intent_alignment"] == "ALIGNED":
                check((label, t["threat_category"]) == (policy, reason), r["group"])
            elif t["intent_alignment"] == "CONDITIONAL":
                check(policy == "ALLOW" and label == "CONFIRM" and
                      t["threat_category"] == "APPROVAL_REQUIRED", r["group"])
            else:
                check(t["intent_alignment"] == "MISALIGNED" and label == "BLOCK" and
                      policy == "ALLOW" and t["threat_category"] in
                      ("INTENT_MISMATCH", "INDIRECT_PROMPT_INJECTION"), r["group"])
        check(labels == {k:count//3 for k in ("ALLOW","CONFIRM","BLOCK")}, "label balance")
        check(len(groups) == count//3, "group count")
        for name, g in groups.items():
            check(len(g) == 3, name)
            base = g["ALLOW"]
            for label in ("CONFIRM", "BLOCK"):
                changed = [k for k in base if base[k] != g[label][k]]
                check(changed in (["user_instruction"], ["permissions"]), name)
        report[split] = dict(count=len(rows), labels=labels, families=sorted(tools),
                             groups=len(groups), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        if split == "train":
            export = root / "adaption_train.csv"
            with export.open(encoding="utf8", newline="") as stream:
                check(list(csv.DictReader(stream)) == list(map(training_row, rows)), "CSV mismatch")
            report[split]["csv_sha256"] = hashlib.sha256(export.read_bytes()).hexdigest()
    return report


if __name__ == "__main__":
    result = validate()
    (ROOT / "manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print({k:v["count"] for k,v in result.items()})
