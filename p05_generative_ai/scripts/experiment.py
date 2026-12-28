"""Run offline P05 validation, smoke testing, or student-approved full adaptation."""
import argparse

from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
from time import perf_counter

from prepare_corpus import (
    MODEL, ROOT, SPLITS, cross_split_matches, digest, token_leaks, verify_documents,
)


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def fingerprint(path):
    return digest(path.read_bytes())


def verify(corpus):
    manifest = json.loads((corpus / "manifest.json").read_text(encoding="utf-8"))
    raw = {p.name: fingerprint(p) for p in (ROOT / "data/raw").glob("VGS-*.pdf")}
    if raw != {row["file"]: row["sha256"] for row in manifest}:
        raise ValueError("Raw PDFs differ from the corpus manifest")
    files = [corpus / name for name in ("manifest.json", "summary.json")]
    text_rows, token_rows, counts = [], [], {}
    for split in SPLITS:
        text_file, token_file = [corpus / f"{split}{suffix}.jsonl" for suffix in ("", "_tokens")]
        texts, tokens = read_rows(text_file), read_rows(token_file)
        for row in texts + tokens:
            if row["split"] != split:
                raise ValueError(f"Unexpected split in {split}")
        text_rows.extend(texts)
        token_rows.extend(tokens)
        files.extend((text_file, token_file))
        counts[split] = {
            "blocks": len(texts), "sequences": len(tokens),
            "content_tokens": sum(len(row["input_ids"]) - 1 for row in tokens),
            "max_length": max(len(row["input_ids"]) for row in tokens),
        }
    verify_documents(manifest, text_rows)
    leaks = {"text_pairs": len(cross_split_matches(text_rows)), "token_pairs": len(token_leaks(token_rows))}
    if any(leaks.values()):
        raise ValueError(leaks)
    return {"pdfs": len(raw), "unique_pdfs": len(set(raw.values())),
            "years": sorted({row["date"][:4] for row in manifest}), "pdf_sha256": raw,
            "counts": counts, "leakage": leaks,
            "artifact_sha256": {path.name: fingerprint(path) for path in files},
            "preparation_script_sha256": fingerprint(ROOT / "scripts/prepare_corpus.py")}


def batches(rows, size, pad_id):
    import torch
    for start in range(0, len(rows), size):
        sequences = [row["input_ids"] for row in rows[start:start + size]]
        lengths = torch.tensor([len(ids) for ids in sequences])
        width = int(lengths.max())
        ids = torch.tensor([ids + [pad_id] * (width - len(ids)) for ids in sequences])
        mask = torch.arange(width) < lengths[:, None]
        labels = ids.masked_fill(~mask, -100)
        yield ids.cuda(), mask.long().cuda(), labels.cuda()


def loss_sum(model, batch):
    import torch.nn.functional as functional
    ids, mask, labels = batch
    logits = model(input_ids=ids, attention_mask=mask, use_cache=False).logits
    targets = labels[:, 1:].contiguous()
    loss = functional.cross_entropy(
        logits[:, :-1].float().flatten(0, 1), targets.flatten(), reduction="sum",
    )
    return loss, int((targets != -100).sum())


def evaluate(model, rows, config, eos):
    import torch
    model.eval()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    start = perf_counter()
    total_loss, total_count = 0.0, 0
    with torch.inference_mode():
        for batch in batches(rows, config["batch_size"], eos):
            loss, count = loss_sum(model, batch)
            total_loss += float(loss)
            total_count += count
    torch.cuda.synchronize()
    mean = total_loss / total_count
    if not math.isfinite(mean):
        raise ValueError("Nonfinite evaluation loss")
    return {"sequences": len(rows), "targets": total_count, "nll_sum": total_loss,
            "nll_per_token": mean, "perplexity": math.exp(mean),
            "seconds": perf_counter() - start,
            "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
            "peak_reserved_bytes": torch.cuda.max_memory_reserved()}


def save_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                         encoding="utf-8")
    temporary.replace(path)


