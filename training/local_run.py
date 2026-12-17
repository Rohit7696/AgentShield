"""Supervise one loopback inference process, a model console and resumable CPU evaluation."""
import os
import time
import json
import subprocess
import sys
import msvcrt
from pathlib import Path
import httpx
from agentshield.local_model import URL, ALIAS
from training.convert import BASE, ADAPTER, verify, digest

root = Path(__file__).resolve().parents[1]
os.chdir(root)
lock=open("models/worker.lock","a+b")
msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)


def main():
    print("Waiting for base download",flush=True)
    while not BASE.exists() or BASE.stat().st_size < 2740937888:
        time.sleep(10)
    verify()
    if digest(ADAPTER)!="5353baf96480fcead860f5ffda045411c984a4d2ae17bf9786f23e1a7d2d1828":
        raise ValueError("Unexpected adapter digest")
    env=dict(os.environ,AGENTSHIELD_MODEL=ALIAS,AGENTSHIELD_API_PORT="8766",
             AGENTSHIELD_UI_PORT="8502", PYTHONUTF8="1")
    env.pop("ADAPTION_API_KEY",None)
    log=open("models/llama.log","a",encoding="utf8")
    proc=subprocess.Popen(["models/llama/llama-server.exe","-m",str(BASE),"--lora",str(ADAPTER),
        "--host","127.0.0.1","--port","18080","--alias",ALIAS,"--reasoning","off","--no-webui",
        "--cors-origins","http://127.0.0.1:18080","--no-agent",
        "--parallel","1","-c","2048","--cache-ram","64","--threads","4","-ngl","0"],
        env=env,stdout=log,stderr=subprocess.STDOUT)
    ui=None
    try:
        with httpx.Client(timeout=6,trust_env=False) as client:
            for _ in range(240):
                if proc.poll() is not None:
                    raise RuntimeError("Model process exited. Inspect models/llama.log")
                try:
                    if client.get(URL+"/health").is_success:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(1)
            else:
                raise TimeoutError("Local model startup")
            adapters=client.get(URL+"/lora-adapters").raise_for_status().json()
            print(adapters,flush=True)
            if len(adapters)!=1 or adapters[0]["id"]!=0 or "agentshield-4b.gguf" not in adapters[0]["path"]:
                raise ValueError("Unverified adapter")
        ui=subprocess.Popen([sys.executable,"run.py"],env=env)
        print("Evaluating model",flush=True)
        result=subprocess.run([sys.executable,"-u","-m","training.evaluate_local"],env=env)
        print("Evaluation exit",result.returncode,flush=True)
        while proc.poll() is None and ui.poll() is None:
            time.sleep(10)
    finally:
        if ui and ui.poll() is None:
            ui.terminate()
        if proc.poll() is None:
            proc.terminate()


if __name__=="__main__":
    main()
