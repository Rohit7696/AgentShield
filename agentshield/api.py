"""Loopback API. The operator credential stays in the Streamlit server process."""
import json
import secrets
import tempfile
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from .gateway import Gateway, Grants, Task, Strict, Call
from pydantic import Field


class Intent(Strict):
    user_instruction: str = Field(min_length=1, max_length=2000)


class Proposal(Strict):
    task_id: str
    proposed_action: Call
    external_content: str = Field(default="", max_length=3000)


class Vote(Strict):
    ticket: str
    approve: bool


def create_app(operator, agent, model=None):
    if not operator or not agent or operator == agent:
        raise ValueError("Two distinct credentials required")

    @asynccontextmanager
    async def lifespan(app):
        with tempfile.TemporaryDirectory(prefix="agentshield-") as root:
            app.state.gateway = Gateway(root, model)
            try:
                yield
            finally:
                app.state.gateway.db.close()

    app = FastAPI(title="AgentShield", lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1","localhost","testserver"])

    def auth(*keys):
        def check(authorization: str = Header(default="")):
            if not any(secrets.compare_digest(authorization.encode(), ("Bearer "+k).encode()) for k in keys):
                raise HTTPException(403, "Access denied")
            return app.state.gateway
        return Depends(check)

    admin = auth(operator)
    caller = auth(agent)

    @app.get("/state")
    def state(g=admin):
        data = g.state()
        try:
            record = json.loads((Path(__file__).resolve().parents[1]/"training/runs.local.json").read_text())[0]
            data["training"] = {k:record[k] for k in ("model","status","iterations_completed","max_iterations")}
        except (OSError,ValueError,KeyError,IndexError,TypeError):
            data["training"] = None
        return data

    @app.put("/policy")
    def policy(grants: Grants, g=admin):
        g.configure(grants)
        return {"updated": True}

    @app.post("/evaluate")
    def evaluate(task: Task, g=admin):
        return g.evaluate(task)

    @app.post("/execute")
    def execute(task: Task, g=admin):
        return g.evaluate(task, execute=True)

    @app.post("/tasks")
    def register(intent: Intent, g=admin):
        with g.lock:
            task_id = secrets.token_urlsafe(24)
            g.tasks[task_id] = (intent.user_instruction, time.monotonic()+300)
            return {"task_id":task_id}

    @app.post("/agent/execute")
    def propose(proposal: Proposal, g=caller):
        with g.lock:
            item = g.tasks.pop(proposal.task_id, None)
            if not item or item[1] <= time.monotonic():
                raise HTTPException(409, "Missing or expired operator task")
            return g.evaluate(Task(user_instruction=item[0], proposed_action=proposal.proposed_action,
                                   external_content=proposal.external_content), execute=True)

    @app.post("/resolve")
    def resolve(vote: Vote, g=admin):
        result = g.resolve(vote.ticket, vote.approve)
        if result is None:
            raise HTTPException(409, "Approval expired, invalidated or already used.")
        return result

    @app.post("/reset")
    def reset(g=admin):
        g.reset()
        return {"reset":True}

    return app
