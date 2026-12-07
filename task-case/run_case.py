#!/usr/bin/env python3
"""L521A/L521B (2026-09-08 oat-bowl / soy) case runner.

Drives the SAME Application entry point used by the CLI and HTTP API through a
faithful reconstruction of the parent-follow-up case:

  clock 10  morning ledger  : reference-1 L521A single package label
                              reference-2 west-kitchen 09-08 pickup record
                              intake-damaged ("soy":"safe") rejected by vocabulary
  clock 10  A trace + opened thread + issued morning handoff (old advice)
  clock 20  advance reading clock
  clock 20  late combined record covering BOTH lots, soy=declared ("含豆")
  clock 20  two-lot supplier correction rev1 covering L521A+L521B, soy=declared
  clock 20  reread old A answer -> changed; old handoff re-issue -> 410 stale
  clock 20  B thread / handoff preparation -> 409 unavailable; refine A -> B
  clock 30  upstream correction UPDATE = same source revision 2 (new head)
  clock 30  final per-lot traces + citation fingerprint verification + snapshot

Every request/response is written to l521-transcript.json so the adjudication is
checkable and every conclusion is tied to a persisted source revision.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from service.application import Application  # noqa: E402
from service.domain import workflow  # noqa: E402
from service.errors import ServiceError  # noqa: E402

CASE_DIR = Path(__file__).resolve().parent
DB_PATH = ROOT / "state" / "l521-case.sqlite3"
TRANSCRIPT = CASE_DIR / "l521-transcript.json"
REQUEST_DIR = CASE_DIR / "requests"

COLLECTION = "allergy-desk"
ACTOR = "desk-operator"
CHANNEL = "guardian-copy"
DAY = "2026-09-08"
SITE = "west-kitchen"
ITEM = "oat-bowl"


def query(lot: str) -> dict:
    return {
        "words": "大豆 燕麦 豆乳 lot",
        "site": SITE,
        "serving_day": DAY,
        "item": ITEM,
        "lot": lot,
        "allergen": "soy",
    }


def trace_request(lot: str) -> dict:
    return {"collection": COLLECTION, "actor": ACTOR, "channel": CHANNEL, "query": query(lot)}


def row(source: str, revision: int, known_at: int, starts: int, until: int,
        title: str, excerpt: str, lots: list[str], document: str,
        declarations: dict) -> dict:
    return {
        "revision": revision,
        "known_at": known_at,
        "starts": starts,
        "until": until,
        "scope": "reader",
        "source": source,
        "record": {
            "title": title,
            "excerpt": excerpt,
            "site": SITE,
            "serving_day": DAY,
            "item": ITEM,
            "lots": lots,
            "document": document,
            "declarations": declarations,
            "exception": False,
        },
    }


def main() -> int:
    REQUEST_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    for suffix in ("-wal", "-shm"):
        p = Path(str(DB_PATH) + suffix)
        if p.exists():
            p.unlink()

    fixture = json.loads((ROOT / "fixtures" / "intake.json").read_text(encoding="utf-8"))
    app = Application(DB_PATH, workflow.configure, workflow.ACTIONS, workflow.REPLAY_ACTIONS)

    events: list[dict] = []
    checks: list[dict] = []

    def check(name: str, condition: bool, detail=None) -> None:
        checks.append({"name": name, "ok": bool(condition), "detail": detail})
        print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f" :: {detail}" if detail is not None and not condition else ""))

    def call(phase: str, action: str, data: dict):
        """Execute one action; always return the JSON response body.

        Business errors are returned as ``{"error": {"code", "message"}}``
        (the same body the CLI writes to stderr) and recorded with status.
        """
        try:
            result, replayed = app.dispatch(action, data)
            event = {"phase": phase, "action": action, "request": data,
                     "response": result, "replayed": replayed, "error": None}
            print(f"--- {phase} :: {action} -> OK")
            events.append(event)
            return result
        except ServiceError as exc:
            err = {"status": exc.status, "code": exc.code, "message": str(exc)}
            event = {"phase": phase, "action": action, "request": data,
                     "response": exc.response(), "replayed": False, "error": err}
            print(f"--- {phase} :: {action} -> ERROR {exc.status} {exc.code}")
            events.append(event)
            return exc.response()

    def cites(result: dict) -> dict:
        return {c["source"]: c for c in (result or {}).get("citations", [])}

    # ---------------------------------------------------------------- T0 clock 10
    call("t0-setup", "establish-collection", {"collection": COLLECTION, "clock": 10})
    grant = dict(fixture["grant"])  # epoch 1, starts 10, expires 85, reader + guardian-copy
    call("t0-setup", "grant-reader-scope", grant)

    morning = dict(fixture["import"])  # verbatim canonical morning intake (ref-1/ref-2/damaged)
    imp = call("t0-morning-intake", "intake-lot-declarations", morning)
    check("morning intake accepts exactly the two valid single-lot documents",
          imp and imp["accepted"] == 2 and imp["rejected"] == [{"row": 3, "code": "invalid_source"}],
          imp)

    req_a10 = trace_request("L521A")
    (REQUEST_DIR / "trace-A-clock10.json").write_text(json.dumps(req_a10, ensure_ascii=False, indent=2), encoding="utf-8")
    a10 = call("t0-trace-A-clock10", "trace-menu-declaration", req_a10)
    d_a10 = a10["decision"]
    check("A@10 documented may-contain via the two single-lot originals",
          d_a10 == {"state": "declaration_documented", "handoff": True, "allergen": "soy",
                    "lot": "L521A", "declaration": "may-contain",
                    "classification": "label-transcription-only", "correction": False}, d_a10)
    check("A@10 citations are exactly reference-1 + reference-2",
          [c["source"] for c in a10["citations"]] == ["reference-1", "reference-2"],
          [c["source"] for c in a10["citations"]])
    fp_ref2_t0 = cites(a10)["reference-2"]["fingerprint"]
    fp_ref1_t0 = cites(a10)["reference-1"]["fingerprint"]
    proof_a10 = a10["proof"]

    req_b10 = trace_request("L521B")
    b10 = call("t0-trace-B-clock10", "trace-menu-declaration", req_b10)
    check("B@10 has no evidence yet (similar lot cannot reuse A labels)",
          b10["decision"]["state"] == "evidence_unavailable" and b10["citations"] == [], b10["decision"])

    thread_a = "guardian-l521-20260908"
    opened = call("t0-open-A-thread", "open-lot-question",
                  {**req_a10, "thread": thread_a})
    check("A question opens at turn 1 with the clock-10 proof", opened and opened["turn"] == 1
          and opened["proof"] == proof_a10, {"turn": opened and opened.get("turn")})

    receipt_a = "handoff-L521A-morning"
    prep = call("t0-A-handoff-prepare", "prepare-handoff",
                {"thread": thread_a, "actor": ACTOR, "receipt": receipt_a, "turn": 1})
    check("A morning handoff reaches draft", prep and prep["state"] == "draft", prep)
    issued = call("t0-A-handoff-issue", "issue-handoff",
                  {"thread": thread_a, "actor": ACTOR, "receipt": receipt_a})
    check("A morning handoff is sent with the may-contain decision",
          issued and issued["state"] == "sent" and issued["decision"]["declaration"] == "may-contain", issued)

    # ------------------------------------------------------------- clock 20 tick
    adv20 = call("tick-clock20", "advance-reading-clock",
                 {"collection": COLLECTION, "clock": 20, "expected": 10})
    check("reading clock advances 10 -> 20", adv20 and adv20["clock"] == 20, adv20)

    late_row = row(
        "late-combined-label", 1, 20, 20, 90,
        "晚到记录：9月8日燕麦餐合批包装记载（L521A/L521B）",
        "晚到记录把 L521A、L521B 两批一起写成含豆（大豆/豆乳），未分批次单列。",
        ["L521A", "L521B"], "package-label", {"soy": "declared"})
    late_imp = call("t1-late-combined-record", "intake-lot-declarations",
                    {"collection": COLLECTION, "import_id": "late-combined-0908", "rows": [late_row]})
    check("late combined two-lot record accepted", late_imp and late_imp["accepted"] == 1, late_imp)

    # Phase: late combined record active, upstream two-lot correction NOT yet ingested
    req_a20late = trace_request("L521A")
    (REQUEST_DIR / "trace-A-clock20-lateonly.json").write_text(
        json.dumps(req_a20late, ensure_ascii=False, indent=2), encoding="utf-8")
    a20late = call("t1-trace-A-lateonly", "trace-menu-declaration", req_a20late)
    check("A keeps may-contain: exact single-lot label+kitchen beat the broad A+B record",
          a20late["decision"]["state"] == "declaration_documented"
          and a20late["decision"]["declaration"] == "may-contain", a20late["decision"])
    check("broad two-lot late record is excluded from A citations",
          [c["source"] for c in a20late["citations"]] == ["reference-1", "reference-2"]
          and "late-combined-label" not in cites(a20late),
          [c["source"] for c in a20late["citations"]])

    req_b20late = trace_request("L521B")
    (REQUEST_DIR / "trace-B-clock20-lateonly.json").write_text(
        json.dumps(req_b20late, ensure_ascii=False, indent=2), encoding="utf-8")
    b20late = call("t1-trace-B-lateonly", "trace-menu-declaration", req_b20late)
    check("B with only the broad combined label lacks the package+kitchen chain",
          b20late["decision"]["state"] == "source_chain_incomplete"
          and b20late["decision"]["handoff"] is False
          and [c["source"] for c in b20late["citations"]] == ["late-combined-label"],
          {"decision": b20late["decision"], "sources": [c["source"] for c in b20late["citations"]]})

    # Two-lot supplier correction rev1 (ONE document covering both lots)
    corr_v1 = row(
        "supplier-correction-L521", 1, 20, 20, 90,
        "供应商更正单：9月8日燕麦餐供货段 L521A/L521B",
        "供应商更正：L521A、L521B 配料列有豆乳，大豆为明确含有的配料；本更正单同时覆盖两个批号。",
        ["L521A", "L521B"], "supplier-correction", {"soy": "declared"})
    corr_imp1 = call("t2-two-lot-correction-v1", "intake-lot-declarations",
                     {"collection": COLLECTION, "import_id": "upstream-correction-both-v1", "rows": [corr_v1]})
    check("two-lot correction rev1 accepted as one source revision",
          corr_imp1 and corr_imp1["accepted"] == 1
          and corr_imp1["sources"] == [{"source": "supplier-correction-L521", "revision": 1, "changed": True}],
          corr_imp1)

    req_a20c1 = trace_request("L521A")
    (REQUEST_DIR / "trace-A-clock20-corr1.json").write_text(
        json.dumps(req_a20c1, ensure_ascii=False, indent=2), encoding="utf-8")
    a20c1 = call("t2-trace-A-correction-v1", "trace-menu-declaration", req_a20c1)
    check("A now conflicts: active two-lot correction says declared vs kitchen may-contain",
          a20c1["decision"] == {"state": "declarations_disagree", "handoff": False,
                                "allergen": "soy", "lot": "L521A"}, a20c1["decision"])
    check("A@corr1 citations = correction rev1 (one multi-lot source) + A kitchen record",
          [(c["source"], c["revision"]) for c in a20c1["citations"]]
          == [("supplier-correction-L521", 1), ("reference-2", 1)],
          [(c["source"], c["revision"]) for c in a20c1["citations"]])
    fp_corr1 = cites(a20c1)["supplier-correction-L521"]["fingerprint"]

    req_b20c1 = trace_request("L521B")
    (REQUEST_DIR / "trace-B-clock20-corr1.json").write_text(
        json.dumps(req_b20c1, ensure_ascii=False, indent=2), encoding="utf-8")
    b20c1 = call("t2-trace-B-correction-v1", "trace-menu-declaration", req_b20c1)
    check("B still incomplete: the shared two-lot correction is not a B single-lot chain",
          b20c1["decision"]["state"] == "source_chain_incomplete"
          and [(c["source"], c["revision"]) for c in b20c1["citations"]]
          == [("late-combined-label", 1), ("supplier-correction-L521", 1)],
          {"decision": b20c1["decision"],
           "cites": [(c["source"], c["revision"]) for c in b20c1["citations"]]})

    # Old A answer invalidation via the conversation/handoff machinery
    reread1 = call("t3-reread-A-turn1-after-correction", "reread-answer",
                   {"thread": thread_a, "actor": ACTOR, "turn": 1})
    check("reread of morning A turn reports changed proof", reread1 and reread1["changed"] is True
          and reread1["proof"] != proof_a10, {"changed": reread1 and reread1.get("changed")})

    stale_resp = call("t3-reissue-old-A-handoff", "issue-handoff",
                      {"thread": thread_a, "actor": ACTOR, "receipt": receipt_a})
    stale_event = events[-1]["error"]
    check("old morning handoff is rejected 410 handoff_stale after upstream correction",
          stale_resp.get("error", {}).get("code") == "handoff_stale"
          and stale_event is not None and stale_event["status"] == 410, stale_resp)

    # B cannot be handed off: no issuable decision
    thread_b = "guardian-l521b-20260908"
    opened_b = call("t4-open-B-thread", "open-lot-question", {**req_b20c1, "thread": thread_b})
    check("B thread opens but its decision is not issuable",
          opened_b and opened_b["turn"] == 1 and opened_b["decision"]["handoff"] is False
          and opened_b["decision"]["state"] == "source_chain_incomplete", opened_b and opened_b["decision"])
    b_prep_resp = call("t4-B-handoff-prepare", "prepare-handoff",
                       {"thread": thread_b, "actor": ACTOR,
                        "receipt": "handoff-L521B-gap", "turn": 1})
    b_prep_event = events[-1]["error"]
    check("B handoff preparation refused 409 handoff_unavailable (no summary credential)",
          b_prep_resp.get("error", {}).get("code") == "handoff_unavailable"
          and b_prep_event is not None and b_prep_event["status"] == 409, b_prep_resp)

    refined = call("t4-refine-A-thread-to-B", "refine-question",
                   {"thread": thread_a, "actor": ACTOR, "expected_turn": 1,
                    "changes": {"lot": "L521B"}})
    check("refining the A thread to L521B stores turn 2 with the incomplete B decision",
          refined and refined["turn"] == 2
          and refined["decision"]["state"] == "source_chain_incomplete",
          refined and {"turn": refined.get("turn"), "decision": refined.get("decision")})

    # ------------------------------------------------------------- clock 30 update
    adv30 = call("t5-clock30", "advance-reading-clock",
                 {"collection": COLLECTION, "clock": 30, "expected": 20})
    check("reading clock advances 20 -> 30 for the upstream update", adv30 and adv30["clock"] == 30, adv30)

    corr_v2 = dict(corr_v1)
    corr_v2.update({
        "revision": 2, "known_at": 30, "starts": 30, "until": 120,
        "record": {
            "title": "供应商更正单（更新版）：9月8日燕麦餐 L521A/L521B",
            "excerpt": "上游更正更新：经供应商复核，9月8日燕麦餐 L521A、L521B 两批配料表均列豆乳，大豆声明为含有；本更新版取代同一来源的前一更正版本，批号覆盖范围仍为 L521A、L521B 两个批号。",
            "site": SITE, "serving_day": DAY, "item": ITEM,
            "lots": ["L521A", "L521B"], "document": "supplier-correction",
            "declarations": {"soy": "declared"}, "exception": False,
        },
    })
    corr_imp2 = call("t5-upstream-correction-rev2-update", "intake-lot-declarations",
                      {"collection": COLLECTION, "import_id": "upstream-correction-both-update-r2", "rows": [corr_v2]})
    check("same correction source accepts contiguous revision 2 (the upstream update)",
          corr_imp2 and corr_imp2["accepted"] == 1
          and corr_imp2["sources"] == [{"source": "supplier-correction-L521", "revision": 2, "changed": True}],
          corr_imp2)

    a30 = call("t5-trace-A-final-after-update", "trace-menu-declaration", req_a20c1)
    (REQUEST_DIR / "trace-A-final-clock30.json").write_text(
        json.dumps(req_a20c1, ensure_ascii=False, indent=2), encoding="utf-8")
    check("A final still conflicts after the update (old may-contain advice stays void)",
          a30["decision"]["state"] == "declarations_disagree" and a30["decision"]["handoff"] is False,
          a30["decision"])
    a_cites30 = [(c["source"], c["revision"]) for c in a30["citations"]]
    check("A final cites the UPDATED correction revision 2 plus reference-2",
          a_cites30 == [("supplier-correction-L521", 2), ("reference-2", 1)], a_cites30)
    fp_corr2 = cites(a30)["supplier-correction-L521"]["fingerprint"]
    check("correction revision change produces a new version fingerprint/proof",
          fp_corr2 != fp_corr1 and a30["proof"] != a20c1["proof"],
          {"fp1": fp_corr1[:12], "fp2": fp_corr2[:12]})

    b30 = call("t5-trace-B-final-after-update", "trace-menu-declaration", req_b20c1)
    (REQUEST_DIR / "trace-B-final-clock30.json").write_text(
        json.dumps(req_b20c1, ensure_ascii=False, indent=2), encoding="utf-8")
    check("B final remains chain-incomplete and cites correction revision 2 as one shared doc",
          b30["decision"]["state"] == "source_chain_incomplete"
          and [(c["source"], c["revision"]) for c in b30["citations"]]
          == [("late-combined-label", 1), ("supplier-correction-L521", 2)],
          {"decision": b30["decision"], "cites": [(c["source"], c["revision"]) for c in b30["citations"]]})

    reread_final = call("t5-reread-A-turn1-final", "reread-answer",
                        {"thread": thread_a, "actor": ACTOR, "turn": 1})
    check("turn-1 morning answer remains changed versus its stored proof at final clock",
          reread_final and reread_final["changed"] is True, {"changed": reread_final and reread_final.get("changed")})

    # ------------------------------------------------------- citation verification
    def check_citation(label: str, request: dict, fingerprint: str, expected_valid: bool):
        res = call("t6-check-citation-" + label, "check-citation",
                   {**request, "fingerprint": fingerprint})
        ok = isinstance(res, dict) and res.get("valid") is expected_valid
        check(f"citation verification {label} valid={expected_valid}", ok, res)
        return res

    check_citation("ref2-kitchen-original-still-live", req_a20c1, fp_ref2_t0, True)
    check_citation("ref1-morning-package-no-longer-cited", req_a20c1, fp_ref1_t0, False)
    check_citation("correction-rev1-superseded", req_a20c1, fp_corr1, False)
    check_citation("correction-rev2-current", req_a20c1, fp_corr2, True)

    coverage = call("t6-citation-coverage-A-final", "citation-coverage", req_a20c1)

    # ------------------------------------------------------------- catalog snapshot
    with app.storage.connection() as db:
        coll = dict(db.execute("SELECT id, clock, generation FROM collections").fetchone())
        versions = [dict(r) for r in db.execute(
            """SELECT s.source, s.revision, s.known_at, s.starts, s.until, s.scope,
                      s.withdrawn, s.digest, s.payload
               FROM source_versions s JOIN source_heads h ON h.source=s.source
               WHERE h.collection=? ORDER BY s.source, s.revision""", (COLLECTION,)).fetchall()]
        for v in versions:
            payload = json.loads(v.pop("payload"))
            v["title"] = payload["title"]
            v["excerpt"] = payload["excerpt"]
            v["lots"] = payload["lots"]
            v["document"] = payload["document"]
            v["declarations"] = payload["declarations"]
        audit = [dict(r) for r in db.execute(
            "SELECT sequence, action, created_at FROM service_audit ORDER BY sequence").fetchall()]

    transcript = {
        "case": "2026-09-08 oat-bowl soy L521A/L521B parent follow-up",
        "db": str(DB_PATH),
        "workspace_root": str(ROOT),
        "collection_state": coll,
        "checks": checks,
        "all_checks_passed": all(c["ok"] for c in checks),
        "key_proofs": {
            "A_clock10_morning_may_contain": proof_a10,
            "A_clock20_correction_v1_disagree": a20c1["proof"],
            "A_clock30_after_update_disagree": a30["proof"],
        },
        "key_fingerprints": {
            "reference-1_rev1_A_package_t0": fp_ref1_t0,
            "reference-2_rev1_A_kitchen_t0": fp_ref2_t0,
            "supplier-correction-L521_rev1": fp_corr1,
            "supplier-correction-L521_rev2": fp_corr2,
        },
        "catalog_versions": versions,
        "audit_trail": audit,
        "citation_coverage_A_final": coverage,
        "events": events,
    }
    TRANSCRIPT.write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nTranscript written: {TRANSCRIPT}")
    print(f"Catalog state: {coll}")
    failed = [c["name"] for c in checks if not c["ok"]]
    print(f"Checks: {len(checks) - len(failed)}/{len(checks)} passed")
    if failed:
        print("FAILED:\n - " + "\n - ".join(failed))
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
