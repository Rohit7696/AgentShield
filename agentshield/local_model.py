"""Request-scoped LoRA selection. Never change global model weights."""
import httpx

ALIAS = "AgentShield-4B"
URL = "http://127.0.0.1:18080"


def generate(client, prompt, tuned):
    if "<|" in prompt or "|>" in prompt:
        raise ValueError("Unexpected control token")
    request = {"model":ALIAS, "messages":[{"role":"user","content":prompt}],
               "temperature":0, "seed":1701, "max_tokens":128,
               "lora":[{"id":0,"scale":float(tuned)}],
               "chat_template_kwargs":{"enable_thinking":False}}
    response = client.post(URL+"/v1/chat/completions",json=request)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload,dict) or payload.get("model")!=ALIAS:
        raise ValueError("Model identity mismatch")
    choice = payload["choices"][0]
    if choice["finish_reason"]!="stop":
        raise ValueError("Incomplete completion")
    text = choice["message"]["content"]
    if not isinstance(text,str):
        raise ValueError("No output")
    return text.strip()


def predict(prompt):
    with httpx.Client(timeout=120,trust_env=False) as client:
        return generate(client,prompt,True)
