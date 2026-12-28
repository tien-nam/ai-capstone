"""Derive a conservative quality-filtered subset of the verified v1 corpus."""
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import tempfile

from experiment import fingerprint, read_rows, verify
from prepare_corpus import ROOT, SPLITS, write_json, write_jsonl

SOURCE = re.compile(r"\bSources?:", re.I)
FOOTNOTE = re.compile(
    r"^(?:\d+\s+(?:Total values rounded|Hundredweight|This table excludes)|"
    r"(?:p|f|FOB)\s*=\s*(?:preliminary|forecast|free-on-board))\b", re.I,
)
TABLE = re.compile(r"(?:^|\s)(?:-?\d[\d,.]*\s+){5}-?\d[\d,.]*(?:\s|$)")


def exclusion(text):
    if SOURCE.search(text) and FOOTNOTE.match(text):
        return "leading_table_note_with_source"
    if TABLE.search(text):
        return "six_consecutive_numeric_cells"
    return None


def derive(source, destination):
    old = verify(source)
    if destination.exists():
        raise FileExistsError(destination)
    summary = json.loads((source / "summary.json").read_text(encoding="utf-8"))
    decisions = []
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        stage = Path(temporary) / "corpus"
        stage.mkdir()
        for path in source.glob("*"):
            if path.is_file():
                shutil.copyfile(path, stage / path.name)
        for split in ("train", "validation"):
            text_path = stage / f"{split}.jsonl"
            token_path = stage / f"{split}_tokens.jsonl"
            keep, removed = [], set()
            for row in read_rows(text_path):
                reason = exclusion(row["text"])
                if reason:
                    removed.add(row["record_id"])
                    decisions.append({key: value for key, value in row.items() if key != "text"}
                                     | {"reason": reason})
                else:
                    keep.append(row)
            chunks = [row for row in read_rows(token_path) if row["record_id"] not in removed]
            lengths = [len(row["input_ids"]) for row in chunks]
            write_jsonl(text_path, keep)
            write_jsonl(token_path, chunks)
            summary["splits"][split].update(
                retained_blocks=len(keep), words=sum(len(row["text"].split()) for row in keep),
                retained_documents=len({row["report"] for row in keep}),
            )
            summary["tokenization"]["splits"][split].update(
                sequences=len(chunks), content_tokens=sum(lengths) - len(chunks),
                tokens_including_eos=sum(lengths), min_sequence_length=min(lengths),
                max_sequence_length=max(lengths),
            )
        summary["retained_blocks"] -= len(decisions)
        summary["quality_filter"] = {
            "source_summary_sha256": fingerprint(source / "summary.json"),
            "script_sha256": fingerprint(Path(__file__)),
            "excluded": dict(Counter(row["reason"] for row in decisions)),
            "rules": {"source": SOURCE.pattern, "footnote": FOOTNOTE.pattern, "table": TABLE.pattern},
            "edited_splits": ["train", "validation"],
        }
        write_json(stage / "summary.json", summary)
        write_jsonl(stage / "quality_exclusions.jsonl", decisions)
        new = verify(stage)
        for name in ("test.jsonl", "test_tokens.jsonl"):
            if old["artifact_sha256"][name] != new["artifact_sha256"][name]:
                raise ValueError(f"Held-out artifact changed: {name}")
        stage.rename(destination)
    return {"old": old["counts"], "new": new["counts"], "leakage": new["leakage"],
            "held_out_sha256": {name: new["artifact_sha256"][name]
                                for name in ("test.jsonl", "test_tokens.jsonl")},
            "quality_filter": summary["quality_filter"]}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data/processed/corpus_v1_tokenized")
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/corpus_v2_tokenized")
    args = parser.parse_args()
    print(json.dumps(derive(args.source, args.output), indent=2))
