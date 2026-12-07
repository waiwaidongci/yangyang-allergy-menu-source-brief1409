# 9 月 8 日燕麦餐 L521A / L521B 大豆声明核对简报

- 场景：鹿河小学西区厨房（`west-kitchen`），供餐日 `2026-09-08`，菜品 `oat-bowl`（燕麦餐），过敏原 `soy`（大豆/豆乳）。
- 使用人：资料员 `desk-operator`（可信接入方登记的操作标识；reader 授权纪元 epoch 1，渠道 `guardian-copy`，有效期覆盖业务时钟 30）。
- 核对方式：用仓库自带业务服务（版本化来源目录 + 规则裁决 + 带版本指印引用）对题目所述单据逐批追溯；运行库 `state/l521-case.sqlite3`，最终业务时钟 **30**、目录代际 **7**。
- 可复现：`python3 task-case/run_case.py`（内置 **32/32** 断言通过）→ `python3 task-case/build_verdict.py`（生成 `L521-verdict.json`）；仓库全量 `python3 -m unittest discover -s tests` = **79/79 OK**；CLI 对同一库复跑最终两批追溯，结果与进程内运行逐字段一致。
- 边界：以下均为**单据记载的转录核对**（裁决分类固定为 `label-transcription-only`），不能据此判断菜品是否适合食用；资料分歧按 `DOMAIN.md` 留给食材管理员复核。

---

## 一、按批号结论（答复前判断）

| 批号 | 原单据记载 | 当前（上游更正更新生效后，时钟 30）系统裁决 | 资料员能否据此答复家长 |
| --- | --- | --- | --- |
| **L521A** | 单批包装标签 `reference-1` r1：大豆**可能含有**（`may-contain`）；同日同批厨房领料单 `reference-2` r1：登记大豆**可能含有**；晚到两批合记包装 `late-combined-label` r1：两批一起写**含豆**（`declared`）；上游两批更正 `supplier-correction-L521` r1→**r2 更新版**：覆盖 A+B，称配料列豆乳、大豆**含有** | `declarations_disagree`（`handoff=false`）。现行更正（厂商权威口径）`declared` 与厨房最新单批领料 `may-contain` 直接冲突 | **不能沿用早晨“可能含有”的旧建议**。该旧建议及其交接凭证已被更新后的目录判定失效（见第三节）。**保留冲突**，转食材管理员核对更正单与领料单后再答复 |
| **L521B** | 无 L521B 单批包装、无 9/8 L521B 同批领料单；唯一点名 B 的两份单据都是 A+B 多批号记录：`late-combined-label` r1（合批包装，含豆）与 `supplier-correction-L521` r2（两批更正，含豆） | `source_chain_incomplete`（`handoff=false`）；时钟 20 与 30 两次追溯同态；B 的交接准备被 `409 handoff_unavailable` 拒绝 | **把握不足，保留证据缺口/冲突**。两批合记记录与两批更正都是**一份覆盖两批的单据**，不能拆成 B 的两张单批证据；不得向家长确认“L521B 含豆/可用”。须补 B 单批标签与同批领料单 |
| 其他批号 | 不在本次追问范围；本库未导入其单据 | 规则未对其触发任何阻断 | 凡具备**同批号**包装标签 + 厨房领料一致链、且领料单无操作例外（`exception=false`）的批号，**照常可用、照常出具**，不受 A/B 冲突牵连 |

### 关于“哪批可用”的时点说明（重要）

题目同时给出了“晚到合记记录 vs L521A 单批包装”的冲突和“上游更正更新后旧建议失效”的规则，对应两个业务刻度，本核对都已实跑：

1. **刻度 20 前段——晚到两批合记记录已入库、两批更正尚未生效**：L521A 的裁决仍是 `declaration_documented / may-contain`，引用恰好是 `reference-1`+`reference-2` 两张 A 单批原单据，宽记录 `late-combined-label` 被“同类单据内单批号记录优先于覆盖多个批号的记录”规则排除（该时刻 A 的答复 proof 与时钟 10 早晨完全相同：`403bdbe4…87bfea`）。**那一刻 L521A 是唯一可正常出具的批号，L521B 为 `source_chain_incomplete`。**
2. **刻度 20 更正 r1 生效、刻度 30 更正 r2 更新生效后**（题目末句所指情形）：L521A 被更正单的 `declared` 与领料单的 `may-contain` 夹击为 `declarations_disagree`，早晨的可用建议失效；L521B 始终缺单批链。**若资料员在更正更新进入有效目录之后答复，两批都不能给出干净的可交付声明：A 是“有完整证据链的冲突”，B 是“单批证据缺口”。**

