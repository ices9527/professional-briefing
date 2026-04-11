# EPIC-2：多源 compose、定时与飞书配图

本文是仓库内 **EPIC-2 唯一权威说明**（决策 + 用户故事）。Obsidian 人读副本：`Documents/Obsidian Vault/专业晨报-EPIC/EPIC-2-多源晨报与用户故事.md`（与本文对拍时 **以 Git 为准**）。

**EPIC-1**（已完成）：JSON 契约 → 校验 → HTML → 飞书 **纯文本** 多群扇出。

**EPIC-2**（本文）：从 **国内 RSS + 国际 Alpha Vantage** 自动 **compose** 成仍符合 **v0 契约** 的 `BriefingDocument`；国际标题经 **你方 LLM** 译为中文；**飞书带图/富文本**；**工作日 07:00（Asia/Shanghai）** 定时发送；**周六、周日与香港公众假期** 不跑。**不接 FMP**（见 [`epic-3-deferred.md`](epic-3-deferred.md)）。

---

## 1. 决策总表

| 维度 | 决定 |
|------|------|
| 读者与叙事 | **大陆为主、全球作背景**；宏观与政策取向；国内 **新华网 RSS**，国际 **AV 英文线索** |
| 标题语言 | **任何展示给读者的主标题须为简体中文**；国际源先取英文，再经 **`BRIEFING_LLM_*` LLM** 机翻（OpenAI 兼容 Chat Completions 或 PR 声明协议） |
| 国际源 | 仅 **Alpha Vantage** `NEWS_SENTIMENT`；**REST**；生产 **不用 MCP** |
| 国内源（首发） | **新华网财经** + **新华网时政** RSS；**标题 + 来源 + 原文链接**；不抓全文 |
| 央视 RSS | **默认关闭**；验证 feed 新鲜、编码（GBK）可用后 **配置开启**（US-E2-03） |
| 契约 | **不修改** `briefing-document.v0.json`；用 **`【国内】` / `【国际】`** 前缀区分 `bullets` |
| 晨报形态 | **不要数字条**（无多标的行情快照） |
| 飞书 | **至少一图** 或等价 **post 富文本**（Mo）；失败可降级纯文本并记 `issues`；应用 **post/图片权限已开通** |
| 定时 | **工作日 07:00 Asia/Shanghai**；**周六、周日** 与 **香港公众假期** 不发送（见 US-E2-07、§5）；「工作日」= 按 **上海时区** 周一至周五且 **非**香港公众假期 |
| 条数上限 | **国内**合并去重后默认 **最多 10 条**；**国际**（AV 拉取/展示）默认 **10 条**；均可 **环境变量覆盖**（`.env.example`） |
| LLM 失败 | **删除该条国际要点**；**不**用占位句顶替标题；**不**因单条失败中止整次 compose（其它国内/国际照常） |
| 合规 | 遵守各站条款；展示以 **链出原文** 为主 |
| FMP | **不在 EPIC-2**；延至 [`epic-3-deferred.md`](epic-3-deferred.md) |

**RSS URL（v1）**

- 新华网财经：`http://www.xinhuanet.com/fortune/news_fortune.xml`
- 新华网时政：`http://www.xinhuanet.com/politics/news_politics.xml`
- 央视（可选）：`http://www.cctv.com/program/rss/02/01/index.xml`、`http://www.cctv.com/program/rss/02/04/index.xml`

---

## 2. 非目标（本 EPIC 不做）

- 用任一商业 API **替代** 监管/部委 **原文**
- **未授权**全文转载
- **固定行情表**、EPIC-2 内接 **FMP**
- **部委列表页抓取**（US-E2-11，另排期）

---

## 3. 用户故事约定

- **Mo**：必须交付 · **S**：尽量 · **C**：明确推迟  
- 验收条件编号 **AC-1…**；评审逐条勾选

### 3.1 建议实施顺序（依赖）

1. US-E2-09 配置与 `.env.example`  
2. US-E2-01 + US-E2-02（国内 RSS）  
3. US-E2-04（AV + LLM）  
4. US-E2-06（compose + validate + render）  
5. US-E2-10（飞书配图）  
6. US-E2-07（GitHub Actions 定时）  
7. US-E2-08（无数字条回归）  
8. US-E2-03 央视（S）

### 3.2 Definition of Done（EPIC-2）

