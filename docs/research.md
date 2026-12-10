# Agent teams and software factories

Research date: December 8, 2026.

## Executive decision

A swarm is a coordination pattern, not a complete delivery system.
A software factory combines agents with an executable delivery process.
The reusable part is the process contract, not one model, prompt, or cloud.
This bootstrap therefore separates project commands, role prompts, harness adapters, and delivery gates.

Copilot is the default adapter.
Squad remains an optional team interface.
Neither product is a dependency of the portable core.
Python is the implementation language of the core, not a restriction on application languages.
Azure remains a deployment example, not a mandatory target.

## Definitions

| Term | Precise meaning | What the term does not guarantee |
|---|---|---|
| Agent loop | One model uses tools, observes results, and repeats against an objective. | Correct results, durable state, or bounded cost. |
| Harness | The environment around the loop, with tools, permissions, context, and execution controls. | A complete software lifecycle. |
| Agent swarm | Multiple agents coordinate through delegation, handoffs, shared state, or parallel tasks. | Parallel execution, independent verification, or useful specialization. |
| Agent team | Named specialist roles with explicit responsibilities and handoffs. | Separate models or actual process isolation. |
| Software factory | A repeatable path from work intake to verified delivery, with agent execution and deterministic controls. | Full autonomy, universal compatibility, or zero human decisions. |
| Dark loop | A bounded unattended step with an observable exit condition. | A complete unattended organization. |
| Dark factory | An ambitious model with little or no human intervention across delivery. | Evidence that the model works for every product or team. |

This report uses "factory" for a delivery architecture, not a product category with one standard definition.
The historical term predates AI by decades.
The current products implement different subsets of the architecture.

## The supplied materials

### The Pragmatic Engineer

