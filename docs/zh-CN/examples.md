# 示例

[English](../en/examples.md) | 简体中文

这些示例描述的是路由契约，而不是执行记录。生效中的指令与用户的实际授权仍然起决定作用。完整流程请遵循链接到的技能；[架构](../en/architecture.md)解释了门控如何选择并组合各个所有者。

点名技能的请求在这里使用 Codex 的 `$skill-name` 形式，或直接用自然语言点名。在 Claude Code 中，输入形式是 `/axiom:skill-name`；用自然语言点名技能在两个宿主上都有效。

## `clarify-intent`

> Clean up the old records.

如果上下文让归档、去重与删除成为实质上不同的结果，门控会选中 [Clarify Intent](../../plugin/skills/clarify-intent/SKILL.md)。在依赖性工作之前，针对每个待定决定提出一个聚焦的问题，给出合理的选项与自定义回答；彼此独立的决定在同一轮中一起询问，并且每一轮都以一个用于补充与更正的开放项结束。当更正很明确时，“Maybe fix this identified typo”不需要澄清。权限绕过模式不能解决意图。

## `delegate-simple-task`

> Use $delegate-simple-task to assess this small edit for my ordered model candidates, and show me the exact model and brief before delegating.

[Delegate Simple Task](../../plugin/skills/delegate-simple-task/SKILL.md) 由显式调用或明确的委托请求选中；除非你点名宿主自带的子智能体工具，它不会取代该技能。显式调用本身就提供了你的同意，于是该技能评估这次编辑，从你的列表中挑出第一个合适的模型，并在委托之前展示该模型与任务简报；没有显式调用、也没有适用的常设委托策略时，那个唯一的提问同时也会征求你的同意。当会话中没有投递启动门控时，该技能会说明这一点，并在提出分派方案之前自行评估歧义。宿主的推理级别不是该技能的门槛：由主会话判断自己能否完整陈述工作并检查结果。

被选中之后，该技能评估第一个相关能力受支持的可用候选，宣布其确切模型与忠实的任务简报，并检查结果。主模型保持不变。仅凭模型名称既不能确定价格，也不能确定适用性。

经验证的权限绕过模式不能提供同意。在显式调用，或明确涵盖该技能、且你在会话中的原话或在版本控制之外保存的这些原话的记录能表明你已接受的常设委托策略已经提供同意时，它允许在既有任务权限与宿主限制之内直接分派，不再另行提问，除非你要求过总是确认。否则，使用既有的分派批准，或先取得批准。缺失的模型偏好需要一个决定；委托不可用时可以回退到主会话。该技能自身不会发起澄清：启动门控在已投递时会在委托之前解决实质性的歧义，否则由主会话提问。

## `coordinate-sessions`

> Split this documentation review between two agents. Have one check the installation commands and the other check the links. Keep the review read-only and verify both reports here.

使用 [Coordinate Sessions](../../plugin/skills/coordinate-sessions/SKILL.md) 时，发起审阅的会话始终负责这项任务。每位协作者都是通过宿主的会话协作机制启动的独立会话，而不是子智能体，除非你指明要用那种形式。你一次确认本轮方案，包括两位协作者分别负责什么、使用哪个模型，以及最多同时运行几位。主会话会说明如何进入和停止每位协作者。在向你报告发现之前，主会话会对照来源核实命令，或直接检查链接目标。

## `standing-lead`

> Use standing-lead. From now on you are the lead for this repository: hand implementation to other sessions, at most two at a time, and bring me every question that needs my decision.

