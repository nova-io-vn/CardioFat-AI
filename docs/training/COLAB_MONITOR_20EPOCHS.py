# ruff: noqa: F821
# Notebook-cell template: named inputs come from preceding authorized cells, not a standalone CLI.
import json
import re
import subprocess
import time
from datetime import datetime

from IPython.display import clear_output

for monitor_tick in range(120):
    state=json.loads((job_root/"training_status.json").read_text())
    text=(job_root/"training.log").read_text(errors="replace")
    epochs=[int(x) for x in re.findall(r"Epoch (\d+)",text)]
    durations=[float(x) for x in re.findall(r"Epoch time: ([\d.]+) s",text)]
    brief={"status":state["status"],"requested_epochs":20,"last_epoch_index_started":max(epochs,default=-1),"completed_epoch_timings":len(durations),"elapsed_seconds":round(time.time()-datetime.fromisoformat(state["started_at"]).timestamp())}
    if durations:
        average=sum(durations[-3:])/len(durations[-3:])
        brief["recent_epoch_seconds"]=round(average,1)
        brief["estimated_training_remaining_minutes"]=round(max(0,20-len(durations))*average/60,1)
    brief["checkpoint_files"]=[{"file":p.name,"bytes":p.stat().st_size} for p in (job_root/"nnUNet_results").rglob("checkpoint_*") if p.is_file()]
    clear_output(wait=True)
    print(json.dumps(brief,indent=2))
    gpu=subprocess.run(["nvidia-smi","--query-gpu=utilization.gpu,memory.used,memory.total","--format=csv,noheader"],capture_output=True,text=True,timeout=10,check=False)
    print("GPU utilization / used / total:",gpu.stdout.strip())
    print("\n".join([line for line in text.splitlines()[-16:] if len(line)<600]))
    if state["status"] in {"COMPLETED","FAILED"}:
        print("FINAL_STATUS",json.dumps(state))
        break
    time.sleep(30)
else:
    print("Monitor window ended; check job status. Training is not stopped by ending this monitor.")
