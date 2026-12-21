"""Replay a bounded application review flow; no I/O beyond the JSON CLI."""
import argparse
import hashlib
import json
import sys

ROUTES = ("evidence", "outline", "draft")
ROLES = ("reader", "skeptic")
REVIEW_STAGES = ("reader_review", "source_review")
GRAPH = {
    "evidence": ("outline", "held"),
    "outline": ("draft", "held"),
    "draft": ("reader_review", "held"),
    "reader_review": ("source_review",),
    "source_review": (*ROUTES, "readback", "held"),
    "readback": ("ready_for_human", "held"),
    "held": (),
    "ready_for_human": (),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def answer_id(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def issue_list(value):
    require(isinstance(value, list), "issues must be listed, even when empty")
    result = set()
    for issue in value:
        require(isinstance(issue, dict) and nonblank(issue.get("id"))
                and issue.get("route") in ROUTES and nonblank(issue.get("reason")),
                "a material issue needs a stable ID, reason and repair route")
        result.add((issue["route"], issue["id"]))
    return result


def run(requirements, max_drafts, events):
    """Replay a trusted host's private events against its original task scope."""
    require(isinstance(requirements, list) and bool(requirements)
            and all(nonblank(x) for x in requirements)
            and len(set(requirements)) == len(requirements), "freeze unique requirements")
    require(type(max_drafts) is int and 1 <= max_drafts <= 10,
            "max_drafts must be an integer from 1 to 10")
    require(isinstance(events, list), "events must be a list")
    fixed = set(requirements)
    state, rev, attempts, reason = "evidence", None, 0, None
    seen, previous_issues, issues = set(), set(), set()
    reviewer_ids, reports = {}, set()
    writer_id = draft_text = None
    trail = []

    def move(destination, why):
        nonlocal state, reason
        require(destination in GRAPH[state], "invalid graph edge")
        trail.append({"from": state, "to": destination, "why": why})
        state, reason = destination, why

    for e in events:
        require(isinstance(e, dict), "invalid event")
        kind = e.get("kind")
        require(state in GRAPH and GRAPH[state], "terminal run; start a new run explicitly")
        if state in ("evidence", "outline"):
            require(kind == state, "event does not match the current stage")
            covered = e.get("covered")
            require(isinstance(covered, list) and all(nonblank(x) for x in covered)
                    and len(set(covered)) == len(covered) and set(covered) <= fixed,
                    "stage evidence must use only the frozen requirement IDs")
            if set(covered) != fixed:
                move("held", "missing " + state + " for: " + ", ".join(sorted(fixed-set(covered))))
            else:
                move("outline" if state == "evidence" else "draft", state + " recorded")
        elif state == "draft":
            require(kind == "draft" and nonblank(e.get("text")) and nonblank(e.get("writer")),
                    "draft requires its exact text and a writer")
            writer_id = e["writer"]
            draft_text = e["text"]
            rev = answer_id(draft_text)
            if rev in seen:
                move("held", "identical draft; do not repeat review")
            else:
                seen.add(rev)
                attempts += 1
                reviewer_ids, reports, issues = {}, set(), set()
                move("reader_review", "freeze the exact draft before blind reading")
        elif state in REVIEW_STAGES:
            require(kind == state and e.get("revision") == rev, "wrong review phase or stale draft")
            role, reviewer = e.get("role"), e.get("reviewer")
            require(role in ROLES and role not in reports and nonblank(reviewer)
                    and reviewer != writer_id, "require one finding per independent review role")
            if state == "reader_review":
                require(reviewer not in reviewer_ids.values(), "review roles must be independent")
                reviewer_ids[role] = reviewer
            else:
                require(reviewer_ids.get(role) == reviewer, "source comparison must follow that reviewer's blind reading")
            require(nonblank(e.get("finding")) and nonblank(e.get("quote"))
                    and e["quote"] in draft_text, "a finding needs an exact quote from the active draft")
            if state == "reader_review":
                require("source_refs" not in e, "do not include source records in blind reading")
            else:
                refs = e.get("source_refs")
                require(isinstance(refs, list) and bool(refs) and all(nonblank(r) for r in refs),
                        "source comparison must record the sources consulted")
            issues |= issue_list(e.get("issues"))
            reports.add(role)
            if reports != set(ROLES):
                continue
            reports = set()
            if state == "reader_review":
                move("source_review", "both blind findings frozen before sources are shown")
            elif not issues:
                move("readback", "both phases completed without recorded material issues")
            elif {key for _, key in issues} & {key for _, key in previous_issues}:
                move("held", "a material issue persists from the prior draft")
            elif attempts >= max_drafts:
                move("held", "revision budget exhausted with open material issues")
            else:
                route = min((r for r, _ in issues), key=ROUTES.index)
                previous_issues = set(issues)
                move(route, "repair the earliest affected stage, then review the new draft")
        elif state == "readback":
            require(kind == "readback" and nonblank(e.get("text")), "reopen the exact final artifact")
            if answer_id(e["text"]) != rev:
                move("held", "reopened text differs from the reviewed version")
            elif e.get("scope_confirmed") is not True:
                move("held", "final scope or required evidence not confirmed")
            else:
                move("ready_for_human", "exact final text and scope confirmed; no submission")
    return {"state": state, "revision": rev, "attempts": attempts, "reason": reason,
            "open_issues": [{"route": route, "id": key} for route, key in sorted(issues)],
            "transitions": trail}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", action="store_true", help="print the supported states and edges")
    args = parser.parse_args(argv)
    try:
        if args.graph:
            result = GRAPH
        else:
            spec = json.load(sys.stdin)
            require(isinstance(spec, dict), "input must be one JSON object")
            result = run(spec.get("requirements"), spec.get("max_drafts"), spec.get("events"))
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (ValueError, TypeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
