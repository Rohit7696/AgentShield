"""Start an isolated dashboard and API on loopback. Ctrl+C stops both."""
import os
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path
import uvicorn
from agentshield.api import create_app


def main():
    root = Path(__file__).resolve().parent
    operator = secrets.token_urlsafe(32)
    agent = os.getenv("AGENTSHIELD_AGENT_KEY") or secrets.token_urlsafe(32)
    app = create_app(operator, agent, os.getenv("AGENTSHIELD_MODEL") or None)
    api_port=int(os.getenv("AGENTSHIELD_API_PORT","8765"))
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=api_port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        if not thread.is_alive():
            raise SystemExit(f"API port {api_port} unavailable.")
        time.sleep(.1)
    if not server.started:
        raise SystemExit("API unavailable")
    env = dict(os.environ, AGENTSHIELD_OPERATOR=operator, PYTHONUTF8="1")
    env.pop("ADAPTION_API_KEY", None)
    env.pop("AGENTSHIELD_AGENT_KEY", None)
    proc = subprocess.Popen([sys.executable,"-m","streamlit","run","dashboard.py",
        "--server.address=127.0.0.1","--server.port="+os.getenv("AGENTSHIELD_UI_PORT","8501"),"--server.headless=true",
        "--browser.gatherUsageStats=false","--server.fileWatcherType=none",
        "--server.enableXsrfProtection=true"], cwd=root, env=env)
    try:
        while thread.is_alive() and proc.poll() is None:
            time.sleep(.5)
    except KeyboardInterrupt:
        pass
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
        server.should_exit = True
        thread.join(timeout=15)


if __name__ == "__main__":
    main()
