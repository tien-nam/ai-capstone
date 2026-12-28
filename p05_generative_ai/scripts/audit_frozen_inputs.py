"""Check the frozen experiment inputs and replay tokenization on development splits."""
import argparse
from importlib.metadata import distributions
import json
from pathlib import Path
import platform

from experiment import fingerprint, read_rows, verify
from prepare_corpus import MODEL, ROOT, SPLITS, digest, tokenize_record


def audit(verification, baseline):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    config_path = ROOT / "experiment.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    corpus = ROOT / config["corpus"]
    recorded = json.loads(verification.read_text(encoding="utf-8"))
    measured = json.loads(baseline.read_text(encoding="utf-8"))
    actual = verify(corpus)
    if (actual["artifact_sha256"] != recorded["artifact_sha256"]
            or config != recorded["config"] or config != measured["config"]
            or actual["artifact_sha256"]["validation_tokens.jsonl"] != measured["scoring_sha256"]):
        raise ValueError("Corpus or config differs from recorded experiment")
    if fingerprint(ROOT / "scripts/experiment.py") != measured["experiment_script_sha256"]:
        raise ValueError("Scoring script differs from recorded baseline")

    def normalized(package):
        return package.lower().replace("_", "-")

    installed = {}
    for package in distributions():
        installed[normalized(package.metadata["Name"])] = package.version
    expected = dict(line.split("==", 1) for line in
                    (ROOT / "requirements.txt").read_text(encoding="utf-8-sig").splitlines()
                    if line.strip())
    mismatches = {name: {"expected": value, "actual": installed.get(normalized(name))}
                  for name, value in expected.items() if installed.get(normalized(name)) != value}
    if mismatches or platform.python_version() != measured["python"]:
        raise ValueError(f"Runtime drift: {mismatches}")

    snapshot = Path(snapshot_download(MODEL, revision=config["model_revision"], local_files_only=True))
    model_hashes = {p.name: fingerprint(p) for p in snapshot.glob("*.safetensors")}
    if model_hashes != measured["model_weights_sha256"] or snapshot.name != measured["snapshot_revision"]:
        raise ValueError("Cached model differs from the measured baseline")
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False)
    tokenizer_hash = digest(tokenizer.backend_tokenizer.to_str().encode())
    if tokenizer_hash != measured["tokenizer_sha256"]:
        raise ValueError("Cached tokenizer differs from the measured baseline")

    maximum = recorded["preprocessing"]["tokenization"]["max_length"]
    eos = tokenizer.eos_token_id
    replayed, checked = {}, {}
    for split in SPLITS:
        texts = read_rows(corpus / f"{split}.jsonl")
        chunks = read_rows(corpus / f"{split}_tokens.jsonl")
        parents = {row["record_id"]: row for row in texts}
        progress = dict.fromkeys(parents, (0, 0))
        for chunk in chunks:
            key = chunk["record_id"]
            number, start = progress[key]
            ids = chunk["input_ids"]
            if (chunk["chunk"] != number + 1 or chunk["token_start"] != start
                    or chunk["token_end"] != start + len(ids) - 1
                    or not 2 <= len(ids) <= maximum or ids[-1] != eos
                    or any(not 0 <= token < len(tokenizer) for token in ids)
                    or {k: chunk[k] for k in parents[key] if k != "text"}
                    != {k: v for k, v in parents[key].items() if k != "text"}):
                raise ValueError(f"Bad chunk or provenance in {split}: {key}")
            progress[key] = (number + 1, chunk["token_end"])
        if any(number == 0 for number, _ in progress.values()):
            raise ValueError(f"Untokenized record in {split}")
        checked[split] = len(chunks)
        if split in ("train", "validation"):
            replay = [chunk for row in texts for chunk in tokenize_record(row, tokenizer, maximum)]
            if replay != chunks:
                raise ValueError(f"Tokenization replay differed in {split}")
            replayed[split] = len(replay)

    return {"config_sha256": fingerprint(config_path),
            "requirements_sha256": fingerprint(ROOT / "requirements.txt"),
            "requirements_matched": len(expected), "python": platform.python_version(),
            "audit_script_sha256": fingerprint(Path(__file__)),
            "model_revision": snapshot.name, "tokenizer_sha256": tokenizer_hash,
            "model_weights_sha256": model_hashes, "artifact_sha256": actual["artifact_sha256"],
            "corpus_counts": actual["counts"], "leakage": actual["leakage"],
            "chunk_structure_checked": checked, "exact_tokenization_replayed": replayed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    evidence = audit(ROOT / "results/frozen_corpus_verification/result.json",
                     ROOT / "results/frozen_pretrained_validation/result.json")
    with options.output.open("x", encoding="utf-8") as handle:
        json.dump(evidence, handle, indent=2)
        handle.write("\n")

