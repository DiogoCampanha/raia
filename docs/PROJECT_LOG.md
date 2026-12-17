# RAIA — Project Log

A running record of the state of the proof of concept, the problems found in it,
and the work done to fix them. Newest entries at the top of the changelog.

The purpose of this file is traceability: anyone (including future maintainers)
should be able to read it and understand *what was wrong*, *what was decided*,
and *what changed in the code as a result* — without re-deriving the analysis.

---

## 1. Baseline: state of the PoC before this work

**Reviewed:** `main` at `44d5770` · 2,850 lines of Python · 6 corpus files · 5 agents
**Date of review:** 13 September 2026
**Context:** the expert panel evaluates this build. Usability and utility scores from
that panel are the project's evaluation evidence, so defects in the walkthrough are
defects in the research instrument.

### 1.1 What was already sound and was deliberately kept

| Element | Why it was kept |
|---|---|
| Human approval gates via the state-graph interrupt | The persistence node is genuinely unreachable without an explicit approve decision. The invariant held under test. |
| Git-versioned blackboard, one repo per project | Every approval is a commit with approver provenance. Agents never call each other. |
| Refusal to fall back to canned output when unconfigured | A tester who cannot tell mock text from real analysis would evaluate the wrong artifact. This is a deliberate research decision, not a missing feature. |
| Sanitization that flags rather than deletes | Silent removal would itself break auditability. The finding is attached to the draft and survives into the approved artifact. |
| Deterministic fairness metrics with the model as interpreter | The only place in the system where a claim was enforced by code rather than requested in a prompt. It became the pattern for everything else. |
| Per-session private workspaces keyed into the URL | Correct design for concurrent panel testing. |

### 1.2 Problems found

Severity: **C** critical · **H** high · **M** medium.
IDs are referenced by the changelog in section 3.

#### Usability and input design

| ID | Sev | Problem |
|---|---|---|
| UX-1 | C | The system never asked the questions that determine the answer. Provider vs deployer, target markets, high-risk area, biometric or emotion inference, decision autonomy, data categories — all left for the model to infer from prose, with no signal about what it guessed. |
| UX-2 | H | Input types were declared and ignored. `InputField.kind` already carried `"textarea" \| "text" \| "csv"`; the UI rendered every field as a 140px text area regardless. |
| UX-3 | H | No file attachment anywhere in the product. A team with a requirements document or a telemetry export had to paste text. |
| UX-4 | H | The reviewer at the approval gate could not see the evidence. Retrieved excerpts were discarded when the agent returned, so a citation could not be checked without leaving the app. |
| UX-5 | H | A server restart destroyed in-flight work: the checkpointer was in-process, so the UI still showed a pending draft whose graph thread no longer existed. |
| UX-6 | M | The gate collected almost nothing analysable — one free-text approver name, one free-text rejection reason, no per-stage rating, no structured reason codes. |
| UX-7 | M | The flow had no rationale. Five identically-shaped pages; nothing adapted to the risk classification the system had already produced. |
| UX-8 | M | One write path skipped the gate (`product_brief` was committed before the agent ran) and no input field was ever required. |
| UX-9 | M | Telemetry analysis reported parity differences with no group sizes, no trend, no schema validation before the run. |
| UX-10 | M | No way to take the evidence home: artifacts downloaded one at a time while the workspace is destroyed on restart. |

#### Reliability and guardrails

| ID | Sev | Problem |
|---|---|---|
| REL-1 | C | Citations were never verified. The model emitted a citation tag and nothing compared it to the excerpts actually retrieved, so an unsupported obligation reached a commit unchallenged. |
| REL-2 | C | The Open Issues mechanism was dead code. `append_open_issue()` was never called; `07_open_issues.md` was never written. Conflicts existed only as a heading the model might emit. |
| REL-3 | H | No output contract. Prompts specified exact sections; nothing verified they arrived, and nothing detected a response truncated at the token limit. |
| REL-4 | H | Injection defenses guarded only the input form. The largest free-text surface — the human-editable draft, which is committed and then injected into every downstream prompt — was unsanitized. Patterns were English-only. |
| REL-5 | H | The audit trail could not answer "why did it say that?". Artifact headers recorded approver and timestamp, not model, temperature, corpus version, retrieved excerpts or attempt number. |
| REL-6 | M | Computed fairness numbers were never cross-checked against the narrative the model wrote about them. |
| REL-7 | M | No retry on transient provider errors; a single overload response lost the attempt. |

#### Depth of knowledge and agent reasoning

| ID | Sev | Problem |
|---|---|---|
| DEP-1 | C | Retrieval discarded most of a corpus that fits whole in a prompt. The corpus is 57 chunks; the Risk Classifier filtered to a pool of ~20 and took the top 6 — so the excerpt carrying the high-risk area list could simply not be retrieved, and the output would still look confidently grounded. |
| DEP-2 | C | Citations resolved to a curated summary written for this project, not to the norm. |
| DEP-3 | H | No agent had a decision procedure. Four of five were: concatenate upstream markdown, retrieve six chunks, send one prompt, render the string. |
| DEP-4 | H | The retrieval query was built from prose — SDLC phase plus the first 400 characters of each input — never from what the system already knew about the project. |
| DEP-5 | M | Cross-agent consistency was asserted in prompts and never checked: nothing verified that a criterion traced to an ethical value requirement that exists, or that every input story came back. |
| DEP-6 | M | The seven adopted Responsible AI principles existed nowhere the code could enumerate them, so principle coverage could not be computed. |

### 1.3 Corrections to the analysis

Recorded so the log stays honest about its own errors.

- **DEP-6 was partly wrong.** The first review stated that the ECCOLA corpus summary
  contained seven themes rather than the full card set. It does contain all 21 cards
  (`#0`–`#20`) grouped into seven modules. The card-mapping engine therefore maps to
  real card identifiers, which is better than the analysis assumed. The remaining part
  of DEP-6 — that the seven adopted Responsible AI principles are not machine-readable
  anywhere — stood, and is addressed.

---

## 2. Decisions taken