- 所有 **Mo** 故事 AC 完成并有证据（PR / 日志 / 截图）  
- `ruff check`、`pytest` 通过；关键路径有测或手工验收清单  
- 至少一次 **`workflow_dispatch`** 全流程成功；**香港假期 + 周末** 跳过策略已文字固化  
- `.env.example` 与本文件一致

---

## 4. 故事明细

### US-E2-01「国内 RSS 聚合」— Mo

**作为** 值班编辑，**我希望** 系统抓取配置的国内 RSS，**以便** `【国内】` 栏有素材。

| AC | 条件 |
|----|------|
| AC-1 | 已配置 **新华网财经、时政**；compose 后 `bullets` 含若干 **`【国内】`** 要点 |
| AC-2 | 每条：**中文标题**、**URL**、**来源标签**；**URL 去重**；合并后 **不超过 `BRIEFING_DOMESTIC_MAX_BULLETS`（默认 10）** |
| AC-3 | 不写入第三方 **全文** |

**依赖**：E2-09

### US-E2-02「RSS 编码与健壮性」— Mo

**作为** 开发者，**我希望** 支持 **UTF-8 / GBK**，**以便** 单源失败不拖垮全集。

| AC | 条件 |
|----|------|
| AC-1 | GBK feed 正确解码，**整次任务不因乱码崩溃** |
| AC-2 | 单 feed 失败 → `issues`；**其余 feed 继续** |

### US-E2-03「央视 RSS 开关」— S

**作为** 产品负责人，**我希望** 央视 RSS **可配置启停**。

| AC | 条件 |
|----|------|
| AC-1 | 关：不请求央视 |
| AC-2 | 开：与 E2-01 一致；陈旧条目策略见 PR（可选） |

### US-E2-04「国际（Alpha Vantage）+ LLM 中文」— Mo

**作为** 值班编辑，**我希望** `NEWS_SENTIMENT` + LLM，**以便** **`【国际】`** 仅见中文主标题。

| AC | 条件 |
|----|------|
| AC-1 | AV Key + `BRIEFING_LLM_*` 有效；至少 **在可译条件下** 有一条 **`【国际】`** 中文标题（若 AV 无稿或全因 LLM 删除则 0 条可接受，须有 `issues` 说明） |
| AC-2 | 可有英文 **原文链接**；飞书/HTML **主串不得仅为未译英文标题** |
| AC-3 | 默认 topics 覆盖 `economy_monetary` / `economy_macro` / `financial_markets` **至少其一**（可配置） |
| AC-4 | AV **429/403** → `issues` |
| AC-5 | **LLM 翻译失败**：**删除该条**国际要点；**不**阻断整次 compose |
| AC-6 | AV `limit` 与 **`【国际】`** 条数 **默认不超过 10**，受 **`BRIEFING_INTERNATIONAL_NEWS_LIMIT`**（或实现中等价变量）约束 |

**依赖**：E2-09

### US-E2-05「FMP 新闻」— 推迟

见 [`epic-3-deferred.md`](epic-3-deferred.md)（对应原 US-E2-05）。

### US-E2-06「合并 v0 + validate/render + E2E」— Mo

**作为** 开发者，**我希望** compose 产出 **v0** 文档并复用 EPIC-1 校验与渲染，发送与 E2-10 对齐。

| AC | 条件 |
|----|------|
| AC-1 | `validate` + `render` **通过** |
| AC-2 | `meta.date` 规则有文档 |
| AC-3 | **纯文本** 或 **富媒体** send **至少一条** E2E 跑通 |

### US-E2-07「定时（GitHub Actions）」— Mo

**作为** 运维，**我希望** **工作日 07:00（上海）** 自动发报；**周六、周日与香港公众假期** 不发。

| AC | 条件 |
|----|------|
| AC-1 | Secrets 齐全；工作日或 `workflow_dispatch` 可成功或日志可诊断 |
| AC-2 | **周末** 或 **香港公众假期**（以香港政府公布之公众假期历为准）**不发送** |

**实现提示**：`schedule` 为 **UTC**。推荐每日接近 07:00 上海时刻触发一次，脚本用 `TZ=Asia/Shanghai` 判断 **周一至周五** 且日期 **不在香港公众假期表**（年度 JSON / 权威 API，PR 写明来源）；否则 exit 0。勿再使用「内地调休历」。

### US-E2-08「无固定数字条」— Mo

