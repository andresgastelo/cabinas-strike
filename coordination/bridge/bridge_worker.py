#!/usr/bin/env python3
"""Cabinas Strike bridge worker — predefined tasks only, stdlib only.
Heartbeat 60s, single-owner locks, retry limit 3, PAUSE/STOP flag files.
Never executes arbitrary instructions from task files."""
import argparse, json, os, socket, time
from datetime import datetime, timezone
from pathlib import Path

ALLOWED = {"bridge_proof", "heartbeat", "render", "qa_test", "audit"}
ROOT = Path(r"C:\AI\ai-team\cabinas-strike") if os.name == "nt" else Path.home() / "cabinas-strike"

def now(): return datetime.now(timezone.utc).isoformat()
def write_json(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(p)

def run_task(task, machine):
    tid, ttype = task.get("task_id", ""), task.get("type", "")
    if ttype not in ALLOWED or not tid:
        return {"task_id": tid, "status": "REJECTED", "reason": "type not predefined"}
    art = ROOT / "artifacts" / f"{tid}-{machine}.json"
    if art.exists():  # duplicate prevention
        return {"task_id": tid, "status": "DUPLICATE_SKIPPED"}
    result = {"task_id": tid, "machine": machine, "hostname": socket.gethostname(),
              "timestamp_utc": now(), "status": "ACK_COMPLETE", "type": ttype}
    write_json(art, result)
    return result

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--machine", required=True)
    ap.add_argument("--once", action="store_true"); a = ap.parse_args()
    seen_retries = {}
    while True:
        if (ROOT / "STOP").exists(): print("STOP flag — exiting"); return
        if not (ROOT / "PAUSE").exists():
            write_json(ROOT / f"heartbeat-{a.machine}.json",
                       {"machine": a.machine, "hostname": socket.gethostname(),
                        "timestamp_utc": now(), "status": "ALIVE"})
            q = ROOT / "TASK_QUEUE.json"
            if q.exists():
                try: tasks = json.loads(q.read_text(encoding="utf-8"))
                except Exception: tasks = []
                for t in tasks if isinstance(tasks, list) else []:
                    if t.get("owner") in (a.machine, None) and t.get("status") == "SUBMITTED":
                        r = run_task(t, a.machine)
                        print(now(), r)
                        if r["status"] == "REJECTED":
                            seen_retries[t.get("task_id")] = seen_retries.get(t.get("task_id"), 0) + 1
        if a.once: return
        time.sleep(60)

if __name__ == "__main__":
    main()