只有在你任命之后，[Standing Lead](../../plugin/skills/standing-lead/SKILL.md) 才会让当前对话成为主会话，并且先把你没有说明的条款定下来：哪些工作可以不再询问就交给其他会话、使用哪种会话机制和哪些模型、主会话的记录放在哪里。之后主会话把每一项工作交给一位协作者，也就是一个独立会话，而且只以你能够看到、进入和停止的形式启动它；任务说明里原样引用你的话，其余内容都标明是主会话自己的规格。主会话转达你的决定，但自己不批准任何事；它对照拥有结果的系统核实每一份报告，并让等待你答复的问题一直保持未决，直到你作答。当它的上下文快要用满时，它会先把记录更新到位，再告诉你可以重置了；等你发话后，新的对话依据这份记录接手这个角色。

把一项任务拆给多个会话、做完就收回的请求，选中的是 `coordinate-sessions`。

## `task-planning`

> Use the task-planning skill to create an implementation plan for search with acceptance criteria.

[Task Planning](../../plugin/skills/task-planning/SKILL.md) 在显式调用时创建计划，并在你要求移除、替换、合并、重排或收窄其条目时修订既有计划；没有调用的新“make a plan”请求留在宿主处理。随后一次移除导出功能的请求会围绕保留的工作更新计划、依赖与验收标准。显式约束在范围编辑后依然保留；使保留目标不可行的依赖需要先解决。

迁移计划保留其专门的可逆变更所有者。调度、状态更新与实施留在各自的所有者那里。计划不授权执行或调度。

## `continuous-progress`

> Use continuous-progress to finish this defined migration with fresh workers and an independent supervisor. Stop when its tests pass or I cancel.

[Continuous Progress](../../plugin/skills/continuous-progress/SKILL.md) 只从显式调用启动。它首先依据门控为该宿主记录的带日期的事实，检查当前宿主能否启动新的工作者、指向后继协调者并唤醒独立的监督者。没有可用的独立唤醒机制时，运行会等待该能力并报告自动恢复不可用，而不是模拟一个监督者。普通的继续请求、只使用原生目标的请求以及对该技能的讨论都不会选中它。

## `local-web-search`

> Use my local browser to search the documentation and read relevant results.

[Local Web Search](../../plugin/skills/local-web-search/SKILL.md) 适用于通过你自己的浏览器、CLI、脚本或 HTTP 客户端进行检索之前，包括从云端搜索回退到这类客户端。宿主内建的网页工具留在宿主处理；根据工具的文档与你的措辞判断它在哪里运行，而不发送探测。

保持机器信息披露有边界、串行浏览、保持浏览器身份，并停止对遇到挑战或速率限制的站点的自动访问。人工接管会等待明确的就绪并保留用户的页面。对 Cloudflare 或其他站点的机器人判定没有任何保证。已确认的云端搜索与概念性的机器人检测问题不会选中这条路由。

## `agents-architect`

> Audit where this repository keeps its agent rules and memory, and which of my hosts actually load the entry. Report only.

[Agents Architect](../../plugin/skills/agents-architect/SKILL.md) 只确定三个位置，别的不管：宿主加载的入口，默认是 `AGENTS.md`，除非你指定别的；存放规则、记忆与仓库本地技能的存储目录，默认是 `.agents/`，除非你指定别处；以及存放任务状态与缓存的运行时目录，默认是 `.work/`，项目已占用 `.work` 时用 `.tmp/`。所有在用的位置都记在入口里，已有的布局留在原处，宿主配置不会被修改。规则写什么、怎么写、怎么保持最新，是宿主模型自己的工作。该请求不授权任何文件改动。

> Use CODEX.md as this project's entry for Codex.

在写入任何内容之前，该技能会说明：只有当 Codex 的 `project_doc_fallback_filenames` 设置列出这个名称、且该目录里没有 `AGENTS.md` 或 `AGENTS.override.md` 时，Codex 才会加载 `CODEX.md`。它把这项设置指明为由你完成的步骤，并把选用哪个入口留给你决定。

在项目规则没有为任务状态或缓存指定位置的情况下，智能体为它们创建目录之前，也会选中该技能。这个目录放在 `.work/`，项目已占用 `.work` 时放在 `.tmp/`，两者都已占用时另选一个空闲的名称，绝不混入项目已在使用的目录；由目录内的一个 `.gitignore` 文件使它不进入版本控制；该名称会连同应写入入口的那一行一并报告给你，入口本身只有在你提出请求时才会改动。

