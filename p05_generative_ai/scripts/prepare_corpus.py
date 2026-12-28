"""Local USDA narrative corpus preparation; never trains or changes source PDFs."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SPLITS = ("train", "validation", "test")
MODEL = "HuggingFaceTB/SmolLM2-135M"
JACCARD = 0.80
CONTAINMENT = 0.90
MIN_SHARED = 20
SHINGLE_SIZE = 5
COVER = re.compile(r"(VGS-\d+)\s*\|\s*([A-Za-z]+\s+\d+,\s+\d{4})")
EXCLUDED = re.compile(r"(?i)(source[s]?:|note[s]?:|\d+/|NA =|Cwt =|MYTD =|NESOI =|Total |table \d|figure \d|in accordance with|usda is an equal)")

def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()

def normalize(text):
    return re.sub(r"\s+", " ", text).strip().casefold()

def split_year(year):
    return "train" if year <= 2024 else "validation" if year == 2025 else "test"

def shingles(text):
    words = re.findall(r"\w+", normalize(text))
    return {tuple(words[i:i+SHINGLE_SIZE]) for i in range(len(words)-SHINGLE_SIZE+1)}

def record_key(r):
    return (r["date"], r["report"], r["page"], r["block"], r["source_file"])

def record_id(r):
    return digest(f'{r["source_sha256"]}:{r["page"]}:{r["block"]}'.encode())

def merged_blocks(page):
    # Reuses the starter audit's geometry, with original page/block provenance.
    merged = []
    for b in page.get_text("blocks", sort=True):
        if b[6] != 0 or b[1] > page.rect.height-85:
            continue
        if merged and 0 <= b[1]-merged[-1][3] <= 9 and abs(b[0]-merged[-1][0]) < 25:
            old = merged.pop()
            merged.append((old[0], old[1], max(old[2], b[2]), b[3], old[4]+" "+b[4], 0, 0))
        else:
            merged.append(b)
    return merged

def eligible(s):
    return (30 <= len(s.split()) <= 650
            and len(re.findall(r"[A-Za-z]",s))/max(len(s),1) >= .65
            and bool(re.search(r"[.!?](?:\s|$)",s))
            and not EXCLUDED.match(s) and "\ufffd" not in s)

def extract(root):
    import fitz
    paths = sorted(root.glob("VGS-*.pdf"),
                   key=lambda f: (bool(re.search(r"\s\(\d+\)$", f.stem)), f.name))
    if not paths:
        raise ValueError(f"No VGS-*.pdf files in {root}")
    manifest, records, hashes, reports = [], [], {}, {}
    for f in paths:
        h = digest(f.read_bytes())
        with fitz.open(f) as doc:
            if not len(doc) or doc.needs_pass:
                raise ValueError(f"Unreadable PDF: {f.name}")
            match = COVER.search(doc[0].get_text())
            if not match:
                raise ValueError(f"Report ID/date not found on cover: {f.name}")
            report, date_text = match.groups()
            date = datetime.strptime(date_text,"%B %d, %Y").date()
            if not re.fullmatch(re.escape(report)+r"(?: \(\d+\))?",f.stem):
                raise ValueError(f"Filename/cover report ID mismatch: {f.name}")
            if report in reports and reports[report] != h:
                raise ValueError(f"Conflicting versions of {report}; resolve manually")
            duplicate = h in hashes
            row = dict(file=f.name, sha256=h, report=report, date=date.isoformat(),
                       split=split_year(date.year), pages=len(doc), repaired=doc.is_repaired,
                       duplicate=duplicate, duplicate_of=hashes.get(h),
                       candidate_blocks=0, rejected_blocks=0, raw_words=0,
                       empty_pages=0, replacement_chars=0)
            manifest.append(row)
            if duplicate:
                continue
            hashes[h], reports[report] = f.name, h
            for i,page in enumerate(doc):
                raw = page.get_text()
                row["raw_words"] += len(raw.split())
                row["empty_pages"] += int(not raw.strip())
                row["replacement_chars"] += raw.count("\ufffd")
                if i == 0:
                    continue
                for j,b in enumerate(merged_blocks(page),1):
                    s = re.sub(r"\s+"," ",b[4]).strip()
                    if not eligible(s):
                        row["rejected_blocks"] += 1
                        continue
                    row["candidate_blocks"] += 1
                    r = dict(text=s,report=report,date=date.isoformat(),split=row["split"],
                             page=i+1,block=j,source_sha256=h,source_file=f.name)
                    r["record_id"] = record_id(r)
                    records.append(r)
    return manifest, records

class SimilarityIndex:
    """Exact normalized text plus complete inverted index of word 5-grams."""
    def __init__(self):
        self.exact = defaultdict(list)
        self.postings = defaultdict(list)
        self.rows = []
        self.grams = []

    def add(self, r):
        i = len(self.rows)
        grams = shingles(r["text"])
        self.rows.append(r)
        self.grams.append(grams)
        self.exact[normalize(r["text"])].append(i)
        for g in grams:
            self.postings[g].append(i)

    def matches(self,r,cross_only=False):
        ids = self.exact.get(normalize(r["text"]),[])
        def allowed(i):
            return not cross_only or self.rows[i]["split"] != r["split"]
        exact = {i for i in ids if allowed(i)}
        for i in sorted(exact):
            yield self.rows[i],"exact",1.0,1.0
        grams = shingles(r["text"])
        if not grams:
            return
        hits = Counter(i for g in grams for i in self.postings.get(g,[]) if allowed(i))
        for i,shared in sorted(hits.items()):
            if i in exact or shared < MIN_SHARED:
                continue
            old = self.grams[i]
            j = shared/(len(grams)+len(old)-shared)
            c = shared/min(len(old),len(grams))
            if j >= JACCARD or c >= CONTAINMENT:
                yield self.rows[i],"near",j,c

def match_info(r,old,reason,j,c):
    return dict(record_id=r.get("record_id") or record_id(r),
                kept_record_id=old.get("record_id") or record_id(old),
                report=r["report"], page=r["page"], block=r["block"], split=r["split"],
                matched_report=old["report"], matched_page=old["page"],
                matched_block=old["block"], matched_split=old["split"],
                reason=reason,jaccard=j,containment=c,cross_split=r["split"]!=old["split"])

def deduplicate(records):
    index = SimilarityIndex()
    kept, removed = [], []
    for r in sorted(records,key=record_key):
        matches = list(index.matches(r))
        if matches:
            # Prefer exact; then the highest similarity, with deterministic tie order.
            old,reason,j,c = max(matches,key=lambda m:(m[1]=="exact",m[2],m[3]))
            removed.append(match_info(r,old,reason,j,c))
        else:
            kept.append(r)
            index.add(r)
    return kept,removed

def cross_split_matches(records):
    index = SimilarityIndex()
    leaks = []
    for r in sorted(records,key=record_key):
        leaks.extend(match_info(r,*m) for m in index.matches(r,cross_only=True))
        index.add(r)
    return leaks

def verify_documents(manifest,records):
    mapping = {m["report"]:m for m in manifest if not m["duplicate"]}
    ids = set()
    for r in records:
        m = mapping[r["report"]]
        if (r["split"] != m["split"] or r["date"] != m["date"]
            or r["source_sha256"] != m["sha256"] or r["source_file"] != m["file"]
            or not 2 <= r["page"] <= m["pages"]
            or r["record_id"] != record_id(r) or r["record_id"] in ids):
            raise ValueError(f"Invalid provenance: {r['report']} page {r['page']}")
        ids.add(r["record_id"])
    for s in SPLITS:
        if not any(r["split"] == s for r in records):
            raise ValueError(f"No retained records in {s}")

def tokenize_record(r,tokenizer,max_length):
    if max_length < 2 or tokenizer.eos_token_id is None:
        raise ValueError("Need max_length >= 2 and EOS token")
    ids = tokenizer.encode(r["text"],add_special_tokens=False)
    if not ids:
        raise ValueError("Empty tokenization")
    # Balanced nonoverlapping chunks, reserving one EOS per chunk.
    count = (len(ids)+max_length-2)//(max_length-1)
    base,extra = divmod(len(ids),count)
    result,offset = [],0
    for i in range(count):
        size = base + (i<extra)
        tokens = ids[offset:offset+size]+[tokenizer.eos_token_id]
        result.append({k:v for k,v in r.items() if k!="text"} | {
            "record_id":r.get("record_id") or record_id(r),"chunk":i+1,
            "token_start":offset,"token_end":offset+size,"input_ids":tokens})
        offset += size
    assert offset==len(ids)
    return result

def token_leaks(rows):
    seen = defaultdict(dict)
    leaks=[]
    for r in rows:
        key=tuple(r["input_ids"])
        for split,old in seen[key].items():
            if split != r["split"]:
                leaks.append(dict(record_id=r["record_id"],chunk=r["chunk"],split=r["split"],
                                  matched_id=old["record_id"],matched_chunk=old["chunk"],
                                  matched_split=split))
        seen[key].setdefault(r["split"],r)
    return leaks

def write_jsonl(path,rows):
    with path.open("w",encoding="utf-8",newline="\n") as handle:
        for r in rows:
            handle.write(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")

def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def prepare(raw,output,tokenize=False,max_length=512,revision=None):
    raw,output = raw.resolve(),output.resolve()
    if output == raw or raw in output.parents or output in raw.parents:
        raise ValueError("Output and raw input must be separate directories")
    if output.exists():
        raise FileExistsError(f"Output already exists; choose a new directory: {output}")
    if not 2 <= max_length <= 512:
        raise ValueError("max-length must be between 2 and 512")
    manifest,candidates = extract(raw)
    kept,removed = deduplicate(candidates)
    verify_documents(manifest,kept)
    leaks = cross_split_matches(kept)
    if leaks:
        raise ValueError(f"Cross-split text leakage: {len(leaks)} pairs")
    import fitz
    summary = {"pymupdf":fitz.VersionBind,"files":len(manifest),
               "unique_documents":sum(not m["duplicate"] for m in manifest),
               "duplicate_files":sum(m["duplicate"] for m in manifest),
               "candidate_blocks":len(candidates),"retained_blocks":len(kept),
               "removed_exact":sum(r["reason"]=="exact" for r in removed),
               "removed_near":sum(r["reason"]=="near" for r in removed),
               "removed_cross_split":sum(r["cross_split"] for r in removed),
               "remaining_cross_split_matches":len(leaks),
               "thresholds":{"word_shingle_size":SHINGLE_SIZE,"jaccard":JACCARD,
                             "containment":CONTAINMENT,"min_shared":MIN_SHARED},
               "tokenization":{"status":"not_requested"},"splits":{}}
    for s in SPLITS:
        rows=[r for r in kept if r["split"]==s]
        docs=[m for m in manifest if m["split"]==s and not m["duplicate"]]
        summary["splits"][s]={"source_documents":len(docs),
            "retained_documents":len({r["report"] for r in rows}),
            "source_pages":sum(m["pages"] for m in docs),
            "candidate_blocks":sum(m["candidate_blocks"] for m in docs),
            "retained_blocks":len(rows),"words":sum(len(r["text"].split()) for r in rows),
            "first_date":min(m["date"] for m in docs),"last_date":max(m["date"] for m in docs)}
    output.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix=".p05-prep-",dir=output.parent))
    try:
        write_json(temp/"manifest.json",manifest)
        write_jsonl(temp/"duplicate_decisions.jsonl",removed)
        write_jsonl(temp/"cross_split_matches.jsonl",leaks)
        for s in SPLITS:
            write_jsonl(temp/f"{s}.jsonl",(r for r in kept if r["split"]==s))
        if tokenize:
            from transformers import AutoTokenizer, __version__ as transformers_version
            kwargs={"local_files_only":True,"trust_remote_code":False,"use_fast":True}
            if revision:
                kwargs["revision"]=revision
            tokenizer=AutoTokenizer.from_pretrained(MODEL,**kwargs)
            if not tokenizer.is_fast or tokenizer.eos_token_id is None:
                raise ValueError("Expected fast SmolLM2 tokenizer with EOS")
            all_chunks=[c for r in kept for c in tokenize_record(r,tokenizer,max_length)]
            t_leaks=token_leaks(all_chunks)
            if t_leaks:
                raise ValueError(f"Exact cross-split token sequence duplicates: {len(t_leaks)}; output not published")
            summary["tokenization"]={"status":"completed","model":MODEL,
                "requested_revision":revision,"tokenizer_sha256":digest(tokenizer.backend_tokenizer.to_str().encode()),
                "transformers":transformers_version,"vocab_size":len(tokenizer),
                "max_length":max_length,"eos_token_id":tokenizer.eos_token_id,
                "remaining_exact_cross_split_sequences":len(t_leaks),"splits":{}}
            for s in SPLITS:
                chunks=[c for c in all_chunks if c["split"]==s]
                write_jsonl(temp/f"{s}_tokens.jsonl",chunks)
                summary["tokenization"]["splits"][s]={"sequences":len(chunks),
                    "content_tokens":sum(len(c["input_ids"])-1 for c in chunks),
                    "tokens_including_eos":sum(len(c["input_ids"]) for c in chunks),
                    "min_sequence_length":min(len(c["input_ids"]) for c in chunks),
                    "max_sequence_length":max(len(c["input_ids"]) for c in chunks)}
        # Detect source changes during preparation. Never rewrite a PDF.
        current={f.name:digest(f.read_bytes()) for f in raw.glob("VGS-*.pdf")}
        if current != {m["file"]:m["sha256"] for m in manifest}:
            raise ValueError("Raw input changed during processing")
        write_json(temp/"summary.json",summary)
        if output.exists():
            raise FileExistsError(output)
        temp.rename(output)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return summary

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=ROOT/"data/raw")
    parser.add_argument("--output",type=Path,default=ROOT/"data/processed/corpus_v1")
    parser.add_argument("--tokenize",action="store_true",help="Use cached SmolLM2 tokenizer; CPU only")
    parser.add_argument("--max-length",type=int,default=512)
    parser.add_argument("--revision",help="Optional cached Hugging Face commit revision")
    a=parser.parse_args()
    print(json.dumps(prepare(a.input,a.output,a.tokenize,a.max_length,a.revision),indent=2))

if __name__=="__main__":
    main()