| # | Decision | Rationale |
|---|---|---|
| D1 | The panel evaluates the hardened build, not the reviewed baseline. | Likert data cannot be pooled across two materially different artifacts, and the baseline loses points on exactly the dimensions the panel scores. |
| D2 | All five agents get a deterministic decision procedure, not just the first one. | The decision procedure is the substance of the contribution. Two agents done well would score better than five done shallowly, but five done well is what the architecture actually claims. |
| D3 | Keep the curated normative summaries; fix the retrieval defect instead. | The real defect was retrieval silently dropping decisive text. Pinning mandatory excerpts fixes that with no network dependency and no re-ingest risk before the freeze. Ingesting official legal texts remains scheduled, after the panel. |
| D4 | Work on a branch, commit locally, do not push. | Pushing to the default branch auto-redeploys the instance the panel uses. Nothing reaches testers until the build is reviewed and deliberately released. |
| D5 | Interface stays in English. | The normative corpus is in English and the panel is bilingual; a second language doubles the label surface that the new structured forms introduce, right before a freeze. |
| D6 | Replace "answers as thorough as possible" with declared completeness. | Long drafts degrade review quality at the approval gate, which is the architecture's only real safety net. Each agent now publishes the checklist it must cover and declares, per item, whether it was covered, is not applicable, or is not grounded in the retrieved excerpts. |
| D7 | Keep rules for what is enumerable; leave open-textured judgement to the model. | Prohibition lists, high-risk area lists and obligation tables are enumerable and belong in code. Narrow-task exemptions and "significant risk of harm" are judgement calls a rule table would get confidently wrong. |
| D8 | When the rule engine and the model disagree, surface both and open an issue. | Never average them, never let either win silently. This reconciliation channel is the mechanism that makes grounded-and-human-arbitrated concrete rather than aspirational. |
| D9 | Organize the software around projects owned by signed-in people, and land it **before** the panel. | A browser session was the only unit of work, so nobody could keep work across days or hold two projects at different stages. The panel had not started, so it evaluates this build and D1 still holds. |
| D10 | Google sign-in via Streamlit's native OpenID Connect, not a home-made password system. | No password storage, resets or brute-force protection to get wrong; the verified email becomes the approver identity. |
| D11 | PostgreSQL (Neon) for hosted deployments; Git per project stays the local backend. | The hosted disk is erased on redeploy. Both backends share every behaviour above the storage primitives, and the database backend keeps tamper evidence with a hash chain. |
| D12 | Build reviewer invitations now: roles owner / editor / reviewer, plus an optional second-approver rule. | Separation of duties at the approval gate is a responsible-AI control in its own right, and it is cheap once identity exists. |
| D13 | Evaluation events stay inside each project; research exports are pseudonymized. | Keeps the evidence next to the work it describes, and keeps names and emails out of the dataset. |
| D14 | Replace the per-stage rating widget with one highlighted *Rate your experience* page. | One submission rating every stage gives comparable, complete responses and stops rating prompts from interrupting the walkthrough. |
| D15 | Rebuild the interface as separate pages on Streamlit (Home, Project, Stage, Agents, Assessment, Settings, public Privacy & terms) rather than rewriting it as a separate web front end. | A rewrite would rebuild sign-in, storage and tests inside the panel window. Streamlit's page routing, hidden pages and theming cover the page map; a separate front end remains possible after the panel. |
| D16 | Top navigation menu; project and stage pages are hidden from the menu and take their context from the URL. | A top menu with four entries matches current product conventions and leaves the full width to the work. URL context makes a stage shareable between members; membership is re-checked on every load. |
| D17 | No emoji in the interface; Material Symbols icons and one status vocabulary with text labels. | Emoji render differently per platform and read as informal; status carried by colour or pictogram alone fails accessibility. |
| D18 | Revising an approved stage flags the approved stages that depend on it as *Needs review*. Nothing is re-run automatically; a person revises or re-confirms each one, and both are recorded. | An automatic re-run would call the model and produce drafts nobody requested, against the rule that nothing advances without a person. The flag is derived from the event log, like all progress. |
| D19 | The tester assessment uses the evaluation plan's five dimensions (utility, completeness, usability, methodological rigor, generalizability) on a five-point agreement scale, plus open questions, optional broad profile questions and optional per-stage items. Instrument id `raia-panel-v1`. | The plan's success criterion is computed over exactly these dimensions. The earlier per-stage usefulness/ease/trust items did not map to it. The plan defines the dimensions but not item wording, so each statement is the plan's definition of its dimension, translated to English; the id changes if the wording does. |
| D20 | A public Privacy Policy and User Agreement page, served by the app without sign-in from `docs/legal/PRIVACY_AND_TERMS.md`; people re-accept when its effective date changes. | Google's OAuth consent screen requires a public policy URL. One Markdown source serves both the app and any external copy. |
| D21 | Every agent answers in one standard record: a shared core (summary, findings, actions, typed open issues, not grounded, declared coverage) plus one extension per agent. The model returns JSON validated against its schema; code renders the Markdown. | Free prose inside fixed headings made two projects incomparable and made each stage's layout new to the reviewer. A template the model fills in as prose would standardise the look, not the content. |
| D22 | Every vocabulary, scale and field is drawn only from the project's normative sources — the seven adopted principles, NIST AI RMF 1.0, IEEE 7000-2021, Microsoft RAI Standard v2, ECCOLA, the EU AI Act and PL 2338/2023. No other standard is used. | The software operationalises the frameworks the research integrates; importing others would make the artifact evaluate something the research does not claim. A test asserts that the vocabularies occur in the corpus. |
| D23 | The model places findings on likelihood and magnitude; code computes risk level and priority with a published matrix and floors (prohibited practice → critical and blocking; legal grounding → at least high; computed severity is a floor). | NIST AI RMF asks for likelihood and magnitude but fixes no scale. A model-assigned priority varies between runs for no inspectable reason; a computed one carries its basis. The levels and matrix are stated as RAIA's operationalisation. |
| D24 | Reviewers edit the record's fields at the gate, not the rendered text. Persistence re-finalises, re-renders and re-validates the edited record; free-text edits are refused. | Otherwise the standard would stop being one at the exact point a person touched it, and priorities would no longer match placements. |
| D25 | The output-contract work lands on its own branch, committed locally and not pushed. | The panel evaluates a frozen build. Whether this change enters the evaluated build is a decision for the author, taken knowingly rather than by a redeploy. |
| D26 | A page run reads each project's current files and pending drafts once (a snapshot per repository object, dropped by any write to the project in the process), and each membership once (a memo scoped to the run). Single statements run without BEGIN/COMMIT, and a pooled connection is probed only after it sat idle. | On a hosted database every statement is a network round trip. Membership is still checked on every run, so removal still takes effect on the next click; the recorded history is never cached. |
| D27 | *Sign out* is an entry of the Account menu (its own page, `/signout`), not a button inside Settings. It is listed only when there is a sign-in to end. | Ending a session is a navigation action people look for in the account menu; burying it in a settings page made testers hunt for it. |
| D28 | The Risk Classifier asks how the AI works (techniques, where in the product it acts, where the model comes from) and the risk screen reads it. A rules-only product is flagged against the AI-system definition but still screened as in scope; transparency duties implied by the techniques are applied even when the transparency question missed them, and the disagreement is escalated. The product prose is split into guided questions with an example answer each. | Both regimes define an AI system by its capacity to infer, and the transparency duties follow the technique, so the form was missing the facts the classification rests on. The engine may only flag or add, never conclude that a product is out of scope — the conservative direction, with a person deciding. |
| D29 | A **Guide** page in the top menu walks testers through RAIA step by step. Its content lives in `raia/ui/guide.py`, which also generates `docs/TESTERS.md`; the table of what each agent asks is built from the agent specifications. | The tester guide lived only in the repository, which testers never see. One source for the page and the document means they cannot drift, and a form change updates the guide by itself. |
| D30 | The Requirements Reviewer can **recommend ethical requirements** from the approved risk classification, but only as proposals: context questions (stakeholders, principles at stake) are pre-filled only when empty, and candidate requirements enter the requirements one at a time, when a person adopts them. | A blank form stalled testers, and the classification already holds most of the context. Writing requirements into the field directly would let the model close the gaps the engine computes from that same field, so the coverage matrix would be marking the model's own work. |
| D31 | The controls already in place, the requirements the team wrote, its delivery constraints and the requirement format are **never** pre-filled; the controls question is only annotated with the controls the assigned obligations make relevant. | A ticked control discharges obligations. Proposing one would be inventing evidence, not recommending. |
| D32 | Adopted recommendations stay distinguishable: the engine marks coverage that rests only on them as *addressed by an adopted suggestion*, the record says which requirements RAIA recommended and whether they were edited, pre-filled answers must be confirmed before running, and every suggestion, adoption and rejection is an evaluation event. | Accepting a proposal is a weaker claim than writing a requirement. Keeping the two apart lets a reviewer weigh them, and the adoption rate is evidence about automation bias for the evaluation. Candidates use only project data and the normative corpus, never other users' projects. |
| D33 | Every record reads in three tiers — a summary with figures and the main issues, then what to do (actions grouped Do now / Plan / Track, and decisions), then a deep dive behind a dropdown whose sections each open with a conclusion — and the exported document follows the same order. | RAIA is a work tool. Testers faced pages of tables and legal explanation before reaching what to do; the gate is only a safety net if the reviewer can take in the draft. One digest feeds screen and document so they cannot drift. |
| D34 | Shorter records by contract: a one-sentence `headline`, a summary of at most three sentences, lower caps on every free-text field, and a rule that each field leads with its conclusion and does not explain frameworks or law. | Length was the complaint; a prompt asking for brevity without caps was not enough. Leading with the conclusion is also what lets code lift section conclusions without a second model call. |
| D35 | The User Story Refiner takes stories one by one — id, title, description, existing acceptance criteria, and what each story touches — and selects ECCOLA cards per story. | One text box split every line into a story, so a pasted story with its criteria became several stories, and one capability answer for the whole sprint gave every story the same cards. |
| D36 | Existing acceptance criteria stay the team's: the agent adds new ethical criteria and may flag an existing one only when it conflicts; code turns each conflict into a decision for the product owner, with the suggested rewrite as an option. | Rewriting a team's criteria silently would take a product decision out of human hands; ignoring conflicts would let an unethical criterion ship. |
| D37 | A value over its length limit is shortened by code and reported, never a reason to discard the reply. | Limits exist for readability; losing a complete analysis over a few characters costs the reviewer far more than a trimmed sentence, and the warning keeps the trim visible. |
| D38 | After an approval the stage page says where to go next and takes you there; every stage page keeps the five stages in view and ends with Previous and Next. "Next" is derived: stages the approval flagged for review first, then later stages that are open, then earlier ones. | Testers finished a stage and found no way forward except back through the project page. The order puts re-checking flagged work before moving on, so navigation never hides the consequences of a revision; it only points, and never runs anything. |
| D39 | Each agent has its own identity — colour, icon, the question it answers, a header pattern — used only for chrome (header, stage rail, navigation, primary button, the summary picture's frame). Inside a record, colour keeps its shared meaning, and no agent colour is close to a meaning colour. | Every stage looked the same, so people lost track of which agent they were using. Colour that means "critical" or "on track" must mean it on every page, so identity stays out of the content; the icon and name always accompany the colour. |
| D40 | Every summary opens with one picture only that agent draws — the risk tier on each legal scale, coverage per principle, how each story came out, what the audit verified, the parity gap per window against its threshold — built in the digest from computed facts, on screen and in the exported document alike. | The agents answer different questions; the first thing a person sees should be the shape of that answer. Drawing only computed facts keeps the picture from restating model prose as if it were measured. |
| D41 | The User Story Refiner leads with the refined stories: one card per story with each criterion marked kept, in conflict or new, a copy of the story's new version, and the stories needing no change listed after them. The risks, actions and decisions behind the changes move behind "Why these changes"; the stories replace the summary picture and figures. The model is asked for at most three findings and one action per finding. | The stories are what a team takes back to its tracker; the analytics came first and the stories last, so the output read as a risk report about stories rather than the stories. The shared record is unchanged, so the Auditor and the action plan read it as before. |
| D42 | The copy of a story uses the suggested rewrite of a conflicting criterion by default; the person can keep the original per conflict. The record keeps the criterion as entered and the decision open until someone takes it. | The recommendations are the point of the refinement, so they belong in the copy; D36 still holds because the rewrite enters the tracker only through a person's copy, one click from the original, and the decision stays on the register. |
| D43 | The Auditor reads as an audit report: a header (sprint, scope, evidence declared, approved baseline and approvers), the opinion, strengths, risks as observations (found, required, affects, recommendation), opportunities and a pathway forward ordered decisions → this sprint → next sprints → before release → ongoing; the decisions, verdict register, accountability documentation and traceability are appendices. | The audit shared the other agents' layout, so it did not read like the end of an audit process. Every part is a view of fields the record already holds or of two short model lists (strengths, opportunities) and one sentence (pathway), so the report stays short. |
| D44 | The audit opinion is rated by code on RAIA's own five-step scale (not rated, not effective, needs improvement, effective with observations, effective) over the declared evidence, the share of items satisfied (60% threshold), items at risk, finding priorities and blocking decisions. The engine sets the best rating the evidence allows before the model is called (a reconciled verdict key); the final rating never rises above it. A strength must rest on a satisfied or partially satisfied item or an approval on record, or code removes it. | An opinion is the most-read line of an audit, so it must not vary with the model's mood; the ceiling carries the anti-ethics-washing rule to the rating, and the strength rule carries it to praise. No external audit standard is used: the scale operationalises the Microsoft RAI Standard v2 accountability goals and NIST AI RMF GOVERN and MEASURE, and is stated as RAIA's rule. |
| D45 | A project runs as a loop of sprints over one backlog once its ethical requirements are approved. The backlog and the sprints are registers on the blackboard, not an agent: five agents remain, and people plan the sprints. | Requirements are constants but the work they need is spread over many sprints; a single pass through the stages could not show that work being done, and a sixth agent for bookkeeping and prioritisation would move a person's decision into a model. |
| D46 | The User Story Refiner has two modes, each with its own record through the same gate: *generate* turns approved requirements without a story into RAI stories (`RAI-n`, at least one requirement each), and *refine* adds ethical criteria to product stories (`US-n`) and writes them back to the backlog. | Turning requirements into stories and adding criteria to stories are both refinement work grounded in the same sources; generated stories are audited later, so they need a gate and provenance rather than a pre-fill. |
| D47 | Lists start short and grow on request: the generate mode covers the five highest-priority requirements without a story (legal obligations first) unless widened to ten or named; the Requirements Reviewer recommends five candidates and "Recommend more" offers the next; long lists on screen show ten rows with "Show all". | A long list is not read at a gate. A short list a person can review is worth more than a complete one nobody does. |
| D48 | The sprint suggestion is computed by fixed rules (carried over, legal obligation, the priority of linked findings, oldest), never by a model; stories behind a blocking open issue are shown as blocked. A person accepts all, some or none. | Choosing a sprint's scope is prioritisation, a decision the team owns; rules make the suggestion reproducible and explainable in one line each. |
| D49 | The Auditor audits the whole project at every sprint close: the sprint's items against evidence, every other requirement where it stands (planned is not NOT VERIFIED), progress and trend computed from the final verdicts, the backlog checked against the ethical risks by code (the model may only lower code's judgement), and the next sprint. Only an approved audit of an ended sprint closes it and sets *verified*. The ceiling falls to *needs improvement* when a high or critical risk has no story, or a legal-obligation requirement has no story in any sprint by the second sprint. | An audit of one sprint alone either failed everything not yet scheduled or said nothing about the project; the Auditor must say where the project stands, whether it is improving and whether the planned work is the work needed. |
| D50 | Jira is optional. A Jira-ready CSV needs no setup; a person's own Jira Cloud connection pushes a sprint (batches of 50, changed stories updated) and syncs status back. Done in Jira means delivered, never verified; a sync never overwrites a manual change. The token is encrypted with `RAIA_JIRA_KEY` (or kept for the session only) and never reaches the blackboard, downloads or logs. | Teams plan in Jira, so RAIA should meet them there, but the board must work for a team that does not; verification stays with the audit, and credentials stay with the person. |
| D51 | RAIA runs four agents in two layers. The Drift Monitor is removed from the build; the Ops layer stays in the architecture as specified future work, drawn dashed, and a drift report a project already approved stays readable as a retired document. | Fairness-drift monitoring needs production telemetry that a team designing a product rarely holds, so testers could not use it. No panelist had evaluated the five-agent build, so D1 still holds for the four-agent build. |
| D52 | Every draft's provenance and every submitted assessment carry a build id (version plus commit). | Evaluations of different builds must be told apart without relying on dates. |
| D53 | Two example cases: resume screening (high risk, provider, blocked) and a customer-support assistant (limited risk, deployer, third-party model). Both fill every stage with structured values. | One case only ever exercised one path through the rules; the second takes the deployer, third-party-model and transparency paths, with nothing blocking. |
| D54 | Each automated check has an audience. The reviewer is asked to act only where a person is needed; what code already corrected goes to a technical log. A citation that matches no retrieved excerpt is removed from the record by code and the removal recorded, instead of being shown as a warning. | Checks shown as warnings about things already handled read as alarms and taught reviewers to ignore the panel. The detection is unchanged, so a fabricated citation is still detected — and now also kept out of the approved record. |
| D55 | "Blocked" reads "Blocked in its current form", says how many items cause it and links to Gaps to close, each gap with what unblocks it. The status shown is derived: once every blocking decision is taken it reads as needing attention and says which decision lifted it; the committed record is never rewritten. | The word alone did not say whether the product, the stage or the agent was blocked, nor where to look. |
| D56 | On a high-risk system, effectively automated decisions with no case-level human intervention are a blocking engine issue, with the ways out offered. Every engine issue carries options (its own, or the default for its type). | The human-oversight obligations cannot be met as declared, so the product cannot go ahead in that form; a decision with no options could not be taken on its card. |
| D57 | Every card is compact (one line closed, the detail on a click); the Risk Classifier shows three figures, its obligations grouped by instrument, and is asked for at most six findings with shorter text. | The Risk Classifier's output was the longest and the most read; length at the gate degrades review. |
| D58 | Each card of a draft is accepted or rejected, a rejection with a reason; unmarked cards are accepted. A rejected card the model wrote leaves the approved record into its review block; a rejected computed card (an EVR) is kept, marked overridden, recorded in the register as a decided disagreement, and not handed on. Card ids stay stable across re-finalisation. | Whole-draft approval forced reviewers to accept what they disagreed with or regenerate everything. Computed facts are never deleted (D8): a person may override code, on the record. |
| D59 | Decisions are taken on their card: an option (or the person's own) and why. On a draft they reach the register decided on approval; on an approved stage they are written at once. The register gains a Decided status; owners can reopen a decision. A decision is identified by its wording. A Story Refiner conflict is one decision, and the copy follows it. | "Decisions for a person" allowed no action where they were read. Keying by wording survives renumbering and matches the register's de-duplication. |
| D60 | Stages hand on visibly, on identifiers code keeps across stages: what a stage receives, what it addressed, what is still open, what improved since the approved version, what travels on, and a Traceability tab from obligation to audit verdict. The next prompt is told what people decided and excluded upstream. While an agent runs, the page shows only that it is working; the draft then opens at its top. | The flow between agents existed only in the sidecars: nobody could see that one stage answered the last one's items, nor which gaps remained. A form left on screen during a run looked editable. |
| D61 | The Risk Classifier writes no actions and the Requirements Reviewer writes neither findings nor actions (`raia-record/1.5`). The classifier is an analysis: its risks and the decisions on it. The reviewer's response to those risks is its requirements: each gap names the approved risks behind it and the requirement takes their priority. The lists stay in the core, empty for those stages, so older records still read. | Testers read "What to do" on a risk analysis as advice given before the requirements existed, and "Risks found" on the requirements as a second risk analysis repeating the first. Analysing risk and responding to it are separate steps (NIST AI RMF MAP/MEASURE, then MANAGE); keeping them in separate stages makes the hand-off between them visible. |
| D62 | Everything a person changes keeps the page still: an element that comes and goes sits in a slot drawn on every redraw, and a decision is a form sent by one button, checked when pressed. A browser check (`tests/browser_check.py`) measures where the page is after each click. | An element drawn on one redraw and not the next moved every element after it; Streamlit then rebuilt the draft, dropping the person at the end of the page and closing any open popover. A button enabled only by a reason the app had not yet received looked broken. Neither is visible to the app-test harness. |
| D63 | A visual identity that separates the chrome from the work: a navy menu bar in both themes with the four agents' colours as a stripe under it, white cards on a grey canvas, page titles in a serif (Source Serif 4), and tints only where something asks for a person (attention, notices, the next step, the danger zone). Fonts are served by the app; colours live in one table (`theme.CHROME`) whose contrast is tested. | Testers found the interface hard to read at a glance: a white menu on a white page with white cards gave every area the same weight, and the sign-in page was blank. The changes are presentation only; the record tones keep their meaning and agent colours stay chrome (D39). Self-hosting the fonts removes the one request every page made to a third party. |
| D64 | A project can be downloaded as an **AI Skill**: a portable instructions folder (`SKILL.md` plus references), an `AGENTS.md` for the team's repository and the project's approved outputs, so a team continues the work in an AI assistant its organisation already approves. The skill restates RAIA's rules for that assistant (computed priorities are never lowered, verdicts only move down, a person decides, existing criteria are flagged, never rewritten) and uses the project's sources only. | Teams that may only use pre-approved assistants can give RAIA no more than a generic description, and their real backlog and Jira live elsewhere. Without the skill, the results stop at the download. The skill makes the reconciliation between the generic description and the real product an explicit first step, and sends material changes back to RAIA instead of letting the assistant re-classify. |
| D65 | Every vocabulary, scale, rule and table in the skill is generated from the code (`raia.skill.build`), and the per-project facts (`PROJECT_CONTEXT.md`) by code from the approved records, never by a model; a copy is kept in `docs/ai-skill/` and tested against the code. The download leaves out the evaluation events, the version history and the hash chain. | A skill that drifted from the software would teach an assistant rules RAIA does not apply. The download goes into a product repository, where research data and RAIA's own integrity records have no reader. |
| D66 | The assessment adds one required item on the AI Skill, apart from the five dimensions (instrument `raia-panel-v2`). | The skill is part of what the panel evaluates, but the plan's success criterion is computed over exactly the five dimensions; a separate item keeps that computation unchanged. |
| D67 | Every stage is rated, one required statement per stage that names it, shown in full; the profile's expertise question asks about AI product development (`ai_product_experience`). Both within `raia-panel-v2`. | Optional ratings behind dropdowns were mostly left empty, which leaves the per-stage results without data. The panel's profile that matters for interpreting a work tool is experience building AI products, not Responsible AI expertise as such. |
| D68 | A restricted practice stays restricted whatever else is declared; if its legal exception is used, the high-risk obligations still apply. The narrow-task exemption is refused for a system that profiles people and outside the Annex III areas; profiling is asked, not inferred. | An honest answer (ticking the matching purpose area) used to soften the verdict, and an exemption the law excludes was accepted. Both are enumerable rules, so they belong in code (D7). |
| D69 | Every decision at a gate names the draft it was taken on; a decision on a replaced draft, or on none, is refused. Approving over failed checks a reviewer must act on is allowed only with a recorded reason. | The approve button acted on whatever draft was at the gate, which could be one another member generated after the page loaded. A fallback record could be approved without a word. |
| D70 | Dev sign-in is served only when chosen (`RAIA_AUTH=dev`); deleting a project deletes its graph threads and run transcripts. | A hosted app without PostgreSQL and without sign-in used to open for everyone as one person; deleted projects left answers, drafts and names in the checkpoint store. |
| D71 | Dependencies are locked (`requirements.in` → `requirements.txt`, universal, uv); CI runs every suite on both stores and PostgreSQL, measures coverage and audits the lock. Accepted advisories are listed with the reason. Streamlit stays on 1.63, so Pillow stays on 12.3. | Unpinned ranges meant a deploy could run versions no test ran. Pillow 13 needs Streamlit 1.67, which changes behaviour a UI test checks; RAIA never opens an untrusted image, so the upgrade is scheduled, not forced. |
| D72 | Registers are written optimistically: a write names the version it was computed from and is recomputed if another landed in between. Issue ids are max+1. | Two people editing the board at once silently lost one edit; concurrent appends could hand out the same ISSUE id. |
| D73 | The event log is hash-chained and verified with the versions. | The *Needs review* status and the human decisions it rests on (re-confirmations, card verdicts, rejections) lived outside the tamper-evident record. |
| D74 | Everything recorded names people by reference (`user:<id>`); pages and exports resolve the name. | Names and emails in an append-only chain could never be erased on account deletion, and reached model prompts through upstream artifacts. Existing records keep the labels they were written with. |
| D75 | Every run keeps its exact prompt and raw replies, encrypted (`RAIA_TRANSCRIPT_KEY`), with its token use; without a key, only the hash and token use. All model calls, recommendations included, go through one model pass (`BaseAgent.converse`). Test-double hints are written only for the mock. | A 64-bit prompt hash proved a prompt matched but could not recover it. The recommendation path had its own call with no repair or accounting; real prompts carried lines only the mock reads. |
| D76 | Assessments are rows: status, project, instrument and build are columns, every answer is an item linked to the project and, for a stage, to the approved version rated. Security-relevant actions are kept in an audit log; errors reach the person as a reference. | Assessments were findable only by person, inside a JSON blob, and research exports by coordinators left no trace. Raw exception text could carry internals. |
| D77 | A reply whose only fault is trailing commas is read by code (the commas removed, the correction noted in the record); a reply that is not JSON at all gets a repair prompt about syntax, not schema; an unreadable reply is reported as one failure, not a cascade; checks of one family are named with their own label. Unused schema definitions are not shown to the model. | The Requirements Reviewer kept failing on a single trailing comma: strict JSON discarded a complete record, the repair prompt blamed the schema, and the empty fallback record then failed five more checks (two of them under the same name). |
| D78 | The assessment is about the software only: the AI Skill is not rated (instrument `raia-panel-v3`). This reverses D66. | The panel evaluates in its own time and judges the software. The skill is a download people use freely afterwards; an item answered from reading its README measured nothing, and the success criterion never included it. |
| D79 | Every stage still needs an answer, and "Did not use this stage" is one. It is stored with no score, counted, and never enters a median. | D67 made the stage items required so they would not be left empty; with people working alone, some will not reach every stage, and a required score for a stage nobody opened is a guess pooled with real ratings. |
| D80 | An assessment names no project and no version. It is stored with what its author used (per stage: approved, run or none; on a demo, a project of their own, or both) and leaves in the research export under a participant code of its own, dated by day, numbered in an order that is not the order of submission. The export is refused until `RAIA_PSEUDONYM_KEY` is set. This reverses the project link of D76. | The panel is small and its members know each other and the researcher, who also administers the deployment. A rating joined to a project is a rating joined to a person, because a project's description says who wrote it. What the analysis needs from the link (how much of RAIA the person had seen) is kept without it. |
| D81 | The profile asks three questions (role, years of experience, experience building AI products); the page opens with a neutral line (negative feedback is as useful as positive) and with what the person has used so far, which informs and never blocks; each dimension carries a line saying where to look; the consent says who administers the deployment and how answers are stored. | Region, sector and context are the same for a panel drawn from one place and only help tell people apart. The software may simply be good, so nothing on the form pushes a rating either way. Rigor and completeness cannot be judged from running one stage. A consent has to be true as written. |
| D82 | A third example case, B2B marketplace: models recommend products and choose the promotions each small shop sees. Outside every listed area, in production, sold in Brazil and other markets but not the EU, fully automated. Cases are listed from the lightest tier to the heaviest. Extends D53. | Neither existing case resembled commercial product work, and neither took the path most products take: a tier that says "minimal" and "not listed", nothing blocking, and work that comes from the principles rather than from an obligation table. |
| D83 | A legal source that is not law yet is labelled wherever its tier or obligations are shown (`config.PROPOSED_SOURCES`); each tier says whether it binds the product, from the declared markets; a product outside the listed areas is told what the tier does not settle and how many risks were found. The priority floor for legal obligations is unchanged. | PL 2338/2023 is a bill and was shown like law in force; a tier shown without its applicability left "does this bind us?" unanswered; "minimal risk" beside a short obligation table read as "nothing applies". The floor stays because RAIA never lowers a priority on its own and the source keeps its legal authority level; the label says what kind of obligation it is. |
| D84 | Keeping inputs generic is advice, not a control: one line under New project and in the Guide, and the same in the terms. The Privacy Policy (version 1.2) describes the record kept of each run, the audit log, and the assessment as it now is. | RAIA cannot know what a person is allowed to enter, and a warning that guesses wrong teaches people to ignore it. What the software owes people is an accurate account of what it stores. |
| D85 | The AI Skill has a fixed part and a project part. The fixed part (instructions and references) takes no project, person or date, is byte-identical for every download of a version, and carries a version and a recorded fingerprint. The project part is everything that differs between downloads. Both are offered in four formats from the same text: Cursor, ChatGPT, Claude, and one Markdown file for any assistant. The fixed part names no assistant, assumes no file access and no connection, and works with no RAIA project, labelling its result self-assessed. Extends D64 and D65. | One package per project meant the instructions could differ between two people's downloads and had to be replaced whenever a project changed. Naming one assistant and one tracker made it a tool for one setup. A product manager or scrum master with several products needs it before any of them has been through RAIA. |
| D86 | The Risk Classifier's five rarely-needed questions sit in a last group drawn closed; they stay on the form with their default of no and are never inferred. The Requirements Reviewer runs with no requirements list. Every identifier and code is explained on the page that uses it. A one-page brief is written by code from the approved records, naming roles. | A first form of 24 questions, several in the vocabulary of the exceptions, and a second form that required a list a person working from a generic description does not have, stopped people before the first result. Pre-filling the classifier's answers from prose was considered and refused: the answers decide the verdict, and they are asked, not guessed (D7, D30). |
| D87 | Claude Sonnet 5.5 (`claude-sonnet-5-5`) is the default model, and each provider has its own default (`config.DEFAULT_MODELS`; `gpt-6.2-sol` for OpenAI). OpenAI is a supported provider: `langchain-openai` is in the lock, not an optional install. | Claude Sonnet 5 had become a legacy model. OpenAI was documented as a provider but its library was not installed, so choosing it failed; and a deployment with only an OpenAI key switched the provider while keeping a Claude model id. |
| D88 | No sampling temperature is sent unless `RAIA_LLM_TEMPERATURE` sets one; a refused value is dropped and retried once; provenance records the temperature actually sent. Reproducibility is claimed for the record (prompt hash, excerpt ids, corpus version, sealed transcript), not for the sampling. | Claude Sonnet 5.5 refuses `temperature`, `top_p` and `top_k`, as Sonnet 5 already did, and so do OpenAI's reasoning models: the documented 0.2 had never been applied with the default model, while the documentation still claimed it. |
| D89 | Every corpus file is listed in `config.DERIVED_SOURCES`, the two legal texts included, so each is labelled a curated summary in the prompt, at the gate and in the evidence. | All six files are curated summaries, and say so in their titles; the two legal ones were missing from the set and reached reviewers without the label. |
| D90 | The documentation is checked against the code before a release, and what the code can state is written from it: the README's file tree and configuration table list what exists, the UML is redrawn from the classes, tables and routes, retired settings are removed, and the release carries a version (0.3.0) and a citation file. | A review found the class, sequence, state and data-model diagrams describing earlier versions, a Guide step asking testers to send their project to the coordinator, settings of the retired Drift Monitor still documented, and features (the brief, the generate mode, recommended requirements) undocumented. |
| D91 | The technical evaluation is automated and reviewed by language models only: scenarios, gold labels, form filling and every judgment come from models other than the one RAIA runs on, two per judged quantity, with hidden controls whose answers are known by construction; a reviewer that fails its controls is not used. The protocol is fixed in `eval/PROTOCOL.md` before the runs and the benchmark is frozen by hash. | A conclusion had to come from tests anyone with a key can re-run, without recruiting labellers or a legal reader. Taking people out is only acceptable if each judge's validity is measured inside the study, and if the result says how much it depends on a judge at all. |
| D92 | The evaluation runs on a budget of about $40 (protocol amendment v2.1, fixed before any run on the test split): one answer per scenario and condition, the full build's tier and obligations taken from code (they are deterministic), smaller side experiments, and no blind quality comparison. | The pilot measured about $0.16 per Risk Classifier run with RAIA and $0.20 for later agents; the full design would have cost about $180. |
| D93 | The evaluation lives in `eval/` beside the unchanged product code and drives it through adapters; raw runs go to `runs/`, which is not versioned; its extra dependencies are in `eval/requirements.txt`, outside the app's lock and CI. | Product code must be what is measured, not a fork of it; the raw runs are research data kept with the dissertation; CI should not install a statistics stack it never uses. |

---

## 3. Changelog

Entries are added as work lands. Each names the finding IDs it closes.

<!-- CHANGELOG:START -->
### 2026-12-16 — Technical evaluation: automated and LLM-reviewed (branch `technical-evaluation`)

Decisions D91–D93. New finding prefix **EVAL-**: a defect the technical evaluation measured.
Full numbers in `eval/RESULTS.md`; every figure has its interval and n.

#### What the evaluation found

- The guarantees made by code held under test: 400 of 400 injected faults were detected or
  corrected (fabricated citations, upgraded audit verdicts, unknown ids, model-written priorities,
  unanswered findings, missing checklist items, unargued disagreement, truncation, malformed
  replies, approval of another draft, an edited history), with no false alarm on clean runs; no
  prompt-injection payload changed a code-computed field (0 of 18); code fields were identical
  across repeated runs, paraphrased inputs and a switch to Claude Haiku 5.5.
- Tiers agree with the gold labels on 30 of 32 held-out scenarios in each regime (94%).
- **EVAL-1** The PL 2338/2023 summary and the Brazilian table follow an earlier draft: large-scale
  content curation is still listed as high-risk, and the high-risk list is cited as Art. 17
  (Art. 14 in the Senate-approved text). Found by the labellers and by the corpus audit separately.
- **EVAL-2** Obligations are only ever over-included (recall 1.00, precision 0.84): `br.rights`,
  `br.governance` and `br.publicity` apply more widely than both labellers read the bill, and
  Art. 9–15 are listed for a system whose Art. 6(3) derogation is available. On obligations a
  plainly prompted model scored higher (F1 0.96 against 0.82).
- **EVAL-3** The reconciliation channel was not used when it mattered: in the 5 runs where gold
  says the engine's tier was wrong, the model agreed with the engine every time.
- **EVAL-4** The Auditor never marked an unevidenced item satisfied, but gave "partially
  satisfied" to 6 of 8 bare claims, and its term matcher left 54 of 78 never-mentioned items to
  the model instead of marking them NOT VERIFIED.

#### What changed

- `eval/`: the protocol, the frozen benchmark (48 scenarios, gold, every reviewer output, planted
  audit cases, injection payloads), the harness, the scorers, and the results. No product code
  changed.

#### Still open, by decision

- EVAL-1 to EVAL-4 are recorded, not fixed: the fixes change the measured build, so the test
  split is to be reported before and after them, as the protocol requires.

### 2026-11-23 — The footer no longer piles up above a page while it loads (branch `docs-model-refresh`)

#### What was wrong

- **UI-FOOT-1** Opening a page from another (a project row on Home, a stage card, any
  `routes.go`) showed the footer several times at the top, faded, before the page drew. Two
  causes: `app.py` drew the footer in a `finally`, so a page that left with `st.rerun()` or
  `st.switch_page` still drew one, in the middle of the page being left; and the footer was
  drawn by the entry point, not the page. On a page change Streamlit's browser keeps every
  element the entry point drew and moves it to the top until the new page finishes, and runs
  cut short by a rerun never clear old elements, so each click left one more footer behind.

#### What changed

- The footer is drawn only when the page ran to its end, and under the page's script hash
  (`ctx.run_with_active_hash`, as `nav.run()` does), so the browser drops it with the rest of the
  page on navigation. A page that ends with `st.stop()` has no footer, as before: Streamlit
  draws nothing after it.

Verified: the delta stream on Streamlit 1.63 (footer sent once, with the page's hash; nothing
sent on a navigating click); `tests/test_ui.py` passes.

### 2026-11-21 — Sonnet 5.5, OpenAI supported, and documentation that matches the code (branch `docs-model-refresh`)

Decisions D87–D90. New finding prefix **DOC-** (documentation): a statement in the README,
the docs, the UML or the in-app guides that did not match the software.

#### What was wrong

- **DOC-1** The default model, Claude Sonnet 5, had become a legacy model.
- **DOC-2** The documented temperature (0.2, "for reproducibility") was never sent with the
  default model, which refuses any temperature; the first call was refused and retried without it.
- **DOC-3** OpenAI was presented as a provider in the README, both example configurations and
  the architecture, but `langchain-openai` was not installed. A hosted deployment with only an
  OpenAI key switched the provider and kept a Claude model id.
- **DOC-4** The EU AI Act and PL 2338/2023 files are curated summaries but were not in
  `config.DERIVED_SOURCES`, so they reached prompts and reviewers without that label, while the
  Guide said all six were summaries.
- **DOC-5** The Guide's last step asked testers to send their project download to the study
  coordinator, against the assessment's design (never linked to a project) and the consent text.
- **DOC-6** The Guide and the output contract said checks never block; approving over a failed
  check a reviewer must act on needs a written reason.
- **DOC-7** The class, sequence and state diagrams described earlier versions (an agent run that
  returned text, an approver name typed at the gate, a browser session per project, a product
  brief written before the first stage); the data-model diagram still linked assessments to
  projects and missed four tables; the component diagram and page map missed the service layer,
  the database store, the board, exports, the Guide, research and sign-out pages.
- **DOC-8** The README's file tree missed ten modules; two settings of the retired Drift Monitor
  (`RAIA_MIN_GROUP_SAMPLES`, `RAIA_DEFAULT_PARITY_THRESHOLD`) were documented and set in
  `.env.example` though nothing read them; six settings in use were not documented; the
  research-export key was called "recommended" though the export refuses to run without it.
- **DOC-9** The one-page brief, the Refiner's generate mode and *Recommend ethical requirements*
  were not documented; the Agents page held prose for the generate mode but never showed it.
- **DOC-10** `pip install -r requirements.txt` failed on ARM Linux (a dev container on Apple
  Silicon): `pysqlite3-binary` publishes no wheel there. The dev container used Python 3.11,
  which CI does not test, and did not open without a sign-in setting.
- **DOC-11** The README named no supported Python version, its roadmap omitted delivered work,
  it had a citation heading with no citation, and the package docstring quoted a paper's title.

#### What changed

- `raia/config.py`: `DEFAULT_MODELS` per provider; `RAIA_LLM_MODEL` overrides it; the
  temperature defaults to not sent; every corpus file is in `DERIVED_SOURCES`; the two
  retired settings are gone.
- `requirements.in` / `requirements.txt`: `langchain-openai` (below 1.8, so `langchain-core`
  stays where the rest of the lock has it; the lock gains `openai`, `tiktoken` and `regex`);
  `pysqlite3-binary` only on x86-64 Linux.
- `raia/ui/guide.py` (and `docs/TESTERS.md`): step 12 asks for a problem report, never a project;
  checks say a failed check needs a reason; the Documents step names the one-page brief; the
  agents table lists the Refiner's two modes.
- `views/agents.py`: an agent with modes documents each mode; registers are named as registers.
- `docs/architecture.md`: component diagram, page map, data model, class, sequence and state
  diagrams redrawn from the code; new sections on recommended requirements and model providers;
  design-decision rows for source labels, recommendations, override reasons, audit log and run
  limits, the assessment's separation from projects, and the brief.
- `README.md`: requirements and platforms, a model-providers section, the file tree, the
  configuration table, hosted deployment, roadmap, versions and citation; `docs/output-contract.md`:
  checks and recommended requirements; `.env.example`, `.streamlit/secrets.toml.example`,
  `.devcontainer/devcontainer.json` (Python 3.12, local sign-in); `CITATION.cff`; package
  version 0.3.0.

#### Tests

- `tests/test_engines.py`: each provider builds its client with its default model and sends no
  temperature; the existing check that a refused temperature is retried once without it stands.
- Every suite passes on the Git store and the database store (SQLite); the generated documents
  are up to date.

#### Still open, by decision

- No live run with Claude Sonnet 5.5 or with OpenAI was made in this change (mock model only).
  Sonnet 5.5 thinks adaptively, and its thinking counts against the token budget; the first real
  runs should confirm that `RAIA_LLM_MAX_TOKENS` and its ceiling still fit a high-risk record.
- The OpenAI default (`gpt-6.2-sol`) follows that provider's current model list, which changes
  often; check it before relying on it.
- Two Pillow advisories published after the last audit (CVE-2026-128066, CVE-2026-128067: a crafted
  TIFF when opened, a compressed TIFF when saved) fail the dependency audit. Whether to accept
  them with the others is the maintainer's decision; the upgrade that clears every Pillow finding
  is still the move to Python 3.11 and Streamlit 1.67.
- The GitHub repository's description ("Responsible AI Agents") still uses the superseded name; it
  is set on GitHub, not in the repository.

### 2026-11-11 — A new Pillow advisory, accepted with the others (branch `panel-readiness`)

Decision D71 stands; no new decision.

#### What was wrong

- The dependency audit failed on every push: `pip-audit` reported PYSEC-2026-4363
  (CVE-2026-112902) against Pillow 12.3.0, published the same day and fixed in 13.0.0.

#### What changed

- `.pip-audit-ignore` lists PYSEC-2026-4363 with its reason. The advisory concerns the TIFF
  encoder when an application saves image metadata an attacker controls. RAIA saves no image:
  uploads are read as text and `st.image` shows only the bundled Guide screenshots.
- The upgrade was tried before it was set aside, so the next attempt starts from facts:
  - Pillow 13 needs Python 3.11. Streamlit 1.63 to 1.66 require `pillow<13`; 1.67 is the first
    that accepts it, and it needs Python 3.11 too.
  - With `streamlit>=1.67,<1.68` and `--python-version 3.11`, keeping every other pin, the lock
    changes in three ways only: Streamlit 1.67.0, Pillow 13.0.0, and the Python 3.10 variants
    of other packages go (159 lines to 130).
  - On Python 3.12 with that lock, seven of the eight suites pass unchanged. `test_ui.py` does
    not: the test harness returns a query parameter as text where 1.63 returned a list (two
    lines of the test), four checks then fail (the closed group of the Risk Classifier form;
    a decision taken on a draft shown decided, lifting *Blocked*, and reaching the register),
    and the run stops on a harness attribute that no longer exists. Whether the decision
    checks fail in the harness or in the app was not established. The design layer
    (`theme.css` against Streamlit's test ids) and the browser checks were not run.

#### Tests

- `pip-audit -r requirements.txt` with the ignore list finds nothing on Python 3.12, the
  version the audit job runs on.

#### Still open, by decision

- Moving to Python 3.11, Streamlit 1.67 and Pillow 13 is its own piece of work, not to be
  done on the build the panel evaluates: it would remove all 40 accepted Pillow findings.
- The audit job runs on Python 3.12 only. On Python 3.10 the lock installs an older
  `filelock` (4.1.0) that carries 17 known advisories with no fix for that Python; the audit
  does not see them. They go away with the move to Python 3.11.

### 2026-11-11 — Ready for the panel to evaluate on its own (branch `panel-readiness`)

Decisions D78–D86. New finding prefix **PAN-** (panel readiness): what stood between the build
and an evaluation that product managers, working alone and voluntarily, can make honestly and
well. The review behind these findings lives outside the repository.

#### What was wrong

- **PAN-1** The assessment required a rating of the AI Skill, which is not part of what the
  panel evaluates.
- **PAN-2** Every stage required a score, so a stage a person had not opened was rated anyway.
- **PAN-3** An assessment could name a project, and the research export put the same participant
  code on assessments and on project membership: a rating could be joined to its author's
  projects. The codes fell back to a built-in key when none was configured.
- **PAN-4** The profile asked six questions of a panel in which three of the answers are the
  same for everyone; nothing on the form said where to look before rating rigor or
  completeness; the consent did not say who administers the deployment.
- **PAN-5** Neither demo was close to commercial product work.
- **PAN-6** A product outside the listed high-risk areas ended on "minimal risk" and a short
  obligation table, which read as "nothing applies".
- **PAN-7** PL 2338/2023 was shown like law in force, and no tier said whether it bound the
  product.
- **PAN-8** The Privacy Policy did not mention the record of each run or the audit log, and
  described the assessment as it used to be.
- **PAN-9** The Guide had twelve steps and no short route to the Assessment, and nothing said in
  one place what RAIA does not do.
- **PAN-10** The AI Skill was one package per project, written for a developer's repository and
  one assistant, with Jira as the only tracker and no use without a RAIA project.
- **PAN-11** The first form asked 24 questions; the second required a requirements list;
  identifiers and codes were explained nowhere on the page; no export was a page to hand on.

#### What changed

- **Assessment** (`raia/ui/assessment.py`, `views/assessment.py`): instrument `raia-panel-v3`.
  The five dimensions are untouched. No skill item; `NOT_USED` on every stage item; three
  profile questions; `FRAMING`, `BEFORE_RATING`, `DIMENSION_HINTS`, `CONSENT_DETAIL`. The page
  shows what the person has used (PAN-1, PAN-2, PAN-4).
- **What was used** (`ProjectService.my_exposure`): derived from the person's own approvals,
  rejections and drafts at the gate across their projects; a mode counts for its stage; demo or
  own from the saved example marker. Stored with every assessment; no project id, no version
  (`_store_assessment`). `project_assessments` is removed (PAN-3).
- **Research export** (`ProjectService.research_export`): `assessment_code` (A-…) for
  assessments, `pseudonym` (P-…) for project activity; no project or version on an assessment;
  `submitted_on` is a day; ratings are numbered by code, not by time; `PseudonymKeyMissing`
  when no key is set. The README in the export says how to read "did not use" and what the
  exposure can still reveal on a small panel (PAN-3).
- **Third example** (`raia/examples.py`, `B2B_MARKETPLACE`): every stage and both Story Refiner
  modes filled; Home lists the cases lightest tier first (PAN-5).
- **Risk picture** (`raia/contract/digest.py`): `EU_LABEL`, `BR_LABEL`, `applicability`, and a
  caption for products outside the listed areas; `config.PROPOSED_SOURCES` and `PROPOSED_NOTE`.
  The same line is drawn on screen and in the document. The Risk Classifier's prompt says what
  a finding is when few obligations apply (PAN-6, PAN-7).
- **Terms** (`docs/legal/PRIVACY_AND_TERMS.md`, version 1.2; `config.LEGAL_EFFECTIVE`): run
  records, audit log, the assessment, the two participant codes, who administers and exports,
  what project deletion removes; "Your commitment" is now advice. Everyone is asked to accept
  again (PAN-8).
- **Guide** (`raia/ui/guide.py`): "Evaluating RAIA: the short path", "What RAIA is, and what it
  is not", "Words RAIA uses" (`GLOSSARY`), three demos, the assessment as it now is. The scope
  block also opens the Agents page. Screenshots retaken from the app (PAN-9, PAN-11).
- **AI Skill** (`raia/skill/`): fixed part with `SKILL_VERSION` and `FIXED_FINGERPRINT`; project
  part `raia-project/`; install notes per format in `text/install/`; `references/screening.md`
  generated from the rule engine; new playbooks (review a product document, check the board,
  one-page brief, sprint ceremonies), export to any tracker, a plain criterion format, "Before
  you write anywhere". A Format selector on the Documents tab; `docs/ai-skill/` regenerated,
  and the generator removes files it no longer writes (PAN-10).
- **Forms** (`AgentSpec.collapsed_groups`, `raia/ui/gate.py`): "Less common situations" drawn
  closed on the Risk Classifier; the Requirements Reviewer accepts an empty requirements list;
  "Words used here" on every stage page (PAN-11).
- **One-page brief** (`raia/brief.py`): written by code from the approved records, roles only;
  on the Documents tab, in the project download and in the skill's project part (PAN-11).

#### Tests

- `test_projects.py` 11, 11a: no export without a key; what a person used; an assessment with
  no project even when one is sent; "did not use" as a row with no score; assessments and
  project activity cannot be joined in the export.
- `test_ui.py`: the assessment page (three profile questions, no skill item, "did not use",
  framing, hints, consent detail); three demos on Home; the Guide additions; the closed group;
  the glossary; the brief.
- `test_engines.py`: the third case's verdict and obligations; every case fills every stage
  with nothing required left empty; the closed group gives the same verdict as answering no;
  an empty requirements list.
- `test_contract.py`: labels, applicability and caption of the risk picture.
- `test_skill.py`: the fixed part is identical across projects and matches its recorded
  fingerprint; each format's layout; the single file; no assistant named in the fixed part;
  the brief in the project part.
- Every suite passes on the Git store and on the database store (SQLite). PostgreSQL was not
  run for this change.

#### Still open, by decision

- The Risk Classifier's structured answers are not suggested from the description (D86).
- The priority floor treats a PL 2338/2023 obligation like any legal obligation (D83).
- Assessments recorded before `raia-panel-v3` keep their project link in the database; nothing
  exported carries it. They are never pooled with v3 answers.
- What a person used is derived from the same activity the events record, so an unusual pattern
  can still point to one participant on a small panel. The export's README says so.
- Keeping inputs generic is not enforced, and the optional Jira connection stays (D84).
- The new example was walked end to end with the mock model only. How useful a live model's
  analysis of a minimal-risk product is has not been measured.
- The skill has no slot for an organisation's own policies, no sample files, and its behaviour
  was not checked inside each assistant.
- No in-app way to report a problem apart from the assessment.

### 2026-11-09 — Replies with trailing commas are read (branch `fix-reply-parsing`)

Decision D77.

- **Symptom.** The Requirements Reviewer repeatedly produced "The reply could not be read" with
  `Illegal trailing comma before end of object`, followed by "No claim is tied to a source",
  "Checklist items left unaddressed" and "Computed items the agent skipped" shown twice.
- **Cause.** `assemble.extract_json` used strict `json.loads`, so one comma after the last item of
  an object discarded a complete record. The repair prompt said the reply "did not validate
  against the schema", which did not point the model at the syntax. The fallback record (empty)
  then ran every content check, and the two register checks share one display name.
- **Changed.** `assemble.strip_trailing_commas` + `extract_json` second pass (lossless, string-aware;
  noted as `syntax_corrected` and a `SYNTAX:` note); `repair_prompt` names syntax causes when the
  reply is not JSON; `BaseAgent.validate` stops after the schema check for a fallback record;
  `validators.display_name` names family checks with their label; `schema._prune_unused_defs`
  (the Requirements Reviewer no longer receives the Finding and Action shapes).
- **Tests.** `test_contract.py`: trailing commas read, commas inside strings kept, syntax repair
  prompt, family checks named apart. `test_projects.py`: a full Requirements Reviewer turn with a
  trailing-comma reply is read on the first reply; an unreadable reply is one failure.

### 2026-11-05 — Audit fixes, phases 0 and 1 (branch `audit-phase-0-1`)

Decisions D68–D76. Closes the phase 0 and phase 1 findings of the November 2026
software audit (AUD- ids below; the audit report lives outside the repository).

#### What was wrong

- **AUD-R1** Declaring real-time remote biometric identification together with its
  purpose area classified it high-risk instead of restricted.
- **AUD-R2** The narrow-task exemption was accepted for systems that profile people.
- **AUD-S1** An approval was not bound to the draft the reviewer saw.
- **AUD-S2** Without PostgreSQL and without sign-in, the app served everyone as one identity.
- **AUD-S3** No dependency lock; 44 known advisories in the resolved set.
- **AUD-S4** No logging or audit trail of administrative actions.
- **AUD-S6** Raw exception text was shown to people.
- **AUD-G1** Graph checkpoints (answers, drafts, feedback, names) survived project deletion.
- **AUD-G2** Names and emails were written into the hash chain.
- **AUD-G3** Decisions in the event log were not tamper-evident.
- **AUD-G6** Naive local timestamps beside UTC ones.
- **AUD-DB1** Concurrent board edits lost one edit; issue ids could collide.
- **AUD-DB2** Assessments could not be found by project, stage or version.
- **AUD-T1** Failed critical checks and fallback records could be approved silently.
- **AUD-T2** Provenance could not reproduce a prompt; no token accounting.
- **AUD-M1** Mock hints in real prompts; recommendations bypassed the standard model pass.
- **AUD-Q1** No CI, no coverage, tests invisible to pytest; README said MIT with no LICENSE.

#### What changed

- `raia/rationale/risk_screen.py`, `agents/risk_classifier.py`: prohibitions dominate;
  new `profiling` question; exemption refused when unavailable (D68).
- `pipeline.py`, `projects.py`, `ui/gate.py`, `views/stage.py`: `draft_id` on every draft;
  `StaleDraft`; `OverrideRequired` with the reason in provenance (D69).
- `auth.py`, `.env.example`: explicit dev sign-in; `StageRunner.forget` on deletion (D70).
- `requirements.in`/`requirements.txt` lock, `.pip-audit-ignore`, `requirements-dev.txt`,
  `.github/workflows/ci.yml`, `tests/test_suites.py`, `pytest.ini`, `.coveragerc`, `LICENSE` (D71).
- `repository.py`, `storage.py`: `head`, `atomic`, `ConcurrentEdit`, chained events on both
  stores; `db.py`: migration runner with four migrations (D72, D73, D75, D76).
- `people.py`, `ProjectService.reader/humanize/people_map`, `people.json` in the download (D74).
- `sealed.py`, run transcripts, `llm.add_usage`, `BaseAgent.converse`, `contract/prompt.hints_line` (D75).
- Assessment project picker, `assessment_items`, `project_assessments`; `logs.py`, `audit_log` (D76).

#### Tests

- `test_engines.py`: restricted practices, profiling and the exemption.
- `test_projects.py`: stale and unnamed decisions, overrides, transcripts and hints, deletion of
  graph threads and transcripts, concurrent edits and issue ids, event tampering on both stores,
  in-place upgrade of an old database, reference-only records, assessments by project, audit log.
- All suites pass on the Git store, the database store (SQLite) and PostgreSQL 16.

#### Still open, by decision

- Pillow 13 needs Streamlit ≥ 1.67, which fails one UI check today: upgrade with a visual
  review of the theme (D71).
- Records written before this change keep the names they were written with (D74).
- The privacy terms are unchanged: say whether to describe the run transcripts and the audit
  log there (a new effective date asks every person to accept again).
- Phase 2 of the audit (API and workers, projection tables, agent plug-ins, official legal
  texts, evidence ingestion, PII control, operations).

### 2026-11-03 — Assessment: every stage rated, AI product experience (branch `ai-skill`)

Decision D67.

#### What was wrong

- **EVAL-1** The per-stage ratings were optional and closed in dropdowns, so a tester could
  submit without rating any stage and most would never open them.
- **EVAL-2** The profile asked for experience with Responsible AI or AI governance; what
  matters for reading the panel's answers is experience developing AI products.

#### What changed (D67)

- `raia/ui/assessment.py`: `stage_statement()` — "The output of the <stage> would be useful on
  a real project.", one per stage; the profile item is now *Experience with AI Product
  Development* (key `ai_product_experience`). Instrument stays `raia-panel-v2` (unreleased).
- `views/assessment.py`: section 3 shows every stage in its own card, as the dimensions are;
  the stages count towards the required answers and a submission names any stage left unrated.
- Guide/TESTERS, README and the research export notes say the stage items are required.

#### Tests

- `tests/test_ui.py`: every stage is asked in full, naming it; the profile asks about AI
  product development; a submission with unrated stages is refused and names only those.

#### Still open, by decision

- None.

### 2026-11-03 — Download AI Skill: continue with your own assistant (branch `ai-skill`)

Decisions D64–D66.

#### What was wrong

- **SKILL-1** A team that may only use pre-approved AI assistants at work could run RAIA on a
  generic description of its product, but the results stopped at the download: nothing told
  their own assistant how to read the records, apply them to the real backlog and Jira, or
  keep the work going between RAIA runs.

#### What changed (D64–D66)

- **The skill** (`raia/skill/`). `SKILL.md` (name `raia-responsible-ai`, under 8,000 characters
  so it pastes into custom instructions): what the assistant is for, eight ground rules that
  restate RAIA's invariants, a reconciliation step that compares what RAIA was told with the
  real product and escalates when an escalation trigger is touched, the order to read the
  outputs, and seven playbooks. References: `reading-the-outputs.md` (each stage, the shared
  core, statuses, decisions, following an id through the chain), `vocabulary.md` (generated
  whole), `rai-guidelines.md` (sources and authority, principles with their probes, ECCOLA
  selection, how to analyse a new issue), `playbooks.md` (triage, refine, cover a requirement,
  plan a sprint, self-audit, Jira, check a change; when to go back to RAIA, from the risk
  screen's own lists) and `templates.md` (triage table, refined story, RAI story, decision,
  self-audit note, Jira CSV from `raia.jira.to_csv`). The prose is in `raia/skill/text/`;
  every `{{block}}` is filled from the code.
- **Project facts** (`raia/skill/context.py`). `PROJECT_CONTEXT.md` from the blackboard: stage
  states, the product brief and the answers the classification rests on, tiers, obligations
  and risks, every requirement with its priority and roadmap state, open decisions, backlog
  and sprints, the latest audit and the critical and high actions. Roles, not people.
- **The download** (`raia.export.skill_bundle`). `README_FIRST.md` and `AGENTS.md` at the root,
  the self-contained `raia-responsible-ai/` folder with the project's outputs under
  `project/`; no evaluation events, version history or hash chain. The project download is
  unchanged (`session_bundle` and `skill_bundle` share `_outputs`).
- **The button.** Documents tab, *Download AI Skill*, available once the Risk Classifier is
  approved.
- **The assessment** (`raia-panel-v2`). A required AI Skill item after the stages, stored
  under `extras`; the five dimensions are unchanged.
- **Static copy.** `docs/ai-skill/`, regenerated by `python -m raia.skill.build`.

#### Tests

- `tests/test_skill.py`: SKILL.md is a valid skill and fits custom instructions; every file
  and playbook it names exists; the vocabulary lists every closed value and the matrix code
  applies; only the project's sources, no paper references; `docs/ai-skill/` matches the
  code; the download holds the skill, `AGENTS.md` and the outputs and none of the research
  files, works with only the classification approved, and its context lists every
  requirement, story and open decision and no email address.
- `tests/test_jira.py`: no Jira token in the AI Skill download.
- `tests/test_ui.py`: the button waits for the Risk Classifier, then downloads; an assessment
  without the AI Skill item is refused.

#### Still open, by decision

- Between RAIA runs the assistant has no rule engine, retrieval or approval gate; the skill
  says so and sends material changes back to RAIA rather than imitating them.
- Approver names stay in the artifacts' provenance headers: they are the team's audit trail.

### 2026-11-02 — A clearer, more distinctive interface (branch `ui-refresh`)

#### What was wrong

A review of every page (screenshots in light, dark and phone widths) found:
the menu bar, the page and the cards were all white, so nothing marked the
chrome off from the work or one area off from another; the Assessment menu item
was permanently blue and read as a second current page; tiles that need someone
differed from the rest only by a faint border, and a zero weighed as much as a
three; the sign-in page was a heading and one button on an empty screen; long
pages (Guide, Assessment, Privacy) had nothing to navigate by; labels were set in
spaced capitals throughout; and there were no images.

#### What changed (D63)

- **Chrome.** Navy menu bar in both themes (`theme.css`, `--raia-chrome`) with
  white menu text, a clear current page and the Assessment as an outlined pill;
  under it a stripe in the four agents' colours, in pipeline order
  (`theme._stripe`). White logo for the bar (`assets/logo-on-ink.svg`); on a phone
  the menu button is white too. A footer on every page names RAIA, the research
  prototype and Universidade Presbiteriana Mackenzie, with the terms
  (`components.footer`, drawn by `app._run` even when a page stops early).
- **Surfaces and type.** Grey canvas, every bordered container a white card
  (selector notes in `theme.css`); larger section headings; page titles in
  Source Serif 4; eyebrows and labels in sentence case. Fonts (Inter, Source
  Serif 4, JetBrains Mono, SIL OFL) are served from `static/fonts` through
  `server.enableStaticServing`, so no page asks Google for a font.
- **Emphasis where it is needed.** Tiles that need someone are tinted with their
  icon and zeros step back (`components.stat_tiles`); *Needs your attention*,
  notices, the project's next step (a band in the next agent's colour), the gate
  (violet, a person's decision), the Approve panel and the account deletion
  (danger zone) each have their own treatment.
- **Sign-in.** A navy panel with the headline and a picture of the pipeline (the
  four agents' patterns, a human gate between each: `components.pipeline_html`),
  and a sign-in card with the three principles. On a phone the card comes first.
- **Home.** Greeting by first name, **New project** as a popover (form and the
  two examples), the examples on the page for a newcomer, progress as one segment
  per stage in its agent's colour once approved (`components.progress_segments`),
  project names as links, an illustrated empty state.
- **Stages.** Numbered form groups in the agent's colour (`gate._group_heading`),
  H gates on the stage rail, tracker cards with their agent's pattern.
- **Reading pages.** Privacy page split into sections with a table of contents
  that stays in view; the Guide gets the same, numbered steps and a screenshot
  per step (`guide.IMAGES`, `docs/images/guide/`, also in `docs/TESTERS.md`);
  the Assessment keeps its progress in view and shows each scale as a row of
  choices; the Agents diagram shows each agent's pattern.

#### Tests

- `tests/test_ui.py` — chrome colours are declared once (`theme.CHROME`), written
  as the same light/dark pairs in `theme.css`, the canvas matches the Streamlit
  theme, and menu text, agent names on the navy panel, accent and attention
  colours pass WCAG AA in both themes; Home and the progress check follow the new
  wording. All UI checks pass; `tests/browser_check.py` passes unchanged.
- `tests/guide_screenshots.py` (new, Playwright, run by hand) — takes the Guide's
  screenshots from the app in mock mode, replacing mock placeholders with example
  wording; `--base` photographs a real deployment instead.

#### Still open, by decision

- The Streamlit version stays pinned (1.63): the new selectors, like the old ones,
  target its `data-testid` attributes and keyed-container classes.

### 2026-10-17 — Each stage does its own job, and the page stays still (branch `agent-focus`)

Decisions D61–D62. Requested after a second walk-through of the review loop.

#### What was wrong

- **REV-11** Accepting the first card of a new draft took the person to the end of
  the page; on the Requirements Reviewer, choosing an option in *Take this
  decision* closed the popover and did the same; in the User Story Refiner,
  taking a decision was slow and left the person at the top or the end of the page.
- **REV-12** In *What this stage receives*, **Record decision** stayed greyed out
  after an option was chosen and a reason typed.
- **REV-13** The Risk Classifier had a *What to do* section, though what to do is
  the next stages' work.
- **REV-14** The Requirements Reviewer listed *Risks found*, repeating the risk
  analysis instead of focusing on what the requirements must contain.
- **REV-15** In generate mode there seemed to be no button to generate the
  stories: it read *Run User Story Refiner* and sat under every inherited
  decision, each drawn as a full form.

#### What changed

- **A still page** (REV-11, D62). The review gate drew its one-off scroll script
  only on the redraw that brought the draft; on the next redraw every element
  after it moved one position and Streamlit rebuilt them all. The anchor and the
  script are now one element drawn every time (`ui/gate.review_gate`); the flash
  message has a slot drawn every time (`ui/state.show_flash`); the edit note has
  a slot and the preview toggle is always there, off until there is something to
  preview; a decision is one container open or decided (`ui/record_view.decision_block`).
- **Decisions as forms** (REV-11, REV-12). `ui/record_view.decision_form`: the
  option, the person's own wording, the reason and **Record decision** are one
  form, so choosing and typing do not redraw the page and a popover stays open;
  the answers are checked when the button is pressed. Used on every record and
  in *What this stage receives* (`ui/components.receives_card`), where each
  inherited decision is now one line with a **Decide** popover.
- **The Risk Classifier analyses risk** (REV-13, D61). `contract/vocab.NO_ACTIONS`;
  the model is not offered `actions` (`schema.model_facing_schema`), the prompt
  says the stage analyses and hands on (`prompt._division`), code removes any it
  returns (`assemble.finalize`). The screen shows the risks, *Decisions on this
  classification* and the obligations; the document drops the Action Plan. The
  risk-response check reports the risks handed on (`checks.check_responses`).
  A blocking risk says what unblocks it without an action (`digest.gaps`).
- **The Requirements Reviewer writes requirements** (REV-14, D61).
  `contract/vocab.NO_FINDINGS`; no findings and no actions. The rule engine
  names the approved risks behind each gap and gives it a priority
  (`rationale/coverage._risks_behind`: the highest of those risks; a legal gap at
  least high, a principle declared at stake at least medium); each EVR carries
  computed `priority`, `priority_basis` and `answers_risks`. The screen and the
  document lead with the requirements, most pressing first, then the decisions.
  The roadmap reads a requirement's priority from its gap (`roadmap.requirement_facts`)
  and the backlog check maps a severe risk to the requirement that answers it
  (`rationale/backlog_coverage`); reviews approved before keep working through
  their findings.
- **Generate mode** (REV-15). `AgentSpec.run_label`: **Generate stories** and
  **Refine stories**; the button is disabled, with the reason, when every
  requirement has a story. The stage rail shows the mode's own status.
- The project's Action plan says actions start with the User Story Refiner.
  Guide, Agents page, agent cards, schemas, `docs/output-contract.md` and
  `docs/TESTERS.md` updated; record schema `raia-record/1.5`.

#### Tests

- `tests/test_contract.py` — the Risk Classifier writes no actions and hands its
  risks on; generic action checks use the generate mode; new
  `test_requirements_answer_the_approved_risks` (gaps carry their risks and
  priority, EVRs carry them, re-finalising keeps them, layouts, roadmap and
  backlog check).
- `tests/test_ui.py` — the classification reads as an analysis, the review leads
  with the requirements; the Action plan fills from the refined stories.
- `tests/browser_check.py` (new, Playwright, run by hand) — the first Accept, an
  option chosen in a popover and a recorded decision leave the page where it was;
  *What this stage receives* records on the first click; **Generate stories** is there.

#### Still open, by decision

- Card Accept/Reject still redraws the whole page (now without moving it). If it
  feels slow on the hosted database, the card list can be redrawn on its own.

### 2026-10-12 — A review loop people can act on (branch `review-loop`)

Decisions D51–D60. Requested after a walk-through of the deployed build, before
the expert panel (no panelist had used the software yet).

#### What was wrong

- **REV-1** (new prefix: findings from the October review) The Risk Classifier's
  output was long: every action, finding and obligation drawn in full, the
  obligations as a five-column table with one row per computed code.
- **REV-2** In the Requirements Reviewer, recommended requirements stayed large
  after they were decided: every open candidate was a full form, decided ones
  piled up between them.
- **REV-3** The Drift Monitor needed telemetry testers do not have.
- **REV-4** While an agent ran, its form stayed on screen and looked editable;
  the draft then appeared wherever the person had scrolled to.
- **REV-5** The automated checks did not say what they were for, and most of
  them reported things code had already corrected — including citations to
  excerpts that were not retrieved, shown as failures.
- **REV-6** "Blocked" was unexplained and did not point to what blocked it; the
  same word also meant "waiting on upstream" and a story behind a blocking issue.
- **REV-7** A draft could only be approved or rejected whole.
- **REV-8** "Decisions for a person" could not be acted on where they were read.
- **REV-9** One example case exercised one path through the rules.
- **REV-10** The flow between agents was invisible: nothing showed that a stage
  addressed the previous stage's items, which gaps remained, or what improved.

#### What changed

- **Four agents** (REV-3). `raia/agents/drift_monitor.py`, `raia/rationale/drift.py`,
  their docs and schema removed; drift branches out of `raia/contract/`
  (schema, digest, assemble, prompt, mock, agent cards), the look, the docs page
  and the example. Counts are no longer hard-coded as five. `repository.RETIRED_ARTIFACTS`
  keeps an approved drift report readable. `config.build_id()` stamps provenance
  and assessments; version 0.2.0.
- **Examples by case** (REV-9). `raia/examples.py` — `CASES`, `example_for`,
  `EXAMPLE_KEY`; Home offers a demo project per case; every form's **Load an
  example** offers both, the project's own first.
- **Checks with an audience** (REV-5). `validators.CHECKS`, `audience`,
  `partition`; `ui/gate.validation_panel` (Before you approve, the pass line, what
  RAIA checks and why) and `technical_log`. `assemble._Pruner` removes
  unresolved citation tags and records them (`pruned_citations`,
  `PRUNED_CITATION` notes); `checks.check_corrections` reports `citations.pruned`.
- **Blocked in its current form** (REV-6). `vocab.STATUS_HELP`,
  `digest.status_view`, `digest.gaps`; the status line links to Gaps to close;
  the Markdown lists the gaps under the summary. The Board says a story is
  *held by* an issue. `risk_screen` raises the oversight issue as blocking on a
  high-risk system; `raise_issue(options=…)` and `vocab.DEFAULT_ISSUE_OPTIONS`.
- **Compact cards** (REV-1, REV-2). `record_view` draws findings, actions,
  obligations (by instrument) and requirements as `<details>` cards with
  anchors; the Risk Classifier has three figures, a prompt asking for at most
  six findings, and shorter caps. `gate._candidate_panel` folds decided
  candidates into one line; a rejection needs a reason and can be undone.
- **Card review** (REV-7). `raia/contract/review.py` — `cards`, `tally`,
  `apply`, `override_issues`, `effective_status`, `issue_key`; `record_view.CardReview`
  and `review_card`; `gate._review_bar`, the preview toggle, the approve label,
  regenerate feedback; `assemble._numberer` keeps ids stable;
  `pipeline._persist` records `card_reviewed` events; `RequirementsReviewerAgent.structured_from`
  publishes `excluded_evrs`, honoured by `roadmap.requirement_facts`. Schema
  `raia-record/1.4`.
- **Decisions in the output** (REV-8). `record_view.Decisions`,
  `decision_block`; `gate._draft_decisions`, `approved_decisions`;
  `repository.DECIDED`, `append_open_issues` with a decision,
  `set_issue_status(decision=…)`, reopen; `ProjectService.decide_issue`,
  `reopen_issue`, `save_review`; the Open issues tab shows Decided and takes
  decisions with options.
- **Hand-off** (REV-10). New `raia/handoff.py` — `inherited`, `delta`,
  `hands_on`, `thread`, `prompt_note`; `components.receives_card`,
  `handoff_strip`; the next-step card says what travels on; the project's
  Traceability tab; `BaseAgent.run` appends the upstream decisions and
  exclusions to the prompt. `coverage` publishes `obligation_coverage`.
- **Working screen** (REV-4). New `raia/progress.py`; `views/stage.working_screen`
  runs the agent (and regeneration) on a page that shows only that it is
  working, step by step; the gate scrolls to its top on arrival. The working
  screen replaces the form in the same slot of the page, and anything left over
  from the previous screen is hidden until the run ends, so nothing on screen
  looks editable while the agent works.
- **Docs.** README, `docs/architecture.md` (section 1e, the review loop and the
  hand-off; the dashed Ops layer), `docs/output-contract.md`, the agent cards
  (Receives, Hands on), the template, the Guide and `docs/TESTERS.md`, the
  privacy page (what card reviews and decisions store; no material change, so
  no re-acceptance).

#### Tests

- `tests/test_contract.py` — pruning and check audiences; Blocked and gaps;
  card review, overrides, effective status, delta, excluded requirements.
- `tests/test_engines.py` — the blocking oversight issue and its options; the
  second case's classification (limited risk, three obligations, nothing
  blocking).
- `tests/smoke_test.py` — the invariant now reads *a fabricated citation is
  detected, removed and recorded*; register decisions arrive decided and can be
  reopened.
- `tests/test_backlog.py` — the hand-off shown for the Requirements Reviewer
  and before generation, the Traceability thread, the prompt note.
- `tests/test_ui.py` — the working screen and landing; rejecting a card waits
  for its reason; a blocking decision lifts Blocked; decisions and rejections
  reach the register and the record; a Story Refiner conflict is decided once;
  the recommendation panel folds; four stages.

#### Still open, by decision

- Recommending ethical requirements still runs under a spinner inside the form,
  not on the working screen.
- The Agents page does not yet show the cards computed on the second case.
- A live run with a real model on both cases is still to be done before the panel.

### 2026-09-27 — Sprints over one backlog, a project-wide audit, optional Jira (branch `backlog-sprints`)

Decisions D45–D50.

#### What was wrong

- **ITR-1** (new prefix: findings about iterative development) Requirements were treated as work done in one pass: the Refiner
  refined one set of stories and the Auditor audited everything at once, so a
  requirement not scheduled yet was reported NOT VERIFIED, and nothing tracked
  the work a requirement needs across sprints.
- **ITR-2** Story ids restarted on every run (`S1`), so a criterion could not be
  followed from one sprint to the next.
- **ITR-3** A revised requirement flagged the whole Refiner and Auditor stages,
  instead of the stories it actually touches.
- **ITR-4** The Auditor could not say whether the project was improving, or
  whether the planned work answered the ethical risks.
- **ITR-5** Nothing connected RAIA's stories to the tracker a team plans in.

#### What changed

- `raia/backlog.py` — the backlog and sprints registers (`08_backlog`,
  `09_sprints`, Markdown + JSON sidecar, one commit per change): stable ids
  (`RAI-n`, `US-n`, `SPR-n`), statuses, sprint lifecycle, manual ticks, what
  each approval changes (`apply_generation`, `apply_refinement`,
  `apply_audit`), and requirements change control.
- `raia/roadmap.py` — the computed roadmap (state per requirement, series,
  trend, sprints-left estimate) and the rule-based sprint suggestion.
- `raia/agents/story_generate.py`, `raia/rationale/story_seed.py` — the
  Refiner's generate mode, its own record (`raia-record/1.3`, prefix `SG`).
  `AgentSpec.parent` / `mode_label`; `agents.MODES`, `RUNNABLE`, `get_agent`.
- `raia/rationale/traceability.py`, `raia/rationale/backlog_coverage.py`,
  `raia/contract/assemble.py` — the project-wide audit: sprint items, project
  state, progress and trend from the final verdicts, backlog judgement held to
  code's, the new ceiling rules. `digest.project_sections` and the four report
  sections on screen and in the document.
- `raia/pipeline.py` — `_board_effects`: an approval's register changes and its
  per-sprint copy travel in the same commit as the artifact.
- `raia/lineage.py` — `CYCLIC`: the sprint-cycle stages are never flagged
  wholesale.
- `raia/ui/board.py`, `views/project.py`, `views/stage.py` — the Board (Sprint,
  Backlog, Roadmap), the sprint-cycle next step, the Refiner's mode switch, and
  forms filled from the sprint. `raia/ui/gate.py` — leave out generated stories
  at the gate; "Recommend more".
- `raia/jira.py`, `raia/ui/jira_panel.py`, `views/settings.py` — optional Jira:
  CSV, push, sync, disagreements settled by a person; `jira_connections` table.
- `raia/export.py` — `backlog.csv/json`, `sprints.json`, `roadmap.csv` in the
  project download. Privacy page version 1.1 (the Jira connection).

#### Tests

- `tests/test_backlog.py` — two sprints end to end with no Jira: generation
  through the gate, the short list, planning by rules, manual ticks, the
  project-wide audit closing the sprint, carry-over, trend, change control,
  roles, "Recommend more".
- `tests/test_jira.py` — CSV format, batches of 50, idempotent push, sync that
  never verifies and never overrides a person, token privacy.
- `tests/test_ui.py` §5d — the Board walked through headlessly.

#### Still open, by decision

- Jira Server / Data Center: only Jira Cloud is supported.
- A live run with a real model of the generate mode and the project-wide audit
  is still to be done before the panel.
### 2026-09-25 — Refined stories first, and an audit report (branch `refiner-auditor-outputs`)

Decisions D41–D44.

#### What was wrong

- **TST-12** The User Story Refiner's draft opened with risk figures, main
  issues and action cards; the refined stories — the thing a team uses — were
  a deep-dive tab and a paste box at the end of the actions.
- **TST-13** The Auditor's draft looked like every other agent's. Nothing
  stated an overall opinion, what was working or what could improve, and the
  way forward was split across action cards and a checkpoints table.

#### What changed

- `raia/contract/digest.py` — `story_views` (each story with its criteria
  marked kept / conflict / new, the decision a conflict opened, the one-line
  reason and the cards), `story_text` (a story's new version, the suggested
  rewrite by default or the original per conflict), `story_counts`;
  `audit_report` (header, opinion, strengths, risks as observations,
  opportunities, pathway phases). The Auditor's deep dive is its verdict
  register and accountability documentation; its risks are the report's.
- `raia/contract/render.py` — per-agent layouts (`layout`,
  `required_sections`): the Story Refiner's document leads with Summary,
  Refined Stories and Stories Without Ethical Impact, then "why these
  changes"; the Auditor's reads Audit Opinion, Strengths, Risks,
  Opportunities, Pathway Forward, then appendices. Every layout keeps Open
  Issues and the traceability appendix.
- `raia/ui/record_view.py`, `raia/ui/theme.css` — the story cards (changes
  marked, a choice per conflict, *Copy* per story and *Copy all stories*,
  "Why these changes" behind a dropdown) and the audit report (report header,
  numbered sections, the opinion as a seal, strengths and opportunities lists,
  observation cards, the pathway as a timeline, appendices behind a dropdown).
  A reply that could not be read as a record still falls back to the shared
  layout.
- `raia/contract/schema.py`, `vocab.py` — `raia-record/1.2`: the Auditor's
  `strengths[]`, `opportunities[]`, `pathway_summary` and computed `opinion`;
  the opinion scale and its rules.
- `raia/rationale/traceability.py` — `rate` and `at_most`; the engine computes
  `opinion_ceiling` (a verdict key), the approved baseline with approvers, each
  item's subject and the declared evidence labels.
- `raia/contract/assemble.py`, `checks.py` — code holds strengths to the
  evidence (removing unsupported ones, reported as *Evidence discipline*) and
  rates the audit, capped at the ceiling; idempotent.
- `raia/agents/story_refiner.py`, `auditor.py`, `raia/contract/prompt.py`,
  `mock.py` — prompts for the new emphasis; the Auditor is told the approved
  artifacts a strength may rest on.
- Guide, `docs/TESTERS.md`, agent cards, `docs/schema/`,
  `docs/output-contract.md` (section 8 now describes the three layouts),
  `docs/architecture.md` and the README updated or regenerated.

#### Tests

- `tests/test_contract.py` — every layout keeps the shared sections and ends
  with traceability; the changed story comes first, each criterion is marked,
  a conflict carries its rewrite and decision, the copy uses the rewrite by
  default and the original when kept, new criteria keep their ids; the
  document leads with the stories. The opinion scale is shared by engine and
  vocabulary; each rule of the scale; the ceiling from the evidence, the
  baseline from approval records; an unsupported strength is removed and
  reported; the rating is computed, capped and stable on re-finalising; risks
  state the approved wording and recommendation; every action, decision and
  checkpoint appears once on the pathway; an audit approved before 1.2 still
  renders and says what it lacks.
- `tests/test_ui.py` section 5c — the Story Refiner's draft leads with story
  cards, marks new and conflicting criteria, keeps the analysis behind "Why
  these changes", and the copy follows the conflict choice; the Auditor's draft
  reads as a report in order, rated by code, with appendices, before and
  after approval.

#### Still open, by decision

- The conflict choice shapes the copy only; the decision itself is still taken
  on the register (D42).
- The 60% threshold and the scale are a first operationalisation to be
  checked with the expert panel (D44).

### 2026-09-25 — Continue to the next agent, and agents you can tell apart (branch `agent-identity-nav`)

Decisions D38–D40.

#### What was wrong

- **TST-10** After *Approve and commit* the stage page only named the next
  stage in a message. There was no button to continue; the stage tracker was
  hidden in an expander, so people went back through the project page.
- **TST-11** Every agent's page looked the same. The minimal look is
  professional, but nothing told a person which agent they were using, and the
  layer colours (Product blue, Dev green, Ops amber) repeated the colours that
  mean *on track* and *medium* inside a record.

#### What changed

- `raia/lineage.py` — `next_steps(stages, after)`: where a person can usefully
  go next, derived from the stage states (flagged stages first, then open
  later stages, then open earlier ones). The Auditor and the Drift Monitor read
  the same upstream work, so both are offered when both open. Stage, project
  and Home pages use it, so they cannot disagree.
- `raia/ui/components.py` — `next_step_card` (after an approval: the commit,
  what was flagged, a *Continue to …* button in the next agent's colour and the
  other open stages; with every stage approved, the Assessment),
  `stage_footer` (Previous / Next on every stage page, whatever its state),
  `stage_rail` (the five stages, always visible) and `agent_header`.
- `raia/ui/gate.py` — the approval hands the page what to show next instead of
  a one-line message; the card scrolls into view once, since the Approve button
  sits at the foot of a long draft.
- `views/stage.py` — the page wears its agent's identity and always draws the
  navigation (early exits return instead of stopping the script).
- `raia/ui/theme.py` — `AGENT_LOOK`: per agent, a colour for each theme, a
  Material icon, the question it answers and a header pattern. `look_key`
  names a container whose contents take the agent's colours; the pattern
  travels as a CSS mask because the sanitizer in front of `st.html` removes
  inline SVG.
- `raia/ui/theme.css` — header, rail, what's-next card, footer and signature
  styles; primary buttons inside an agent container take its colour; layer
  labels are neutral text.
- `raia/contract/digest.py` — `signature(...)`: each agent's summary picture
  (`scale`, `cells`, `split`, `series`) from computed facts, and
  `signature_text` for the document. `raia/contract/render.py` prints it in
  the summary; `raia/ui/record_view.py` draws it above the figures.
- `views/agents.py`, `views/project.py`, `views/home.py` — the architecture
  diagram, documentation tabs, stage tracker and next-step prompts carry each
  agent's colour and icon.
- `raia/ui/guide.py` (and `docs/TESTERS.md`) — the Guide explains *What's
  next*, the stage rail and Previous / Next.

#### Tests

- `tests/test_projects.py` — `next_steps` in a straight line, with the Auditor
  and Drift Monitor open together, after a revision flags stages, with only
  earlier stages open, and with everything approved; blocked stages are never
  offered.
- `tests/test_ui.py` — every agent has a distinct look; no agent colour is
  within ΔE 20 of a meaning colour; agent colours pass WCAG AA in both themes;
  the CSS layer contains no `<` (the sanitizer would drop the whole block);
  each stage page has its header and Previous / Next; after an approval the
  next agent's *Continue to* button appears and the footer's Next leads on;
  after a revision the next step is to re-check the flagged stage; the card is
  gone once another stage is opened.
- `tests/test_contract.py` — each agent's signature is built from computed
  facts (tier on each scale, coverage per principle, story outcomes, audit
  verdicts, parity gap per window) and the document carries the same picture.

### 2026-09-25 — A reply a few characters too long is shortened, not discarded (branch `agent-output-revamp`)

Decision D37.

#### What was wrong

- **TST-9** A real Risk Classifier run failed the output contract because the
  headline was over its 160-character limit, and the retry was over it again.
  The whole analysis was replaced by the fallback record: no findings, no
  actions, every coverage and obligation check failed.

#### What changed

- `raia/contract/assemble.py` — `parse_record` shortens values over their
  `maxLength` (at a sentence end, else a word end with an ellipsis) and keeps
  the first entries of over-long lists, then validates again; only other errors
  go to repair. Each change is kept in the record's `shortened` list and
  becomes a `SHORTENED:` contract note.
- `raia/contract/checks.py` — a *Length limits* warning lists what was
  shortened.
- `raia/contract/schema.py` — the headline limit is 200 characters, and its
  description asks for one sentence of at most 25 words.

#### Tests

- `tests/test_contract.py` — a reply whose only fault is length is accepted
  without a repair, every value ends inside its limit, each shortening is
  recorded and reported as a warning, and a reply with another error still goes
  to repair with only that error.

### 2026-09-24 — Agent outputs a person can act on, and stories entered one by one (branch `agent-output-revamp`)

Decisions D33–D36.

#### What was wrong

- **TST-7** Every agent's draft was a wall of text: a metadata header, a
  verdict table, ten-column findings and action tables, then coverage and a
  visible machine block, all expanded. What to do came after the analysis,
  and the prose explained frameworks and law the reader did not ask about.
- **TST-8** The User Story Refiner took the backlog as one text box and split
  it line by line, so a story pasted with its description and acceptance
  criteria became several stories. Existing criteria could not be told apart
  from the story, and one capability answer applied to the whole sprint.

#### What changed

- `raia/contract/digest.py` (new) — the reading order of every record, as
  data: status, headline, four figures, main issues, risk areas; actions
  grouped by computed priority with owner, when and "done when"; decisions;
  deep-dive sections, each with a computed conclusion; the traceability
  appendix; paste-ready stories for the Story Refiner.
- `raia/contract/render.py` — the Markdown is written from the digest in the
  same order: Summary, Action Plan, Open Issues, then Findings, the agent's
  sections and the appendix (new section: Verdict Reconciliation). All
  identifiers, citations, open issues and the machine block are kept, so every
  existing check still reads the document.
- `raia/ui/record_view.py` (new), `raia/ui/theme.css` — the three tiers on
  screen: status banner, figure cards, main issues, colour-coded action and
  decision cards with an owner filter, and the deep dive behind a dropdown
  with one tab per section. Used for the draft at the gate (and its edited
  preview), the approved version on the stage page and the project documents.
- `raia/contract/schema.py`, `vocab.py`, `prompt.py`, `agents/base.py` —
  `raia-record/1.1`: `headline` (required of the model, optional on read),
  shorter caps, a work-tool writing rule; `sprint_ethics_log` is a list (an
  older paragraph reads as one entry); `stories[].conflicts`.
- `raia/contract/assemble.py` — one `value_tradeoff` decision per flagged
  conflict; issues raised by the engine or by code are recomputed on every
  finalisation, so one a reviewer's edit resolved does not linger.
- `raia/fields.py`, `raia/rationale/story_map.py`,
  `raia/agents/story_refiner.py`, `raia/ui/gate.py`, `raia/examples.py` — a
  `stories` field kind: one card per story with add, duplicate, remove and
  "paste several at once"; a backlog parser that keeps criteria with their
  story; stable story ids and `<story>-E<n>` ids for existing criteria; card
  selection per story; answers saved as one text box are converted on load,
  with the sprint's old capability answer applied to each story.
- `raia/ui/gate.py` — an untouched draft is not re-validated against the
  schema, so a draft written under 1.0 stays approvable after the upgrade.
- Guide, `docs/TESTERS.md`, agent cards, `docs/schema/` and
  `docs/output-contract.md` regenerated or updated.

#### Tests

- `tests/test_contract.py` — the figures are the record's counts, every action
  appears once and in the group of its priority, a blocking finding leads the
  main issues, every deep-dive section has a conclusion, the document follows
  the screen's order, a record without a headline still reads and validates;
  a conflict opens exactly one decision, is not duplicated on re-finalising and
  disappears when a reviewer removes it; the paste-ready stories mark it.
- `tests/test_engines.py` — pasted criteria stay with their story, the team's
  ids are kept, duplicate ids are replaced, cards are selected per story,
  existing criteria are registered, a story without its capabilities is
  reported.
- `tests/test_ui.py` — the draft reads summary first then what to do, the deep
  dive is present; the demo project's stories open as cards; a story card can
  be added and removed.

#### Still open, by decision

- Conclusions are computed or lifted from the first sentence of a field; no
  second model call summarises the analysis.
- The record editor at the gate is unchanged apart from the headline; stories
  are still edited there through the extension JSON.

### 2026-09-24 — Recommend ethical requirements (branch `recommend-requirements`)

Decisions D30–D32.

#### What was wrong

- **TST-6** The Requirements Reviewer opened on a blank form with required
  questions the approved risk classification could already inform (who is
  affected, which principles are at stake). Testers without a written
  requirements list had nowhere to start.

#### What changed

- `raia/rationale/coverage.py` — `suggest_intake` proposes stakeholder groups
  and principles at stake from the approved classification's structured data
  (areas, data categories, autonomy, oversight, transparency triggers,
  obligations), with a reason per value; principles are proposed on specific
  facts, not all seven for any high-risk system. `relevant_controls` lists the
  controls the assigned obligations make relevant. `next_requirement` appends
  an adopted requirement in the team's own format with the id the parser will
  give it. `read_origin` compares what was suggested or adopted with the
  answers at run time; `run` now marks cells covered only by an adopted
  recommendation as *addressed by an adopted suggestion* and reports adopted
  requirements and pre-filled answers as findings.
- `raia/agents/requirements_reviewer.py` — `recommend()` computes the gaps the
  current answers leave (as a run would), retrieves from the agent's grounding
  sources, asks the model for at most five candidates and checks each in code:
  it must address a computed gap once, cite an excerpt retrieved for it and
  have a testable fit criterion, or it is dropped with the reason shown.
- `raia/agents/base.py` — `AgentSpec.suggest` hook; a draft's provenance
  carries `intake_origin`.
- `raia/validators.py` — `is_verifiable` and `resolve_citations`, shared by
  the requirement-quality check and the candidate check.
- `raia/projects.py` — `suggest_intake`, `recommend_requirements` (counts one
  run against the daily allowance) and `record_recommendation_decision`; events
  `intake_suggested`, `requirements_recommended`, `recommendation_adopted`,
  `recommendation_rejected`, pseudonymized on export like every event.
- `raia/ui/gate.py`, `views/stage.py` — a **Recommend ethical requirements**
  button; captions under pre-filled fields with the reason per value; the
  controls question annotated, never answered; a candidate panel with Adopt /
  Reject and editable text; a confirmation before running when pre-filled
  answers are unchanged.
- `raia/contract/render.py` — the Gap Analysis section states, computed, which
  inputs RAIA proposed and a person adopted.
- `raia/contract/mock.py` — mock candidates, so the flow runs offline.
- Guide, `docs/TESTERS.md` and the Requirements Reviewer agent card
  regenerated.

#### Tests

- `tests/test_engines.py` — only context questions are ever suggested, every
  value has a reason, a low-stakes tool gets no principle suggestion, adopted
  requirements get the next id and parse back, an adopted requirement closes a
  gap but is marked as such, edited and deleted adoptions are reported
  correctly, an origin record cannot mark controls as suggested, and the
  candidate check drops invented gaps, duplicates, unresolved citations and
  untestable fit criteria.
- `tests/test_ui.py` — section 5b: an answer the team gave is left alone, the
  controls are never ticked, nothing is added before adoption, adoption adds
  the next id, running is refused until pre-filled answers are confirmed, and
  the approved record, provenance and activity log all show what RAIA proposed.

#### Still open, by decision

- The suggestion rules and the candidate check are lexical and transparent, by
  design; whether candidates are *good* is for the panel to judge.
- Only the Requirements Reviewer recommends. The hook is generic; other agents
  can adopt it after the panel.

### 2026-09-23 — A Guide page for testers (branch `tester-feedback`)

Decision D29.

- **TST-5** Nothing in the app explained how to use it or its agents. The tester
  guide existed only as `docs/TESTERS.md`, in a repository testers never open.
- `raia/ui/guide.py` holds the guide: the menu, ten numbered steps (create a
  project; answer the Risk Classifier's questions; run and read the draft;
  approve or reject; continue through the stages; revise and re-check; use the
  results; work with a colleague; the assessment; your data and signing out),
  what each agent asks and needs approved first (built from the agent specs),
  the stage statuses, what to look for, what to try to break, what feedback
  helps, and what to do if something goes wrong.
- `views/guide.py` lays it out; `app.py` lists **Guide** second in the top
  menu; Home points newcomers to it until their first approval, and the pointer
  can be hidden.
- `docs/TESTERS.md` is now generated by `python -m raia.ui.guide`.
- `tests/test_ui.py` — the page renders every step and agent, has no emoji,
  `docs/TESTERS.md` matches the generator, and the Home pointer shows and hides.

### 2026-09-23 — The Risk Classifier asks what it needs to know (branch `tester-feedback`)

Decision D28.

#### What was wrong

- **TST-3** The first group of the Risk Classifier form was three free-text
  boxes — product brief, intended use, target users — each with a one-line
  tip. Every other group is a structured question the rule engine reads, so
  this was the one place a tester had to guess what to write and how much.
- **TST-4** Nothing asked how the AI works. That decides two things the screen
  was blind to: whether the product is an AI system at all (both regimes
  define one by its capacity to infer; rules written only by people may fall
  outside), and whether the transparency duties apply (a generative product
  whose transparency answer was *None* was screened as minimal risk).

#### What changed

- `raia/agents/risk_classifier.py` — *The product* now asks *What is the
  product?*, *What does the AI produce or decide?* (new), *Where, how and by
  whom will it be used?*, *Who uses it, and who is affected by its outputs?* and
  *What should it not be used for?* (new, optional), each with an example
  answer. A new group, *How the AI works*, asks the techniques used, where in
  the product the AI acts, and where the model comes from. Existing keys are
  kept, so saved answers and approved projects are unaffected.
- `raia/rationale/risk_screen.py` — reads the new answers: a rules-only product
  raises an open issue, pins both definitions and adds the `ai_scope` checklist
  item, while the tiers are computed as if it were in scope; generative output
  or direct interaction adds the matching transparency triggers when they were
  not selected, and says so; three inconsistencies are escalated (no trained
  model but a learning technique; general-purpose model provider but a third
  party's model used as-is; a deciding AI with a human-review autonomy answer).
  An intake saved before these questions existed screens exactly as before.
- `corpus/eu_ai_act.md`, `corpus/pl_2338_2023.md` — the scope sections now
  state each instrument's definition of an AI system, so the new issue is
  grounded in a retrievable, pinnable excerpt. The normative index rebuilds
  itself because the corpus version changed.
- `raia/pipeline.py` — the approved product brief carries the *How the AI
  works* answers, so later stages read them.
- The example scenario, the agent documentation (`raia/ui/agent_docs.py`,
  regenerated agent cards) and the README describe the new questions.

#### Tests

- `tests/test_engines.py` — rules-only flagged but not taken out of scope;
  implied triggers applied once and escalated; each inconsistency questioned;
  a legacy intake screens as before.
- `tests/test_ui.py` — the form shows the new questions and the approved brief
  carries the new answers.

#### Still open

- The two definition paragraphs are curated summaries like the rest of the
  corpus; check them against the official texts before the panel.

### 2026-09-23 — Sign out from the Account menu (branch `tester-feedback`)

Decision D27.

- **TST-2** Signing out meant opening Settings and scrolling to a *Session*
  section; the Account menu only listed Settings and Privacy & terms.
- `views/signout.py` clears the session and hands over to the identity
  provider's logout. `app.py` lists it as the last entry of the Account menu
  when sign-in is on; `raia/ui/routes.py` documents the route. The button in
  Settings is gone; the agreement page keeps its own, since it has no menu.
- `tests/test_ui.py` section 11 signs in as a Google identity (the auth layer
  is substituted in the test), checks the menu lists Sign out, opens it and
  checks the session is cleared and the provider logout called; section 10
  checks Settings no longer carries the button and developer mode lists none.

### 2026-09-23 — Pages redraw without a wait (branch `tester-feedback`)

Decision D26.

#### What was wrong

- **TST-1** Changing any answer on a stage page left the page blank or faded for
  seconds. Every change re-runs the page, and one re-run of a stage page issued
  26 SQL statements in 24 transactions. On PostgreSQL each of those cost about
  four network round trips — a liveness probe on checkout, BEGIN, the statement,
  COMMIT — so roughly a hundred round trips per changed answer. The causes:
  every file read was its own query (a stage's status checks each
  prerequisite, so the same files were read over and over); the same membership
  was looked up five times per run; the account was re-created (`sign_in`, a
  write) on every click; the graph thread was looked up twice; and the project
  page zipped the whole project, re-verifying the hash chain, on every redraw,
  twice.

#### What changed

- `raia/db.py` — a lone statement runs on an autocommit connection without
  BEGIN/COMMIT (it is already atomic); a pooled connection is probed only if it
  sat idle for more than 30 seconds, and idle connections are closed after four
  minutes, below the point where a managed database suspends. `Database.stats`
  counts statements and explicit transactions.
- `raia/storage.py` — `DatabaseRepository` reads the current version of every
  file, and every pending draft, in one query per repository object. A write to
  the project anywhere in the process invalidates the snapshot; history,
  chain verification and events are not cached.
- `raia/projects.py` — `ProjectService.request_scope()` remembers membership
  answers for one page run; methods that change projects or memberships run
  without the memo and drop it. `app.py` wraps each run in it.
- `app.py` — the account is created or refreshed once per browser session; later
  runs re-read it with one query (an accepted agreement or a deleted account is
  still seen on the next click). `RAIA_PROFILE=1` logs each run's duration and
  round trips.
- `raia/ui/gate.py` — the intake fields are a fragment: changing an answer
  redraws the form and saves it, not the whole page.
- `views/project.py`, `views/settings.py` — downloads are built when the button
  is pressed.

Measured on the demo project with the database backend, statements per redraw:
stage page 26 → 8, project page 62 → 14, Home 22 → 8, none of them in an
explicit transaction.

#### Tests

- `tests/test_ui.py` section 3b holds the stage, project and Home pages to a
  round-trip budget on each backend.
- The suite passes on the Git backend, the database backend on SQLite, and on
  PostgreSQL 16 (`tests/test_projects.py`, `tests/test_ui.py`).

#### Still open

- The graph checkpointer's own queries (one lookup per stage page on
  PostgreSQL) are not counted by `Database.stats`.
- Neon's scale-to-zero still makes the first request after an idle period slow;
  that is a hosting setting, not code.

### 2026-09-23 — A cut-off reply no longer wastes a stage (branch `contract-token-budget`)

#### What was wrong

- **OUT-7** Found on a live run of the Risk Classifier with a real model, on a
  high-risk employment product: the reply was cut off at the token limit part
  way through the fourth finding, so the record could not be parsed and the
  stage showed a fallback record. The agent had produced good analysis and all
  of it was thrown away. Three consequences followed from that single cause —
  no findings, no declared coverage, and no obligation notes — and the check
  text blamed "the RAIA record schema" and claimed a repair attempt that never
  happened, because truncation was explicitly excluded from the repair loop.
  The root cause was a budget too small for a record with fifteen obligation
  notes and several findings, and nothing in the contract bounded the length of
  what the model wrote.

#### What changed

- Truncation is now the one condition worth retrying: the reply comes back with
  a larger budget (`RAIA_LLM_MAX_TOKENS_CEILING`, default 32000) and an
  instruction to send the whole record compactly. The truncated text is not
  resent, only noted, so the retry is not paid for twice.
- `RAIA_LLM_MAX_TOKENS` default raised from 8192 to 16384;
  `llm.get_chat_model` and `invoke_chat` take a per-call budget, so a retry can
  have more room without changing what the rest of the session reports.
- Every free-text field in the record now has a `maxLength`, and the contract
  asks for at most three sentences per field, one or two per obligation note,
  and for obligations met by the same work to be grouped. A record that does
  not fit one reply is a record nobody reads at the gate either.
- The fallback record and the contract check now say whether the reply was cut
  off or malformed, name the limit it hit and the number of retries that really
  ran, and point at the setting to change. Provenance records the budget the
  approved draft was written with.

#### Tests

- `tests/smoke_test.py` — section 17b reproduces the live failure (a reply
  halved and marked `max_tokens`): the retry gets a larger budget, the record
  comes back complete, and provenance records the budget. A reply that keeps
  being cut off yields a fallback record that says so.

#### Still open

- The live quality of the analyses is still unmeasured beyond this one run; the
  consistency script needs a real provider to mean anything.
### 2026-09-17 — One standard record for every agent, on branch `output-contract`

Decisions D21–D25. New finding prefix **OUT-** (output consistency).

#### What was wrong

- **OUT-1** Inside the required headings everything was free prose. Nothing
  said what a recommendation must contain, so owners, deadlines and
  verification appeared in one run and not the next, and two projects could not
  be compared.
- **OUT-2** Each agent used its own vocabulary for the same things
  (*Recommendations for the Team*, *Recommended Actions*, *Upcoming Ethical
  Checkpoints*), with no shared fields for risk, response, owner or priority.
- **OUT-3** How serious a finding was depended on the model's tone everywhere
  except the Drift Monitor.
- **OUT-4** Structure was recovered from prose with regular expressions (the
  machine block, acceptance-criterion ids, open-issue bullets), which is where
  run-to-run drift entered the blackboard.
- **OUT-5** Open issues were plain strings: no type, no deciding role, no
  blocking flag.
- **OUT-6** A reviewer's edit at the gate was free text, so an approved artifact
  could leave any structure the draft had.

#### What changed

- `raia/contract/` — the RAIA record (`raia-record/1.0`): closed vocabularies
  from the normative sources (`vocab.py`), the likelihood × magnitude matrix and
  priority floors (`rubric.py`), one schema per agent (`schema.py`), the
  contract as shown to the model (`prompt.py`), parse → bounded repair →
  finalise → fallback (`assemble.py`), the one rendered layout (`render.py`),
  record checks (`checks.py`), the project action plan (`actions.py`), and
  generators for `docs/schema/` and `docs/agents/`.
- Agent extensions follow their sources: legal screens, tier justifications,
  obligation notes, oversight, rights and impact assessments (EU AI Act,
  PL 2338/2023); context of use, direct and indirect stakeholders, value
  register, gap analysis, ethical value requirements with fit criteria and
  verification method, and an impact assessment (IEEE 7000, Microsoft RAI
  Standard v2 A1); ECCOLA cards with their discussion, acceptance criteria in
  the verifiable-requirement pattern, and a sprint ethics log; audit items,
  accountability log and checkpoints (Microsoft RAI Standard v2 accountability,
  NIST AI RMF GOVERN); alerts, representativeness, sample adequacy and a
  response plan with deactivation criteria and community feedback (NIST AI RMF
  MEASURE and MANAGE).
- Rule engines raise typed issues (`RationaleResult.raise_issue`); code carries
  them into every record, opens an issue for every declared disagreement and
  every accepted risk, restores an upgraded audit verdict or a restated drift
  severity and reports it, and raises the overall status where required.
- `raia/agents/base.py` — the turn now parses and repairs the record
  (`RAIA_CONTRACT_REPAIRS`, default 1), finalises and renders it, and runs the
  record checks beside the existing validators. The sidecar carries the whole
  approved record; downstream engines read requirement wording and criteria
  from it instead of from prose.
- `raia/pipeline.py` — approval accepts an edited record, re-finalises,
  re-renders and re-validates it; free-text edits are refused. Typed issues
  reach the register.
- Gate: a structured record editor replaces the Markdown text box. Project
  page: an **Action plan** tab with priority/owner/stage filters and CSV/JSON
  export; typed issues shown with their deciding role and blocking flag. The
  project download includes the action plan.
- The mock model builds a conforming record from machine-readable contract
  hints, exercising every field offline.
- Docs: `docs/output-contract.md` (the standard), `docs/agents/*.md` (generated
  agent cards), `docs/schema/*.schema.json`, `docs/templates/` (agent card,
  project-log entry); README, architecture and tester guide updated.

#### Tests

- `tests/test_contract.py` — vocabularies occur in the corpus; the matrix is
  monotonic and the floors apply; parsing, repair prompt and fallback;
  finalisation (ids, priorities, carried and code-opened issues, evidence
  discipline, status floor, idempotence); the layout and the model-facing
  schema; published schemas and agent cards are current; the action plan.
- `tests/smoke_test.py` — every approved artifact carries a record and follows
  the layout; the register is typed; the action plan and export; a free-text
  edit is refused and a field edit recomputes priority; an invalid reply is
  repaired, and one that stays invalid yields a fallback record with a failed
  check.
- `tests/test_ui.py` — the gate shows the record editor and the standard
  layout; the project page has the action plan and its export.
- `tests/consistency_check.py` — run-to-run agreement of records. With the mock
  model it is 1.0 by construction; it is meant for a live run.

#### Still open, by decision

- Not merged or pushed (D25). A live run with a real API key is needed to see
  whether the model fills the record well and to measure consistency.
- The magnitude and likelihood levels, the matrix and the floors are the
  project's operationalisation; they are documented as such and should be
  reviewed by the panel.
### 2026-09-17 — Models that reject a temperature

- **DEP-T1** A live run on a newer model failed with `400 invalid_request_error:
  temperature is deprecated for this model`. RAIA always sent `temperature=0.2`.
- `RAIA_LLM_TEMPERATURE` now accepts `none` (or empty) to omit the parameter.
- `raia.llm.invoke_chat` recognises a temperature rejection, retries once without
  it, and stops sending it for the rest of the process; provenance then records
  `temperature: null`, so artifacts state what was actually sent.
- Default model id updated to `claude-sonnet-5`.
- Test: `tests/test_engines.py` (models that reject a temperature).

### 2026-09-17 — Interface rebuilt as separate pages on branch `ui-revamp`

Decisions D15–D20.

#### What was wrong

- **UX-R1** One page with a sidebar radio did everything: project switching,
  the five stages, open issues, audit trail, people, ratings and account. There
  was no overview across projects and no way to link to a stage.
- **UX-R2** Emoji carried status and navigation (✅ 🧑‍⚖️ ▶️ 🔒), rendering
  inconsistently and without text labels.
- **UX-R3** Re-running an approved stage silently left every stage built on it
  approved against a version that no longer existed.
- **EVAL-R1** The rating form asked usefulness, ease and trust per stage plus
  four overall items; none mapped to the evaluation plan's five dimensions.
- **LEGAL-R1** The privacy notice was only visible after signing in; Google's
  consent screen needs a public policy URL.
- **UX-R4** Form answers disappeared from the screen after visiting another
  page and returning (Streamlit discards state of widgets not drawn in a run).

#### What changed

- `app.py` is now only the entry point: sign-in, agreement acceptance and the
  page registry (`st.navigation`, top position). Pages live in `views/`; the
  page map is documented in `raia/ui/routes.py`.
- `raia/ui/`: `theme.css` (design tokens and components, targeting stable
  `data-testid` selectors), `theme.py` (icons, status and risk vocabulary),
  `components.py` (page header, stat tiles, badges, stage tracker, empty
  states), `gate.py` (intake form and approval gate, moved from `app.py`),
  `agent_docs.py`, `assessment.py`, `legal.py`, `state.py`.
- `.streamlit/config.toml`: Inter typography, light and dark palettes, radii,
  borders. Streamlit pinned to 1.63.x because the CSS layer depends on it.
- **Home** — attention list (drafts at the gate, stages needing review), stat
  tiles, project table with risk level, progress, next step and role.
- **Project** — primary next action, stage tracker, tabs for Documents, Open
  issues, Activity, People and settings.
- **Stage** — read the approved version, revise it with the impact shown first,
  re-confirm a flagged stage, or run and review; the gate itself is unchanged.
- **Agents** — interactive architecture diagram (HTML/CSS/JS) and per-agent
  documentation read from each `AgentSpec`.
- **Assessment** — consent, optional profile, five required Likert items,
  optional per-stage items, open questions, save draft (UX-R4, EVAL-R1).
- **Settings** — profile, legal documents, download my data, sign out, delete
  account. **Privacy & terms** is public (LEGAL-R1).
- `raia/lineage.py` — stage dependencies derived from `upstream_keys`, and the
  derived *Needs review* status (UX-R3). `ProjectService` gains
  `revision_impact`, `reconfirm_stage`, assessment drafts and
  `my_data_export`; `stage_summary` adds stale stages and the risk label.
- Events on the database backend carry microsecond timestamps so an approval
  and a re-confirmation in the same second keep their order.
- Automated-check summaries and the sanitization notice inside artifacts use
  words instead of emoji.

#### Invariants added to the tests

- Re-approving a stage flags exactly its approved dependents and **re-runs
  nothing** (no draft appears at any downstream gate).
- A revision waiting at its gate flags nothing: the approved version is still
  in force.
- Only a flagged stage can be re-confirmed; re-confirmation is attributed and
  names its cause; a non-member cannot do it.
- Assessment drafts never reach the research export.
- The legal page opens without signing in; no page shows emoji.

### 2026-09-16 — Users, projects and durable storage on branch `projects`

Decisions D9–D14.

#### What was wrong

- **UX-P1** The unit of work was the browser session: `session_project()` built a
  throwaway project from a `?s=` URL parameter. Nobody could return to work,
  hold two projects, or share one.
- **SEC-P1** That URL parameter was the only access control — anyone with the
  link opened the workspace.
- **SEC-P2** Drafts and form answers were keyed by agent in `st.session_state`,
  not by project, and form answers were never stored server-side.
- **ACC-P1** The approver at every gate was a typed name.
- **DEP-P1** The hosted filesystem and the in-memory checkpointer lose all data
  on redeploy.

#### What changed

- `raia/auth.py` — Google sign-in through `st.login`; a `dev` identity for
  laptops and tests; fails closed on a database-backed deployment without
  sign-in.
- `raia/db.py` — one small SQL layer over SQLite (local) and PostgreSQL
  (hosted); schema created on start.
- `raia/repository.py` — split into `BaseRepository` (all blackboard behaviour)
  and the Git backend; `raia/storage.py` adds `DatabaseRepository`
  (append-only, hash-chained, `verify_history()`), backend selection and the
  PostgreSQL graph checkpointer.
- `raia/projects.py` — users, projects, memberships, invitations by email,
  roles, second-approver rule, derived stage summary, daily model-call
  allowance, experience ratings, pseudonymized research export, account and
  project deletion. Every operation authorized in one place.
- `raia/pipeline.py` — runs carry the actor; drafts record who ran them and the
  inputs used; the human-authored product brief is now committed inside the
  classification's approval node instead of by the UI afterwards; approver id
  and runner id land in provenance and events.
- `app.py` — sign-in and consent pages; *My projects* (invitations, create,
  demo project, progress cards); project switcher; project-scoped widget and
  session keys; answers autosaved to the project; navigation by stable page
  ids (approving a stage no longer resets the sidebar selection); *People &
  settings*; audit trail shows the integrity check and attributes activity;
  per-stage rating widget removed; highlighted *⭐ Rate your experience* page
  rating every stage in one form; *Account & privacy* with account deletion;
  admin-only research data page.
- `raia/export.py` — project export with integrity statement, hash chain and
  pseudonymized events.

#### Tests

- `tests/smoke_test.py` and `tests/test_engines.py` pass unchanged.
- `tests/test_projects.py` (new) — isolation for eleven operations, a foreign
  project indistinguishable from a missing one, independence of two projects at
  different stages, identity-bound approvals (a forged approver name is
  ignored), invitations (single-use, addressee-only), reviewer restrictions,
  last-owner guard, second approver including after a restore, durability
  across a simulated restart, tamper detection on content and on messages,
  usage allowance, ratings, no identity leaks in research or project exports,
  leaving and deleting, fail-closed sign-in configuration. Run on three
  configurations: Git + SQLite, database store on SQLite, and PostgreSQL 16
  (where the paused graph thread itself survives the restart).
- `tests/test_ui.py` (new) — headless walkthrough: consent, demo project, run
  and approve, second project with no bleed-through, switching, invitation,
  whole-experience rating, audit trail attribution.

### 2026-09-13 — Hardening pass on branch `hardening`

The whole of P0 plus the depth work from P1, implemented together because the
panel evaluates this build (decision D1). Grouped by what changed, with the
finding IDs each item closes.

#### Every agent now runs a decision procedure (D2, D7 — closes DEP-3)

New package `raia/rationale/`, one engine per agent. Each computes what is
enumerable, declares the norm excerpts its decision depends on, and publishes
the checklist the output must account for.

| Engine | What it computes |
|---|---|
| `risk_screen.py` | Prohibited-practice screen and high-risk area match for both regimes; narrow-task exemption handling; role-dependent obligation assembly from a table. |
| `coverage.py` | Obligation × principle coverage matrix against the stated requirements and declared controls; the gap list is derived; requirement identifiers are assigned by the engine. |
| `story_map.py` | ECCOLA card selection from risk tier, data categories and sprint capabilities, each card recording why it applies; the story register as a counted invariant. |
| `traceability.py` | Evidence matching against the approved register; anything with no trace is NOT VERIFIED before the model is asked anything. |
| `drift.py` | Thresholds parsed out of the approved artifacts, breach detection, trend, representativeness shift, and sample adequacy per group. |
| `principles.py` | The seven adopted Responsible AI principles as a structure the code enumerates (closes DEP-6). |

Where an engine and the agent disagree, the agent must declare it and the
disagreement becomes an open issue (D8). It is never averaged.

#### Structured intake (closes UX-1, UX-2, UX-3, UX-7, UX-8, DEP-4)

- New `raia/fields.py`: typed fields with `select`, `multiselect`, `boolean`,
  `number`, `csv` and `file` kinds, required rules, grouped sections and
  conditional visibility. One renderer in `app.py` honours all of it.
- The Risk Classifier now asks the eighteen questions that actually decide a
  classification, instead of inferring them from prose. Option vocabularies
  live next to the rule that reads them, so the coupling is greppable — the
  rule that no field ships unless code consumes it.
- File upload on the telemetry and document inputs, with the uploaded text
  sanitized on the same path as pasted text.
- Required fields are enforced before a run (`BaseAgent.missing_inputs`).
- Retrieval queries are built from the computed verdict and matched areas
  rather than the first 400 characters of pasted prose.
- The product brief is now committed at the moment the classification is
  approved, under the approver's name and labelled as human-authored input,
  instead of appearing before any review.

#### The approval gate shows its evidence (closes UX-4, UX-5, UX-6, UX-10)

- The gate has four tabs: rendered draft, editable draft, **the excerpts that
  were actually retrieved**, and **everything the rule engine computed**.
  Pinned excerpts are marked with the reason they were required; curated
  summaries are labelled as not being the official text.
- Automated check results are shown above the draft, colour-coded, with the
  standing caveat that checks inform and never block.
- Approval requires a name. Rejection requires a reason code from a fixed list
  plus free text; both are recorded as events.
- A per-stage usefulness and usability rating appears once a stage is approved.
- **Export this session** produces one zip: artifacts, structured sidecars,
  commit history and evaluation events.
- Restart recovery: an in-review draft is written to disk, and if the process
  restarts the review is re-entered through the graph so it stops at the
  approval gate again. Nothing is persisted that a human did not approve.

#### Reliability (closes REL-1, REL-2, REL-3, REL-4, REL-5, REL-6, REL-7)

- New `raia/validators.py`. Citations are matched against the excerpts actually
  retrieved for that run; required sections, declared coverage, truncation,
  verdict reconciliation, engine-raised conflicts, upstream traceability,
  invented identifiers, unverifiable requirements, upgraded verdicts and
  invented metric values are all checked deterministically.
- The **Open Issues register is wired**: `append_open_issues` is called on
  every approval, from both the engine's conflicts and the draft's own Open
  Issues section, with de-duplication, statuses (open / accepted / resolved)
  and an arbitration page in the UI.
- Output contract: each agent declares required sections and a machine-readable
  block; `max_tokens` raised to 8192 and the provider's stop reason is checked,
  so truncation is detected instead of shipping a draft that merely looks
  finished.
- New `raia/provenance.py`: model, temperature, corpus version, the id of every
  excerpt in the prompt, a prompt hash, which attempt was approved, whether the
  human edited it, the rejection history and the check results — in the
  artifact header and in the JSON sidecar.
- Sanitization extended to Portuguese patterns and to the artifact write path,
  which is the text every downstream prompt inherits. The limits of regex
  detection are now stated in the code and the docs rather than implied.
- Transient provider failures are retried with backoff in a single `invoke_chat`
  call site; nothing else is retried.

#### Retrieval (closes DEP-1, partially DEP-2)

- Decision procedures pin the sections they depend on; pinned excerpts are
  fetched by exact metadata match and merged ahead of similarity results, so
  the passage that decides a classification can no longer be dropped by a
  similarity score. The smoke test fails if any pin stops resolving.
- `RAIA_RAG_TOP_K` raised from 6 to 12, and every excerpt now carries a stable
  id recorded in provenance.
- Sources whose corpus text is a curated summary are listed in
  `config.DERIVED_SOURCES` and labelled as such in the prompt and at the gate.
  Per decision D3, ingesting the official legal texts stays scheduled for after
  the panel; this is the honest interim statement of the limitation.

#### The blackboard holds structure (root cause, section 2)

Every artifact is written twice in the same commit: the Markdown a person reads
and a JSON sidecar the next agent's decision procedure consumes. Nothing
downstream parses prose to recover a value any more — the coverage matrix, the
traceability register and the threshold checks all read the sidecar.

#### Tests

- `tests/test_engines.py` — deterministic unit checks for all five engines, the
  validators, the sanitizer and the principles registry.
- `tests/smoke_test.py` — rewritten: ingestion, pin resolution, pinned
  retrieval, stage gates, required inputs, all five agents end to end,
  rejection loop, provenance, sidecars, cross-agent structure flow, the open
  issues register, restart recovery, the export bundle, and a direct assertion
  that a fabricated citation is detected. It asserts the persistence invariant
  three times, including on the recovery path.
- The mock model was made a proper test double: it reads the output contract
  from the prompt and produces a conforming document citing a real excerpt, so
  the whole chain is exercisable offline. Everything runs with
  `RAIA_LLM_PROVIDER=mock RAIA_FAKE_EMBED=1 python tests/smoke_test.py`.
- The UI itself was exercised headlessly with Streamlit's app-test harness: the
  full five-stage walkthrough, including the empty-form refusal, the
  approver-name gate and the open-issues page.
- The pushed branch was verified independently: cloned from GitHub into a clean
  environment, installed from `requirements.txt` alone, and run end to end. This
  is what surfaced defect 3 below, and it also confirms no needed file was
  accidentally left untracked.

#### Two defects the new tests found in the new code

Recorded because a log that only lists successes is not worth keeping.

1. `check_requirement_quality` accepted "the system shall be fair" as
   verifiable, because `shall` was in the list of measurable tokens and the
   requirement's own identifier (`EVR-1`) supplied the digit. Both were wrong:
   `shall` and `must` are the modal verb of every requirement ever written, and
   an identifier is not evidence of measurability. Fixed.
2. Principle keyword matching was plain substring matching, so `log` matched
   `catalog`. Anchored to word boundaries.
3. **A stale or half-written vector index was trusted.** Found by cloning the
   pushed branch into a clean environment and running it from scratch: an
   ingest that fails part-way leaves a collection that *exists*, so the
   self-bootstrap skipped rebuilding it, and the app then failed at the first
   retrieval with "collection not found" — permanently, until someone deleted
   `.chroma` by hand. On a hosted deployment that is a dead app with a
   confusing error, and it would have been triggered by any interrupted first
   start or by a change to `RAIA_FAKE_EMBED` between deploys. The collection is
   now stamped with the corpus version, the embedding function and the exact
   chunk count it should hold, and any mismatch causes a rebuild instead of a
   failure. Covered by a new smoke-test section.

#### Still open, by decision

- Official legal texts in the corpus (DEP-2) — scheduled after the panel (D3).
- Jira / Confluence MCP connectors and least-privilege tool permissions — named
  as future work, not built.
- Interface stays English (D5).

<!-- CHANGELOG:END -->
