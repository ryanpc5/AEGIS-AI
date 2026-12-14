import hashlib
import json
import sys
from pathlib import Path

import torch

from core.generative import Engine
from core.ethics import EthicsEngine

if len(sys.argv) != 2 or sys.argv[1] not in (
    "before", "after"
):
    raise SystemExit(
        "Usage: python verify_checkpoint.py before|after"
    )

mode = sys.argv[1]
directory = Path("data/generative")
checkpoint = directory / "model.pt"
backup_directory = directory / "backups"
backup_directory.mkdir(parents=True, exist_ok=True)

if not checkpoint.exists():
    raise SystemExit("Model checkpoint not found.")

ethics = EthicsEngine()

if ethics.is_shutdown():
    raise SystemExit("AEGIS is stopped. Resume first.")

engine = Engine(
    directory,
    ethics.is_shutdown,
    ethics.detect_private_information
)

torch.set_num_threads(1)

tokenizer, model, history = engine.load()
model.eval()

prompt = "solar panels convert sunlight"

attention = engine.attention(prompt)

if attention["status"] != "OK":
    raise SystemExit(attention)

torch.manual_seed(42)

generation = engine.generate(
    prompt,
    count=20,
    temperature=0.5
)

if generation["status"] != "GENERATED":
    raise SystemExit(generation)

report = {
    "checkpoint_sha256": hashlib.sha256(
        checkpoint.read_bytes()
    ).hexdigest(),

    "checkpoint_bytes": checkpoint.stat().st_size,

    "parameters": sum(
        p.numel()
        for p in model.parameters()
        if p.requires_grad
    ),

    "vocabulary_size": len(tokenizer.tokens),

    "vocabulary": list(tokenizer.tokens),

    "transformer_layers": len(model.blocks),

    "training_history": history,

    "test_prompt": prompt,

    "random_seed": 42,

    "temperature": 0.5,

    "maximum_new_tokens": 20,

    "generation": generation,

    "attention_tokens": attention["tokens"],

    "attention_weights": attention["weights"]
}

report_path = backup_directory / (
    f"checkpoint-{mode}.json"
)

report_path.write_text(
    json.dumps(report, indent=2)
)

print("=" * 60)
print("AEGIS CHECKPOINT VERIFICATION")
print("=" * 60)
print("Mode:", mode)
print("Parameters:", report["parameters"])
print("Vocabulary:", report["vocabulary_size"])
print("Layers:", report["transformer_layers"])
print("Checkpoint bytes:", report["checkpoint_bytes"])
print("SHA256:", report["checkpoint_sha256"])
print("Generated text:", generation["text"])
print("Attention heads:", len(attention["weights"]))
print("Report saved:", report_path)
print("=" * 60)
