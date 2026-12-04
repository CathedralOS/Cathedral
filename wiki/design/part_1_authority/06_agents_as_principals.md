# Chapter 06: Agents as Principals

The accepted [input channels](../../spec/human_surface/input_channels.md) and
[focus routes](../../spec/human_surface/focus_routes.md) supersede any mandatory
agent-seat coupling below. An agent may register its own authorized focus group;
a labeled cursor alone grants no input or selection authority. Cursor attribution
and presentation details remain design proposals.

> Autonomous software that acts for the user is a principal like any other: it holds a scoped, leased, revocable bundle of capabilities, and every action it takes is in the authority graph. The OS owns none of the AI; it governs the authority.

## The Legacy Model

Mainstream OSes have no concept of an autonomous agent. An "AI assistant" runs as a normal app, stuck between two bad extremes: full ambient user authority, or a narrow app sandbox unable to work across apps. Neither models delegated, scoped, time-bounded authority. Because agents consume untrusted input (web pages, emails, tool outputs), giving an agent broad power creates a steerable confused deputy. Prompt injection is not just a filtering problem — it is an OS authority problem.

## The Cathedral Model

Cathedral owns none of the AI. Inference runtimes and weights are ordinary userspace libraries, like networking ([[networking]]) or typed IPC ([[ipc_and_service_invocation]]); NPUs and GPUs are shared devices managed by drivers and the scheduler ([[driver_model]], [[scheduler_and_resources]]). There is no kernel "AI subsystem" — models are tools agents run.

Cathedral owns the authority of whatever acts:

- **An agent is a principal** ([[identity_and_principals]]). It receives a narrow, ideally leased subset of the user's capabilities ([[capability_lifecycle]]). Every action lands in the authority graph ([[capability_model]]) and event log ([[audit_compliance_provenance]]), making "What did the agent do, under whose authority, and why" a direct query.
- **Least authority contains prompt injection.** An agent can abuse only what it holds. Handing it one file via a picker ([[human_permission_ux]]) instead of ambient disk access means hostile text in its context has no other capability to exploit. Input filtering helps; tight authority bounds the blast radius.
- **Context is purpose-scoped data.** Reading files, contacts, or messages for context uses purpose-scoped capabilities ([[data_model_and_privacy]]) — e.g., "This agent may read these contacts for the purpose of drafting this reply" — instead of ambient scraping.
- **Human gestures mint high-authority actions.** Spending money, sending messages, or deleting data requires an action-confirm (WYSIWYS) gesture ([[human_permission_ux]]) outside the agent's reach.
- **Credentials stay sealed as operation-capabilities.** Agents receive `Capability<Use…>`, never raw keys or tokens ([[secrets_and_keys]]). A hijacked agent can misuse the attenuated operation (GET-only, one host, rate-capped), but cannot exfiltrate bytes it never held — strictly stronger than taint labels. For richer workflows, [code-shipping capability](../../speculation/code_shipping_capability.md) explores running verified code next to the credential.

### The decided mechanism

Splitting the model (a pure tool with no identity or authority, running on a budgeted accelerator) from the **agent** (the principal holding capabilities) makes "Prompt injection is an authority problem, not a model problem" structural. Even a fully adversarial model does nothing on its own; every action goes through the agent's checked capabilities, and sub-agents receive only attenuations.

Least authority contains injection rather than eliminating it: a steered agent can still abuse its standing grants. Keep standing authority tiny (leased, volume-capped, monitored) and keep irreversible minting outside the agent on the human's action-confirm path ([[human_permission_ux]]). So the answer to "can least authority fully contain injection?" is no — the goal is containment, not perfection.

The "dangerous sequence" problem (1,000 safe read-sends = exfiltration; 100 approved charges = drained account) is ordinary authority abuse, not agent-specific, and uses [[security_policy_and_sandboxing]]:

- **Containment.** Scope reads and egress so sequences cannot reach real harm.
- **Aggregate task-calibrated budgets.** Cap totals (≤$X per session, ≤N files per hour) so overruns flag anomalies.
- **Plan review for irreversible batches.** Approve the aggregate plan once (output-commit).
- **LLM-advised anomaly monitoring.**

Assuming worst-case steerable intent changes nothing about the mechanism.

Multi-principal collusion (A holds secrets, B holds egress, A pipes bytes to B) is bounded at the Matrix boundary, not per agent: a Matrix that never holds real-sensitive ∧ real-egress leaks nothing regardless of internal collusion. Within a proven graph, reach-ceiling composition proves cross-component flows safe directly ([[security_policy_and_sandboxing]]).

An agent acts as a seated principal without raw input control. Because "The user" is whoever holds input ([[identity_and_principals]], [[windowing_and_compositor]]), giving an agent raw mouse and keyboard makes it the user. Instead, an agent uses its own labeled virtual seat — concurrent, visible, and revocable — while the hardware-rooted **OS key** reclaims physical input exclusively and severs the agent. Any consent gate bound to the OS-attested physical seat is provably human-only.

## Concerns & Design Space

The [pointer lease proposal](../../proposals/0001_input_and_pointer_leases.md) explores agent cursors with scoped motion and action rights without automatic keyboard focus, potentially loosening the seat coupling above.

- **Agent identity and lifecycle.** Each agent has a birth, task, and death; its bundle reclaims on exit or lease expiry.
- **Bundle scoping.** Zero ambient authority; tasks widen access only via attenuated grants.
- **Sub-agents and delegation.** Spawned helpers receive strictly attenuated slices recorded in the graph.
- **Untrusted tool output.** Tool results inform next steps without ever escalating authority.
- **Human-in-the-loop cost.** Balance unspoofable trusted-path confirmations ([[windowing_and_compositor]]) against prompt fatigue.
- **Provenance of outputs.** Record which model, version, and inputs produced each action ([[audit_compliance_provenance]]).
- **Inference as a metered resource.** Budget and account NPU/GPU inference like any compute resource ([[scheduler_and_resources]]).

## Key Questions

- What authority does an agent hold by default? None ambient; everything delegated.
- How is "the user approved this action" expressed as a capability mint rather than a dismissible prompt?
- How do we bound an agent composing many benign tool calls into a harmful sequence?
- Is a model ever a principal, or always a tool invoked by an agent principal?

## Omega Leverage

- Value capabilities carry the agent's attenuable, leasable, revocable bundle ([Omega Chapter 19: Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Authority-flow reports and reach ceilings bound what an agent can touch regardless of model output.
- The audit graph attributes every agent action automatically.
- Omega may still need purpose-tagged authority to enforce (not just record) "read for this purpose" ([[data_model_and_privacy]]).

## Open Questions

- How much residual risk remains whenever an agent holds any standing authority?
- How do we present an agent's active authority clearly enough for informed human consent (the legibility problem)?
- Where is the per-task line between useful autonomy and safe bounds?

## Related
- [[capability_model]] — the agent's actions are edges in the authority graph.
- [[identity_and_principals]] — an agent is a principal type.
- [[capability_lifecycle]] — leased, attenuated, revocable agent authority.
- [[data_model_and_privacy]] — context as purpose-scoped data.
- [[human_permission_ux]] — high-authority actions minted by a human gesture.
- [[audit_compliance_provenance]] — every agent action recorded and attributable.
- [[scheduler_and_resources]] — the accelerator as a budgeted resource; inference is scheduled.