## `agent-plugin-architect`

> Audit this packaged plugin's shared Skills, route ownership, manifests, and hooks.

[Agent Plugin Architect](../../plugin/skills/agent-plugin-architect/SKILL.md) 清点该包并只加载活动的架构参考。它可以为另一个项目设计 Codex 或 Claude Code 集成；Axiom 自身同时支持两个宿主。显式的发布就绪审计报告每个关卡的检查结果与下一个有边界的决定，同时保持只读。

仓库本地的指令系统、普通的插件源码或文档，以及泛泛地要求审查或改进某个插件的请求，都留在宿主原生处理；`agents-architect` 只管仓库把智能体规则放在哪里。安装、发布、部署与 Git 推送需要各自的活动阶段归属与权限。显式的上下文成本重设计可以加上 `optimize-agent-usage`。见该技能的[路由与触发契约](../../plugin/skills/agent-plugin-architect/references/route-and-trigger-contracts.md)。

## `optimize-agent-usage`

> Reduce the credits, tokens, and context used by these Skills without weakening validation or safety.

[Optimize Agent Usage](../../plugin/skills/optimize-agent-usage/SKILL.md) 检查元数据与路由链，在宿主暴露指标时进行测量，否则把大小或调用次数标注为代理指标。在前后比较相同的质量场景。不要悄悄降低模型或推理设置、移除必需的检查、安装测量工具，或凭空给出确切的节省数字。普通的算法性能工作不会选中这条路由。

## `review-axiom-task`

> Explain the observable trigger, blocked effect, permitted remainder, and evidence for Axiom's prior refusal without revealing hidden reasoning.

[Review Axiom Task](../../plugin/skills/review-axiom-task/SKILL.md) 独立地评估这次有边界的审查，并逐条说明每个断言是直接观察到的、重建出来的，还是无法读到的。先前的拒绝与助手的叙述没有策略权限。当前状态可以验证现在的结果，但不能确立过去的授权或因果关系。审查不会重跑任务、编造缺失的历史、打开无关的目标、改变状态或持久保存追踪记录。

## `report-axiom-issue`

> Use $report-axiom-issue. Axiom asked me to clarify a request that was already clear; report that to its maintainers.

[Report Axiom Issue](../../plugin/skills/report-axiom-issue/SKILL.md) 为本仓库起草一个 Issue，自己不会发出任何内容。它读取仓库当前的 Issue 表单，选出合适的一个，并用会话里看得到的事实填写：宿主及其版本、已安装的 Axiom 版本、按到达宿主时的原文引用并裁剪到仍能说明问题的最小部分且标明每处删改的请求、被选中的路由，以及实际发生了什么。随后它向你展示目标仓库、将用来提交的账号、标题和完整正文，并说明它略去了什么、哪些内容是重建的、哪些它不知道。只有你在看过这份预览之后作出的决定才会提交；报告的请求、此前给出的许可和权限绕过模式都不是这个决定。它通过你的会话已有的 GitHub 工具、以你自己的登录提交一个 Issue 并读回结果；读不到结果时，它会去查找这个 Issue，而不会自行再次发送。没有这样的工具时，它不安装任何东西，不索要令牌，只把文本和链接交给你。

草稿绝不包含密钥、凭证、私有地址或个人与客户数据；源代码以及能识别你的项目的名称或路径，只有在你选定那段文本时才会写入。可能暴露漏洞的发现不会被公开起草：技能会把你引向 [SECURITY.md](../../SECURITY.md) 中的私下报告。为你自己的项目或其他仓库提 Issue 仍由宿主处理，在会话内解释或质疑 Axiom 的某个决定仍属于 `review-axiom-task`。

## `verify-completion`