| AC | 条件 |
|----|------|
| AC-1 | 默认输出 **无**多标的 **行情快照**；PR 附样例 |

### US-E2-09「配置与密钥」— Mo

| AC | 条件 |
|----|------|
| AC-1 | `.env.example` 含 **LLM、AV、RSS/开关、飞书、条数上限**等（配图见 §5 Q2：`send --image-url` 与 sidecar） |
| AC-2 | 文档指向 **GitHub Secrets** 清单 |

### US-E2-10「飞书配图 / 富文本」— Mo

| AC | 条件 |
|----|------|
| AC-1 | 有可用 **HTTPS 图片 URL**，来源遵循 **§5 配图策略**；飞书 **`post`** 或 **image+文本** |
| AC-2 | 降级纯文本须 **`issues`**；PR 截图与版权注意 |

### US-E2-11「部委列表页抓取」— C

| AC | 条件 |
|----|------|
| AC-1 | **法务 + 白名单** 后再做；**本 EPIC 不做** |

---

## 5. 运行参数与行为（原 Q1～Q6，已确认）

### Q2 说明：「图片来源」指什么？

飞书里的 **那一张图**，图片的 **URL 从哪来**。compose 将 RSS中 **HTTPS** `enclosure`写入 **`*.sidecar.json`**；去解析门户「头图」**不稳定**，不作默认。**不设**环境变量兜底 URL（已移除 `BRIEFING_FALLBACK_IMAGE_URL`）。

**采纳策略（默认，可改 PR）**：

1. **send / e2e**：若传入 **`--image-url`（HTTPS）**，**优先**于 sidecar。  
2. **否则**：使用 sidecar 中的 **`featured_image_url`**（来自 compose 所选 RSS 条的 HTTPS `enclosure`）。  
3. **皆无**：仍发送 **`post`**，正文**无** `img` 行（无 `FEISHU_IMAGE_SKIPPED`）；**post 失败**时降级纯文本并记 **`FEISHU_RICH_FALLBACK`**（见 US-E2-10）。

### 确认表

| 编号 | 结论 |
|------|------|
| Q1 | **香港公众假期**：与 **内地假期/调休** 脱钩；不发送日 = **周六、周日** + **香港公众假期**；假期数据来源 PR 说明（建议政府假期表 JSON 年度更新） |
| Q2 | 配图 **§5 默认链**：`--image-url` → sidecar（HTTPS enclosure）→ 无图 post；post 失败再降级文本 |
| Q3 | LLM 失败：**删除该条**国际要点；**不**阻断整次 compose |
| Q4 | **国际**默认 **10 条**（AV `limit`/展示一致上限），**`BRIEFING_INTERNATIONAL_NEWS_LIMIT`** 可改 |
| Q5 | 飞书 **post/图片** 权限：**已开通** |
| Q6 | **国内**合并去重后默认 **最多 10 条**，**`BRIEFING_DOMESTIC_MAX_BULLETS`** 可改 |

---

## 6. 实现备忘

- CLI：`compose`（产出 `*.sidecar.json`：RSS **HTTPS** `enclosure` 配图 URL）、`send`/`e2e`（`--image-url` → sidecar）、`daily-gate`（CI 闸门）  
- **香港假期**：`hk_public_holidays.json`（按年更新）；`daily-gate` 默认 **周一至周五且非港假** 为 RUN；**`BRIEFING_DAILY_GATE_STRICT=false`** 时不拦 **周末与港假**（仅调试）  
- **定时**：`.github/workflows/briefing-daily.yml`（UTC `0 23 * * *` ≈ 次日 **07:00 Asia/Shanghai**）+ `workflow_dispatch`  
- **错误码**：[`briefing-error-codes.md`](briefing-error-codes.md)（含 RSS、AV、LLM、飞书配图/降级）  
- **`meta.date`**：compose 使用 **Asia/Shanghai** 的 **当日 `YYYY-MM-DD`**

---

## 7. 相关文档

- [`configuration.md`](configuration.md)（配置分层）  
- [`epic-11-professional-edition-briefing.md`](epic-11-professional-edition-briefing.md)（EPIC-11：专业版多段晨报，并行轨，**不改变本文**）  
- [`epic-3-deferred.md`](epic-3-deferred.md)（FMP）  
- [`adr/001-python-uv-and-github-actions.md`](adr/001-python-uv-and-github-actions.md)
