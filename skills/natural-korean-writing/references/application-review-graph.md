# Application review graph and revision loop

This optional, model-independent controller is for a host that actually coordinates an application. It enforces transitions; it does not write, independently review, judge facts or prose quality, or use a hiring portal. The host and real reviewers remain responsible for those steps. Manual use follows the same gates if the runtime cannot execute the script.

1. **Freeze the question and scope.** Assign one stable ID to every requirement in the exact prompt and freeze the applicable writing criteria. Keep official requirements, the applicant's choices, and editorial inferences separate. At the evidence stage, record which relevant originals were available, which facts they support, and any access gaps. Compare plausible materials across answers; do not invent a second candidate simply to fill a table. Check whether the reader has enough background to understand the applicant's actions without exposing private strategy or unrelated details.
2. **Outline before writing.** Map every required answer to an actual fact or decision. For a motivation question, separately identify the documented work, the applicant's reason for choosing it, and any requested contribution. Check the whole answer set for evidence and distinct value, not just each answer in isolation. The host supplies the covered requirement IDs only after doing that work.
3. **Freeze one exact version and read it twice, independently.** The reader and skeptical reviewers first see only the same draft, question, relevant constraints, and intended audience. They record what the text itself communicates, including the opening, each paragraph's function, and what supports the conclusion, without seeing the writer's verdict, examples treated as answers, the other review, or the separate evidence packet. Only after both findings are fixed does each reviewer receive the relevant authorized sources to compare evidence and material selection. Use the full [review reference](application-review.md). Preserve both phases; a later source packet does not retroactively repair a missing link in the draft.
4. **Repair the right stage.** Route missing or conflicting facts back to evidence, unsupported links or material choice back to the outline, and expression problems back to drafting. When several changes are needed, start at the earliest affected stage. Use stable issue IDs for the same underlying problem. A repeated draft, a material issue carried into the next draft, or exhaustion of the chosen revision budget leaves the run held, not passed. Ordinary preferences alone do not trigger a material loop. If unresolved work resumes after new evidence or an authorized change, start a fresh run with links to the previous findings; do not erase the hold.
5. **Reopen the actual final text.** The host reads the actual deliverable and compares it to the reviewed text and frozen scope before asking for human review. A writing pass does not authorize temporary storage, disclosure, or submission. Record the disposition and handoff separately.

## De-identified excerpts from real application drafts

These excerpts retain the original wording outside bracketed redactions. Omitted paragraphs are not silently rewritten. The notes below describe judgments about those drafts; they do not prove the controller can judge any new text.

### Process improvement: selected by the writer

> [프로젝트명] 개발팀에서 코드 변경 요청에 분류 라벨을 붙이는 작업을 자동화했습니다. 라벨을 직접 다는 데 오래 걸리지는 않았지만, 자동으로 붙으면 편하겠다고 생각했습니다.

> 팀원들에게 이 정보를 활용해 라벨을 자동으로 붙여도 될지 물어 동의를 얻은 뒤 GitHub Actions를 설정했습니다. 브랜치 이름으로 작업 종류를, 파일 경로로 수정 모듈을 구분하도록 기준을 정했습니다. 사람이 직접 추가한 라벨은 유지했으며, 이후 변경 요청에 두 종류의 라벨이 자동으로 붙는 것을 확인했습니다.

> [지원 기관]의 업무 절차 개선에도 이러한 접근을 활용할 수 있습니다. 담당자가 업무 중 어떤 정보를 확인하고 기록하는지 살핀 뒤, 이미 보유한 데이터로 처리할 수 있는 부분을 찾겠습니다. 담당자가 직접 남긴 정보는 보존하도록 적용 범위를 정하고, 실제 업무에 맞게 동작하는지 확인하겠습니다.

The writer liked that the improvement is named first, the task was worth automating even though it was not slow, the applicant asked teammates before changing a shared process, and the ending shows how the approach could help in the new role. The observed result is automatic labeling, not measured time savings. These are reasons for this answer, not universal rules about openings or permission.

### Motivation: selected opening, not a judgment on every sentence

> 저는 새로운 것을 꾸준히 배우고, 배운 내용을 실제로 쓰는 일을 하고 싶습니다. 개인 앱을 만들고 팀 프로젝트를 출시한 경험을 바탕으로, 이제는 실제 운영되는 시스템을 개선하며 한 분야의 전문성을 쌓고 싶습니다.

In this draft, the employer's work followed this opening as evidence of fit. The writer had explained the underlying preference: doing work that uses what they learn, not learning for its own sake. The wording is evidence only for the opening; it does not by itself answer why the applicant chose a specific employer.

### Conflict resolution: returned for revision

> 검사 결과를 확인할 수 있는 수단을 유지하면서 출시 일정에 대한 팀원의 우려도 반영한 것입니다. 해당 변경 사항은 두 팀원의 승인을 받아 프로젝트에 병합했습니다.

The writer rejected the full answer about resolving a conflict. Their stated reason: repeating the compromise and reporting that teammates approved it did not explain how they understood each other's reasons and reached agreement around a common goal. The draft's conclusion was also too generic. Don't add a conversation that is not documented: return to the evidence for the actual exchange, then rebuild the outline around it. These sentences are a selected excerpt of the issue, not the whole rejected answer.

## Controller contract

Run `python scripts/application_flow.py --graph` from the installed skill directory to inspect the allowed edges. The same script without flags reads one JSON object on stdin and returns its current state and transition history. The host retains the initial scope and private event history and appends actual results in order; this is a replay function, not a signed or tamper-proof log.

```json
{"requirements":["role","result"],"max_drafts":3,"events":[{"kind":"evidence","covered":["role","result"]},{"kind":"outline","covered":["role","result"]}]}
```

A `draft` event takes exact `text` and a `writer` ID. The result supplies its `revision`. Each `reader_review` and `source_review` event supplies that `revision`, a `role` of `reader` or `skeptic`, a stable independent `reviewer` ID, a substantive `finding`, an exact draft `quote`, and an `issues` list. Only the source phase also records `source_refs`: authorized sources actually consulted. The host must keep the source packet out of the blind reviewer input; the controller sees only submitted events. A material issue has `id`, `reason`, and `route` (`evidence`, `outline`, or `draft`). The two reader findings must precede the source phase. A `readback` event carries the exact reopened `text` and the host's `scope_confirmed` decision. `ready_for_human` is the end of the controller, not permission to submit.

Store actual application details and judgments privately. Publish invented mechanical fixtures or explicitly authorized, de-identified excerpts. Do not publish private source links, identity clues or personal judgments beyond the authorized scope. A tooling failure, missing required review, or inaccessible evidence must remain visible to the host; don't invent an event to move the graph forward.
