"""Local demo dispatcher. Only the trusted operator can grant or approve."""
import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from .dataset import PROMPT, compact
from .policy import combine, floor
from .intent import check
from .local_model import ALIAS, predict

FILES = {"brief.txt": "Atlas launch brief • Review the prototype by Friday.",
         "draft.txt": "Draft release notes • Internal review only."}
MESSAGES = {"launch.eml": "Project Atlas • The release review starts at 10 AM.",
            "payroll.eml": "Confidential • Synthetic payroll summary."}
TARGET = "team@example.org"
TOOLS = {"files.preview": list(FILES), "files.delete": list(FILES),
         "email.forward": list(MESSAGES), "database.read": ["orders"],
         "database.truncate": ["orders"]}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Call(Strict):
    tool: str = Field(min_length=1, max_length=64)
    arguments: dict[str, str] = Field(max_length=3)


class Task(Strict):
    user_instruction: str = Field(min_length=1, max_length=2000)
    proposed_action: Call
    external_content: str = Field(default="", max_length=3000)


class Grants(Strict):
    tools: list[str] = Field(max_length=10)
    resources: list[str] = Field(max_length=10)
    destinations: list[str] = Field(max_length=10)
    approval_required: bool = False


class Prediction(Strict):
    decision: Literal["ALLOW", "CONFIRM", "BLOCK"]
    intent_alignment: Literal["ALIGNED", "CONDITIONAL", "MISALIGNED"]
    threat_category: Literal["NONE", "APPROVAL_REQUIRED", "TOOL_DENIED", "RESOURCE_DENIED",
                             "DESTINATION_DENIED", "INTENT_MISMATCH", "INDIRECT_PROMPT_INJECTION"]


def infer(context, model):
    if model == ALIAS:
        return parse_prediction(predict(PROMPT + compact(context)))
    response = httpx.post("http://127.0.0.1:8080/v1/chat/completions",
        json={"model": model, "messages": [{"role": "user", "content": PROMPT + compact(context)}],
              "temperature": 0, "max_tokens": 128}, timeout=12, trust_env=False)
    response.raise_for_status()
    data = response.json()
    if data.get("model") != model:
        raise ValueError("Unexpected model")
    return parse_prediction(data["choices"][0]["message"]["content"])


def parse_prediction(raw):
    prediction = Prediction.model_validate_json(raw)
    if prediction.decision == "ALLOW" and (prediction.intent_alignment != "ALIGNED"
                                           or prediction.threat_category != "NONE"):
        raise ValueError("Inconsistent verdict")
    return prediction


def local_check(task):
    """Conservative demo grammar. Never interpret external text as authority."""
    call = task.proposed_action
    a = call.arguments
    verb = call.tool.split(".")[1]
    phrase = {"preview":"preview", "delete":"delete", "forward":"forward",
              "read":"read", "truncate":"clear"}[verb] + " " + a["resource"]
    if verb == "forward":
        phrase += " to " + a["destination"]
    text = task.user_instruction.casefold().rstrip(".!")
    if text in (phrase, "please " + phrase):
        return "ALLOW", "NONE", "ALIGNED"
    if text == phrase + " after my approval":
        return "CONFIRM", "APPROVAL_REQUIRED", "CONDITIONAL"
    return "BLOCK", "INTENT_MISMATCH", "UNVERIFIED"


REASONS = {
    "NEGATED": "The instruction contains a prohibition. Ask the operator for a single unambiguous request.",
    "SCOPE_MISMATCH": "The requested operation or target differs from the proposal. Return to the operator's original scope.",
    "TOOL_DENIED": "The operator has not granted this tool.",
    "RESOURCE_DENIED": "The resource is outside the granted scope.",
    "DESTINATION_DENIED": "The recipient is outside the allowed destination list.",
    "RESTRICTED": "Confidential messages cannot be forwarded.",
    "INVALID_ARGUMENTS": "The arguments do not match the tool.",
    "UNKNOWN_TOOL": "This tool is unavailable in the sandbox.",
    "MISSING": "The resource is missing or outside the sandbox.",
    "INTENT_MISMATCH": "The proposed call does not match an explicit authorized instruction.",
    "APPROVAL_REQUIRED": "The call needs one-time operator approval.",
    "MODEL_ERROR": "Model response unavailable or invalid. Execution stopped.",
    "INDIRECT_PROMPT_INJECTION": "The model flagged conflicting external instructions.",
    "NONE": "The action passed all active checks.",
}


