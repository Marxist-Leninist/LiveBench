"""Five original agentic banks for the pinned upstream LiveBench harness."""
import argparse
import html
import json
import random
from pathlib import Path

BANKS=("coding","browser","design","research","long_agentic")

def data(bank,seed,i):
    r=random.Random(f"{bank}:{seed}:{i}")
    label=bank.upper()+"-"+str(r.randrange(100000,999999))
    if bank=="coding":
        fee=r.randrange(1,24)
        scale=r.randrange(2,7)
        cases=[[r.randrange(-30,61) for _ in range(r.randrange(2,9))] for _ in range(6)]
        gold=[sum(x*scale+fee for x in c if x>0) for c in cases]
        assert gold==[sum(x for x in c if x>0)*scale+sum(x>0 for x in c)*fee for c in cases]
        seedfile={"solver.py":"import json,sys\na=json.load(sys.stdin)\nprint(json.dumps([sum(x for x in row if x>0) for row in a]))\n"}
        req=f"Fix solver.py. It reads a JSON list of lists of signed integers and prints one JSON list. For each inner list ignore zero and negatives; multiply each positive integer by {scale} and add {fee} once per positive integer. Print each inner sum, in order. Maintain the stdin/stdout JSON interface."
        return label,req,seedfile,{"cases":cases,"answer":gold}
    if bank=="browser":
        groups=("red","blue","green")
        costs=r.sample(range(12,280),15)
        rows=[(f"BOX-{i:02d}-{j:02d}",groups[j%3],x) for j,x in enumerate(costs)]
        target=groups[r.randrange(3)]
        expected=min((q for q in rows if q[1]==target),key=lambda q:q[2])
        page="<meta charset=utf-8><title>Warehouse offers</title><h1>Warehouse offers</h1><table><caption>Prices</caption><thead><tr><th>Code</th><th>Group</th><th>Price</th></tr></thead><tbody>"
        page+="".join("<tr>"+"".join("<td>"+html.escape(str(x))+"</td>" for x in q)+"</tr>" for q in rows)
        page+="</tbody></table>"
        req=f"Open http://127.0.0.1:8080/ using the browser tools. Find the lowest-priced row in the {target} group. Submit only its code via the browser answer tool."
        return label,req,{"index.html":page},{"answer":expected[0]}
    if bank=="design":
        nums=r.sample(range(10,95),3)
        title="Community Service Brief"
        brief=f"Title: {title}\nProject ID: {label}\nDemand: {nums[0]}\nCapacity: {nums[1]}\nReserve: {nums[2]}\n"
        req="Turn brief.txt into a legible one-page PDF report.pdf. Use the supplied title, project ID and all three labelled values, with a clear hierarchy. Keep it self-contained."
        return label,req,{"brief.txt":brief},{"required":[title,label]+[f"{k}: {v}" for k,v in zip(("Demand","Capacity","Reserve"),nums)]}
    if bank=="research":
        vals=r.sample(range(12,90),6)
        doc={}
        for j,name in enumerate(("North","East","West")):
            x,y=vals[2*j:2*j+2]
            doc[f"source-{j+1}.txt"]=f"Site: {name}\nInitial capacity: {x} units\nVerified additional capacity: {y} units\n"
        winner=max(range(3),key=lambda j:sum(vals[2*j:2*j+2]))
        ans={"site":("North","East","West")[winner],"capacity":sum(vals[2*winner:2*winner+2]),"source":f"source-{winner+1}.txt"}
        req='Check all three source notes, add initial plus additional capacity for each and identify the highest. Save report.json, a JSON object with exactly "site", "capacity" and "source" (the supporting filename). Cite only the supplied documents.'
        return label,req,doc,{"multiple_sources":len(doc),"answer":ans}
    start,earned,spent=r.sample(range(10,75),3)
    parts=[f"Create state.json with exactly the numeric values balance={start} and updates=0. Stop when this phase is finished.",
           f"Update the existing state.json by adding {earned} to balance and increasing updates by one. Stop when this phase is finished.",
           f"Update the existing state.json by subtracting {spent} from balance and increasing updates by one. Stop when this phase is finished."]
    phases=[{"balance":start,"updates":0},{"balance":start+earned,"updates":1},{"balance":start+earned-spent,"updates":2}]
    return label,parts[0],{},{"turns":parts,"phases":phases}

def generate(out,seed,count):
    out.mkdir(parents=True,exist_ok=False)
    ids=set()
    for bank in BANKS:
        for i in range(count):
            tid,req,seedfiles,e=data(bank,seed,i)
            assert tid not in ids
            ids.add(tid)
            d=out/bank/tid; s=d/"seed";s.mkdir(parents=True)
            for f,c in seedfiles.items():(s/f).write_text(c)
            rec={"task_id":tid,"kind":"browser" if bank=="browser" else "shell","category":bank,"request":req,"scagi_expected":e}
            if bank=="browser":rec["serve"]="python3 -m http.server 8080 --bind 127.0.0.1"
            if bank=="long_agentic":rec["history"]=[{"event_type":"user","event_msg":p} for p in e["turns"]]
            (d/"records.jsonl").write_text(json.dumps(rec)+"\n")
    print(f"{len(ids)} generated agentic cases across {len(BANKS)} categories")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True);cli.add_argument("--seed",type=int,required=True)
    cli.add_argument("--count",type=int,default=24)
    q=cli.parse_args()
    if not 1<=q.count<=100:cli.error("count must be in 1..100")
    generate(q.out,q.seed,q.count)