[What is a software factory?](https://newsletter.pragmaticengineer.com/p/what-is-a-software-factory), Gergely Orosz, December 8, 2026.

The public portion traces earlier factory attempts and the current rise of agent-based developer tools.
It distinguishes useful unattended loops from claims about complete autonomous factories.
It also describes systems at OpenAI, Ramp, Stripe, and other companies.
The visible contents favor good engineering and selective automation over a universal factory prescription.

Access limit: the public article stops at the start of section 4.
Sections 4 through 7 remain behind the subscription boundary.
This report does not claim access to their full text.

### Lauren Tan's talk

[All Code Is Slop (Except Mine)](https://www.youtube.com/watch?v=O_zcc6Xl12g), AI Engineer channel, Lauren Tan.
[Accessible transcript](https://www.longcut.ai/v/all-code-is-slop-except-mine-lauren-tan-spacexsi-O_zcc6Xl12g).

The talk places architecture, static constraints, and executable verification before prose instructions.
Tan describes custom lint rules, API constraints, runtime tools, property-based tests, and selective formal methods.
She presents stronger verification as a prerequisite for greater autonomy.
She also describes release-driven application exercises that generate repair PRs.

The transcript reports about 3,000 personal PRs and 11,000 team PRs in a month.
It also reports a revert rate near 0.5%.
These are speaker-reported figures, not independent measurements or normalized productivity comparisons.
PR volume does not establish feature value, defect rates, or cost effectiveness.

Access limit: YouTube metadata establishes the title and channel.
The content analysis uses a third-party transcript.
The transcript contains repeated phrases and apparent product-name transcription errors.
This report does not treat the transcript as an exact audiovisual record.

### OpenAI Swarm

[Official repository](https://github.com/openai/swarm).

Swarm provides lightweight agents, tools, context variables, and conversation handoffs.
Its README labels it experimental and educational.
It is stateless between calls unless the caller preserves state.
A handoff selects the next active agent, not necessarily a concurrent worker.

The README explicitly directs production users to the OpenAI Agents SDK.
Swarm is therefore a useful design reference, not the selected dependency.

### OpenAI Agents SDK

[Official Python repository](https://github.com/openai/openai-agents-python).
[Sandbox client documentation](https://openai.github.io/openai-agents-python/sandbox/clients/).

The SDK provides agents, tools, handoffs, sessions, guardrails, traces, and sandbox integrations.
It also supports agent-as-tool composition and human decisions within a run.
It replaces the educational Swarm implementation.
It does not, by itself, define the project's tests, release policy, work queue, or acceptance contract.

The current documentation includes Docker and hosted sandbox clients.
Its Unix-local client is not a universal security boundary.
The README directs Windows users to Docker or a hosted sandbox for sandbox agents.
A custom SDK adapter can satisfy this bootstrap's command contract without a core dependency.
This version does not claim a tested SDK integration.

## Existing options

| Option | Best use | Important limit | Decision for this bootstrap |
|---|---|---|---|
| [Copilot CLI](https://docs.github.com/en/copilot/concepts/agents/about-copilot-cli) | An existing developer harness with tools and model access. | Local state, entitlements, tool approvals, and model availability remain external prerequisites. | Default command adapter. |
| [GitHub Squad](https://github.com/github/squad) | Persistent specialist teams and repository-based team context. | Another orchestration layer can duplicate the factory's workers. | Optional outer team interface, not a nested worker team. |
| [GitHub Agent HQ](https://github.blog/news-insights/company-news/welcome-home-agents/) | A GitHub-centered control surface for multiple agent products. | A management interface does not define project acceptance or a portable release contract. | Useful interface, not the portable core. |
| [GitHub Agentic Workflows](https://github.com/github/gh-aw) | Event-driven repository agents through GitHub Actions. | GitHub-specific compilation, engine credentials, hosted permissions, and cost controls require setup. | Optional hosted extension, not a core dependency. |
| [GitHub Spec Kit](https://github.com/github/spec-kit) | Structured specifications, tasks, and reusable agent processes. | A specification process does not replace execution isolation or delivery gates. | Useful optional intake method. |
| [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | Custom code-level agent composition with tools and traces. | A team must still build repository and release integrations. | Adapter option for future requirements. |
| [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) | Explicit agent workflows in .NET and Python. | Framework adoption adds application code and runtime dependencies. | Strong alternative for a hosted Azure-oriented control plane. |
| [LangGraph](https://github.com/langchain-ai/langgraph) | Stateful graphs, durable execution, checkpoints, and interrupts. | A low-level graph library is not a ready-made software factory. | Consider when durable distributed execution becomes necessary. |
| [CrewAI](https://github.com/crewAIInc/crewAI) | Role-based crews and event-driven flows. | Commercial control-plane capabilities differ from the open-source framework. | Viable for business workflows, unnecessary for this first core. |
| [OpenHands](https://github.com/OpenHands/OpenHands) | A self-hosted control center with multiple agent backends. | A larger deployment and isolation surface exceeds a small repository bootstrap. | Consider for an always-on service rather than a copied template. |
| [Gas Town](https://github.com/steveyegge/gastown) | Persistent multi-project agent coordination, work state, supervisors, and merge queues. | Its larger runtime and operational model exceed a small copied bootstrap. | Consider for a dedicated multi-project agent service. |
| [OpenAI Symphony](https://github.com/openai/symphony) | Work-item-driven isolated implementation runs with a reusable specification. | Its README labels the reference implementation an engineering preview for trusted environments. | Closely related architecture, not a mandatory dependency. |
| [Superpowers](https://github.com/obra/superpowers) | Reusable development skills with design, tests, and subagent review across several harnesses. | A methodology plugin depends on each harness and does not replace external delivery enforcement. | Optional process input, not a second controller. |
| Commercial factories | Managed orchestration, environments, and integrations. | Contracts, credentials, price, retention, and project adaptation vary. | Compare with measured task outcomes before procurement. |

Agent HQ's [original announcement](https://github.blog/news-insights/company-news/welcome-home-agents/) dates to October 28, 2025.
It describes a shared interface, agent choice, controls, and platform integrations.
That announcement includes future plans, not proof that every listed integration was available at publication.

Copilot's native fleet mode already delegates independent tasks.
It is useful within an interactive session.
The factory does not enable fleet inside each worker because that multiplies orchestration and cost.
The factory owns cross-task dependencies, integration, gates, and candidate publication instead.

### Current release evidence

GitHub's release API reported Squad `v2.0.0`, published November 19, 2026.
The npm registry reported `@bradygaster/squad-cli` version `2.0.0` and Node.js `>=22.5.0`.
GitHub's release API reported `gh-aw` `v1.4.8`, published December 5, 2026.
These observations describe the research date, not future compatibility.
Squad's development documentation pins a different gh-aw revision for its hosted package.
The latest releases of two projects do not establish compatibility between them.

The implementation host reported Copilot CLI `1.0.124-0`.
The session's built-in help described `1.0.123-2`.
The installed executable's help also confirmed the preset flags.
This report does not infer a hosted product's release status from an old announcement.
The public npm registry reported Copilot `1.0.119-0`.
The optional CI lane pins that available package rather than the host's internal build.

## Factory examples and useful evidence

### Peli's Agent Factory

[Original article](https://github.github.com/gh-aw/blog/2026-01-12-welcome-to-pelis-agent-factory/), January 12, 2026.

The current page describes over 100 workflows across triage, documentation, quality, and other repository tasks.
It explicitly says most repositories do not need dozens of workflows.
It presents a reference collection of patterns, not a promise of universal autonomous development.
The page can change after its original publication date.
The reported workflow count therefore describes the current page, not necessarily its initial text.

The gh-aw README recommends conventional Actions for deterministic builds, tests, and deployments.
It recommends agents for tasks that need interpretation or judgment.
Its compiler produces executable workflow locks from Markdown source.
Its default agent jobs use read-only GitHub access and controlled output jobs.

### Stripe Minions

[Original engineering article](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents), February 9, 2026.

Stripe reports over 1,000 agent-produced merged PRs per week.
Humans still review those PRs.
The system combines a customized harness, isolated developer environments, internal tools, and deterministic checks.
Stripe bounds CI feedback to at most two rounds.
Its environment and private tools reflect substantial prior engineering investment.

This supports the selected architecture: agents propose changes, while deterministic code owns mandatory delivery steps.
It does not prove that the same volume or economics applies to a new repository.

### StrongDM

[Original article](https://factory.strongdm.ai/), Justin McCarthy, February 6, 2026.
[Independent commentary](https://simonwillison.net/2026/Feb/7/software-factory/), Simon Willison, February 7, 2026.

StrongDM describes specifications, external scenarios, and behavioral replicas of third-party services.
The original article presents a deliberately aggressive goal without human code authorship or review.
Its token-spend guideline is at least $1,000 per engineer per day.
That figure is a stated practice, not a measured cost per useful change.

Independent scenarios reduce the chance that an agent changes the tests to match faulty code.
Behavioral replicas also need periodic comparison with the real services.
A replica alone cannot establish source accuracy.
This bootstrap supports protected acceptance checks but does not claim StrongDM's isolation or evaluation maturity.

### OpenAI's harness experiment and Symphony

[Harness engineering](https://openai.com/index/harness-engineering/), Ryan Lopopolo, February 11, 2026.

OpenAI reports an internal experiment with about 1,500 PRs over five months and an estimated tenfold reduction in development time.
The article describes worktree-specific application instances, runtime tools, structured repository knowledge, and executable constraints.
Its time estimate is a team-reported counterfactual, not a controlled comparison.
Its lessons closely match Tan's emphasis on the environment around the model.

[Symphony](https://github.com/openai/symphony) turns work items into isolated agent runs.
Its repository includes a language-independent specification and an experimental Elixir reference implementation.
Its README links a [demonstration](https://player.vimeo.com/video/1186371009?h=5626e4b899) with a Linear work queue and execution evidence.
The README labels Symphony an engineering preview for trusted environments.
The demonstration describes the intended flow but does not establish universal reliability.

## Videos

| Video | Why it matters | Evidence access |
|---|---|---|
| [Lauren Tan: All Code Is Slop (Except Mine)](https://www.youtube.com/watch?v=O_zcc6Xl12g) | Explains code constraints and verification before broad automation. | Title metadata and third-party transcript. |
| [The factory mindset: Agentic workflows in production](https://www.youtube.com/watch?v=TYhsC-S-Fx0) | GitHub Universe 2026 examples with Peli de Halleux and industry teams. | Search metadata, dated November 23, 2026. No transcript analysis. |
| [Microsoft Agent Framework introduction](https://www.youtube.com/watch?v=AAgdMhftj8w) | Introduces the alternative framework for an explicit custom control plane. | Link and description in the official framework README. No transcript analysis. |

The second and third videos serve as further references.
Their titles and descriptions do not establish independent performance evidence.

## Architecture decision

The core uses a small Python executable and the standard library.
Applications can use any stack that exposes executable project commands.
A command adapter owns the selected harness and model.
A project file owns build, test, acceptance, and cloud commands.
The controller owns task dependencies, retries, integration, gate execution, and candidate publication.

Independent tasks use distinct Git worktrees and bounded concurrent processes.
Each task starts from a known integration revision.
The controller audits changed paths and commits successful changes.
Each task passes build, lint, and unit-test gates.
The integrated candidate also passes the full acceptance contract.
A fresh reviewer process gives a separate verdict.

This is process and context separation, not proof of statistically independent judgment.
Two calls to the same model can share the same blind spots.
The reviewer does not replace executable acceptance checks.

The controller creates a local candidate branch after success.
It does not push, merge, open a PR, or deploy automatically.
Deployment needs explicit approval and verification for the exact source revision and factory policy.
The selected cloud remains a project concern.

### Why not install everything?

A complete stack of Squad, Spec Kit, gh-aw, CrewAI, and an SDK creates overlapping control planes.
Each layer adds configuration, credentials, context, upgrades, and possible failure modes.
The first version therefore uses one owner for execution and one small adapter boundary.
Optional tools remain external until a concrete requirement justifies them.

### Why not promise instant universal execution?

No template knows every project's acceptance criteria, test commands, cloud account, or release risks.
The installer can run immediately.
Useful autonomous work still needs a committed project, executable gates, and a configured authenticated harness.
An unsupported prerequisite causes a visible failure.
It never produces a false readiness result through automatic command guesses.

## Cost and outcome data

No primary source supplies a controlled head-to-head comparison across these complete factory designs.
Stars, PR counts, workflow counts, and token volume are not interchangeable with engineering value.
Provider prices also vary by model, contract, cache use, and tool execution.
This report therefore supplies no invented universal speedup or cost estimate.

Each local command record includes its duration and exit code.
The run record includes attempts, outcomes, gate results, and the candidate revision.
Harness-native logs remain the source for exact tokens and billed usage.
The generic core does not claim an accurate cross-provider dollar budget.
Process timeouts bound elapsed execution, not charges that a remote provider already accepted.

Use the following adoption measures:

- Accepted changes per attempted task.
- Time and direct spend per accepted change.
- Human intervention time.
- Regressions, reverts, and incidents.
- Acceptance failures and repair attempts.

## Scope and exit gates

| Phase | Deliverable | Exit gate |
|---|---|---|
| Research | Definitions, source comparison, evidence limits, and design decision. | Claims trace to the cited materials. |
| Portable core | Installer, task graph, adapter protocol, workspaces, records, and release gates. | Contract tests pass in fresh temporary repositories. |
| Presets | Generic, Python, .NET, Copilot, custom command, and Azure examples. | Configuration parses and applicable executable presets pass. |
| Acceptance | Failure cases and a bounded live Copilot contract. | Failed tests block candidate publication, and the live supported adapter completes a verified change. |

The contract uses one minimal feature fixture.
It exercises prompt-file and standard-input adapters without paid model access.
The opt-in live mode runs the same contract with Copilot.
CI uses a fast contract lane and one optional weekly live lane.

## Limits of this version

- Local workspaces do not restrict host filesystem or network access.
- The core does not provide a hosted queue, distributed leases, or crash resume.
- Harness credentials, model access, and provider limits remain external.
- Other harnesses need an adapter that meets the documented output contract.
- Azure examples require real infrastructure definitions and health checks.
- Protected paths are local audits, not tamper-proof external acceptance infrastructure.
- A production environment must enforce branch, credential, and release policies outside model prompts.

These limits keep the first version reusable without a false claim of production autonomy.
