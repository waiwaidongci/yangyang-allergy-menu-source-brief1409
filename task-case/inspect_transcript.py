#!/usr/bin/env python3
import json
from pathlib import Path

t = json.loads(Path("/workspace/task-case/l521-transcript.json").read_text(encoding="utf-8"))
print("collection:", t["collection_state"])
print("all checks passed:", t["all_checks_passed"])
print("\n== key proofs/fingerprints ==")
for k, v in t["key_proofs"].items():
    print(k, v)
for k, v in t["key_fingerprints"].items():
    print(k, v)
print("\n== catalog versions ==")
for v in t["catalog_versions"]:
    print(f"{v['source']} r{v['revision']} known_at={v['known_at']} "
          f"window=[{v['starts']},{v['until']}) withdrawn={v['withdrawn']} "
          f"doc={v['document']} lots={v['lots']} soy={v['declarations'].get('soy')}")
    print("   title:", v["title"])
    print("   excerpt:", v["excerpt"])
print("\n== event timeline ==")
for e in t["events"]:
    r = e["response"]
    a = e["action"]
    if a == "trace-menu-declaration":
        d = r.get("decision", {})
        cs = [(c["source"], c["revision"]) for c in r.get("citations", [])]
        print(f"{e['phase']:28s} clock={r.get('clock')} {d.get('state'):28s} "
              f"decl={str(d.get('declaration', '-')):12s} handoff={d.get('handoff')} cites={cs}")
    elif a in ("reread-answer", "open-lot-question", "refine-question"):
        d = r.get("decision", {})
        print(f"{e['phase']:28s} {a:20s} turn={r.get('turn')} changed={r.get('changed')} "
              f"state={d.get('state')} handoff={d.get('handoff')}")
    elif a == "issue-handoff":
        if e["error"]:
            print(f"{e['phase']:28s} issue-handoff            ERROR {e['error']['status']} {e['error']['code']}")
        else:
            print(f"{e['phase']:28s} issue-handoff            state={r.get('state')} token={r.get('token', '')[:20]}")
    elif a == "prepare-handoff":
        if e["error"]:
            print(f"{e['phase']:28s} prepare-handoff          ERROR {e['error']['status']} {e['error']['code']}")
        else:
            print(f"{e['phase']:28s} prepare-handoff          state={r.get('state')}")
    elif a == "check-citation":
        print(f"{e['phase']:28s} check-citation           valid={r.get('valid')} epoch={r.get('authority_epoch')}")
    elif a == "intake-lot-declarations":
        print(f"{e['phase']:28s} intake                   accepted={r.get('accepted')} "
              f"rejected={r.get('rejected')} replayed={r.get('replayed')}")
    elif a == "advance-reading-clock":
        print(f"{e['phase']:28s} advance                  clock={r.get('clock')} gen={r.get('generation')}")
    elif a == "establish-collection":
        print(f"{e['phase']:28s} establish                clock={r.get('clock')}")
    elif a == "grant-reader-scope":
        print(f"{e['phase']:28s} grant                    epoch={r.get('epoch')} changed={r.get('changed')}")

print("\n== citation coverage A final ==")
print(json.dumps(t["citation_coverage_A_final"], ensure_ascii=False, indent=1)[:1500])
print("\n== audit count:", len(t["audit_trail"]))
