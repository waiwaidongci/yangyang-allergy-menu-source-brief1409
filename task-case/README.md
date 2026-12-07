# L521A / L521B 大豆声明核对（2026-09-08 燕麦餐）

本目录是针对家长追问的可复现核对包，结论见 [`L521-soy-brief.md`](L521-soy-brief.md)，机器可读裁决见 [`L521-verdict.json`](L521-verdict.json)。

## 一键复现

```sh
cd /workspace
python3 task-case/run_case.py       # 重建 state/l521-case.sqlite3，跑完整时间线 + 32 项断言
python3 task-case/build_verdict.py  # 从转录生成 L521-verdict.json
python3 -m unittest discover -s tests   # 仓库既有回归（79 项）
```

`run_case.py` 会删除并重建 `/workspace/state/l521-case.sqlite3`（该目录已被 `.gitignore` 忽略），不改动 `service/` 与 `tests/` 任何文件。

## 文件

| 文件 | 内容 |
| --- | --- |
| `run_case.py` | 场景驱动：导入原单据→两批追溯→追问/交接→晚到合记记录→两批更正 r1→更新 r2→失效与指印校验；每步带断言，输出转录 |
| `build_verdict.py` | 从转录与 CLI 输出汇总 `L521-verdict.json` |
| `inspect_transcript.py` | 转录时间线人工核对小工具 |
| `l521-transcript.json` | 全部动作的请求/响应/错误、32 项检查、目录版本快照、审计序列 |
| `L521-verdict.json` | 按批号的最终裁决、proof、引用与处置建议 |
| `L521-soy-brief.md` | 给资料员的中文核对简报（含原单据追溯表与时间线） |
| `requests/*.json` | 各业务时点的 `trace-menu-declaration` 请求体 |
| `cli-trace-A-final.json` / `cli-trace-B-final.json` | 用 CLI 对同一库复跑最终两批追溯的原始输出 |

## 裁决要点

- **L521A（时钟 30，更正更新生效后）**：`declarations_disagree`，`handoff=false`；早晨 `may-contain` 旧建议与 `handoff-L521A-morning` 已失效（reread `changed=true`，重发凭证 410 `handoff_stale`）。
- **L521B**：`source_chain_incomplete`，`handoff=false`；只有 A+B 多批号单据，两批更正为同一份 source/revision/指印，不能算两张单批证据；交接准备 409 `handoff_unavailable`。
- **其他批号**：链完整且无例外者照常可用。