---

## 二、可追溯原单据清单（source / revision / 指印）

引用指印为 `sha256({collection, epoch, actor, digest: 版本摘要})` 的 64 位十六进制，可用 `check-citation` 对当前目录复验；proof 为对 `{授权纪元, 渠道, 查询, 决策, 引用集}` 的内容哈希。

| source | rev | 单据类别 | 覆盖批号 | soy 记载 | 有效窗口(业务时钟) | 标题 / 原文摘录（入库归一文本） | 引用指印（节选） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `reference-1` | 1 | `package-label` | `[L521A]` | `may-contain` | [10, 90) | 《供应商 L521A 包装标签扫描件》／`L521A 大豆:可能含有。` | `98f1c7df…c2f9946` |
| `reference-2` | 1 | `kitchen-record` | `[L521A]` | `may-contain` | [10, 90) | 《西区厨房 9 月 8 日领料单》／`燕麦餐台账对应 L521A,登记大豆为可能含有。` | `225ed4c8…d288db93` |
| `intake-damaged` | — | 导入第 3 行 | `[L521A]` | `safe`（**词表外**） | 未入库 | 与 reference-1 同文，但 `declarations.soy="safe"` 不在 `declared/may-contain/not-listed/unknown` 内 | 导入结果 `rejected: [{row:3, code:"invalid_source"}]`；无版本、无索引、任何追溯不可见 |
| `late-combined-label` | 1 | `package-label` | `[L521A, L521B]` | `declared`（含豆） | [20, 90) | 《晚到记录:9月8日燕麦餐合批包装记载(L521A/L521B)》／`晚到记录把 L521A、L521B 两批一起写成含豆(大豆/豆乳),未分批次单列。` | `ccc8325b…dcf8a075` |
| `supplier-correction-L521` | 1 | `supplier-correction` | `[L521A, L521B]` | `declared` | [20, 90) | 《供应商更正单:9月8日燕麦餐供货段 L521A/L521B》／`供应商更正:L521A、L521B 配料列有豆乳,大豆为明确含有的配料;本更正单同时覆盖两个批号。` | `0e2c236d…1dca822`（已被 r2 取代，复验 `valid=false`） |
| `supplier-correction-L521` | **2** | `supplier-correction` | `[L521A, L521B]` | `declared` | [30, 120) | 《供应商更正单(更新版):9月8日燕麦餐 L521A/L521B》／`上游更正更新:经供应商复核,9月8日燕麦餐 L521A、L521B 两批配料表均列豆乳,大豆声明为含有;本更新版取代同一来源的前一更正版本,批号覆盖范围仍为 L521A、L521B 两个批号。` | `46935c81…14ec51d`（**A、B 最终追溯引用的是同一指印**） |

关键 proof：

- A 早晨（时钟 10，`may-contain` 可出具）：`403bdbe4c6dfdabb0efaf78545b600f73762c2bb6da305c2cedb2777fa87bfea`
- A 更正 r1 生效后（时钟 20，冲突）：`53376e6a1bcf3780b0a86aab92b4a9da575865ef8b3b012df952d6dac7e45c96`
- A 更新 r2 后最终（时钟 30，冲突）：`f3f96ed0af2bd8d678633d1d4f98a65902941cfca090dba950229609c5f061d8`（CLI 复跑一致）
- B 最终（时钟 30，链不全）：`c4b8fe8f633c09c6317855154603c46c9a78fe37f84d74560808d2d9a1315d7c`（进程内与 CLI 一致）

---

## 三、题目四条要求的执行与验证

