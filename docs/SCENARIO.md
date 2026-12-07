# 学校食堂配料声明修订及来料批号的操作演示

在工程根目录对新库运行 `python3 -m service --db state/demo.sqlite3 demo`。输出逐步列出结构化响应。使用 `python3 -m service actions` 获取其余操作，`trace-menu-declaration` 是一个可单独调用的业务入口。按下表准备前置状态后，再执行该动作。

| 步骤 | 动作 | 核对字段或状态 |
| --- | --- | --- |
| 1 | `establish-collection` | `clock` |
| 2 | `grant-reader-scope` | `epoch` |
| 3 | `intake-lot-declarations` | `accepted`、`rejected` |
| 4 | `intake-lot-declarations` | `replayed` |
| 5 | `trace-menu-declaration` | `decision` |
| 6 | `open-lot-question` | `decision`、`turn` |
| 7 | `prepare-handoff` | `state` |
| 8 | `issue-handoff` | `state`、`decision` |
| 9 | `intake-lot-declarations` | `accepted` |
| 10 | `trace-menu-declaration` | `decision` |
| 11 | `advance-reading-clock` | `clock` |
| 12 | `reread-answer` | `changed`、`decision` |
| 13 | `issue-handoff` | HTTP 410 |
| 14 | `refine-question` | `turn` |
| 15 | `revoke-reader-scope` | `epoch` |
| 16 | `trace-menu-declaration` | HTTP 403 |
