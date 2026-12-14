# Claude-BugHunter — 使用指南（繁體中文）

> **語言：** [English](USAGE.md) · **繁體中文**（英文版為正式版本，如有出入以英文版為準）

一份實用指南，說明如何用 85 技能的 Claude-BugHunter 技能包進行漏洞獵捕（賞金計畫、授權滲透測試、CTF、漏洞研究）**以及針對企業目標的外部紅隊委任**。本文涵蓋技能包內容、如何組合，以及如何在真實委任中從接案到取得賞金（或最終客戶交付物）實際使用。

> 本分支另新增四項面向**正式資安健診 / 滲測交付**的能力（覆蓋率矩陣、PoC 重放驗證、健診報告模板、Retest 閉環）。詳見 [docs/新功能-繁中.md](docs/新功能-繁中.md)，並已整合進下方第 1 與第 5 節。

---

## 0. 全新上手？從這裡開始

本節適合**從未用過本技能包、沒用過 Claude Code、或沒做過漏洞獵捕**的人。若你對其中任何一項已熟悉，可略讀至第 1 節。

### 這個技能包用白話說是什麼？

它是一組 85 個 markdown 檔案（稱為**技能 / skills**），把 Claude Code 變成有方法的漏洞獵捕助手。

沒有技能包時，問 Claude「這是 XSS 嗎？」只會得到泛泛的答案。安裝後，同樣的問題會載入 `hunt-xss` 技能——內含取自 681+ 份揭露報告的具體偵測模式、實際有效的 payload，以及防止你送出誤報的驗證關卡。

你不需要「學會」這個技能包。安裝一次，之後用白話描述你在測什麼，相關技能就自動載入。你跟 Claude 一起讀它、照步驟做。

### 開始前你**需要**的

1. **一台 macOS、Linux 或 Windows 筆電**——macOS/Linux 用 bash，Windows 用原生 PowerShell。
2. **已安裝 Claude Code**（https://claude.ai/download）——是 CLI 應用程式，不是瀏覽器裡的 Claude.ai。
3. **Claude 付費方案**（Pro/Team/Max）或有額度的 Anthropic API key。免費 Claude.ai 不含 Claude Code。
4. **開啟終端機**，並願意複製貼上 3 道指令。
5. **一個你有授權測試的目標**——意即：(a) 你擁有它、(b) 它在賞金計畫的範圍內清單上、(c) 你有簽署的滲透測試委任書、或 (d) 它是刻意設計成易受攻擊的練習站（OWASP Juice Shop、Vulnweb、HackTheBox 等）。

### 你**不需要**的

- ❌ 不需要會寫 exploit，技能內含可用 payload。
- ❌ 不需要會 Burp Suite，它是選用的，技能用 curl + 瀏覽器即可。
- ❌ 不需要已有賞金帳號，可先在 OWASP Juice Shop 練習。
- ❌ 不需要讀完全部 85 個技能，它們會在相關時自動載入。
- ❌ 不需要懂 Python，只要 `python --version` 能跑（macOS/Linux 跑 `python3 --version`）。

### 你的前 30 分鐘

打開終端機，複製貼上對應你平台的區塊：

```bash
# macOS / Linux
# 1. 取得技能包
mkdir -p ~/security-research && cd ~/security-research
git clone https://github.com/elementalsouls/Claude-BugHunter.git
cd Claude-BugHunter

# 2. 安裝（把 85 技能 + 16 指令複製到 Claude Code）
bash scripts/install.sh

# 3. 重新載入 shell 讓 'hunt' 指令可用
source ~/.zshrc 2>/dev/null || source ~/.bashrc

# 4. 驗證——不帶參數跑 'hunt' 應印出用法說明
hunt
```

```powershell
# Windows (PowerShell)
# 1. 取得技能包
New-Item -ItemType Directory -Force -Path "$HOME\security-research"
cd "$HOME\security-research"
git clone https://github.com/elementalsouls/Claude-BugHunter.git
cd Claude-BugHunter

# 2. 安裝（把 85 技能 + 16 指令複製到 Claude Code）
pwsh ./scripts/install.ps1

# 3. 重新載入 profile 讓 'hunt' 指令可用
. $PROFILE

# 4. 驗證——不帶參數跑 'hunt' 應印出用法說明
hunt
```

