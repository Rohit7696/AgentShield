"""Convert the verified AgentShield PEFT adapter to llama.cpp's GGUF LoRA format."""
import hashlib
import json
import re
from pathlib import Path
import gguf
import numpy as np

ROOT = Path("models")
SOURCE = next((p.parent for p in ROOT.glob("*/checkpoint.tgz")),ROOT/"export")
BASE = ROOT/"Qwen3.5-4B-Q4_K_M.gguf"
ADAPTER = ROOT/"agentshield-4b.gguf"
SHA = "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def convert():
    cfg = json.loads((SOURCE/"adapter_config.json").read_text())
    if (cfg["base_model_name_or_path"] != "togethercomputer/Qwen3.5-4B"
        or cfg["peft_type"] != "LORA" or cfg["r"] != 32 or cfg["lora_alpha"] != 64
        or cfg.get("use_rslora") or cfg.get("use_dora")):
        raise ValueError("Unexpected checkpoint")
    if digest(SOURCE/"checkpoint.tgz") != "c357f202cf314fced96a76563cdb6b651836bba184683b131177b9508691ced3":
        raise ValueError("Changed export")
    out = gguf.GGUFWriter(ADAPTER.with_suffix(".tmp"),"qwen35")
    out.add_string("general.type","adapter")
    out.add_string("adapter.type","lora")
    out.add_float32("adapter.lora.alpha",float(cfg["lora_alpha"]))
    out.add_name("AgentShield-4B")
    shapes = {}
    with (SOURCE/"adapter_model.safetensors").open("rb") as f:
        header=json.loads(f.read(int.from_bytes(f.read(8),"little")))
        start=f.tell()
        header.pop("__metadata__",None)
        for key,t in header.items():
            layer,kind,module,side = re.fullmatch(
                r"base_model\.model\.model\.language_model\.layers\.(\d+)\.(mlp|self_attn)\.(\w+)_proj\.lora_([AB])\.weight",key).groups()
            prefix="ffn" if kind=="mlp" else "attn"
            name=f"blk.{layer}.{prefix}_{'output' if module=='o' else module}.weight"
            left,right=t["data_offsets"]
            f.seek(start+left)
            arr=np.frombuffer(f.read(right-left),dtype="<f4").reshape(t["shape"])
            if t["dtype"]!="F32" or not np.isfinite(arr).all() or arr.shape[0 if side=="A" else 1]!=32:
                raise ValueError(key)
            shapes.setdefault(name,{})[side]=arr.shape
            out.add_tensor(name+".lora_"+side.lower(),arr.astype(np.float16))
    if len(shapes)!=128 or not all(set(pair)=={"A","B"} for pair in shapes.values()):
        raise ValueError("Incomplete adapter")
    out.write_header_to_file()
    out.write_kv_data_to_file()
    out.write_tensors_to_file()
    out.close()
    ADAPTER.with_suffix(".tmp").replace(ADAPTER)
    print(len(shapes),"LoRA pairs",digest(ADAPTER))


def verify():
    if digest(BASE)!=SHA:
        raise ValueError("Base incomplete or changed")
    sizes={t.name:tuple(t.shape) for t in gguf.GGUFReader(BASE).tensors}
    tensors={t.name:tuple(t.shape) for t in gguf.GGUFReader(ADAPTER).tensors}
    if len(tensors)!=256:
        raise ValueError("Unexpected tensor count")
    for name,shape in tensors.items():
        parent,side=name.rsplit(".",1)
        if shape != ((sizes[parent][0],32) if side=="lora_a" else (32,sizes[parent][1])):
            raise ValueError(name)
    print("Base SHA256 and 256 tensor dimensions checked")


if __name__=="__main__":
    convert()
    if BASE.exists() and BASE.stat().st_size==2740937888:
        verify()
