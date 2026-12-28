"""Join manually verified cross-page continuations without changing the test split."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from experiment import fingerprint, read_rows, verify
from prepare_corpus import MODEL, ROOT, digest, tokenize_record, write_json, write_jsonl


def repair(source, destination, config):
    from transformers import AutoTokenizer

    original = verify(source)
    summary = json.loads((source / "summary.json").read_text(encoding="utf-8"))
    tokenizer = AutoTokenizer.from_pretrained(
        MODEL, revision=config["model_revision"], local_files_only=True, trust_remote_code=False,
    )
    tokenization = summary["tokenization"]
    if digest(tokenizer.backend_tokenizer.to_str().encode()) != tokenization["tokenizer_sha256"]:
        raise ValueError("Cached tokenizer differs from the input corpus")
    review_file = ROOT / "reviewed_page_joins.json"
    joins = json.loads(review_file.read_text(encoding="utf-8"))
    if set(joins) != {"train", "validation"} or destination.exists():
        raise ValueError("Expected train/validation reviews and a fresh output path")

    decisions = []
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        stage = Path(temporary) / "corpus"
        shutil.copytree(source, stage)
        for split, pairs in joins.items():
            text_path = stage / f"{split}.jsonl"
            token_path = stage / f"{split}_tokens.jsonl"
            rows = read_rows(text_path)
            indices = {row["record_id"]: index for index, row in enumerate(rows)}
            replacements, removed = {}, set()
            for left, right in pairs:
                a, b = rows[indices[left]], rows[indices[right]]
                if (indices[right] != indices[left] + 1 or b["page"] != a["page"] + 1
                        or a["source_sha256"] != b["source_sha256"]
                        or left in replacements or left in removed
                        or right in replacements or right in removed):
                    raise ValueError(f"Invalid reviewed page join in {split}")
                spans = [{key: row[key] for key in ("record_id", "page", "block",
                                                    "source_file", "source_sha256")}
                         for row in (a, b)]
                replacements[left] = a | {"text": a["text"] + " " + b["text"], "source_spans": spans}
                removed.add(right)
                decisions.append({"split": split, "source_spans": spans})

            kept = [replacements.get(row["record_id"], row) for row in rows
                    if row["record_id"] not in removed]
            chunks = [chunk for row in kept
                      for chunk in tokenize_record(row, tokenizer, tokenization["max_length"])]
            lengths = [len(row["input_ids"]) for row in chunks]
            write_jsonl(text_path, kept)
            write_jsonl(token_path, chunks)
            summary["splits"][split].update(retained_blocks=len(kept),
                                            words=sum(len(row["text"].split()) for row in kept))
            tokenization["splits"][split].update(
                sequences=len(chunks), content_tokens=sum(lengths) - len(chunks),
                tokens_including_eos=sum(lengths), min_sequence_length=min(lengths),
                max_sequence_length=max(lengths),
            )
        summary["retained_blocks"] -= len(decisions)
        summary["page_joins"] = {"count": len(decisions), "review_sha256": fingerprint(review_file),
                                 "script_sha256": fingerprint(Path(__file__)),
                                 "parent_summary_sha256": fingerprint(source / "summary.json")}
        write_json(stage / "summary.json", summary)
        write_jsonl(stage / "page_join_decisions.jsonl", decisions)
        current = verify(stage)
        for filename in ("test.jsonl", "test_tokens.jsonl"):
            if current["artifact_sha256"][filename] != original["artifact_sha256"][filename]:
                raise ValueError(f"Held-out artifact changed: {filename}")
        stage.rename(destination)
    return current["counts"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data/processed/corpus_v2_tokenized")
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/corpus_v3_tokenized")
    args = parser.parse_args()
    configuration = json.loads((ROOT / "experiment.json").read_text(encoding="utf-8"))
    print(json.dumps(repair(args.source, args.output, configuration), indent=2))
