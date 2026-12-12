"""Merge a PEFT LoRA adapter (q/k/v proj) into Llama safetensors shards, one shard at a time.

usage: python merge_lora.py BASE_DIR ADAPTER_DIR OUT_DIR
W' = W + (alpha / r) * B @ A, computed in float32 and stored back in the base dtype (bf16).
"""

import json
import shutil
import sys
from pathlib import Path

from safetensors.torch import load_file, save_file

base, adapter, out = (Path(a) for a in sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((adapter / "adapter_config.json").read_text())
scale = cfg["lora_alpha"] / cfg["r"]
lora = load_file(str(adapter / "adapter_model.safetensors"))
pairs = {}
for k in lora:
    if ".lora_A." in k:
        target = k.replace("base_model.model.", "", 1).replace(".lora_A.weight", ".weight")
        pairs[target] = (lora[k], lora[k.replace(".lora_A.", ".lora_B.")])
print(f"scale={scale} lora pairs={len(pairs)}")

done = 0
for shard in sorted(base.glob("model-*.safetensors")):
    tensors = load_file(str(shard))
    for name in list(tensors):
        if name in pairs:
            a, b = pairs[name]
            w = tensors[name]
            tensors[name] = (w.float() + scale * (b.float() @ a.float())).to(w.dtype)
            done += 1
    save_file(tensors, str(out / shard.name), metadata={"format": "pt"})
    print(f"{shard.name}: merged so far {done}")
    del tensors

if done != len(pairs):
    raise SystemExit(f"only {done}/{len(pairs)} LoRA targets found in the base weights")
for f in base.iterdir():
    if f.is_file() and not f.name.startswith("model-"):
        shutil.copy(f, out / f.name)
print("ok", out)