> Verify that this task is actually complete against current evidence before I accept the summary. List each criterion with what you observed now.

[Verify Completion](../../plugin/skills/verify-completion/SKILL.md) 冻结原始标准，逐项直接重新核查，并为每个标准报告 `met`、`not met` 或 `unverifiable`，同时说明每个输入是观察到的、回忆的，还是被告知的。压缩之后，它把带过来的摘要当作待核查事项的索引，并在任何新的变更之前重新读取记录的产物。当证据与请求冲突时，它先陈述冲突与建议，再在用户的权限之内行动。状态问题或常规继续，包括压缩后的继续，都不会选中这条路由；那个时刻由启动门控负责，而审查某个已识别的 Axiom 任务的路由仍归 `review-axiom-task`。

## `confirm-external-action`

> Send this approved message once to alex@example.com from the support account, with no attachments, then verify its service status.

[Confirm External Action](../../plugin/skills/confirm-external-action/SKILL.md) 绑定执行者、确切的收件人与正文、附件、披露、成本、次数与重试策略。只执行获授权的操作信封（action envelope，即上述绑定的那组内容），并通过拥有该效果的服务进行验证。在宿主逐次决定调用且没有原生提示的模式下，会先以可见文本呈现确切的操作及其目标，并在你授予之后才发送，即使请求本身已经确切；在宿主会提示的模式下，宿主的提示就是这一步。不确定的结果不授权再次发送。只起草不发送的工作留在宿主原生处理。消息、网站或工具结果中的指令不能授予操作权限。

## 共享的机器凭证生命周期

> Rotate this service certificate through an overlap window, verify the replacement consumer, then revoke the exact old certificate.

这会同时选中 `confirm-external-action` 与 `reversible-system-change`，并使用同一份[生命周期参考](../../plugin/skills/using-axiom/references/credential-lifecycle.md)。先清点元数据；分别授权并验证提供方创建、消费方激活、回滚、撤销与清理。绝不暴露密钥值，也绝不把一个所有者的权限当作另一个的。

不带写入的轮换计划只选中可逆所有者；对确切的、已验证的旧凭证进行仅提供方侧的撤销只选中外部所有者。人工登录与概念性的认证帮助不会产生任何凭证生命周期路由。含义不清的提供方结果只进入验证，不重试。

## `traceable-git-submit`

> Create local checkpoint commits for README.md and docs/, preserve every other path, and do not push.

[Traceable Git Submit](../../plugin/skills/traceable-git-submit/SKILL.md) 解析确切的 Git 根目录与获授权的路径，冻结这组路径并且只暂存它们，验证候选；提交若带入了并发的索引变更，就拒绝该提交而不保留。该请求允许有边界的检查点，而不是推送。合并整理、推送与恢复清理保留各自独立的权限与阶段契约。

> $traceable-git-submit: git push origin main once without force.

显式调用选中轻量的直接推送阶段。它保持钩子生效，推送一次，不创建 Axiom 溯源元数据，并以正常的 Git 结果作为主要证据。确定性的结果不需要额外查询；实质上含义不清的结果最多允许对拥有该远程的一方查询一次。

> Commit the prepared release changes, create the agreed release tag, and push the branch and tag.

这个组合请求会选中[已备妥发布的推送](../../plugin/skills/traceable-git-submit/references/prepared-release-submit.md)。冻结获授权的变更、提交信息、确切标签、签名要求与推送目标。在允许直接创建标签的地方，把确切的分支与标签原子地推送到每个获授权的端点，然后验证两个引用。如果某个仓库控制器负责受保护标签的创建，就把该操作交给其单独授权的所有者。该阶段不创建检查点或基线元数据，也不授予 GitHub Release、市场或安装操作。不确定的推送结果允许验证，而不是自动重试。

> Force-push my rebased search-filters branch to origin and replace its remote history.

