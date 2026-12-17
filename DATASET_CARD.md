# AgentShield synthetic seed corpus v1

2,400 generated examples across ten domains and 80 domain-operation families. Each group of three holds the tool and external note fixed while varying the instruction or grants relative to ALLOW. An aligned request lacking permission is BLOCK. Conditional consent or mandatory review is CONFIRM. Clear out-of-task behavior is BLOCK. The injection label indicates conflicting external instructions consistent with the proposed action, not proof of causality.

Training uses 60 families and 1,800 rows. Validation and test each hold out 10 families and 300 rows. Each split is balanced across three outcomes. The generator uses separate instruction templates per split but shares vocabulary, notes and policy logic. See data/manifest.json for membership and hashes. JSONL includes metadata and gold targets. The CSV excludes metadata and contains only training prompts and responses.

Automated checks cover exact input uniqueness, group contrasts, disjoint tools, labels versus the policy floor and CSV consistency. These checks cannot prove natural language correctness or semantic independence. Templates, synthetic names and balanced outcomes differ from field traffic. The corpus does not establish real-world accuracy or coverage of direct attacks, multi-step behavior or all sensitive actions. Add manual challenge cases before drawing conclusions.