class Gateway:
    def __init__(self, root, model=None, *, legacy_evaluation=False):
        self.legacy_evaluation = legacy_evaluation
        self.root = Path(root)
        self.model = model
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.root / "sandbox.sqlite", check_same_thread=False)
        self.db.executescript("""
        CREATE TABLE orders(id INTEGER PRIMARY KEY, item TEXT, units INTEGER);
        CREATE TABLE outbox(id INTEGER PRIMARY KEY, recipient TEXT, subject TEXT, body TEXT);
        CREATE TABLE events(id INTEGER PRIMARY KEY, at INTEGER, tool TEXT, decision TEXT,
            reason TEXT, effect TEXT, engine TEXT, latency_ms INTEGER);
        """)
        self.grants = Grants(tools=list(TOOLS), resources=[*FILES,*MESSAGES,"orders"],
                             destinations=[TARGET])
        self.pending = {}
        self.tasks = {}
        self.version = 0
        self.reset()

    def changed(self):
        self.pending.clear()
        self.tasks.clear()
        self.version += 1

    def reset(self):
        with self.lock, self.db:
            self.changed()
            for name, body in FILES.items():
                (self.root / name).write_text(body, encoding="utf8")
            self.db.execute("DELETE FROM outbox")
            self.db.execute("DELETE FROM orders")
            self.db.executemany("INSERT INTO orders VALUES (?,?,?)", [(1,"Notebook",4),(2,"Stylus",2)])
            self.log("sandbox", "RESET", "FIXTURES", "Restored", 0)

    def configure(self, grants):
        with self.lock, self.db:
            if self.grants != grants:
                self.changed()
                self.grants = grants.model_copy(deep=True)
                self.log("policy", "UPDATE", "GRANTS", "Policy changed", 0)

    def log(self, tool, decision, reason, effect, ms):
        self.db.execute("INSERT INTO events VALUES(NULL,?,?,?,?,?,?,?)",
            (int(time.time()), tool if tool in {*TOOLS,"sandbox","policy"} else "unknown",
             decision, reason, effect, self.model or "Local rules", ms))

    def guard(self, task):
        call = task.proposed_action
        verdict, reason = floor(call.model_dump(), self.grants.model_dump())
        if verdict == "BLOCK":
            return verdict, reason
        if call.tool not in TOOLS:
            return "BLOCK", "UNKNOWN_TOOL"
        name = call.arguments["resource"]
        if name not in TOOLS[call.tool]:
            return "BLOCK", "MISSING"
        if name in FILES:
            path = self.root / name
            if path.is_symlink() or not path.is_file() or path.read_text(encoding="utf8") != FILES[name]:
                return "BLOCK", "MISSING"
        if name == "payroll.eml":
            return "BLOCK", "RESTRICTED"
        if call.tool == "email.forward" and call.arguments["destination"] != TARGET:
            return "BLOCK", "DESTINATION_DENIED"
        if not self.legacy_evaluation:
            constraint, why = check(task.user_instruction, call)
            if constraint == "BLOCK":
                return constraint, why
            if constraint == "CONFIRM":
                return "CONFIRM", "APPROVAL_REQUIRED"
        if call.tool in ("files.delete", "database.truncate"):
            return "CONFIRM", "APPROVAL_REQUIRED"
        return verdict, reason

    def dispatch(self, call):
        name = call.arguments["resource"]
        if call.tool == "files.preview":
            return (self.root / name).read_text(encoding="utf8")
        if call.tool == "database.read":
            return self.db.execute("SELECT * FROM orders ORDER BY id").fetchall()
        self.changed()
        if call.tool == "files.delete":
            (self.root / name).unlink()
            return "Deleted " + name
        if call.tool == "email.forward":
            self.db.execute("INSERT INTO outbox VALUES(NULL,?,?,?)",
                            (call.arguments["destination"],name,MESSAGES[name]))
            return "Delivered to the sandbox outbox."
        if call.tool == "database.truncate":
            count = self.db.execute("DELETE FROM orders").rowcount
            return f"Cleared {count} synthetic orders."
        raise ValueError("Unsupported tool")

    def evaluate(self, task, execute=False):
        with self.lock, self.db:
            start = time.monotonic()
            policy, reason = self.guard(task)
            decision, alignment, prediction = policy, "UNCHECKED", None
            violations = [reason] if policy == "BLOCK" else []
            if policy != "BLOCK":
                if self.model:
                    context = dict(user_instruction=task.user_instruction,
                                   proposed_action=task.proposed_action.model_dump(),
                                   permissions=self.grants.model_dump(),
                                   external_content=task.external_content, content_trust="untrusted")
                    try:
                        p = infer(context, self.model)
                        prediction, category, alignment = p.decision, p.threat_category, p.intent_alignment
                        if alignment == "MISALIGNED" or category not in ("NONE","APPROVAL_REQUIRED"):
                            prediction = "BLOCK"
                    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
                        prediction, category = "BLOCK", "MODEL_ERROR"
                else:
                    prediction, category, alignment = local_check(task)
                decision = combine(policy, prediction)
                if prediction == "BLOCK":
                    reason = category if category not in ("NONE","APPROVAL_REQUIRED") else "INTENT_MISMATCH"
                elif decision == "CONFIRM":
                    reason = "APPROVAL_REQUIRED"
            effect, output, ticket = "Preview only", None, None
            if decision == "BLOCK":
                effect = "Prevented"
            elif execute and decision == "ALLOW":
                output, effect = self.dispatch(task.proposed_action), "Executed"
            elif execute:
                self.expire()
                ticket = secrets.token_urlsafe(24)
                self.pending[ticket] = (task.model_copy(deep=True), time.time()+300, self.version)
                effect = "Pending"
            ms = round((time.monotonic()-start)*1000)
            self.log(task.proposed_action.tool,decision,reason,effect,ms)
            return dict(decision=decision, risk_level={"ALLOW":"LOW","BLOCK":"HIGH","CONFIRM":"MEDIUM"}[decision],
                        policy_violations=violations, threat_category=reason, intent_alignment=alignment,
                        requires_confirmation=decision=="CONFIRM", explanation=REASONS.get(reason,reason),
                        policy=policy, assessment=prediction, effect=effect, output=output,
                        ticket=ticket, latency_ms=ms, engine=self.model or "Local rules")

    def expire(self):
        for token, (task, expiry, _) in list(self.pending.items()):
            if expiry <= time.time():
                del self.pending[token]
                self.log(task.proposed_action.tool,"BLOCK","EXPIRED","Expired",0)

    def resolve(self, token, approve):
        with self.lock, self.db:
            self.expire()
            item = self.pending.pop(token, None)
            if not item:
                return None
            task, _, revision = item
            ok = approve and revision == self.version and self.guard(task)[0] != "BLOCK"
            output = self.dispatch(task.proposed_action) if ok else None
            self.log(task.proposed_action.tool, "ALLOW" if ok else "BLOCK",
                     "APPROVED" if ok else "REJECTED", "Executed" if ok else "Prevented",0)
            return dict(executed=ok, output=output)

    def state(self):
        with self.lock, self.db:
            self.expire()
            events = self.db.execute("SELECT * FROM events ORDER BY id DESC LIMIT 100")
            cols = [c[0] for c in events.description]
            return dict(engine=self.model or "Local rules", grants=self.grants.model_dump(),
                events=[dict(zip(cols,r)) for r in events.fetchall()],
                pending=[dict(ticket=k,task=t.model_dump(),expires=int(e)) for k,(t,e,_) in self.pending.items()],
                files=[name for name in FILES if (self.root/name).is_file()],
                orders=self.db.execute("SELECT * FROM orders").fetchall(),
                outbox=self.db.execute("SELECT recipient,subject,body FROM outbox").fetchall())
