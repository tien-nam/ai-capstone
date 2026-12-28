"""Execute approved training and numeric comparison without generation."""
import argparse
import json
import math
import os
from pathlib import Path
from time import perf_counter

from audit_frozen_inputs import audit
from experiment import ROOT, batches, evaluate, fingerprint, loss_sum, read_rows, save_json
from prepare_corpus import MODEL


def train_epoch(model, optimizer, rows, config, eos, generator):
    import torch

    model.train()
    order = torch.randperm(len(rows), generator=generator).tolist()
    group_size = config["micro_batch"] * config["accumulation"]
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    start = perf_counter()
    nll = 0.0
    targets = 0
    steps = 0
    for offset in range(0, len(order), group_size):
        group = [rows[i] for i in order[offset:offset + group_size]]
        group_targets = sum(len(row["input_ids"]) - 1 for row in group)
        optimizer.zero_grad(set_to_none=True)
        for batch in batches(group, config["micro_batch"], eos):
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                loss, count = loss_sum(model, batch)
            if not bool(torch.isfinite(loss)):
                raise ValueError("Nonfinite BF16 training loss")
            (loss / group_targets).backward()
            nll += float(loss.detach())
            targets += count
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
        steps += 1
    torch.cuda.synchronize()
    return {"targets": targets, "nll_sum": nll, "nll_per_token": nll / targets,
            "perplexity": math.exp(nll / targets), "optimizer_steps": steps,
            "seconds": perf_counter() - start,
            "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
            "peak_reserved_bytes": torch.cuda.max_memory_reserved()}


def weight_hashes(directory):
    return {path.name: fingerprint(path) for path in directory.glob("*.safetensors")}


def compare_pair(base, adapted, rows, config, eos, load):
    import torch

    scores = {}
    for label, directory in (("baseline", base), ("adapted", adapted)):
        model = load(directory)
        scores[label] = evaluate(model, rows, config, eos)
        del model
        torch.cuda.empty_cache()
    scores["delta_nll"] = scores["adapted"]["nll_per_token"] - scores["baseline"]["nll_per_token"]
    scores["perplexity_ratio"] = scores["adapted"]["perplexity"] / scores["baseline"]["perplexity"]
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--student-approved", action="store_true")
    args = parser.parse_args()
    if not args.student_approved:
        parser.error("This run requires student approval")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer

    args.output.mkdir(parents=True)
    config_file = ROOT / "approved_experiment.json"
    config = json.loads(config_file.read_text(encoding="utf-8"))
    results = ROOT / "results"
    verified = audit(results / "frozen_corpus_verification/result.json",
                     results / "frozen_pretrained_validation/result.json")
    save_json(args.output / "verified_inputs.json", verified)
    frozen = json.loads((results / "frozen_inputs.json").read_text(encoding="utf-8"))
    for field in ("config_sha256", "requirements_sha256", "artifact_sha256", "model_revision",
                  "tokenizer_sha256", "model_weights_sha256"):
        if verified[field] != frozen[field]:
            raise ValueError(f"Frozen input changed: {field}")
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("Native BF16 CUDA training unavailable")
    torch.manual_seed(config["seed"])
    generator = torch.Generator().manual_seed(config["seed"])
    base = Path(snapshot_download(MODEL, revision=config["model_revision"], local_files_only=True))
    tokenizer = AutoTokenizer.from_pretrained(base, local_files_only=True, trust_remote_code=False)
    eos = tokenizer.eos_token_id

    def load(directory):
        return AutoModelForCausalLM.from_pretrained(
            directory, local_files_only=True, trust_remote_code=False,
            use_safetensors=True, use_kernels=False, dtype=torch.float32).cuda()

    corpus = ROOT / config["corpus"]
    training = read_rows(corpus / "train_tokens.jsonl")
    validation = read_rows(corpus / "validation_tokens.jsonl")
    model = load(base)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["learning_rate"])
    observed_dtypes = set()
    def record_dtype(module, inputs, output):
        observed_dtypes.add(str(output.dtype))

    hook = model.get_output_embeddings().register_forward_hook(record_dtype)
    history = []
    start = perf_counter()
    for epoch in range(1, config["epochs"] + 1):
        metrics = train_epoch(model, optimizer, training, config, eos, generator)
        if observed_dtypes != {"torch.bfloat16"}:
            raise RuntimeError(f"Unexpected training logits precision: {observed_dtypes}")
        observed_dtypes.clear()
        hook.remove()
        validation_metrics = evaluate(model, validation, config, eos)
        hook = model.get_output_embeddings().register_forward_hook(record_dtype)
        name = f"epoch-{epoch}"
        staging = args.output / f".{name}.tmp"
        model.save_pretrained(staging)
        torch.save({"optimizer": optimizer.state_dict(), "epoch": epoch,
                    "shuffle_rng": generator.get_state(), "cpu_rng": torch.get_rng_state(),
                    "cuda_rng": torch.cuda.get_rng_state()}, staging / "training_state.pt")
        staging.rename(args.output / name)
        history.append({"epoch": epoch, "training": metrics, "validation": validation_metrics,
                        "checkpoint": name})
        save_json(args.output / "history.json", history)
        print(json.dumps(history[-1]), flush=True)
    hook.remove()
    training_wall_seconds = perf_counter() - start
    chosen = min(history, key=lambda row: row["validation"]["nll_per_token"])
    adapted = args.output / chosen["checkpoint"]
    del model, optimizer
    torch.cuda.empty_cache()
    decisions = {
        "configuration": config, "config_sha256": fingerprint(config_file),
        "script_sha256": fingerprint(Path(__file__)),
        "scorer_sha256": fingerprint(ROOT / "scripts/experiment.py"),
        "inputs": verified["artifact_sha256"], "model_revision": base.name,
        "baseline_weights": weight_hashes(base), "adapted_weights": weight_hashes(adapted),
        "chosen": chosen["checkpoint"], "selection_rule": config["selection"],
        "evaluation": "same sequence order, shifted targets, FP32, micro-batch 2, no generation",
    }
    save_json(args.output / "frozen_decisions.json", decisions)
    validation_result = compare_pair(base, adapted, validation, config, eos, load)
    if not math.isclose(validation_result["adapted"]["nll_per_token"],
                        chosen["validation"]["nll_per_token"], rel_tol=1e-6):
        raise ValueError("Selected checkpoint does not replay validation score")
    test = read_rows(corpus / "test_tokens.jsonl")
    test_result = compare_pair(base, adapted, test, config, eos, load)
    result = {"gpu": torch.cuda.get_device_name(), "torch": torch.__version__,
              "cuda": torch.version.cuda, "training_logits_dtype": "torch.bfloat16",
              "training_wall_seconds": training_wall_seconds, "history": history,
              "decision_sha256": fingerprint(args.output / "frozen_decisions.json"),
              "selected": chosen["checkpoint"], "validation": validation_result,
              "test": test_result}
    save_json(args.output / "result.json", result)


if __name__ == "__main__":
    main()