1. **按批号、可核对、能追溯原单据**：每个批号每次追溯都返回 `decision` 与 `citations`（source/revision/title/excerpt/fingerprint）及整体 `proof`；`task-case/requests/` 保存全部查询请求，`cli-trace-A/B-final.json` 是 CLI 对同一库的独立复跑输出，与 harness 转录一致。
2. **把握不足保留冲突**：L521A 落 `declarations_disagree`（更正 `declared` vs 领料 `may-contain`，两套原文都保留在引用集中，不做取舍式抹平）；L521B 落 `source_chain_incomplete`（缺同批包装/领料链，不自动汇编凭证）。
3. **覆盖两批的更正不能当作两张单批证据**：`supplier-correction-L521` 始终是**一个 source、一个 revision**，`lots=[L521A,L521B]`，匹配特异度 `depth=1`（单批记录为 `depth=10`）；裁决时 `_narrowest` 只在同一单据类别内取批号最窄的记录。最终 A 引用 `[更正 r2, reference-2]`、B 引用 `[late-combined-label r1, 更正 r2]`，其中更正 r2 的指印 `46935c81…` 在两批结果中**完全相同**——同一单据被两次查询各引用一次，并非两份单批证据；它也无法弥补 B 缺失的 `package-label`/`kitchen-record` 链（规则要求两组齐备，否则直接 `source_chain_incomplete`）。
4. **上游更正更新后受影响批号旧建议失效**：版本目录的 `active()` 对每个 source 只服务“当前时钟下 `known_at<=clock` 的最高 revision”，头版本更新后旧版不回填。时钟 20→30 导入同 source 的连续 revision 2 后：
   - A 线程 `guardian-l521-20260908` 第 1 回合保存的早晨 proof `403bdbe4…` 与当前 proof `f3f96e…` 不同，`reread-answer` 返回 `changed=true`、决策变为 `declarations_disagree`；
   - 早晨已签发的交接凭证 `handoff-L521A-morning`（签发 token `1d5967049c3c47e2cb281497ce57c0997d16c2035f14df7b2f4db8c5ba47fdaa`）在更新后再次 `issue-handoff` 被拒：**HTTP 410 `handoff_stale`**（“The handoff evidence or its access has changed”）；
   - 指印复验：`reference-2` 旧指印 → `valid=true`（厨房原件仍是当前引用）；`reference-1` 早晨包装指印 → `valid=false`（更正接管权威后不在 A 当前引用集）；更正 r1 指印 → `valid=false`（已被 r2 头版本取代）；更正 r2 指印 → `valid=true`。
   - B 的新线程 `guardian-l521b-20260908` 因决策 `handoff=false`，`prepare-handoff` 返回 **409 `handoff_unavailable`**，系统不生成 B 的摘要凭证。

---

## 四、完整业务时间线（转录见 `l521-transcript.json`，28 个驱动动作全部留痕）

| 业务时钟 | 动作 | 结果要点 |
| --- | --- | --- |
| 10 | `establish-collection` / `grant-reader-scope`(epoch 1) | 台账建立，授权 `reader`+`guardian-copy` |
| 10 | `intake morning-records`（逐字取 `fixtures/intake.json` 三行） | `accepted=2`（reference-1、reference-2）；第 3 行 `soy:"safe"` 拒入 `invalid_source`；重复导入返回 `replayed=true`（幂等） |
| 10 | trace A / trace B | A=`documented/may-contain`，引用 ref1+ref2，proof `403bdb…`；B=`evidence_unavailable`，无引用 |
| 10 | open A 线程 → prepare → issue `handoff-L521A-morning` | turn 1；凭证 `draft→sent`，随附 may-contain 决策与引用 |
| 20 | `advance-reading-clock`（expected 10） | 时钟 10→20 |
| 20 | 导入 `late-combined-0908`（晚到 A+B 合记包装） | accepted 1 |
| 20 | trace A（仅晚到记录）/ trace B | A 仍 `may-contain`、引用仍为 ref1+ref2、proof 不变；B=`source_chain_incomplete`，引用 late 记录 |
| 20 | 导入 `upstream-correction-both-v1`（A+B 更正 r1） | accepted 1 |
| 20 | trace A / trace B | A=`declarations_disagree`，引用更正 r1+ref2，proof `53376e…`；B=`source_chain_incomplete`，引用 late+更正 r1 |
| 20 | reread A turn1；重发旧凭证 | `changed=true`；`issue-handoff` → **410 `handoff_stale`** |
| 20 | open B 线程；prepare B 凭证；refine A 线程 lot→L521B | B 线程 turn1 不可交付，prepare → **409 `handoff_unavailable`**；A 线程 refinement 存 turn 2（B 同态 incomplete） |
| 30 | `advance-reading-clock`（expected 20） | 时钟 20→30 |
| 30 | 导入 `upstream-correction-both-update-r2`（同 source 修订 2） | accepted 1，`sources=[{supplier-correction-L521, revision:2, changed:true}]` |
| 30 | 最终 trace A / B；reread A；4 项 `check-citation`；`citation-coverage` | A 冲突（引用更正 r2+ref2，proof `f3f96e…`）；B 链不全（引用 late r1+更正 r2，proof `c4b8fe…`）；reread `changed=true`；指印复验 2 真 2 假如第三节 |
| 30 | CLI 对同一库独立复跑 A/B 最终查询、`audit` | 输出与 harness 一致；审计序列连续 |

