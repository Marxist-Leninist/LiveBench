"""Run original task banks with the LiveBench harness, not its private task set."""
import json
import re
import shlex
from livebench.harness.tools.browser import BrowserActTool, BrowserReadPageTool, OpenURLTool, SubmitAnswerTool
from livebench.harness.tools.stop import StopTool
from livebench.runners.demo import DemoSuite, WORK

def json_match(payload, expected):
    if len(payload)>65536:
        return False
    try:
        observed=json.loads(payload,parse_constant=lambda value: float("nan"))
    except (TypeError,ValueError,RecursionError):
        return False
    def same(a,b):
        if type(a) is not type(b):
            return False
        if isinstance(b,dict):
            return a.keys()==b.keys() and all(same(a[k],v) for k,v in b.items())
        if isinstance(b,list):
            return len(a)==len(b) and all(same(i,j) for i,j in zip(a,b))
        return a==b
    return same(observed,expected)

def pdf_grade(payload, terms):
    if "SCAGI_PDF_TOOL_MISSING" in payload:
        return None
    pages=re.search(r"(?m)^Pages:\s*(\d+)\s*$",payload)
    text=" ".join(payload.split("SCAGI_PDF_TEXT",1)[-1].split()).casefold()
    return float(bool(pages and pages.group(1)=="1" and all(k.casefold() in text for k in terms)))

class ScagiWorkspaceSuite(DemoSuite):
    task_type="scagi_workspace"
    task_file=""
    iteration_limit=16
    def turn_wall_limit_for(self,task):
        return 240
    def tools(self,sandbox,ctx):
        if ctx.get("kind")=="browser":
            return [OpenURLTool(sandbox,ctx),BrowserActTool(sandbox,ctx),BrowserReadPageTool(sandbox,ctx),
                    SubmitAnswerTool(sandbox,ctx),StopTool(sandbox,ctx)]
        return super().tools(sandbox,ctx)
    def user_message(self,task,ctx):
        if task.category=="long_agentic":
            return task.turns[ctx.get("turn_index",0)]
        return task.request
    def _output(self,sandbox,cmd):
        x=sandbox.execute_command("cd "+shlex.quote(WORK)+" && "+cmd,timeout=15)
        return (x.get("output") or "")[:65536]
    def _state(self,sandbox,expected):
        return float(json_match(self._output(sandbox,"test -f state.json && head -c 65537 state.json"),expected))
    def on_turn_boundary(self,sandbox,task,ctx,stats,completed_turn,next_turn):
        if task.category=="long_agentic":
            stages=ctx.setdefault("scagi_stage_scores",{})
            stages[str(completed_turn)]=self._state(sandbox,task.raw["scagi_expected"]["phases"][completed_turn])
    def finalize(self,sandbox,task,ctx,stats):
        target=task.raw["scagi_expected"];category=task.category
        if category=="browser":
            ctx["score"]=float(str(ctx.get("answer") or "").strip()==target["answer"])
        elif category=="coding":
            payload=shlex.quote(json.dumps(target["cases"],separators=(",",":")))
            raw=self._output(sandbox,"printf '%s' "+payload+" | timeout 8s python3 -I -B solver.py")
            ctx["score"]=float(json_match(raw,target["answer"]))
        elif category=="design":
            cmd="if ! command -v pdfinfo >/dev/null || ! command -v pdftotext >/dev/null; then echo SCAGI_PDF_TOOL_MISSING; elif test -f report.pdf && test $(wc -c <report.pdf) -le 2000000; then timeout 5s pdfinfo report.pdf; echo SCAGI_PDF_TEXT; timeout 5s pdftotext -layout report.pdf -; fi"
            ctx["score"]=pdf_grade(self._output(sandbox,cmd),target["required"])
            if ctx["score"] is None:ctx["env_fault"]="PDF grading tools unavailable"
        elif category=="research":
            raw=self._output(sandbox,"test -f report.json && head -c 65537 report.json")
            ctx["score"]=float(json_match(raw,target["answer"]))
        elif category=="long_agentic":
            stage=ctx.setdefault("scagi_stage_scores",{})
            i=int(ctx.get("turn_index",0))
            stage[str(i)]=self._state(sandbox,target["phases"][i])
            ctx["score"]=sum(stage.values())/len(target["phases"])
            ctx["grade_detail"]={"per_turn":stage,"total_turns":len(target["phases"])}
        else:raise ValueError("Unknown extension category")
    def result_row(self,task,ctx,stats,transcript_path):
        row=super().result_row(task,ctx,stats,transcript_path)
        row["category"]=task.category
        return row