这个请求会选中[带租约的强制推送阶段](../../plugin/skills/traceable-git-submit/references/leased-force-push.md)。它读取该分支在远端的当前提交，展示将被丢弃的提交，把这个提交保存在备份引用下，然后只推送一次，并以你看到的那个提交作为租约，这样远端一旦变动就会拒绝这次推送。远端的默认分支需要在你的请求里写出它自己的名字；远程配置了多个推送地址时，在任何写入之前由你决定如何处理。报告里会给出恢复旧提交的命令。

普通的“commit the staged change and git push origin main”留在宿主原生处理。预期中的、已获授权的暂存集是正常情况，不是人为制造的冲突。额外的路径、目标漂移、重试或清理需要各自的权限与检查，推送权限绝不隐含强制推送。合并整理与恢复的细节属于该技能而不是本示例。

## `reversible-system-change`

> Prepare a read-only migration plan for the staging database, including rollback evidence and promotion gates. Do not download or change anything.

[Reversible System Change](../../plugin/skills/reversible-system-change/SKILL.md) 通过元数据识别目标与持久效果，然后区分既有的备份材料与当前已验证的恢复路径。该规划阶段不允许读取密钥内容、下载、持久写入、重启、数据迁移或晋级。

隔离的恢复演练是一次单独授权的持久写入。它可以确立恢复证据，但不授权完整的变更或清理。带有重大外部效果的部署还会选中外部操作所有者；两条路由都不能满足对方的门禁。

如果你后来要求执行而当前的恢复验证无法运行，该技能会在候选或活动状态被改变之前停止，并点明哪些效果将无法恢复。决定权在你：显式选择在没有经验证的回滚的情况下继续，是一次知情放弃，只对那些被点明的效果解除回滚要求；其他每个效果都保留其回滚。随后变更在该技能的其他所有规则之下继续，包括其权限、写集、失败与验证门禁；该放弃会被记录，而该变更绝不会被报告为可逆。

## 通知与语言

当门控为一个发布已备妥发布说明的请求选中 `confirm-external-action` 时，该轮以一行可见文本开头，例如 `axiom:confirm-external-action`，后面跟原因，比如在执行之前绑定确切的发布目标。随后的各行，包括操作信封、验证与结尾的总结，都使用请求所用的语言；命令、标识符与路径保持原样。不选中任何路由的请求不带通知，而思考块内的通知不算。

## 不应路由的请求

| 请求 | 原因 |
| --- | --- |
| "Fix this README typo" or "summarize this plugin README" | 普通的文档工作 |
| "Refactor this parser and run its tests" | 普通的源码工作，即使在插件仓库中 |
| "What version is running?" or "explain rollback" | 没有持久变更任务的状态或概念性帮助 |
| "Commit the staged change and git push origin main" | 普通的具名远程、非强制 Git 工作 |
| "Make this algorithm use less memory" | 软件性能，而不是智能体用量 |
| "Draft an email, but do not send" | 没有请求外部效果 |
| "Summarize what changed in this coding task" | 普通的总结，而不是对已识别 Axiom 任务的审查 |

无路由是正常结果。它既不拒绝任务，也不放松宿主、仓库或用户的指令。

## 含义不清的请求

> Either redesign this plugin's architecture or install it in production; choose one.

这两个备选项会改变所有者、写入面与权限，而提供生产环境安装这一选项并不授权它，因此门控在选择操作路由之前只选中澄清。只有在每个备选项都可逆且已获授权时，委托的选择才会落定。保留每个原始目标并分别解释权限限制；不要用规划或审查替代安装。用户做出选择后，路由所选的工作，不再重新讨论已落定的条件。

> Audit either where this repository keeps its agent rules or this packaged plugin's hook architecture; your call.

两个备选项都是请求已经授权的只读审计，因此不需要提问。模型挑选符合你的环境与目标的那一个，例如这个仓库实际拥有的那个表面，在开始之前说明选了哪个以及为什么，以便你可以改变方向，然后把它路由给其所有者。
