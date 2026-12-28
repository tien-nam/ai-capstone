"""Reconcile approved P05 logs and replay selected validation without retraining."""
import argparse
import json
import math
from pathlib import Path

from audit_frozen_inputs import audit
from experiment import ROOT, evaluate, fingerprint, read_rows, save_json


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(run, output, figure):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import torch
    from transformers import AutoModelForCausalLM

    saved = ROOT / "results/approved_bf16_v3"
    for name in ("history.json", "result.json", "frozen_decisions.json", "verified_inputs.json"):
        if fingerprint(saved / name) != fingerprint(run / name):
            raise ValueError(f"Saved file differs from original run artifact: {name}")
    history = read(run / "history.json")
    result = read(run / "result.json")
    decisions = read(run / "frozen_decisions.json")
    selected = min(history, key=lambda row: row["validation"]["nll_per_token"])
    if (history != result["history"] or selected["checkpoint"] != decisions["chosen"]
            or result["selected"] != decisions["chosen"]
            or fingerprint(run / "frozen_decisions.json") != result["decision_sha256"]):
        raise ValueError("Run history, selection or decision digest mismatch")
    if fingerprint(ROOT / "approved_experiment.json") != decisions["config_sha256"]:
        raise ValueError("Approved configuration changed")
    if fingerprint(ROOT / "scripts/approved_training.py") != decisions["script_sha256"]:
        raise ValueError("Approved training script changed")
    for epoch in history:
        for metrics in (epoch["training"], epoch["validation"]):
            if not math.isclose(metrics["nll_sum"] / metrics["targets"], metrics["nll_per_token"]):
                raise ValueError("Inconsistent epoch aggregate")
    frozen = audit(ROOT / "results/frozen_corpus_verification/result.json",
                   ROOT / "results/frozen_pretrained_validation/result.json")
    if frozen != read(run / "verified_inputs.json"):
        raise ValueError("Frozen inputs differ from the original run verification")
    config = decisions["configuration"]
    corpus = ROOT / config["corpus"]
    checkpoint = run / selected["checkpoint"]
    weights = {path.name: fingerprint(path) for path in checkpoint.glob("*.safetensors")}
    if weights != decisions["adapted_weights"]:
        raise ValueError("Selected checkpoint weights have changed")
    model = AutoModelForCausalLM.from_pretrained(
        checkpoint, local_files_only=True, trust_remote_code=False,
        use_safetensors=True, use_kernels=False, dtype=torch.float32).cuda()
    eos = read(corpus / "summary.json")["tokenization"]["eos_token_id"]
    replay = evaluate(model, read_rows(corpus / "validation_tokens.jsonl"), config, eos)
    expected = result["validation"]["adapted"]
    if (replay["targets"] != expected["targets"]
            or not math.isclose(replay["nll_per_token"], expected["nll_per_token"], rel_tol=1e-6)):
        raise ValueError("Selected checkpoint did not reproduce validation")

    # The test split is referenced only through previously saved aggregate metrics.
    improvements = {}
    for split in ("validation", "test"):
        before, after = (result[split][key] for key in ("baseline", "adapted"))
        if before["targets"] != after["targets"]:
            raise ValueError(f"Mismatched recorded target counts in {split}")
        improvements[split] = {
            "nll_reduction_percent": 100 * (1 - after["nll_per_token"] / before["nll_per_token"]),
            "perplexity_reduction_percent": 100 * (1 - after["perplexity"] / before["perplexity"]),
        }
    fig, ax = plt.subplots(figsize=(7, 4))
    epochs = [row["epoch"] for row in history]
    for label, key in (("Training", "training"), ("Validation", "validation")):
        ax.plot(epochs, [row[key]["nll_per_token"] for row in history], "o-", label=label)
    ax.axhline(result["validation"]["baseline"]["nll_per_token"], ls="--", color="gray",
               label="Pretrained validation")
    ax.set(xlabel="Epoch", ylabel="NLL per target token", xticks=epochs, title="SmolLM2-135M adaptation")
    ax.legend()
    fig.tight_layout()
    fig.savefig(figure, dpi=160)
    plt.close(fig)
    save_json(output, {"selected": selected["checkpoint"], "checkpoint_weights": weights,
                       "run_history_sha256": fingerprint(run / "history.json"),
                       "validation_replay": replay, "relative_improvements": improvements,
                       "training_wall_seconds": result["training_wall_seconds"],
                       "peak_training_gib": max(row["training"]["peak_allocated_bytes"]
                                                for row in history) / 2**30})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--figure", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.figure.exists():
        parser.error("Choose fresh verification outputs")
    verify(args.run, args.output, args.figure)
