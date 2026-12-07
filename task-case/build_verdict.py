#!/usr/bin/env python3
"""Build the per-lot verdict JSON from the recorded transcript + CLI outputs."""
import json
from pathlib import Path

D = Path("/workspace/task-case")
t = json.loads((D / "l521-transcript.json").read_text(encoding="utf-8"))
events = {(e["phase"], e["action"]): e for e in t["events"]}


def resp(phase, action="trace-menu-declaration"):
    return events[(phase, action)]["response"]


def cite_map(r):
    return {c["source"]: c for c in r["citations"]}


a_late = resp("t1-trace-A-lateonly")
b_late = resp("t1-trace-B-lateonly")
a_c1 = resp("t2-trace-A-correction-v1")
b_c1 = resp("t2-trace-B-correction-v1")
a_final = resp("t5-trace-A-final-after-update")
b_final = resp("t5-trace-B-final-after-update")
a10 = resp("t0-trace-A-clock10")
b_cli = json.loads((D / "cli-trace-B-final.json").read_text(encoding="utf-8"))["result"]
a_cli = json.loads((D / "cli-trace-A-final.json").read_text(encoding="utf-8"))["result"]

verdict = {
    "case": "家长追问 2026-09-08 鹿河小学西区厨房 oat-bowl 燕麦餐 L521A/L521B 大豆声明",
    "generated_from": "task-case/l521-transcript.json (run_case.py, 32/32 checks passed)",
    "db": t["db"],
    "final_reading_clock": t["collection_state"]["clock"],
    "catalog_generation": t["collection_state"]["generation"],
    "lots": {
        "L521A": {
            "final_state_after_upstream_update": a_final["decision"]["state"],
            "final_handoff": a_final["decision"]["handoff"],
            "final_proof": a_final["proof"],
            "final_decision": a_final["decision"],
            "final_citations": a_final["citations"],
            "morning_advice_at_clock10": {
                "state": a10["decision"]["state"],
                "declaration": a10["decision"]["declaration"],
                "proof": a10["proof"],
                "citations": a10["citations"],
                "handoff_receipt": "handoff-L521A-morning (issued sent; re-issue after update -> 410 handoff_stale)",
            },
            "state_when_only_late_combined_record_active_clock20": {
                "state": a_late["decision"]["state"],
                "declaration": a_late["decision"].get("declaration"),
                "proof": a_late["proof"],
                "cited_sources": [c["source"] for c in a_late["citations"]],
                "note": "broad A+B package record displaced by exact L521A single-lot label+kitchen chain",
            },
            "conflict": {
                "manufacturer_current": "supplier-correction-L521 revision 2 (lots L521A+L521B): soy=declared (含豆/豆乳)",
                "kitchen_latest_single_lot": "reference-2 revision 1 (L521A): soy=may-contain (可能含有)",
                "single_package_original": "reference-1 revision 1 (L521A): soy=may-contain",
            },
            "clerk_action": "保留冲突，停止沿用早晨 may-contain 旧口径答复；旧 handoff 已 410 失效；转食材管理员核对供应商更正与厨房领料单。",
        },
        "L521B": {
            "final_state_after_upstream_update": b_final["decision"]["state"],
            "final_handoff": b_final["decision"]["handoff"],
            "final_proof": b_final["proof"],
            "cli_crosscheck_proof": b_cli["proof"],
            "final_decision": b_final["decision"],
            "final_citations": b_final["citations"],
            "state_when_only_late_combined_record_active_clock20": {
                "state": b_late["decision"]["state"],
                "proof": b_late["proof"],
                "citations": b_late["citations"],
            },
            "evidence_gap": [
                "无 L521B 单批包装标签（reference-1 仅 L521A）",
                "无 2026-09-08 L521B 同批厨房领料单（reference-2 仅 L521A）",
                "唯一覆盖 L521B 的 late-combined-label r1 与 supplier-correction-L521 r2 均为 A+B 多批号单据；"
                "同一更正 source/revision/fingerprint 在 A、B 两次追溯中各引用一次，是一份单据，不能计作两张单批证据",
            ],
            "handoff_attempt": "prepare-handoff -> 409 handoff_unavailable（无摘要凭证）",
            "clerk_action": "保留证据缺口/冲突，不得据两批合记或两批更正直接答复 B 含豆或可用；补 L521B 单批标签与同批领料单后再汇编。",
        },
    },
    "other_lots_policy": "不在本冲突内、且具备同批号包装标签+厨房领料一致链且无操作例外的其他批号，照常可用、照常出具。",
    "invalidation_evidence": {
        "reread_A_turn1_after_correction": events[("t3-reread-A-turn1-after-correction", "reread-answer")]["response"]["changed"],
        "reissue_old_receipt_status": events[("t3-reissue-old-A-handoff", "issue-handoff")]["error"]["status"],
        "reissue_old_receipt_code": events[("t3-reissue-old-A-handoff", "issue-handoff")]["error"]["code"],
        "citation_checks": [
            {"label": c["phase"], "valid": c["response"].get("valid")}
            for c in t["events"] if c["action"] == "check-citation"
        ],
    },
}
out = D / "L521-verdict.json"
out.write_text(json.dumps(verdict, ensure_ascii=False, indent=2), encoding="utf-8")
print("wrote", out)
print("A lateonly proof == morning proof:", a_late["proof"] == a10["proof"], a_late["proof"][:20])
print("B final proof transcript:", b_final["proof"])
print("B final proof CLI       :", b_cli["proof"])
print("A final proof CLI       :", a_cli["proof"])
print("shared corr r2 fingerprint A==B:",
      cite_map(a_final)["supplier-correction-L521"]["fingerprint"]
      == cite_map(b_final)["supplier-correction-L521"]["fingerprint"])
