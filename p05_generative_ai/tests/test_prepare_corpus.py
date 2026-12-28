import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_corpus as p

def record(text, report="VGS-364", year=2024, page=2):
    return {"text": text, "report": report, "date": f"{year}-01-01",
            "split": p.split_year(year), "page": page, "block": 1,
            "source_sha256": "a"*64, "source_file": report+".pdf"}

class FakeTokenizer:
    eos_token_id = 999
    def encode(self, text, add_special_tokens=False):
        assert not add_special_tokens
        return list(range(len(text.split())))

class PreparationTests(unittest.TestCase):
    def test_split_boundaries(self):
        self.assertEqual([p.split_year(y) for y in (2020,2024,2025,2026,2027)],
                         ["train","train","validation","test","test"])
    def test_exact_whitespace_case(self):
        a = record("Fresh  vegetables are available.")
        b = record("fresh vegetables ARE available.", "VGS-377", 2025)
        kept, removed = p.deduplicate([b,a])
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["split"], "train")
        self.assertEqual(removed[0]["reason"], "exact")
    def test_near_and_unrelated(self):
        a = " ".join(f"commodity{i}" for i in range(70))
        b = a.replace("commodity35", "replacement")
        c = " ".join(f"other{i}" for i in range(70))
        kept, removed = p.deduplicate([record(a), record(b,"VGS-377",2025),
                                       record(c,"VGS-380",2026)])
        self.assertEqual(len(kept),2)
        self.assertEqual(removed[0]["reason"],"near")
        self.assertEqual(p.cross_split_matches(kept),[])
    def test_containment(self):
        a = " ".join(f"word{i}" for i in range(50))
        b = a + " " + " ".join(f"extra{i}" for i in range(100))
        self.assertEqual(len(p.cross_split_matches([record(a),record(b,"VGS-377",2025)])),1)
    def test_token_chunks_no_loss(self):
        r = record(" ".join(["word"]*1024))
        chunks = p.tokenize_record(r,FakeTokenizer(),512)
        self.assertTrue(all(2 <= len(c["input_ids"]) <= 512 for c in chunks))
        self.assertTrue(all(c["input_ids"][-1]==999 for c in chunks))
        self.assertEqual([i for c in chunks for i in c["input_ids"][:-1]],list(range(1024)))
        self.assertTrue(all(c["report"]==r["report"] for c in chunks))
    def test_token_cross_split_duplicate(self):
        a={"split":"train","input_ids":[1,2,999],"record_id":"a","chunk":1}
        b={**a,"split":"test","record_id":"b"}
        self.assertEqual(len(p.token_leaks([a,b])),1)
    def test_jsonl_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"x.jsonl"
            p.write_jsonl(path,[{"text":"café"}])
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")),{"text":"café"})
    def test_pdf_duplicate_and_immutable(self):
        import fitz
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for n,year in [(364,2024),(377,2025),(380,2026)]:
                doc=fitz.open()
                doc.new_page().insert_text((50,50),f"VGS-{n} | May 1, {year}")
                page=doc.new_page()
                lines=[" ".join([f"vegetable{n}"]*8)+"." for _ in range(5)]
                page.insert_text((50,100),"\n".join(lines),fontsize=9)
                doc.save(root/f"VGS-{n}.pdf")
                doc.close()
            (root/"VGS-364 (1).pdf").write_bytes((root/"VGS-364.pdf").read_bytes())
            before={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in root.glob("*.pdf")}
            manifest, records=p.extract(root)
            self.assertEqual(sum(x["duplicate"] for x in manifest),1)
            self.assertEqual({x["split"] for x in records},{"train","validation","test"})
            self.assertEqual(before,{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in root.glob("*.pdf")})
            out=root.parent/(root.name+"-output")
            try:
                summary=p.prepare(root,out)
                self.assertEqual(summary["unique_documents"],3)
                self.assertEqual(summary["remaining_cross_split_matches"],0)
                self.assertEqual(summary["tokenization"]["status"],"not_requested")
                self.assertTrue(all((out/f"{split}.jsonl").stat().st_size>0 for split in p.SPLITS))
                original=(out/"summary.json").read_bytes()
                with self.assertRaises(FileExistsError): p.prepare(root,out)
                self.assertEqual((out/"summary.json").read_bytes(),original)
                with self.assertRaises(ValueError): p.prepare(root,root/"bad")
            finally:
                import shutil
                if out.exists(): shutil.rmtree(out)
    def test_tokenized_export_with_fake_backend(self):
        import types
        from unittest.mock import patch
        class Tokenizer:
            is_fast=True
            eos_token_id=999
            backend_tokenizer=types.SimpleNamespace(to_str=lambda: "fake-test-only")
            def __len__(self): return 1000
            def encode(self,text,add_special_tokens=False):
                return [int(text[-1])]*600
        fake=types.SimpleNamespace(__version__="test-only",
            AutoTokenizer=types.SimpleNamespace(from_pretrained=lambda *a,**k: Tokenizer()))
        with tempfile.TemporaryDirectory() as d:
            raw=Path(d)/"raw"
            raw.mkdir()
            rows=[record("unique narrative "+str(i),f"VGS-{364+i}",2024+i) for i in range(3)]
            for r in rows: r["record_id"]=p.record_id(r)
            # Distinct report hashes are needed for unique provenance IDs.
            for i,r in enumerate(rows):
                name=r["source_file"]
                (raw/name).write_bytes(str(i).encode())
                r["source_sha256"]=p.digest((raw/name).read_bytes())
                r["record_id"]=p.record_id(r)
            manifest=[dict(file=r["source_file"],sha256=r["source_sha256"],report=r["report"],
                           date=r["date"],split=r["split"],duplicate=False,pages=2,candidate_blocks=1)
                      for r in rows]
            out=Path(d)/"output"
            with patch.object(p,"extract",return_value=(manifest,rows)), patch.dict(sys.modules,{"transformers":fake}):
                summary=p.prepare(raw,out,tokenize=True)
            self.assertEqual(summary["tokenization"]["status"],"completed")
            for split in p.SPLITS:
                tokens=[json.loads(line) for line in (out/f"{split}_tokens.jsonl").read_text().splitlines()]
                self.assertEqual(len(tokens),2)
                self.assertEqual(sum(len(t["input_ids"])-1 for t in tokens),600)
                self.assertTrue(all(len(t["input_ids"])<=512 for t in tokens))
    def test_conflicting_report_id(self):
        import fitz
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for suffix in (""," (1)"):
                doc=fitz.open(); doc.new_page().insert_text((50,50),"VGS-364 | May 1, 2024"+suffix)
                doc.save(root/f"VGS-364{suffix}.pdf"); doc.close()
            with self.assertRaises(ValueError): p.extract(root)
if __name__=="__main__": unittest.main()