def train(model, rows, validation, config, eos, output, smoke):
    import torch
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["learning_rate"])
    history = []
    generator = torch.Generator().manual_seed(config["seed"])
    for epoch in range(1, 2 if smoke else config["epochs"] + 1):
        model.train()
        order = torch.randperm(len(rows), generator=generator).tolist()
        nll, targets = 0.0, 0
        for batch in batches([rows[i] for i in order], config["batch_size"], eos):
            optimizer.zero_grad(set_to_none=True)
            loss, count = loss_sum(model, batch)
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite training loss")
            (loss / count).backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
            optimizer.step()
            nll += float(loss.detach())
            targets += count
        metrics = evaluate(model, validation, config, eos)
        checkpoint = output / f"epoch-{epoch}"
        staging = output / f".epoch-{epoch}.tmp"
        model.save_pretrained(staging)
        torch.save({"optimizer": optimizer.state_dict(), "epoch": epoch,
                    "shuffle_rng": generator.get_state(), "cpu_rng": torch.get_rng_state(),
                    "cuda_rng": torch.cuda.get_rng_state()}, staging / "training_state.pt")
        staging.rename(checkpoint)
        history.append({"epoch": epoch, "train_nll": nll / targets,
                        "validation": metrics, "checkpoint": checkpoint.name})
        save_json(output / "history.json", history)
    return min(history, key=lambda row: row["validation"]["nll_per_token"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "baseline", "smoke", "train", "compare"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "experiment.json")
    parser.add_argument("--student-approved", action="store_true")
    parser.add_argument("--adapted", type=Path)
    parser.add_argument("--final-test", action="store_true")
    args = parser.parse_args()
    if args.mode in ("train", "compare") and not args.student_approved:
        parser.error("Student review is required for assessed training and comparison")
    if args.mode == "compare" and not args.adapted:
        parser.error("Comparison requires --adapted")
    if args.final_test and args.mode != "compare":
        parser.error("Final test access requires comparison mode")

    config = json.loads(args.config.read_text(encoding="utf-8"))
    corpus = ROOT / config["corpus"]
    summary = json.loads((corpus / "summary.json").read_text(encoding="utf-8"))
    result = {"mode": args.mode, "config": config, "python": platform.python_version(),
              "dependencies": {name: version(name) for name in (
                  "torch", "transformers", "tokenizers", "huggingface-hub", "pymupdf", "safetensors")},
              "experiment_script_sha256": fingerprint(Path(__file__))}
    if args.mode == "verify":
        result.update(verify(corpus))
        result["preprocessing"] = summary
        args.output.mkdir(parents=True)
        save_json(args.output / "result.json", result)
        return

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from huggingface_hub import snapshot_download

    torch.manual_seed(config["seed"])
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required")
    if float(torch.ones(2, device="cuda").sum()) != 2.0:
        raise RuntimeError("CUDA tensor smoke test failed")
    snapshot = Path(snapshot_download(MODEL, revision=config["model_revision"], local_files_only=True))
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False)
    tokenizer_hash = digest(tokenizer.backend_tokenizer.to_str().encode())
    eos = tokenizer.eos_token_id
    if (tokenizer_hash, eos) != (summary["tokenization"]["tokenizer_sha256"],
                                 summary["tokenization"]["eos_token_id"]):
        raise ValueError("Tokenizer does not match corpus")
    result.update(gpu=torch.cuda.get_device_name(), cuda=torch.version.cuda,
                  tokenizer_sha256=tokenizer_hash, snapshot_revision=snapshot.name,
                  dtype="float32", parameters=None,
                  model_weights_sha256={p.name: fingerprint(p) for p in snapshot.glob("*.safetensors")})
    args.output.mkdir(parents=True)
    model = AutoModelForCausalLM.from_pretrained(snapshot, local_files_only=True,
                                                trust_remote_code=False, use_safetensors=True, use_kernels=False,
                                                dtype=torch.float32).cuda()
    result["parameters"] = sum(p.numel() for p in model.parameters())
    split = "test" if args.final_test else "validation"
    validation_file = corpus / f"{split}_tokens.jsonl"
    rows = read_rows(validation_file)
    result.update(split=split, scoring_sha256=fingerprint(validation_file))
    if args.mode in ("baseline", "compare"):
        result["baseline"] = evaluate(model, rows, config, eos)
        result["generation"] = generate(model, tokenizer, config)
    if args.mode == "compare":
        del model
        torch.cuda.empty_cache()
        model = AutoModelForCausalLM.from_pretrained(args.adapted, local_files_only=True,
                                                    trust_remote_code=False, use_safetensors=True, use_kernels=False,
                                                    dtype=torch.float32).cuda()
        result["adapted_weights_sha256"] = {
            p.name: fingerprint(p) for p in args.adapted.glob("*.safetensors")}
        result["adapted"] = evaluate(model, rows, config, eos)
        result["adapted_generation"] = generate(model, tokenizer, config)
    if args.mode in ("train", "smoke"):
        training_file = corpus / "train_tokens.jsonl"
        training = read_rows(training_file)
        result["training_sha256"] = fingerprint(training_file)
        smoke = args.mode == "smoke"
        if smoke:
            training, rows = training[:2], rows[:2]
            ids, mask, labels = next(batches([{"input_ids": [1, eos]}, {"input_ids": [1, 2, eos]}], 2, eos))
            assert ids.tolist() == [[1, eos, eos], [1, 2, eos]]
            assert mask.tolist() == [[1, 1, 0], [1, 1, 1]]
            assert labels.tolist() == [[1, eos, -100], [1, 2, eos]]
        result["best"] = train(model, training, rows, config, eos, args.output, smoke)
        if smoke:
            del model
            reloaded = AutoModelForCausalLM.from_pretrained(
                args.output / result["best"]["checkpoint"], local_files_only=True,
                use_safetensors=True, use_kernels=False, dtype=torch.float32).cuda()
            result["reload"] = evaluate(reloaded, rows, config, eos)
            if not math.isclose(result["reload"]["nll_per_token"],
                                result["best"]["validation"]["nll_per_token"], rel_tol=1e-6):
                raise ValueError("Reloaded checkpoint does not reproduce validation loss")
    save_json(args.output / "result.json", result)


def generate(model, tokenizer, config):
    import torch
    results = []
    with torch.inference_mode():
        for prompt in config["prompts"]:
            inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
            ids = model.generate(**inputs, do_sample=False, max_new_tokens=config["max_new_tokens"],
                                 pad_token_id=tokenizer.eos_token_id)
            completion = tokenizer.decode(ids[0, inputs.input_ids.shape[1]:], skip_special_tokens=True)
            results.append({"prompt": prompt, "completion": completion})
    return results


if __name__ == "__main__":
    main()


