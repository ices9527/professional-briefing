# EPIC-11：专业版多段晨报（TrendRadar 信息架构）

本文是仓库内 **EPIC-11 唯一权威说明**（范围、数据契约、依赖）。Obsidian 人读副本：`Documents/Obsidian Vault/专业晨报-EPIC/EPIC-11-专业版多段晨报-TrendRadar轨.md`（与本文对拍时 **以 Git 为准**）。

## 0. 定位与边界

**作为** 同一仓库「专业晨报」产品下的 **可选呈现轨**，**我希望** 在 **不修改 EPIC-2 范围与 DoD** 的前提下，产出 **信息架构对齐** `demos/trendradar-reference/professional-briefing-trendradar-style-demo.html` 的 **扩展 HTML**（多区块：快照、综述、分栏要闻、市场一览、双时间轴等），**以便** 与 EPIC-2 的「标准版」（v0 契约 + 飞书）并行服务不同读者与渠道。

| 维度 | 决定 |
|------|------|
| 与 EPIC-2 | **不替代**；EPIC-2 继续交付 v0、`compose`/`send`、港假闸门、无多标的行情快照等 **既有承诺** |
| 产物 | **主要**为 **扩展 HTML**（第二套模板）；**v1 不向飞书发送专业版全文/长图**（标准版仍 EPIC-2；专业版进飞书见 **EPIC-3** 与 §4）；**图表（今日图表）** 在 **EPIC-11 v1 不做**（见 §2） |
| 数据 | **我方（产品/运营）寻找并提供** 行情、日历等 **结构化输入**；工程侧定义 **契约与 ingest**；要闻两栏：**按栏** 从 v0 与 B 的 `pro_news_sections` 合并（见 §5.5 · §5.7） |
| 仓库 | **同一** `professional-briefing` 仓库；可为扩展契约增加 schema、渲染与 CLI 子命令，**不**要求另立项目 |

---

## 1. 信息架构（与 Demo 对位）

v1 区块目标（无图表层级）：

1. **页头**：标题、kicker、生成时间/时区、可选 meta 格（如「数据源批次」「版本」）；语音入口仅 **占位或外链**，真 TTS **非 EPIC-11 v1 范围**。
2. **市场快照**：多标的 **价 + 涨跌幅（或等价）** + **来源/延时说明**（须可展示合规）。
3. **隔夜综述**：一段或多段 **叙述** + 文内 **链出**。**v1 默认**：每期 **均调用 LLM** 做受限总结（输入为当日 v0 要点与（若有）快照等）；**不假设** B 会提供「已有隔夜正文」。若 schema 日后支持 B 直灌正文，**非默认路径**，由 PR 单独约定是否跳过 LLM。
4. **国际要闻 / 大中华新闻**：结构化列表。**按栏** 规则（§5.7）：在满足触发条件时，**每一栏** 独立决定来自 v0 前缀拆解或来自 B；**不**做「整包两栏强制只信 B」。
5. **市场一览**：多格 **定性** 文案（美股、中国股票、美债、外汇、大宗等）；可由 **规则/模板**、**供数 JSON** 或 **LLM（有锚点）** 填充。
6. **经济数据日程（北京时间）**：时间 + 事件名 + 可选国家/重要性；来自 **供数**。
7. **央行与政府动态**：时间 + 事件名 + 可选链出；来自 **供数**（允许手工表为主）。
8. **风险提示与页脚**：与产品免责声明一致；可含 **数据截至时间、来源列表**。

**EPIC-11 v1 明确不包含**：内联 **图表**（柱状/折线等可编程图表）；若未来纳入，以 **EPIC-11 v2** 或独立用户故事排期。

---

## 2. 非目标（v1）

- 修改 **EPIC-2** 的 schema、定时策略或「无数字条」等已发布约束。
- **EPIC-11 v1 不实现**向飞书 **发送**专业版 HTML（不新增专业版 `send`）；**标准简报**仍仅走 EPIC-2 **`send`**。
- **未授权全文**转载；综述与一览须遵守与全局一致的 **链出与合规** 原则。
- **单一供应商锁定** 文案；具体 API 以 `.env.example` / 配置文档列 **可选实现**，数据由我方对接。

---

## 3. 数据契约（原则）

工程侧在实现阶段落盘 **JSON Schema**（建议：`schemas/briefing-professional.v0.json` 或与 v0 **合并扩展** 的单一文档，二选一在首个 PR 中 ADR 说明）。逻辑上至少区分：

| 输入类型 | 说明 |
|----------|------|
| `pro_market_snapshot` | 标的列表：名称、代码、价格、涨跌、货币、报价时间、`source_attribution` |
| `pro_overnight_narrative` | （可选）段落数组。**v1 默认不依赖**：综述由 **LLM 每期生成**（§5.8）；本字段供日后「直灌」等扩展，**非默认路径**。 |
| `pro_news_sections` | **可选**。见 §5.7：**按栏** + **触发条件 A**；键缺失/`null` 的栏回退 v0，数组（含 `[]`）的栏以 B 为准。其下要闻列表键名 **已定**：**`international`**（国际要闻）、**`greater_china`**（大中华新闻），值为字符串数组（元素格式由 schema PR 约束）。 |
| `pro_market_glance` | 多键短文案 |
| `pro_calendar_macro` | 宏观数据日程 |
| `pro_calendar_policy` | 央行与政府动态 |

**SLA**：供数须在 **每日晨报生成窗口** 前可用；缺失时对应 **区块降级**（隐藏或短提示 + `issues`），**不**伪造行情或虚构日程。

---

## 4. 渠道与 EPIC-3