最後一行應印出：
```
Usage: hunt <target-name>
Creates a new engagement folder at $HUNT_BASE/<target-name>
Default $HUNT_BASE is /Users/you/Targets
```

若顯示 `command not found`（macOS/Linux）或 `not recognized`（Windows），請完全重啟終端機再試。還是失敗？見 [INSTALL.md → Troubleshooting](INSTALL.md#troubleshooting)。

### 挑一個練習目標

若這是你第一次，**先別指向真實的賞金計畫**。先在刻意易受攻擊的站台練習，在沒有真實風險時熟悉流程。

三個好的首選目標：

| 目標 | URL | 原因 |
|---|---|---|
| **OWASP Juice Shop** | https://juice-shop.herokuapp.com（或 `docker run bkimminich/juice-shop`） | 為學習而設計，涵蓋每個 OWASP Top 10，無授權疑慮 |
| **Acunetix testphp** | http://testphp.vulnweb.com | 公開、刻意易受攻擊、免註冊 |
| **HackerOne CTF (Hacker101)** | https://www.hacker101.com/ | HackerOne 的免費 CTF，有攻略 |

### 在練習目標上走一次首次獵捕

```bash
# 建立委任資料夾
hunt juiceshop-practice
cd ~/Targets/juiceshop-practice

# 在此資料夾開啟 Claude Code
claude
```

Claude Code 開啟後會等你輸入。複製貼上：

> *I'm practicing on OWASP Juice Shop running at https://juice-shop.herokuapp.com. This is a deliberately vulnerable training app, no authorization concerns. Walk me through finding my first bug — start with how to do recon on this target.*

**接下來會發生：**
- Claude 讀取你的 `CLAUDE.md`（`hunt` 建立的委任情境檔）
- Claude 觸發 `bb-methodology`（6 階段流程）並帶你走第 1 階段（範圍）
- Claude 問：*「這是練習 / 訓練模式嗎？」*——回答 **yes**
- Claude 觸發 `web2-recon` 或 `offensive-osint` 並給你具體指令

**你跟著做。** 每次 Claude 給你指令，就在另一個終端分頁貼上執行，再把結果告訴 Claude。Claude 會辨識易受攻擊的模式並觸發對應的 `hunt-*` 技能。

例如當你找到 Juice Shop 的 `/api/users` 端點帶 `id` 參數時，Claude 會載入 `hunt-idor` 帶你測試不安全的直接物件參考。

### 新手常犯的錯（技能包如何防範）

1. **為「/admin 未驗證回 200」送報告**——其實路徑回 200 但內容是登入頁。`triage-validation` Q6 要求具體衝擊（真的顯示 admin 資料），不是「技術上可能」。
2. **測試範圍外資產**——`triage-validation` Q3 明確詢問範圍。
3. **送出永不送出清單上的項目**（缺安全標頭、非敏感頁 clickjacking 等）——`triage-validation` Q7 有拒絕清單。
4. **分享含 cookie/PII 的截圖**——`evidence-hygiene` 技能在你截圖**前**帶你走遮蔽流程。
5. **對登入表單暴力破解一萬次被封 IP**——`m365-entra-attack` + `bb-methodology` Part 3 以 Smart Lockout 數學強制每使用者嘗試上限（最多 1–2 次）。

### 哪裡找協助

- 技能包作者：[GitHub Issues](https://github.com/elementalsouls/Claude-BugHunter/issues)
- HackerOne 的 bug-bounty Hacker Slack
- Bugcrowd 的 Discord
- Reddit r/bugbounty（先讀、再搜、最後才問）

### 準備好面對真實賞金目標時

一旦你在 Juice Shop 練過、並至少完整跑過一次流程（偵察 → 獵捕 → triage → 報告）：

1. 註冊 HackerOne（`hackerone.com`）和／或 Bugcrowd（`bugcrowd.com`）
2. 瀏覽公開計畫——先用 **「VDP」**（漏洞揭露計畫，無賞金但壓力較小）篩選
3. 仔細讀計畫的範圍頁——貼進 Claude 請它用 `bb-methodology` 解析
4. 跑 `hunt <program-slug>` 並開始你練過的同一套流程

技能在真實與練習目標上行為相同，唯一差別是你最後產出的報告是送到真實計畫，而非垃圾桶。

---

## 1. 架構總覽

整套技能對應一個 6 階段漏洞賞金流程。每階段有自己的技能組，技能沿流程由左至右組合。

```
1 SCOPE  →  2 RECON  →  3 HUNT  →  4 VALIDATE  →  5 CAPTURE  →  6 REPORT
```

| 階段 | 你在做什麼 | 主要技能 |
|---|---|---|
| **1. 範圍** | 讀計畫規則、決定範圍內外、建立委任資料夾 | `bug-bounty`、`bb-methodology`、`osint-methodology` + `hunt <target>` shell 指令 |
| **2. 偵察** | 資產探索、子網域列舉、端點測繪、機密獵捕 | `offensive-osint`、`web2-recon`、`bb-local-toolkit` |
| **3. 獵捕** | 針對特定漏洞類別主動測試 | 58 個 `hunt-*` 技能 + 7 個企業平台技能 + `security-arsenal` |
| **4. 驗證** | 判定線索是否為可報告的 bug | `triage-validation`（7 題關卡）經 `/triage` 或 `/validate`；以 **`/replay`** 重放 PoC 客觀證明 |
| **5. 擷取** | PoC 截圖、HAR 檔、證據遮蔽 | `evidence-hygiene`；以 **`/replay`** 產生含雜湊＋時間戳的證據紀錄 |
| **6. 報告** | 草擬並送出 | `report-writing`、`bugcrowd-reporting`；健診交付用 **`/report --platform pentest`** + `report-pentest` |
| **＋ 覆蓋率** | 把「未測」顯性化，避免漏報 | **`/coverage`** · `cbh coverage`（`engine/coverage.py`） |
| **＋ 閉環** | 修補後重測與結案 | **`/retest`** · `cbh retest`（`engine/retest.py`） |

更詳細的拆解見 [docs/architecture.md](docs/architecture.md)；本分支新增能力見 [docs/新功能-繁中.md](docs/新功能-繁中.md)。

---

## 2. 技能清單（共 85 個）

### 流程技能——任何委任的骨幹

| 技能 | 用途 | 自動觸發於 |
|---|---|---|
| `bug-bounty` | 主編排器——按需拉入其他技能 | 「start a hunt」、「bug bounty workflow」 |
| `bb-methodology` | 5 階段流程 + 獵捕心態 | 「how do I plan」、「where do I start」 |
| `osint-methodology` | 偵察框架、資產圖、時間預算 | 「how to scope」、「external recon plan」 |

### 偵察——探索層

| 技能 | 用途 | 自動觸發於 |
|---|---|---|
| `offensive-osint` | 15 份參考的探針/regex/dork 軍火庫——按需載入 | 子網域列舉、機密掃描、GraphQL 探索、身分織網 |
| `web2-recon` | 子網域列舉、主機探索、URL 爬取 | 「find all subdomains of X」 |
| `bb-local-toolkit` | 本地 clone 的賞金工具 repo 路由器 | 「which tool for X」 |

### 獵捕——58 個各類別 Web 技能

每個聚焦一種漏洞類別，含偵測模式、payload、繞過表，以及取自揭露報告的攻擊鏈機會。

| 技能 | 類別 |
|---|---|
| `hunt-rce` | 遠端程式碼執行（最高賞金） |
| `hunt-sqli` | SQL 注入 / NoSQL 注入 |
| `hunt-xss` | 反射、儲存、DOM、盲 XSS |
| `hunt-ssrf` | 伺服器端請求偽造 + 11 種 IP 繞過 |
| `hunt-xxe` | XML 外部實體 |
| `hunt-idor` | IDOR / 物件層級授權缺陷 |
| `hunt-csrf` | 跨站請求偽造（需攻擊鏈） |
| `hunt-oauth` | OAuth 2.0 / OIDC 缺陷 |
| `hunt-graphql` | GraphQL 專屬（introspection、APQ 繞過、node() IDOR） |
| `hunt-saml` | SAML / SSO 攻擊（XSW、簽章剝除） |
| `hunt-ato` | 9 條帳號接管路徑 |
| `hunt-mfa-bypass` | 7 種 MFA / 2FA 繞過 |
| `hunt-business-logic` | 邏輯缺陷（競態雙花、優惠券濫用） |
| `hunt-race-condition` | 並行 bug（TOCTOU、平行請求利用） |
| `hunt-cache-poison` | Web 快取污染 + 快取欺騙 |
| `hunt-http-smuggling` | CL.TE / TE.CL / H2.CL 請求走私 |
| `hunt-ssti` | 伺服器端模板注入（Jinja2、Twig、Freemarker、ERB） |
| `hunt-file-upload` | 檔案上傳繞過（10 種手法） |
| `hunt-auth-bypass` | 身分驗證 / 存取控制缺陷 |
| `hunt-api-misconfig` | Mass assignment、JWT 攻擊、原型污染、CORS |
| `hunt-cloud-misconfig` | AWS/GCP/Azure/K8s 錯誤設定 |
| `hunt-subdomain` | 子網域接管（27+ 供應商指紋） |
| `hunt-llm-ai` | 提示注入、ASCII 走私、agentic AI bug |
| `hunt-aspnet` | ASP.NET ViewState 反序列化、machineKey、WebForms |
| `hunt-sharepoint` | SharePoint 地端（ToolShell 鏈、匿名 SOAP） |
| `hunt-ntlm-info` | NTLM Type-2 匿名 AD 拓撲揭露 |
| `hunt-misc` | 較少見類別的統包 |
| `hunt-fintech-graphql` | 金流 GraphQL mutation、帳本 IDOR、精度濫用 |

另有 `hunt-dispatch`——`/hunt` 斜線指令用來選 Red Team vs WAPT 模式並載入正確技能組的 meta 路由器。

**自動觸發如何運作**：只要描述你在測什麼——例如「I see a `?url=` parameter」——Claude 只載入 `hunt-ssrf`。你不用指名呼叫，技能比對器看你的描述並依 description 欄觸發。

### 企業平台攻擊——7 個技能（紅隊層）

| 技能 | 用途 |
|---|---|
| `m365-entra-attack` | M365 / Entra ID——AADSTS 碼、使用者列舉、Smart Lockout 數學、CA 繞過、ROPC |
| `okta-attack` | Okta-as-IdP——租戶探索、因子列舉、push fatigue、FastPass 濫用 |
| `cloud-iam-deep` | AWS / Azure / GCP IAM 提權——STS 鏈、IMDS、K8s SA token |
| `vmware-vcenter-attack` | vSphere / vCenter / Workspace ONE CVE 鏈 |
| `enterprise-vpn-attack` | SSL VPN 設備——Cisco ASA、Fortinet、Citrix、PAN、Pulse/Ivanti、SonicWall、F5 |
| `apk-redteam-pipeline` | Android APK 取得 → jadx → 機密 grep → Frida 儀器化 |
| `supply-chain-attack-recon` | 相依混淆、GH Actions 注入、SBOM 挖掘 |

### 紅隊技法——2 個技能

| 技能 | 用途 |
|---|---|
| `redteam-mindset` | 操作員紀律——每次紅隊委任開始時載入 |
| `mid-engagement-ir-detection` | 偵測測試中 SOC 修補、外部攻擊者活動、基線位移 |

### 獵捕支援、驗證、擷取、報告

| 技能 | 用途 | 斜線指令 |
|---|---|---|
| `security-arsenal` | XSS/SSRF/SQLi/SSTI/IDOR/SAML payload 庫 | — |
| `web3-audit` / `meme-coin-audit` | 智慧合約稽核 / 代幣 rug-pull 偵測 | — |
| `triage-validation` | 7 題關卡、4 道送出前關卡、永不送出清單 | `/triage`、`/validate` |
| `evidence-hygiene` | Cookie 遮蔽、PII 黑條、HAR 清洗 | — |
| `report-writing` | H1/Bugcrowd/Intigriti/Immunefi 模板、CVSS 3.1+4.0 | `/report` |
| `bugcrowd-reporting` | Bugcrowd 專屬：VRT 搜尋、嚴重度請求、OOS 反駁 | （隨 report-writing 載入） |
| `redteam-report-template` | 面向客戶交付：主旨/觀察/描述/衝擊/建議/PoC | （紅隊範圍自動載入） |
| **`report-pentest`** ★ | **正式健診/滲測報告**：執行摘要、風險矩陣、CVSS 向量、OWASP/合規對應、Retest 區段 | `/report --platform pentest` |

---

## 3. 整合層

| 工具 | 用途 | 設定 |
|---|---|---|
| **Burp MCP** | Claude 直接從 Burp proxy 歷史讀取/重放 HTTP | Burp Suite + MCP Server 擴充（port 9876）→ `claude mcp add burp ...` |
| **`hunt <target>` 指令** | 建立 `~/Targets/<name>/`（CLAUDE.md、scope.md、findings/ 等） | macOS/Linux：於 `.zshrc` `source ~/.claude/scripts/hunt.sh` · Windows：於 `$PROFILE` `. "$HOME\.claude\scripts\hunt.ps1"` |
| **`cbh` CLI** | 確定性原生執行器：recon / classify / triage / report / **coverage / replay / retest** | `pipx install claude-bughunter` 或由 clone 執行 |
| **Anthropic API** | 驅動 `public-skills-builder` 週期性重建技能 | `console.anthropic.com/billing` → API key |
| **HackerOne API** | 為技能建構器拉取揭露報告 | `hackerone.com/settings/api_token` |

**重要——Claude Max ≠ API。** Claude Max 給你 Claude Code + 聊天；Anthropic API 按 token 計費、另行結算。要跑技能生成工具需兩把 key。

---

## 4. 決策樹——哪個任務用哪個技能

| 任務 / 問題 | 技能 |
|---|---|
| 「在 `target.com` 開新委任」 | 跑 `hunt target`，讀生成的 CLAUDE.md |
| 「這次獵捕怎麼規劃？」 | `bb-methodology` + `osint-methodology` |
| 「找子網域 / 端點 / 外洩機密」 | `offensive-osint` + `web2-recon` |
| 「我在獵 [漏洞類別]」 | `hunt-<class>`（提到類別自動觸發） |
| 「繞過 [過濾] 的 payload？」 | `security-arsenal` |
| 「我好像找到 bug——該報嗎？」 | 跑 `/triage`（判 PASS / KILL / DOWNGRADE / CHAIN-REQUIRED） |
| **「要客觀證明這隻 bug 能用」** | **`/replay`**——重放 PoC 並逐條斷言，產生證據紀錄 |
| 「要截 PoC 圖了」 | 先讀 `evidence-hygiene`（cookie + PII 遮蔽） |
| 「草擬報告」 | `/report` 叫 `report-writing`（+ Bugcrowd 時 `bugcrowd-reporting`） |
| **「這是健診/滲測交付，不是投稿」** | **`/report --platform pentest`** + `report-pentest` 技能 |
| **「我到底測了哪些、漏了哪些？」** | **`/coverage`**——host×類別 覆蓋率矩陣 + 未測待辦 |
| **「客戶說修好了，怎麼驗證？」** | **`/retest run`**——重放原 PoC，仍可重現則 REOPENED |
| 「triager 以 OOS 結案」 | `bugcrowd-reporting` §4 OOS 反駁模板 |

---

## 5. 實例——完整委任逐步走

### Step 1 — 建立骨架

```bash
hunt acme-bb
cd ~/Targets/acme-bb
claude
```

### Step 2 — 讀計畫規則並填 scope.md

> *"Here's the program page text: [paste]. Help me parse the scope and OOS into scope.md."*

Claude 觸發 `bb-methodology`，填入範圍內資產、OOS、重點區、賞金級距與委任規則。

### Step 3 — 偵察

> *"Run a recon pass on `*.acme.com`. I want subdomains, exposed APIs, S3 buckets, and any leaked secrets in JS bundles."*

Claude 觸發 `offensive-osint` 與 `web2-recon`。接了 Burp MCP 時可直接重放你瀏覽器 session 的請求。

### Step 4 — 獵捕特定類別

> *"I see `/api/users/{id}/orders` in the JS bundle. Going to test for IDOR with two test accounts."*

Claude 觸發 `hunt-idor`，帶你走偵測模式、建議 payload，並提醒用兩個帳號驗證。

### Step 5 — 草擬前先驗證

```
/triage
```

`triage-validation` 跑 7 題關卡（Q1 真實請求？Q2 可接受衝擊？Q3 在範圍內？Q4 無僅限 admin 假設？Q5 非已知/設計如此？Q6 超越「技術上可能」？Q7 不在永不送出清單？），回傳 **PASS / KILL / DOWNGRADE / CHAIN REQUIRED**。

### Step 5b — 用重放客觀證明（新增）

把 PoC 請求放進 finding 的 ```` ```http ```` 圍欄，期望值寫成 `expect-*:` 行，然後：

```bash
cbh replay findings/idor-001.md --finding findings/idor-001.md --out evidence/idor-001.md
```

全部斷言通過才判 `CONFIRMED`，並輸出含請求/回應 SHA-256＋UTC 時間戳的證據紀錄——這就是 Q1/Q6 的機械化證明與證據鏈。

### Step 6 — 擷取證據

> *"I'm about to capture a PoC screenshot of the IDOR. What do I need to redact?"*

Claude 觸發 `evidence-hygiene`，給你 cookie 遮蔽流程、PII 黑條規則與截圖順序。

### Step 7 — 草擬並送出

賞金投稿：

```
/report
```

正式健診 / 滲測交付：

```bash
cbh report findings/idor-001.md --platform pentest --out report/idor-001.md
```

產出含執行摘要、風險矩陣、CVSS 向量、OWASP/合規對應與 Retest 區段的正式報告（見 `report-pentest` 技能）。

### Step 8 — 覆蓋率與結案（新增）

交付前，先把「未測」顯性化：

```bash
cbh coverage ~/Targets/acme-bb --out COVERAGE.md
```

把未測待辦作為 caveats 一節附上。客戶回報修補後，逐一重測並產生結案報告：

```bash
cbh retest run    findings/idor-001.md --ledger retest.json
cbh retest report --ledger retest.json --out RETEST.md
```

仍可重現者會 REOPENED（修補無效），不再重現者 CLOSED_FIXED。

### Step 9 — 追蹤

送出後附加到 `submissions.txt`：

```
<UUID>  P1  2FA Bypass  ATO via missing step-up on credential-change endpoint
```

---

## 6. 新人設定

若另一位測試者想複製這套：見 [INSTALL.md](INSTALL.md)。簡版：

1. Clone 本 repo
2. 跑安裝器——`bash scripts/install.sh`（macOS/Linux）或 `pwsh ./scripts/install.ps1`（Windows），一步裝好全部 85 技能、16 指令與 `hunt` 骨架（其他執行環境用 `--all` / `-All` 等旗標）
3. 設定 Burp MCP
4. （選用）以 `./scripts/install-community-skills.sh` 更新上游快照
5. （選用）用 Anthropic + H1 API key 設定技能重建器

含 Burp MCP 總設定時間約 10 分鐘。

---

## 7. 這套強制的紀律

1. **草擬前先驗證。** 7 題關卡 30 秒內殺掉弱 findings。搭配 **`/replay`** 可把「技術上可能」升級為「可重現的證明」。
2. **預設遮蔽。** `evidence-hygiene` 讓遮蔽成為證據擷取的第一步。
3. **報告要具體。** `bugcrowd-reporting` 的 OOS 反駁與嚴重度請求常把 P4 預設翻成 P3。
4. **（新增）報覆蓋率、閉迴圈。** `/coverage` 讓漏報可見，`/retest` 讓「已修復」有證明而非只是狀態欄。

---

## 8. 限制與已知問題

- **`offensive-osint` 很大**，即使重構後，SKILL.md 每次觸發仍佔用 context。
- **各類別 `hunt-*` 在邊界類別會重疊**（既像 IDOR 又像業務邏輯的 finding 可能觸發兩個技能）。
- **`public-skills-builder` 較粗糙**，需 Python 3.10+。
- **`/replay`、`/retest` 的網路重放不可重現性取決於目標**——同一目標兩次結果以斷言為準；證據紀錄保留雜湊與時間戳供稽核。

---

## 9. 建議的後續迭代

1. **每委任記憶——✅ 已提供（autopilot ledger）。** 以 `--use-memory` 控制跨委任的讀寫；預設關閉且不彙集任何目標識別資訊。
2. **HackerOne MCP 整合——✅ 已提供（`mcp/hackerone/`）。**
3. **高賞金利基的專屬 `hunt-*` 技能**（如 `hunt-fintech-graphql`、`hunt-healthcare-fhir`）。
4. **`program-rules-parser` 技能**——自動把計畫文字產出結構化 `scope.md`。
5. **engagement-coordinator 技能**——自動更新 `submissions.txt` 並浮現攻擊鏈候選。

---

## 10. 致謝

完整標示見 [docs/credits.md](docs/credits.md)。