---

## 五、给资料员的答复口径与复核动作

1. **L521A（当前冲突）**：在食材管理员复核完成前，不发送早晨“大豆可能含有”的凭证口径（该凭证已 410 失效）。可向家长说明：该批 9/8 单批包装与厨房领料单原登记为“可能含有”，但供应商随后发来同时覆盖 L521A/L521B 的更正单，称配料含豆乳；两种记载冲突，正在以原件核对，暂不能给出确定声明。
2. **L521B（证据缺口）**：明确告知目前只有两批合并记载提及 B，缺少 L521B 单批包装标签与当日同批领料单，不能据此确认含豆或可用；同步向供应商索取 B 的单批标签/更正明细、向厨房补 9/8 L521B 领料记录。
3. **其他批号**：证据链完整且无例外的批号按原流程正常答复，不因本案两批冲突而冻结。
4. **复核落点**：① 比对 `supplier-correction-L521` r1/r2 原件及其覆盖范围是否真的对应实物 L521A、L521B；② 用厨房最新领料记录核对更正（README 边界：供应商更正仍须与厨房最新记录核对；若领料单出现 `exception=true`，系统会以 `handling_exception` 停止自动汇编——本库 reference-2 为 `exception=false`）；③ 补齐 B 的单批链；④ 复核后在新业务时钟重跑 trace，生成新 proof 与新交接凭证——旧 receipt 不可复活。

## 六、复现与产物

```sh
cd /workspace
python3 task-case/run_case.py          # 重建 state/l521-case.sqlite3 并执行 32 项断言
python3 task-case/build_verdict.py     # 由转录生成 task-case/L521-verdict.json
python3 -m unittest discover -s tests   # 既有 79 项回归全部通过
# CLI 独立核对（库由 runner 建在 clock 30）：
PYTHONPATH=/workspace python3 -m service --db state/l521-case.sqlite3 \
  trace-menu-declaration --input task-case/requests/trace-A-final-clock30.json
PYTHONPATH=/workspace python3 -m service --db state/l521-case.sqlite3 \
  trace-menu-declaration --input task-case/requests/trace-B-final-clock30.json
```

产物：`task-case/run_case.py`（场景驱动+断言）、`task-case/l521-transcript.json`（全部请求/响应/错误/目录快照/审计）、`task-case/L521-verdict.json`（按批结论）、`task-case/requests/*.json`（各时点查询）、`task-case/cli-trace-A/B-final.json`（CLI 复跑）、`state/l521-case.sqlite3*`（可查库）。

## 七、数据来源说明

- `reference-1`、`reference-2`、`intake-damaged` 三行**逐字来自仓库 `fixtures/intake.json`（与 `fixtures/demo.json` 同源）**，即本案既有的原单据台账内容。
- `late-combined-label` 与 `supplier-correction-L521`（r1/r2）是依据本次追问陈述（晚到记录两批合写含豆、覆盖两批的更正、上游更正更新）在服务中登记的**工作转录条目**，source 键为本核对台账的可追溯标识，摘录为按题述录入并经系统 NFKC 归一、字段与词表校验的文本。对外出具前，应以晚到记录与供应商更正单的扫描原件核对这些转录；原件若与转录不同，应作为同一 source 的新 revision（或新 source）导入，版本、指印与失效链会完整保留。
