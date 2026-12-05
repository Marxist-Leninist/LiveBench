
"""Generate original, offline LiveBench 2.0-compatible quiz banks.

These original procedural items are not released or private LiveBench tasks.
Use the upstream quiz runner with --task-file for each emitted JSONL.
Pass a private evaluation seed that has not been used in training.
"""
import argparse
import csv
import hashlib
import io
import itertools
import json
import random
from pathlib import Path

def emit_record(suite, task, prompt, answer):
    h = hashlib.sha256((suite + "\0" + task + "\0" + prompt).encode()).hexdigest()
    return dict(question_id=h, category=suite, turns=[prompt], ground_truth=answer,
                task=task, livebench_release_date="2026-12-05", livebench_removal_date="")

def number(r, mode):
    w, h = r.sample(range(3, 17), 2)
    dims = [f"A rectangular grid is {w} unit cells wide and {h} unit cells tall.",
            "A rectangle is formed by choosing two vertical and two horizontal grid lines."]
    W, H = range(w + 1), range(h + 1)
    lengths = [(b-a, d-c) for a,b in itertools.combinations(W,2)
               for c,d in itertools.combinations(H,2)]
    if mode == 0:
        dx, dy = r.randint(2,w-1), r.randint(2,h-1)
        count = (w-dx+1)*(h-dy+1)
        assert count == lengths.count((dx,dy))
        ask = f"How many rectangles of width exactly {dx} and height exactly {dy} are there?"
    elif mode == 1:
        size = r.randint(2,min(w,h)-1)
        count = sum((w-s+1)*(h-s+1) for s in range(size,min(w,h)+1))
        assert count == sum(a==b and a>=size for a,b in lengths)
        ask = f"How many squares have side length at least {size}?"
    else:
        # Independent check; for n+1 grid lines, opposite parities = floor((n+1)^2/4).
        count = ((w+1)//2)*((w+2)//2)*((h+1)//2)*((h+2)//2)
        assert count == sum(a%2==1 and b%2==1 for a,b in lengths)
        ask = "How many rectangles have both width and height odd?"
    return emit_record("reasoning", "spatial", " ".join(dims+[ask,"End with the answer as a bold integer: **number**."]), str(count))

def table(r, mode, ordinal):
    title = ("fixtures", "shipments", "meters")[mode]
    columns = [["batch", "mass_g", "sample_count"], ["route", "delay_min", "units", "delta"],
               ["meter", "reading", "baseline", "flags"]][mode]
    records = [{col: ((ordinal+i+1)*97 if j==0 else r.randint(-500,950))
                for j,col in enumerate(columns)} for i in range(r.randint(4,10))]
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
    w.writeheader()
    w.writerows(records)
    csv_text = f.getvalue()
    back = [{k:int(v) for k,v in row.items()} for row in csv.DictReader(io.StringIO(csv_text))]
    assert back == records
    prompt = ("Please convert the Input Table from CSV format to JSON format. "
              f"These are synthetic {title} records. Return only a JSON array of row objects, "
              "keeping row order, headers and numeric types.\nSource Format: CSV\nTarget Format: JSON\nInput Table: " + csv_text + "\nOutput:")
    return emit_record("data_analysis","tablereformat",prompt,json.dumps(dict(enumerate(records)),separators=(",",":")))

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--seed",type=int,required=True)
    a.add_argument("--count",type=int,default=24)
    a.add_argument("--out",type=Path,required=True)
    p=a.parse_args()
    if not 3<=p.count<=120: a.error("--count must be between 3 and 120")
    r=random.Random(p.seed)
    numbers={}
    for i in range(p.count):
        for _ in range(1000):
            row=number(r,i%3)
            if row["question_id"] not in numbers:
                numbers[row["question_id"]]=row
                break
        else:raise RuntimeError("insufficient distinct items")
    tables=[table(r,i%3,i) for i in range(p.count)]
    assert len({x["question_id"] for x in tables})==p.count
    p.out.mkdir(parents=True,exist_ok=False)
    for name, bank in (("reasoning",numbers.values()),("data_analysis",tables)):
        path=p.out/(name+".jsonl")
        payload="".join(json.dumps(x,separators=(",",":"))+"\n" for x in bank)
        path.write_text(payload,encoding="utf-8")
        print(name,len(bank),hashlib.sha256(payload.encode()).hexdigest())

if __name__=="__main__":
    main()