- **浏览器 / 产物文件**：EPIC-11 **v1** 主交付为 **专业版 HTML 文件**（本地或 CI 产物；见 **`.gitignore`** 约定）。
- **飞书 · 标准版**：仍仅 **EPIC-2** `compose` → `send`（文本/post），**不**因 EPIC-11 改变。
- **飞书 · 专业版形态**：**不在 EPIC-11 v1 范围**内自动推送。若要把专业版送进飞书，走 **EPIC-3 飞书长图**：HTML（宜为 **专业版 HTML**）→ 截图/长图 → 飞书图片消息；输入哪套 HTML、开关与降级在 **EPIC-3** 文档与实现中约定。

---

## 5. 用户故事明细

约定：**Mo** 必须 · **S** 尽量 · **C** 明确推迟；验收条件 **AC-1…**。

### 5.0 用户故事一览（索引）

| ID | 标题 | 优先级 | 一句话价值 |
|----|------|--------|------------|
| US-E11-01 | 专业版数据契约与示例 | **Mo** | Schema + 示例 + 校验，避免供数字段静默漂移 |
| US-E11-02 | 供数 ingest | **Mo** | 从本地路径读 B；失败有 `issues`、不拖垮整进程 |
| US-E11-03 | 专业版 HTML 渲染（无图表） | **Mo** | 单页 HTML 对齐 TrendRadar Demo 信息架构（无「今日图表」） |
| US-E11-04 | 合并 v0 与供数并产出 HTML | **Mo** | 一条命令（`render-professional`）合成专业版 |
| US-E11-05 | 要闻分栏映射（按栏） | **Mo** | 国际/大中华可分别来自 v0 或 B（§5.7） |
| US-E11-06 | 降级与 6.2 | **Mo** | 单块失败可追踪、禁止用假数据填空 |
| US-E11-07 | 配置与文档 | **S** | `.env.example` / `configuration.md` 列出 EPIC-11 变量 |
| US-E11-08 | 隔夜综述 LLM（v1） | **Mo** | 默认每期 LLM 综述；失败固定降级句 + `issues` |
| US-E11-09 | 可编程图表模块 | **C（v2）** | 「今日图表」类模块，非 v1 DoD |
| US-E11-10 | 市场快照供数（同仓独立脚本，方案 A） | **Mo** | 同仓库内独立脚本 + **独立 Workflow** 写入 B 的 `pro_market_snapshot`；标的由 **YAML** 配置 |

**运维前置（快照 / US-E11-10）**：凭据与环境就绪清单见 **§5.0.5**（与 §5.0.4「需提供」对照）。

**引擎侧（Mo）与供数侧**：US-E11-01～06、**08**、**10** 为 v1 **Mo**（含快照供数自动化）；US-E11-07 为 **S**。US-E11-10 采用 **方案 A**：与 **`briefing-daily` 解耦**，通过 **另建 Workflow** 更新 B；细则见 **§5.0.1～5.0.5**。

### 5.0.1 供数 B 与快照：写入策略（**工程建议**，产品可采纳）

| 议题 | 建议 | 理由 |
|------|------|------|
| **Merge 还是整文件覆盖** | **Merge**：脚本只更新 **`pro_market_snapshot`**（及实现时约定的辅助字段），**保留** B 内 `pro_market_glance`、`pro_calendar_*`、`pro_news_sections`、`branding` 等 | 避免覆盖编辑手工维护的日程/一览/要闻覆盖 |
| **是否把每日 B 提交 Git** | **默认不提交**「日更全量 B」；仓库保留 **空壳/示例**（如 `demos/briefing.pro-payload.v0.json` 或 `examples/`） | 减噪、减误提交；生产 B 留在 **runner 工作区** 或 **artifact**，与 `render-professional` 路径约定一致即可 |

### 5.0.2 独立 GitHub Workflow 与密钥（**产品已定：另建 Workflow**）

- **独立 workflow 文件**（名称实现时自定，如 `pro-market-snapshot-daily.yml`）：职责为 **读 YAML 标的清单 → 按链路透拉取 → Merge 写入 B**（路径同 `BRIEFING_PRO_PAYLOAD_PATH` / 默认 `demos/briefing.pro-payload.v0.json`）。**不**并入 `briefing-daily.yml` 的必选步骤（方案 A）。  
- **调度**：建议 **早于** `briefing-daily` 足够时间执行（如 **15～30 分钟**），或两 workflow 同仓内用 **artifact / 约定路径**衔接（实现 PR 定稿）。  
- **密钥**：**Finnhub** 使用环境变量 **`BRIEFING_FINNHUB_API_KEY`**（**已定**）。**GitHub Actions** 写入 **Secrets**；**本地**写入 **`.env`**（不入库），**同名**即可。实现 PR 须同步 `.env.example` 与 `configuration.md`。

### 5.0.3 市场快照标的清单（**YAML，可配置**）

以下为 **规范示例**（实现时文件路径以 PR 为准，建议 `config/pro-market-snapshot.tickers.yaml`）。**`region`** 用于选择 **大中华区链** vs **国际链**（与产品讨论的 AKShare / Finnhub / yfinance / 新浪降级一致；**实现 PR 映射到具体调用**）。

- **`symbols` 下各源**：实现阶段按真实 API 补全；表中 **`null` 表示待实现或未使用** 。  
- 增删标的：原则上 **只改 YAML**，不改 Python 硬编码列表（**US-E11-10 验收倾向**）。
- **纳斯达克（已定）**：指 **纳斯达克综合指数 IXIC**，行情符号 **`^IXIC`**（YAML 中 `nasdaq_ixic`）。

### 5.0.4 快照源：需你方提供的内容（清单）

实现 US-E11-10 时，数据源侧 **需要你准备**如下（无 Key 的源亦列出，便于运维心里有数）：

