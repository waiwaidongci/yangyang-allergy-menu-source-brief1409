"""Apply source-backed business rules and produce an extractive decision."""
from . import sources


def _base_record(raw, required, optional=()):
    sources.object_(raw, ("title", "excerpt", *required), optional)
    return {"title": sources.text(raw["title"], 180), "excerpt": sources.text(raw["excerpt"], 1800)}


def _query(raw, required, optional=()):
    sources.object_(raw, ("words", *required), optional)
    if not isinstance(raw["words"], str):
        raise ValueError("words must be a string")
    words = sources.text(raw["words"], 160) if raw["words"].strip() else ""
    return {"words": words}


def _choice(value, choices):
    if value not in choices:
        raise ValueError(f"Expected one of {', '.join(choices)}")
    return value


def _list(raw, parser, minimum=1, maximum=24):
    if not isinstance(raw, list) or not minimum <= len(raw) <= maximum:
        raise ValueError(f"Supply between {minimum} and {maximum} list values")
    values = [parser(value) for value in raw]
    if len(set(values)) != len(values):
        raise ValueError("List entries must not be repeated")
    return sorted(values)


def _result(state, handoff, **fields):
    return {"state": state, "handoff": handoff} | fields


def _unavailable():
    return _result("evidence_unavailable", False), []


def _sorted_unique(rows):
    return list({row["source"]: row for row in rows}.values())


def adjudicate(question, candidates, channel, hidden, clock):
    """Reject oversized proofs and enforce provenance for all selected excerpts."""
    outcome, references = decide(question, candidates, channel, hidden, clock)
    if not isinstance(outcome["state"], str) or type(outcome["handoff"]) is not bool:
        raise RuntimeError("Decision state is invalid")
    selected = _sorted_unique(references)
    available = {item["source"]: item for _, item in candidates}
    if any(available.get(item["source"]) != item for item in selected):
        raise RuntimeError("Decision returned a citation outside the eligible sources")
    if len(selected) > 64:
        return _result("proof_too_broad", False, requested_refinement=True), []
    if outcome["handoff"] and not selected:
        raise RuntimeError("An issuable decision requires a source excerpt")
    return outcome, selected


def subject_tokens(record):
    """Return ranked fields with zero-length optional values omitted."""
    return [(value, weight) for value, weight in index_terms(record) if value]

CHANNELS = ("kitchen-desk", "guardian-copy")
DOCUMENTS = ("package-label", "kitchen-record", "supplier-correction")
STATUSES = ("declared", "may-contain", "not-listed", "unknown")


def _menu_day(raw):
    from datetime import date

    value = sources.text(raw, 10)
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("Menu day must use YYYY-MM-DD")
    return value


def _allergens(raw):
    if not isinstance(raw, dict) or not 1 <= len(raw) <= 30:
        raise ValueError("Allergen declarations require one to 30 explicitly named entries")
    declarations = {sources.ident(key).lower(): _choice(value, STATUSES) for key, value in raw.items()}
    if len(declarations) != len(raw):
        raise ValueError("Duplicate normalized allergen identifiers")
    return declarations


def validate(raw):
    record = _base_record(raw, ("site", "serving_day", "item", "lots", "document", "declarations", "exception"))
    document = _choice(raw["document"], DOCUMENTS)
    if type(raw["exception"]) is not bool or raw["exception"] and document != "kitchen-record":
        raise ValueError("Only kitchen records can report on-site exceptions")
    return record | {"site": sources.ident(raw["site"]), "serving_day": _menu_day(raw["serving_day"]),
                     "item": sources.ident(raw["item"]), "lots": _list(raw["lots"], sources.ident),
                     "document": document, "declarations": _allergens(raw["declarations"]),
                     "exception": raw["exception"]}


def query(raw):
    value = _query(raw, ("site", "serving_day", "item", "lot", "allergen"))
    return value | {"site": sources.ident(raw["site"]), "serving_day": _menu_day(raw["serving_day"]),
                    "item": sources.ident(raw["item"]), "lot": sources.ident(raw["lot"]),
                    "allergen": sources.ident(raw["allergen"]).lower()}


def index_terms(record):
    return [(record["site"], 2), (record["item"], 5), (" ".join(record["lots"]), 4),
            (record["document"], 3), (" ".join(record["declarations"]), 3)]


def match(question, record, clock):
    if question["lot"] not in record["lots"]:
        return None
    if any(question[key] != record[key] for key in ("site", "serving_day", "item")):
        return None
    depth = 10 if len(record["lots"]) == 1 else 1
    return depth + DOCUMENTS.index(record["document"])


def _statement(rows, allergen):
    return {row["record"]["declarations"].get(allergen, "unknown") for row in rows}


def _narrowest(rows):
    if not rows:
        return rows
    width = min(len(row["record"]["lots"]) for row in rows)
    return [row for row in rows if len(row["record"]["lots"]) == width]


def _source_chain(candidates):
    groups = {name: [] for name in DOCUMENTS}
    for _, row in candidates:
        groups[row["record"]["document"]].append(row)
    package = _narrowest(groups["package-label"])
    kitchen = _narrowest(groups["kitchen-record"])
    corrections = _narrowest(groups["supplier-correction"])
    return package, kitchen, corrections


def _same_declaration(left, right):
    if len(left) != 1 or len(right) != 1:
        return None
    if left != right:
        return None
    return next(iter(left))


def decide(question, candidates, channel, hidden, clock):
    if channel not in CHANNELS or hidden or not candidates:
        return _unavailable()
    package, kitchen, corrections = _source_chain(candidates)
    allergen = question["allergen"]
    if not package or not kitchen:
        return _result("source_chain_incomplete", False, allergen=allergen, lot=question["lot"]), _sorted_unique(package + kitchen + corrections)
    exceptions = [row for row in kitchen if row["record"]["exception"]]
    if exceptions:
        return _result("handling_exception", False, allergen=allergen, lot=question["lot"]), exceptions
    authoritative = corrections or package
    manufacturer_status = _statement(authoritative, allergen)
    kitchen_status = _statement(kitchen, allergen)
    cited = _sorted_unique(authoritative + kitchen)
    status = _same_declaration(manufacturer_status, kitchen_status)
    if status is None:
        return _result("declarations_disagree", False, allergen=allergen, lot=question["lot"]), cited
    if status == "unknown":
        return _result("declaration_unknown", False, allergen=allergen, lot=question["lot"]), cited
    return _result("declaration_documented", True, allergen=allergen, lot=question["lot"],
                   declaration=status, classification="label-transcription-only", correction=bool(corrections)), cited