| 数据源 | 你需提供 | 放入何处 | 说明 |
|--------|----------|----------|------|
| **Finnhub** | 在 [finnhub.io](https://finnhub.io) 注册账号并创建 **API Key** | 本地：`.env` 中 `BRIEFING_FINNHUB_API_KEY`；CI：仓库 **Actions → Secrets** 同名 | 国际链 **主源**（标普、纳指 IXIC、部分港股/加密等，以 YAML 为准）；注意免费层 **调用频率** |
| **AKShare** | **无 Key** | 仅需在运行环境安装依赖（`pip`/`uv`） | 大中华链 **主源**；依赖 Python 包与 **网络可达性**（CI runner 需能访问数据源） |
| **yfinance** | **无 Key** | 同安装依赖 | **降级**用；非官方接口，延迟与稳定性以实际为准 |
| **新浪 sinajs** | **无 Key** | 无需配置，脚本内 HTTP | **最后降级**；部分标的见 YAML，**格式需实现侧解析** |

**不要求你单独提供**的：各标的 **具体 symbol 映射**以仓库内 **YAML**（§5.0.3）为单一配置源；若日后增加 **FMP** 等付费源，另开故事并在表中补「Key + Secret 名」。

```yaml
version: 1
defaults:
  source_chain_greater_china: [akshare, yfinance, sina]
  source_chain_global: [finnhub, yfinance]
instruments:
  - id: sse_composite
    display_name: 上证指数
    region: greater_china
    symbols: { akshare: "000001", finnhub: null, yfinance: "000001.SS", sina: "sh000001" }
  - id: csi300
    display_name: 沪深300
    region: greater_china
    symbols: { akshare: "000300", finnhub: null, yfinance: "000300.SS", sina: "sh000300" }
  - id: hsi
    display_name: 恒生指数
    region: greater_china
    symbols: { akshare: "HSI", finnhub: "^HSI", yfinance: "^HSI", sina: "hkHSI" }
  - id: hstech
    display_name: 恒生科技
    region: greater_china
    symbols: { akshare: "HSTECH", finnhub: "^HSTECH", yfinance: "^HSTECH", sina: null }
  - id: sp500
    display_name: 标普500
    region: global
    symbols: { akshare: null, finnhub: "^GSPC", yfinance: "^GSPC", sina: "gb^GSPC" }
  - id: nasdaq_ixic
    display_name: 纳斯达克
    region: global
    symbols: { akshare: null, finnhub: "^IXIC", yfinance: "^IXIC", sina: "gb^IXIC" }
  - id: btc
    display_name: 比特币
    region: global
    symbols: { akshare: null, finnhub: "BINANCE:BTCUSDT", yfinance: "BTC-USD", sina: "gb_BTCUSD" }
  - id: brent
    display_name: 布伦特原油
    region: global
    symbols: { akshare: null, finnhub: null, yfinance: "BZ=F", sina: null }
  - id: dxy
    display_name: 美元指数
    region: global
    symbols: { akshare: null, finnhub: null, yfinance: "DX-Y.NYB", sina: null }
  - id: usdcny
    display_name: 人民币汇率
    region: global
    symbols: { akshare: null, finnhub: null, yfinance: "USDCNY=X", sina: null }
```

**说明**：`brent` / `dxy` / `usdcny` 的 **Finnhub** 符号需在实现时按官方文档填入；上表 **`null`** 表示当前规范占位。`布伦特` 默认 yfinance 使用 **`BZ=F`**（布伦特连续）；若产品要 WTI 可另开 `id` 或改 `yfinance` 符号。

### 5.0.5 US-E11-10：运维前置与用户故事勾稽

**目的**：把「市场快照」相关的 **运维准备** 写进 EPIC，与 **US-E11-10** 验收、独立 workflow 上线对齐；与 §5.0.4「需提供什么」**一一对应**。

| 前置项 | 用户故事 | 完成标准（验收时核对） |
|--------|----------|------------------------|
| **Finnhub API Key** | US-E11-10（AC-1、AC-2：workflow/脚本可调用国际链） | ① 本地 **`.env`** 已设置 `BRIEFING_FINNHUB_API_KEY`（**不**提交 Git）；② **GitHub Actions → Secrets** 已创建 **同名** Secret，供 **独立快照 workflow** `env` 注入 |
| **无 Key 源就绪** | US-E11-10（AC-6：降级链） | 实现 PR 在 **依赖文件** 中声明 `akshare` / `yfinance` 等；CI **网络**可访问对应端点（失败时走降级，不伪造） |
| **YAML 标的** | US-E11-10（AC-3） | 仓库内提交 **`config/pro-market-snapshot.tickers.yaml`**（或 PR 最终路径），内容与 **§5.0.3** 规范一致 |

**产品进度记录（非自动状态）**：**Finnhub** 密钥 **已在本地 `.env` 与 GitHub Actions Secrets 完成配置**（运维已操作）。**新 fork / 新环境** 仍须按上表自行配置；复制本文时可删去本段或改写日期。

**与 US-E11-10 DoD 的关系**：独立 workflow **首次合并前**应满足表中 **Finnhub** 行；无 Key 行与 YAML 行随 **E11-W10** 实现 PR 关闭。

### 5.1 建议实施顺序（依赖）

1. US-E11-01（契约 + 示例 + CI 校验）  
2. US-E11-02（供数 ingest，至少本地路径）  
3. US-E11-03（专业版 HTML 渲染，无图表；可用 fixture 合并对象测渲染）  
4. US-E11-04（CLI：v0 JSON + 供数 → 合并 → HTML）  
5. US-E11-05（要闻 **按栏** 映射；常与 E11-04 **同一 PR** 实现）  
6. US-E11-08（隔夜综述 **LLM**，v1 **Mo**）  
7. US-E11-06（降级与 6.2）  
8. US-E11-07（文档与 Secrets 清单）— **S**  
9. US-E11-09（可编程图表）— **C（v2）**  
10. US-E11-10（市场快照供数 + 独立 Workflow + YAML）— **Mo**；依赖 US-E11-01；可与管线工程 **并行开发**，但 **v1 整体 DoD** 须含本故事闭环

---

### US-E11-01「专业版数据契约与示例」— Mo

**作为** 开发者，**我希望** 有 **版本化 JSON Schema** 与 **全字段示例**，**以便** CI 与人工能校验供数与合并结果、避免静默字段漂移。

| AC | 条件 |
|----|------|
| AC-1 | 仓库内存在 **`schemas/briefing-professional.v0.json`**（或经 ADR 说明的 **合并扩展单一 schema**）；含 §3 所列逻辑块的最小字段 |
| AC-2 | **`examples/briefing-professional.v0.example.json`**（或等价路径）通过 schema 校验 |
| AC-3 | CI 或 `pytest` 对示例做 **校验回归**（与 EPIC-1 校验风格一致） |
| AC-4 | **已定为双文件**（v0 JSON + B）；若将来引入 bundle 须 ADR |

**依赖**：无（可与 EPIC-2 并行起草）。

---

### US-E11-02「供数 ingest」— Mo

**作为** 运维，**我希望** 系统在运行时能读取 **我方提供的结构化供数**，**以便** 快照、日历、一览、综述等区块有真实输入。

| AC | 条件 |
|----|------|
| AC-1 | **至少支持一种**来源：仓库内 **文件路径**（相对 repo root 或显式绝对路径，由配置/CLI 指定） |
| AC-2 | JSON **解析失败**或 **schema 校验失败** → 写入 **结构化 `issues`**（或等价错误码）；**不**因供数 alone 崩溃整进程（除非 CLI 显式 `--strict` 若实现） |
| AC-3 | 供数 **缺失**某可选块时，对应 **HTML 区块降级**（隐藏或显示简短「本日无数据」类提示，文案在 PR 中固定） |
| AC-4 | **v1 仅支持从本地路径读 B**（含 checkout 工作区内的仓库相对路径）；**HTTPS 拉取 B** 不纳入 v1（延至 v1.1+）；PR 说明超时/体积上限 |

---

### US-E11-03「专业版 HTML 渲染（无图表）」— Mo

**作为** 读者，**我希望** 在浏览器中打开 **单页 HTML**，版式与信息架构 **对齐** `professional-briefing-trendradar-style-demo.html`，**以便** 一览快照、综述、分栏要闻、一览与双时间轴。

| AC | 条件 |
|----|------|
| AC-1 | 含 §1 所列 **全部 v1 区块**（页头、市场快照、隔夜综述、国际要闻、大中华新闻、市场一览、宏观日程、政央动态、风险提示/页脚）；**不含**可编程图表区 |
| AC-2 | **移动端**可读（viewport + Demo 同级响应式意图；具体断点以 PR 截图或说明为准） |
| AC-3 | 外链、用户可见文本 **经转义**，无注入；样式可 **内联于单文件** 或约定模板路径（PR 说明） |
| AC-4 | **语音按钮**：**占位或禁用**即可（真 TTS 非 v1）；页头 meta 格可为空 |

---

### US-E11-04「合并 v0 与供数并产出 HTML」— Mo

**作为** 开发者，**我希望** **一条命令**（或固定两步顺序）能把 **EPIC-2 的 v0 JSON** 与 **专业版供数** 合成并渲染，**以便** 定时或本地一键出专业版。

| AC | 条件 |
|----|------|
| AC-1 | 输入：**已校验或可校验的 v0 `BriefingDocument` JSON** + **供数 JSON**（或 US-E11-01 决定的 **单一合并文档**） |
| AC-2 | 输出：**专业版 HTML 文件路径** 可配置；可选同时写出 **合并后的中间 JSON** 便于排错（**S**，PR 定） |
| AC-3 | `meta.date` / 标题与 v0 **一致或可覆盖规则** 在 PR 中写明（默认与 v0 `meta.date` 对齐） |

**依赖**：US-E11-01、US-E11-02、US-E11-03；**硬依赖** EPIC-2 `compose` 产出 v0。

---

### US-E11-05「要闻分栏映射（按栏）」— Mo

**作为** 值班编辑，**我希望** **国际**与**大中华**两栏 **可分别** 来自 v0 或来自 B，**以便** 只覆盖其中一栏时不必重复供稿。

| AC | 条件 |
|----|------|
| AC-1 | **触发按栏逻辑的前提**（§5.7 D2）：B 中存在 **`pro_news_sections` 对象**，且 **`international`** 与 **`greater_china`**（键名 **已定**，见 §3）至少一侧为 **非空数组**。若不满足（含 `pro_news_sections` 缺失、或存在但两侧皆无「非空数组」），则 **两栏均** 从 v0 `bullets` 按 **`【国内】` / `【国际】`** 前缀拆解。 |
| AC-2 | **按栏规则**（§5.7 D1）：在 AC-1 已触发的前提下，对 **国际**、**大中华** **分别**判断：该栏在 B 中 **键缺失或为 `null`** → 该栏用 v0 前缀拆解；该栏在 B 中为 **数组**（**含** `[]`）→ 该栏 **仅以 B 为准**（`[]` 表示故意空态，**不**回退 v0）。 |
| AC-3 | 两栏渲染结果均为空时，页面显示 **明确空态**（非伪造新闻） |

**依赖**：US-E11-04；EPIC-2 compose（v0 来源）。**细则**：§5.5 · §5.7。

---

### US-E11-06「降级与 6.2」— Mo

**作为** 读者，**我希望** 任一块坏数据或缺失 **不导致整页崩溃或假数据**，**以便** 信任简报诚实、可继续阅读其余区块。

| AC | 条件 |
|----|------|
| AC-1 | **单区块校验失败**：该区块降级 + **全局或区块级 `issues`** 可追踪（错误码或摘要与 [`briefing-error-codes.md`](briefing-error-codes.md) 扩展策略一致，PR 新增码须同步） |
| AC-2 | **禁止**用虚构行情、虚构日程 **填补**缺失供数（与 §3 SLA 一致） |
| AC-3 | 与全局 **6.2** 一致：不向用户展示「假装完整」的正文；页内短提示可接受 |

**依赖**：US-E11-02、US-E11-03。

---

### US-E11-07「配置与文档」— S

**作为** 运维，**我希望** `.env.example` 与 `configuration.md` **列出 EPIC-11 相关变量**，**以便** 配置供数路径、可选 URL、feature 开关。

| AC | 条件 |
|----|------|
| AC-1 | `.env.example` 含 **EPIC-11** 节（占位符与说明）；**无真实密钥** |
| AC-2 | `configuration.md` 列出 EPIC-11 **环境变量**（水印/页脚、日历上限等，见 §5.5）；v1 无 HTTPS ingest 则 **不**强制 Secrets 拉取 B |

---

### US-E11-08「隔夜综述 LLM」— Mo（v1）

**作为** 产品负责人，**我希望** **每次**生成专业版时系统 **默认调用 LLM** 基于 **当日 v0 要点与（若有）快照摘要** 产出 **受限**隔夜综述，**以便** v1 每日成稿且不依赖 B 预写正文。

| AC | 条件 |
|----|------|
| AC-1 | **默认路径**：**每期须调用 LLM** 生成隔夜综述（见 §5.8）。**仅**允许通过 **调试用**环境变量跳过 LLM（名称见 `.env.example`，**生产 cron 勿长期关闭**）。**v1 不将「B 已供隔夜正文」作为常规分支**；若将来 schema 支持 B 直灌综述，是否跳过 LLM 由后续 PR 约定，**非 v1 默认**。 |
| AC-2 | 提示词约束：**仅**使用输入要点/快照字段，**禁止**编造未出现的事实；**LLM 失败时**展示 §5.5 **固定降级句**（允许有限次重试后仍失败），并 **`issues`**；不得无说明空白 |
| AC-3 | 与 EPIC-2 **共用** `BRIEFING_LLM_*`（base URL / Key / Model）；见 §5.4 |

**依赖**：US-E11-04（合并管线可调用）。

---

### US-E11-09「可编程图表模块」— C（v2）

**作为** 读者，**我希望** 专业版含 **数据驱动的图表**，**以便** 对齐完整 TrendRadar 体验。

| AC | 条件 |
|----|------|
| AC-1 | **不在 EPIC-11 v1 DoD**；排期 **v2** 或独立 PR |
| AC-2 | 纳入时需 **可追溯数据源** 与 **许可** 说明 |

---

### US-E11-10「市场快照供数（同仓独立脚本 + 独立 Workflow，方案 A）」— **Mo**

**作为** 运维/数据负责人，**我希望** 在 **本仓库内** 用 **独立脚本** 与 **独立 GitHub Workflow**（与 `briefing-daily` 解耦）按 **YAML 可配置标的** 与约定优先级拉取/合并行情，并 **Merge** 写入 B 的 **`pro_market_snapshot`**，**以便** 专业版 HTML 默认有真实快照且不拖垮主流水线。

**方案约定（产品已选）**：**A** — **同仓**；**另建 Workflow**（§5.0.2）；**不**作为 `briefing-daily` 内必选步骤；密钥 **Secrets + 本地 .env**（§5.0.2）；标的清单 **§5.0.3 YAML**。单标的/整源失败时沿用 **数据层 / 区块级降级**，**不**伪造价格。

| AC | 条件 |
|----|------|
| AC-1 | 仓库内 **可执行入口**（如 `scripts/`）+ **文档**（README 或 `docs` 一节）：依赖、**环境变量与 Secrets 名称**、B 输出路径、与 `briefing-daily` 的 **时间先后** 建议 |
| AC-2 | **`.github/workflows/` 下独立 workflow**（名称自定）可在 CI 中跑通：checkout → 装依赖 → 跑脚本 → 产出可读的 B（路径与 `BRIEFING_PRO_PAYLOAD_PATH` 约定一致） |
| AC-3 | 标的列表来自 **仓库内 YAML**（规范见 §5.0.3；默认包含 **上证指数、沪深300、恒生指数、恒生科技、标普500、纳斯达克、比特币、布伦特原油、美元指数、人民币汇率**）；**增删标的以改 YAML 为主** |
| AC-4 | 写入策略优先 **Merge** `pro_market_snapshot` 入现有 B，**不**无意覆盖其它块（§5.0.1）；若 B 不存在可创建最小合法 JSON |
| AC-5 | 输出行项符合 **`schemas/briefing-professional.v0.json`** 中 `pro_market_snapshot`；**单标的失败**跳过该行；`source_attribution` **如实**标出实际数据源与延迟口径（文案模板 PR 定） |
| AC-6 | 实现 **分层降级**（大中华链 / 国际链，与 §5.0.3 `defaults.source_chain_*` 一致）；**可选** 短 TTL 缓存（PR 说明） |

**依赖**：US-E11-01；**运维前置**：§5.0.5（**Finnhub** 等）；**运行上** `briefing-daily` 或本地须在快照 workflow **成功写入 B 之后**再跑 `render-professional`（或接受快照空态降级）。

**非目标（本故事）**：不将快照步骤 **合并进** `briefing-daily.yml`；HTTPS 拉取 B 仍遵循 US-E11-02 v1 范围。

---

### 5.2 Definition of Done（EPIC-11 v1）

- 所有 **Mo** 故事（**E11-01～E11-06**、**E11-08** 与 **E11-10**）AC 完成并有证据（PR / 样例 HTML / workflow 运行记录 / 手工清单）  
- **S** 故事（**E11-07**）可随 v1 或紧跟发版，**不**作为 Mo 阻断条件（团队若要求 v1 必含文档，可将 E11-07 升为 Mo）  
- **`briefing-daily.yml`** 在 v1 中包含 **专业版 HTML** 生成步骤（与 §5.5流水线约定一致）  
- `ruff`、`pytest` 通过；**至少一份** 全字段供数示例 + 对应专业版 HTML  
- 与 `docs/epic-2.md` **无冲突**（并行轨、不修改 EPIC-2 schema/承诺）

---

### 5.3 术语说明（Q1 / Q2 / Q4）

若对下表「合并形态、供数网络、市场一览键」不熟悉，可先读本节。

**Q1「合并形态」在说什么？**

**常见误解**：「专业版是不是 **只用一个**专业版 JSON？」——**按当前 EPIC-11 设计，不是。**

- 专业版 **页面上的要闻**（大中华 / 国际两栏）默认来自 **EPIC-2 `compose` 已经写进 v0 的 `bullets`**（`【国内】` / `【国际】`），**不**要求你每天把同一条新闻再抄进专业版 JSON。  
- 专业版 JSON（**B**）主要装 **compose 不会自动产出的块**：市场快照、日程、市场一览、（可选）综述正文、品牌水印配置等。  
因此正常运行时至少是：**一份 v0 JSON（A）+ 一份专业版增量 JSON（B）**；渲染时 **在内存里合并**成一页 HTML。磁盘上可以是 **两个文件**，也可以事先脚本合成 **一个大 JSON（bundle）**——见下表。

程序要把 **A + B** 合成一页专业版 HTML：

| 角色 | 内容 |
|------|------|
| **A（v0）** | `BriefingDocument`：标题、`bullets`、免责声明、`meta`……通常来自 `compose`。 |
| **B（专业版供数）** | 快照、日历、市场一览、综述（可选）、`branding` 等。 |

「合并形态」只问：**A和 B 在磁盘上是分两个文件，还是预先打成一个大文件？**

| 方案 | 含义 | 特点 |
|------|------|------|
| **双文件** | 例如 `briefing.v0.json` + `briefing.pro-payload.json` | 与 EPIC-2产物 **解耦**；你只更新 B 时不用动 v0。**当前默认**。 |
| **单文件 bundle** | 一个 JSON 里 **同时包含** v0 全部字段 + B 的字段 | 只带一个文件出门方便；生成时要 **把 compose 结果和 B 写进同一文件**（脚本或 CI 一步完成）。 |

**若你坚持「只交一个 JSON 文件」**：应选 **bundle**，且该文件 **必须仍含** v0 里的 `bullets` 等（或由 CI 在跑 `compose` 后自动拼进去）；**不能**只有 B 否则要闻两栏没有默认来源（除非你在 B 里手工维护全套要闻，与 EPIC-2 脱钩——**不推荐**）。

**当前约定**：**双文件**（A+B）；若改 bundle 须 ADR 说明生成步骤。

---

**Q2「供数网络」在说什么？**（再白话一点）

只问一件事：**程序从哪里读到你的专业版 JSON（B）？**

- **本地路径**（无「网络」）：像从 **自己硬盘 / CI 工作目录** 打开文件——路径例如 `data/briefing-pro-2026-04-11.json`，不经过互联网下载。  
- **HTTPS**（有「网络」）：JSON 放在 **某个网址**上，程序运行时 **像浏览器下载**一样 `GET` 拉下来；若地址不公开，要在 GitHub Secrets 里配 **Token**。

类比：本地路径 = **从自家冰箱拿**；HTTPS = **让程序去网上取**（你要提供 URL 和钥匙）。

**与 GitHub 的关系**：若 B 放在 **本仓库某路径**（已 commit 或由 CI 前一步写入工作目录），`actions/checkout` 之后程序仍是对 **工作区内的文件路径** 读取，**属于本地路径**，**不必**理解为「从 GitHub 网站再下载一次」。只有 B **仅**托管在 **raw URL / 对象存储** 且未出现在 checkout 目录时，才属于 **HTTPS 拉取**。

**当前约定**：**v1 必须会做「从本地路径读 B」**；**v1 不实现 HTTPS 拉 B**（延至 v1.1+，见 §5.5）。

---

**Q4「市场一览键名」在说什么？**  
「市场一览」是页面上 **多块小摘要**（Demo 里类似：美股、中国股票、美债、外汇、大宗）。「键名」指：schema 里是每个格子 **固定死五个名字**，还是 **你们想加多少块就多少块、名字任意**。

| 方案 | 含义 |
|------|------|
| **固定五键** | Schema 规定五个槽位（与 Demo 一致），缺省可空。 |
| **自由 key** | `{"美股": "…", "自定义板块": "…"}` 任意键值对，渲染按顺序或配置排序。 |

**当前约定**：**固定五键**（美股、中国股票、美债、外汇、大宗）+ 可选 **`extra`** 数组或键值扩展（首个 schema PR 二选一写死一种，避免渲染歧义）。**产品已口头确认「可以」按此执行。**

---

### 5.4 已定结论（产品确认）

| # | 结论 |
|---|------|
| Q1 | **双文件**：**v0 JSON（compose）+ 专业版供数 JSON（B）**；见 §5.3。若只要 **磁盘上一个文件**，须用 **bundle**（ADR）。 |
| Q2 | **v1 仅从本地路径读 B**；**v1 不做 HTTPS 拉 B**（§5.3类比仍适用，供 v1.1+ 参考）。 |
| Q3 | **宏观日程**、**政央动态** **分开**限制条数：各 **最多 5 条**。环境变量建议 **`BRIEFING_PRO_CALENDAR_MACRO_MAX`**、**`BRIEFING_PRO_CALENDAR_POLICY_MAX`**，默认值均为 **`5`**（实现 PR 可微调键名，须在 `.env.example` 统一）。 |
| Q4 | **固定五键** + 允许 **可配置扩展**（见 §5.3）；**已确认。** |
| Q5 | **水印与页脚**：**以环境变量为主**（如 **`BRIEFING_PRO_WATERMARK_TEXT`**、**`BRIEFING_PRO_FOOTER_LINE`**，最终实现名以 PR / `.env.example` 为准）；**可定制**。**不使用「TrendRadar」作为默认商标**（Demo 仅为样式参考）。 |
| Q6 | **与 EPIC-2 共用** `BRIEFING_LLM_*`。**综述 LLM 失败**时须 **可见降级** + `issues`，**禁止**无说明空白，**禁止**编造事实。**固定降级句**（可配置开关但默认须为此句，见 §5.5）。 |

§7 中 **行情供应商** 等仍待法务/采购；**§7 第 3、4 点**已由本节 Q5、Q6 **部分关闭**。

---

### 5.5 实现参数一览（已定，便于 PR 对拍）

| 项 | 决定 |
|----|------|
| **要闻 `pro_news_sections`** | **按栏**（§5.7 D1）+ **触发条件 A**（§5.7 D2）：见 `US-E11-05`。 |
| **B 的读取方式（v1）** | **仅本地路径**（含仓库内相对路径）；**无 HTTPS ingest**。 |
| **日程条数** | **两变量**，**宏观**、**政央** 各默认 **5** 条上限（§5.4 Q3）。 |
| **水印 / 页脚** | **环境变量** 配置（§5.4 Q5）。 |
| **综述 LLM** | **v1 Mo**；**默认每期调用**总结，**不假设** B 含「已有隔夜正文」（§5.8）；失败固定句见下行。 |
| **综述 LLM 失败固定句** | 正文展示（转义后）：「本日综述未能自动生成，请以下方「国际要闻」「大中华新闻」中的要点及原文链接为准；若需排查原因，请查看本期 `issues` 中的说明。」 可同时 **有限次重试**；仍失败则显示该句 + `issues`。 |
| **GitHub Actions** | **v1**：**`briefing-daily.yml`** 在 `compose` / `render` 之后含 **专业版 HTML**（§5.7 D3）。**另建独立 workflow** 负责 **市场快照 → 写 B**（US-E11-10 / §5.0.2），**不**并入 `briefing-daily` 必选步骤。 |
| **CLI 子命令（v1）** | 暂定 **`render-professional`**（§5.7 D5）；形如 `python -m professional_briefing.cli render-professional --v0 … --pro-payload … --out …`（参数名以 PR 为准）。 |
| **B 的默认路径（固定路径策略）** | **仓库内单一固定相对路径**，便于 CI 与本地一致：暂定 **`demos/briefing.pro-payload.v0.json`**（与 `demos/briefing.daily.v0.json` 同目录）。可通过环境变量 **`BRIEFING_PRO_PAYLOAD_PATH`** 覆盖；未设置时使用该默认。**若首 PR 改用其他路径，须同步 workflow、`.env.example` 与本文。** |
| **专业版 HTML 与 Git** | 日更/流水线生成的专业版 HTML **不入库**：见仓库根 **`/.gitignore`**（`demos/briefing.professional*.html`）。**参考用静态 Demo** 仍放在 `demos/trendradar-reference/` 等已跟踪路径。 |

---

### 5.6 执行拆分：迭代包

> 本节把 §5 中 **US-E11-01～10**（及 09 v2）落成 **可逐包提交的实现顺序**。§5.7（D1～D5）**已定**。

**与上级 US 的映射**

| 迭代包 ID | 目标（交付物） | 覆盖的 US |
|-----------|----------------|-----------|
| **E11-W1** | `schemas/briefing-professional.v0.json` 定稿 + 示例 JSON + 校验测试（pytest/CI） | E11-01 |
| **E11-W2** | 从 **本地路径**读 B → 解析 → 按 professional schema 校验；失败产出结构化 `issues` / 错误码草案 | E11-02 |
| **E11-W3** | **合并内核**：读入 v0（`BriefingDocument`）+ 已校验的 B →生成 **渲染用视图对象**；内含 **要闻按栏**（E11-05）、**双日历截断**（两 env 各 5）、**水印/页脚**从 env 注入 | E11-04（逻辑）、E11-05 |
| **E11-W4** | **专业版 HTML**：单函数/模块输出整页字符串，对齐 TrendRadar Demo 结构，**无图表** | E11-03 |
| **E11-W5** | **CLI**：子命令 **`render-professional`**（可 PR 微调）串联读 v0 + B → 合并 → 写 HTML；**并**更新 **`briefing-daily.yml`** 增加专业版 HTML 一步（§5.7 D3，可与本包同 PR） | E11-04（外壳）· DoD |
| **E11-W8** | 综述 **LLM**（v1 **Mo**）+ 固定降级句 + 重试；挂入合并管线或 CLI | E11-08 |
| **E11-W6** | **分块降级**、错误码写入 [`briefing-error-codes.md`](briefing-error-codes.md)、与 6.2 一致 | E11-06 |
| **E11-W7** | `.env.example`（EPIC-11 节）+ `configuration.md` 补充 | E11-07（S） |
| **E11-W10** | 快照脚本 + **YAML 标的** + **独立 workflow** + Merge 写 B；Secrets / `.env` 文档 | E11-10（**Mo**） |
| **E11-W9** | 可编程图表（**C / v2**） | E11-09 |

**推荐依赖顺序**：`W1 → W2 → W3 → W4 → W5 → W8 → W6`；**`W10` 与 `W5` 可并行或紧随 W1**（快照不阻塞渲染管线首次合并，但 **v1 DoD** 须含 W10）；`W7` 与 `W5` 可并行；`W9` 另立项。

**每个迭代包建议附**：样例输入文件、生成 HTML 截图或快照测试（除 W1 可仅 JSON fixture）。

---

### 5.7 拆分结论（D1～D5，**已确认**）

| # | 结论 |
|---|------|
| **D1** | **按栏**：对 **国际**、**大中华** **分别**判断。B 中该栏 **键缺失或为 `null`** → 该栏用 v0 **`【国际】` / `【国内】`** 前缀拆解。B 中该栏为 **JSON 数组**（**含** `[]`）→ 该栏 **仅以 B 为准**；`[]` 为 **故意空态**，不回退 v0。 |
| **D2** | **条件 A**：当 B 中存在 **`pro_news_sections` 对象**，且 **`international` 与 `greater_china`（键名已定，见 §3）至少一侧为「非空数组」**时，进入 **按栏**流程（对两侧分别套用 D1）。否则（`pro_news_sections` 缺失，或存在但**两侧都没有非空数组**）→ **两栏均** 仅从 v0 前缀拆解。 |
| **D3** | **v1** 在 **`briefing-daily.yml`** 中 **增加**生成专业版 HTML 的步骤（具体路径、artifact 策略见 PR）。 |
| **D4** | **综述 LLM（E11-08 / W8）为 v1必做（Mo）**，已写入 §5.1 · §5.2 · `US-E11-08`。 |
| **D5** | **CLI 子命令**指：在终端执行 `python -m professional_briefing.cli <子命令>` 时，`<子命令>` 的名字（与现有 `compose`、`render`、`send` 并列）。**暂定 v1 子命令名**：**`render-professional`**；完整示例：`uv run python -m professional_briefing.cli render-professional --v0 <v0.json> --pro-payload <B.json> --out <out.html>`（**参数名以 PR 为准**）。若需改名，在首个 CLI PR 中一次性调整并更新本文 §5.5。 |

---

### 5.8 综述 LLM（**产品已定**）

**默认行为（v1）**：**每次**生成专业版时 **调用 LLM** 生成隔夜综述（在有关闭开关、失败降级的前提下）。**不将「B 已提供隔夜正文」作为默认或常规分支**——即 **默认不存在**「已有隔夜正文、因而跳过 LLM」的流程；B 的常态职责 **不包含**预写综述。

**调试用**：可通过环境变量 **跳过 LLM**（见 `US-E11-08` AC-1），生产勿长期开启。

**扩展（非 v1 默认）**：若日后在 B 中增加「直灌综述」字段并希望 **有正文则跳过 LLM**，由 **单独 PR** 约定字段名与判定，**不改变**上述默认。

---

## 6. 依赖关系

- **硬依赖**：EPIC-2 已可提供稳定 `BriefingDocument`（或等价 compose 输出）以供要闻映射。  
- **软依赖**：EPIC-3 若要做「专业版长图」，以 EPIC-11 HTML 为输入之一。  
- **与 EPIC-4/5/6…**：长期可收敛为「自动采集日程/快照」；**EPIC-11 v1 允许** 日程与快照 **完全来自我方供数**，不与 EPIC-4/5 的自动化进度强绑定。

---

## 7. 待产品/法务确认（开放问题）

以下不影响撰写本 EPIC，但 **首个对接数据源的 PR 前** 建议闭环：

1. **行情**：选用哪类供应商、展示许可与 **延时/实时** 标注口径。  
2. **供数通道（运维）**：v1 已定为 **仓库/工作区内路径**；若日后需 **对象存储 / 受控 HTTPS** 拉 B，在 v1.1+ 另开故事并与 Secrets 策略对齐。  

**已确认（见 §5.4 · §5.5 · §5.7 · §5.0）**：综述 LLM **v1 Mo**、**共用** `BRIEFING_LLM_*`；失败用 **固定降级句**。水印/页脚 **环境变量**。要闻 **`pro_news_sections`：按栏 + 触发条件 A**（§5.7）。日程 **分两上限各 5**。v1 **无 HTTPS ingest**；**`briefing-daily.yml` 增加专业版 HTML**。CLI 子命令暂定 **`render-professional`**。默认 **不** 使用 TrendRadar 商标。**市场快照供数 US-E11-10 为 Mo**：**同仓**、**独立 Workflow**、**YAML 配置标的**（§5.0.3）；**Finnhub** 密钥名为 **`BRIEFING_FINNHUB_API_KEY`**（Secrets + 本地 `.env`）。**纳斯达克** 指 **IXIC**（`^IXIC`）。详见 §5.0.4 **快照源清单**、§5.0.5 **运维前置与 US-E11-10 勾稽**（含 Finnhub 配置进度记录）。

---

## 8. 相关文档

- [`epic-2.md`](epic-2.md)（标准版 EPIC-2）  
- [`configuration.md`](configuration.md)  
- Demo：`demos/trendradar-reference/professional-briefing-trendradar-style-demo.html`
