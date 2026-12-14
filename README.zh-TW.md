![claude-bughunter banner](assets/banner-v2.svg)

# claude-bughunter（繁體中文）

> **語言：** [English](README.md) · **繁體中文**
>
> 本文件為 `README.md` 的繁體中文翻譯，供中文使用者參考；英文版為正式版本，如有出入以英文版為準。

> 一套自帶內容的 Claude 技能包，用於漏洞獵捕與外部紅隊作業 · **85 個技能** · 16 個斜線指令 · 24 個核心漏洞類別、**681 個公開揭露報告模式**（其中 633 個已逐一引用且可稽核）· 企業身分 + 基礎架構攻擊矩陣 · 委任資料夾骨架 · Burp MCP 整合 · 已在授權紅隊與漏洞獵捕委任、以及公開練習平台（DVWA、OWASP Juice Shop、Hacker101、testphp.vulnweb.com）上實戰驗證。

作者 **[Sachin Sharma](https://www.linkedin.com/in/sachinsharma8080/)** — 漏洞獵捕與生成式 AI 安全研究。

---

## 這是什麼？

`claude-bughunter` 是一個可直接掛載到 [Claude Code 技能系統](https://docs.claude.com/en/docs/claude-code/skills) 的技能包。安裝一次之後，Claude Code 不再只是聊天機器人，而是表現得像資深漏洞獵捕研究員或紅隊操作員：它知道各種手法、攻擊鏈範本、VRT 對應、平台 CVE 鏈與作業衛生習慣——而且會守在授權範圍內。

四層能力堆疊：

- **思考（Think）** — `bb-methodology` + `redteam-mindset`：5 階段非線性工作流程、批判性思考框架、紅隊操作紀律。
- **獵捕 Web App（Hunt webapps）** — 58 個 `hunt-*` 技能，取材自 681 份公開揭露的 HackerOne 報告：各類別偵測模式、payload、繞過表與攻擊鏈範本。
- **打擊邊界（Hit the perimeter）** — 企業平台攻擊鏈（M365/Entra、Okta、vCenter、SSL-VPN 設備、SharePoint、Cloud IAM）：涵蓋 2024–2026 最新 CVE 鏈與取得憑證後的提權。
- **交付（Ship it）** — `triage-validation` + 報告 + `evidence-hygiene`：7 題關卡、VRT 感知嚴重度、超出範圍（OOS）反駁、PII 遮蔽與紅隊交付物。

全部依主題自動觸發——用白話描述你在測什麼，相關技能就會載入，不需要指名呼叫。

---

## 快速開始

**方式 A — 以 Claude Code 外掛安裝（推薦）。** 在 Claude Code 中：

```text
/plugin marketplace add elementalsouls/Claude-BugHunter
/plugin install claude-bughunter@elementalsouls
```

全部 85 個技能 + 16 個指令會以 `claude-bughunter:` 命名空間載入，並在你升級外掛版本時更新——不會複製檔案到 `~/.claude/`。

**HackerOne 帳號為選用。** 安裝時會詢問 HackerOne API 使用者名稱與 token；它們只用於讓 HackerOne MCP 讀取你的私有計畫與你自己的報告，不需要就留空。所有技能、指令與 MCP 的公開工具（重複性搜尋、計畫範圍）都不需要它們即可運作。

**方式 B — 複製安裝（沒有外掛系統／想釘在某個 clone）：**

```bash
git clone https://github.com/elementalsouls/Claude-BugHunter.git
cd Claude-BugHunter
```

```bash
# macOS / Linux
bash scripts/install.sh

# Windows (PowerShell)
pwsh ./scripts/install.ps1
```

兩者都會把技能 + 指令複製到 `~/.claude/`（macOS/Linux）或 `%USERPROFILE%\.claude\`（Windows），並接上 `hunt` 委任骨架工具。

**各安裝路徑提供的內容：**

| 路徑 | 85 技能 + 16 斜線指令 | `cbh` CLI | `hunt` 骨架工具 |
|---|---|---|---|
| **A — 外掛** | ✅ 以 `claude-bughunter:` 命名 | ➕ 另外 `pipx install` | ❌ 僅 clone |
| **B — 複製安裝** | ✅ 複製到 `~/.claude/` | ✅ 來自 clone | ✅ 來自 clone |

外掛是取得技能 + 斜線指令最快的路徑。終端機原生的 `cbh` 執行器可獨立安裝——`pipx install claude-bughunter`（或 `pipx install git+https://github.com/elementalsouls/Claude-BugHunter` 取 main 最新版）——讓外掛使用者不必完整 clone 也能加上它（見 [`cbh` CLI](docs/cbh-cli.md)）。`hunt` 委任骨架工具隨 clone 提供（方式 B）。

就這樣。打開 Claude Code，用白話描述你在測什麼——正確的技能會自動載入，不需指名呼叫：

```text
> Testing acme.com — an in-scope HackerOne target. Run recon and rank the surface.

  ⟳ loading skills: web2-recon, offensive-osint, bb-methodology …
    → subdomain enum (subfinder + crt.sh) … 47 hosts
    → live hosts (httpx) … 12 · tech fingerprint … 6 distinct stacks
    → ranked surface: api.acme.com (GraphQL, introspection ON)  ← start here
                      auth.acme.com (OAuth, SSO)               ← hunt-oauth

  Next: want me to probe the GraphQL introspection + OAuth redirect_uri?
```

→ 完整 [安裝指南](INSTALL.md) · [使用指南](USAGE.md) · [可搜尋的技能目錄](docs/skills.md)。

---

## 可在多種 Agent 執行環境上運作

這些技能是標準的 [Agent Skills](https://docs.claude.com/en/docs/claude-code/skills)——同一份 `SKILL.md` 格式，**Claude Code · OpenCode · OpenAI Codex CLI · Hermes Agent · Google AntiGravity** 都能載入。一道指令即可全部安裝：

```bash
# macOS / Linux
bash scripts/install.sh --all --burp-mcp

# Windows (PowerShell)
pwsh ./scripts/install.ps1 -All -BurpMcp
```

| 執行環境 | 目標技能目錄 | 旗標 |
|---|---|---|
| **Claude Code**（基準） | `~/.claude/skills/` | *(預設)* |
| **OpenCode** | 讀取 `~/.claude/skills/` 與 `~/.agents/skills/` | *(預設)* / `--agents` |
| **OpenAI Codex CLI** | `~/.agents/skills/` | `--agents` |
| **Hermes Agent** | `~/.hermes/skills/` | `--hermes` |
| **Google AntiGravity** | `~/.gemini/config/skills/` | `--antigravity` |

`--all`（`-All`）會偵測已安裝的執行環境，並把技能複製到各自路徑；`--burp-mcp`（`-BurpMcp`）會把 Burp MCP 伺服器接到每一個環境。完整的*知識*層可移植到全部五種——斜線指令與 `/hunt` 引擎依設計仍僅限 Claude Code。

→ [多執行環境指南](docs/multi-harness.md)

---

## 範圍——這個技能包用於什麼、不用於什麼

本技能包涵蓋**外部攻擊面**——所有無須先攻陷內部端點即可從網際網路觸及的目標。

### 範圍內

- **漏洞賞金獵捕** — Web App、API、SaaS、GraphQL、OAuth、JWT、檔案上傳、IDOR、SSRF、RCE 鏈
- **Web 應用程式滲透測試** — 完整的 `hunt-*` 覆蓋，對應 OWASP 的漏洞類別 + 紀律規則
- **外部紅隊委任** — 針對面向網際網路的企業資產取得初始存取：M365 / Entra ID、Okta-as-IdP、地端 SharePoint（ToolShell + 舊版 SOAP）、VMware vCenter / Workspace ONE、SSL VPN 設備（Cisco / Fortinet / Citrix / Palo Alto / Pulse / SonicWall / F5）、Android APK 紅隊、供應鏈偵察
- **雲端錯誤設定 + 取得憑證後提權** — 公開 S3、IMDS 鏈、STS AssumeRole、跨帳號 confused-deputy
- **偵察 + OSINT** — 子網域列舉、身分織網測繪、憑證透明度、JS 分析、機密掃描
- **報告** — H1、Bugcrowd（VRT 感知）、Intigriti、Immunefi，以及面向客戶的紅隊交付格式

### 範圍外（刻意的設計決策，不是缺口）

- **內網 Active Directory 攻擊** — BloodHound、Kerberoasting、ASREProast、DCSync、Pass-the-Hash、AD CS 濫用、ntlmrelayx、Responder、PetitPotam 等。作業風險輪廓不同，需要不同工具與判斷。**未來另出，不在此包。**
- **C2 框架** — Cobalt Strike、Sliver、Mythic、Havoc、BRC4 技法。不在純外部委任模型內。
- **後滲透 / 持久化 / 橫向移動** — Mimikatz/comsvcs 轉存 LSASS、金/銀票證、具名管線冒用、持久化（登錄檔、排程工作、WMI 事件、COM 劫持）、token 竊取。這些都在邊界已被突破之後才開始——屬於另一個技能包的領域。
- **規避（Evasion）** — AMSI 繞過、ETW 修補、AV/EDR 繞過。與上述 C2 技法相連。
- **iOS 滲透 / 硬體 / RF / ICS** — 依設計不在範圍。
- **二進位利用 / 核心 pwn / 瀏覽器內部** — 另一個技能宇宙。

如果你做的是包含透過 Kerberos 的網域接管鏈或橫向移動的內部紅隊，**此技能包在那些階段幫不上忙**——我們寧可先講清楚，也不要你在委任中途才發現。外部攻擊面交接給內部紅隊工具（Impacket、NetExec、CrackMapExec、Rubeus、Certify、BloodHound）刻意不在我們範圍內。**內網 AD 與後滲透的覆蓋可能在未來更新中加入。**

---

## 裡面有什麼

**85 個技能**，依主題自動載入——不需指名呼叫。覆蓋外部攻擊面：

| 類別 | 數量 | 範例 |
|---|---|---|
| Hunt — Web App 漏洞類別 | 58 | XSS、SQLi、SSRF、IDOR、LFI、SSTI、XXE、CSRF、CORS、open-redirect、SharePoint、ASP.NET/NTLM |
| 企業平台攻擊 ★ | 10 | M365/Entra、Okta、cloud-IAM-deep、vCenter、企業 VPN、APK/iOS 紅隊流水線、供應鏈偵察 |
| 報告與驗證 | 7 | triage-validation、evidence-hygiene、report-writing、bugcrowd-reporting |
| 偵察與 OSINT | 5 | web2-recon、offensive-osint、osint-methodology、recon-scope-triage |
| 方法論與心態 | 5 | bb-methodology、bug-bounty、redteam-mindset、bb-local-toolkit |

完整可搜尋目錄 → **[docs/skills.md](docs/skills.md)**。另附 **16 個斜線指令**（`/hunt`、`/recon`、`/report`…）與一個確定性**委任引擎**（`engine/`），負責測繪目標的攻擊面，並把每個發現路由到對應的技能。

---

## 運作方式

一個 6 階段、非線性的工作流程——**偵察 → 測繪與排序 → 獵捕 → 驗證 → 報告**——在程式碼中強制範圍檢查，並在送出任何東西之前先過 **7 題關卡**。兩種驅動方式：

- **白話** — 描述你在測什麼，相關技能自動載入。
- **`/hunt` 骨架 + `cbh` CLI** — 委任資料夾結構、狀態與編排。

→ [使用指南與實例](USAGE.md) · [6 階段架構與技能對階段對應](docs/architecture.md) · [`cbh` CLI](docs/cbh-cli.md)

---

## 本分支新增功能（繁中化與資安檢測流程補強）

本繁體中文分支在原流程「偏重外部 Web/雲端、重防誤報、輕漏報、不易稽核、缺 retest 閉環」的基礎上，補上四項以**正式資安健診 / 滲透測試交付**為導向的核心能力。四者全為 stdlib 實作、附自我測試，並以確定性 `cbh` 子指令呈現：

| 能力 | 解決的不足 | 斜線指令 / CLI | 引擎模組 |
|---|---|---|---|
| **覆蓋率矩陣** | 漏報無從得知；只列發現＝隱含其他都檢查過了 | `/coverage` · `cbh coverage <委任>` | `engine/coverage.py` |
| **PoC 重放驗證** | 7 題關卡 Q1/Q6 靠人工目視、不可重現、無證據鏈 | `/replay` · `cbh replay <請求>` | `engine/replay.py` |
| **正式健診 / 滲測報告** | 原報告為投稿格式，缺執行摘要、風險矩陣、OWASP/合規對應 | `/report --platform pentest` · `report-pentest` 技能 | `cbh/cli.py` |
| **Retest 閉環** | 工具止於「已送出」，沒有修補後重測與結案 | `/retest` · `cbh retest <動作>` | `engine/retest.py` |

設計要點：

- **覆蓋率矩陣**把委任的「負空間」顯性化——以 host × 漏洞類別 的矩陣標出每格是 `已測/發現/n-a/封鎖/未測`，並列出「未測待辦」。`cbh coverage` 在仍有未測格時回傳非零碼，可當 CI 關卡。「沒有發現」**不等於**「沒有漏洞」，這個指令就是如此陳述並以帳本佐證。
- **PoC 重放驗證**把 PoC 的原始 HTTP 請求確定性重放，對明確期望值（狀態碼／內容包含／內容不得出現／標頭）逐條判定 PASS/FAIL，並輸出含「請求與回應 SHA-256＋UTC 時間戳」的**證據紀錄**。全部期望通過才算 `CONFIRMED`；沒宣告期望值則為 `INCONCLUSIVE`，絕不默默當成成功。
- **正式健診 / 滲測報告**（`--platform pentest`）產出：發現 ID／嚴重度／狀態表、執行摘要、可能性 × 衝擊的風險評級表 + 完整 CVSS 3.1 向量、受影響範圍、技術細節與重現、衝擊、具優先序的修補建議、OWASP WSTG / Top 10 / CWE + 選用合規對應（ISO/IEC 27001、PCI DSS、IEC 62443），以及 Retest 區段。
- **Retest 閉環**由重放結果驅動 finding 生命週期：PoC 仍可重現（`CONFIRMED`）→ **REOPENED（修補失敗）**；不再重現（`FAILED`）→ **CLOSED_FIXED**；無法判定 → **RETEST_PENDING**。每次狀態轉換都有時間戳並保留重放證據雜湊，端到端可稽核。對應關係刻意保守：仍可重現者「重開」，絕不默默結案。

詳見 → **[docs/新功能-繁中.md](docs/新功能-繁中.md)**。

---

## 授權使用

這些技能僅供你**擁有**或已取得**書面授權評估**的資產使用（漏洞賞金範圍內資產、滲透測試委任書、CTF 題目、你自己的基礎設施）。

技能內含在你把 Claude 指向未經驗證的第三方目標時自動觸發的驗證關卡——`triage-validation` 的 7 題關卡明確詢問該資產是否在範圍內（Q3）、是否在計畫可接受衝擊清單上（Q2）。`bugcrowd-reporting` 技能包含研究員端的作業衛生（Bugcrowdninja 別名、帳號狀態還原、友善測試者姿態），向目標的防詐團隊示意這是合法授權測試。

本技能包明確**排除**：對未授權目標武器化 0-day、後滲透工具、惡意軟體開發、大規模攻擊基礎設施。完整立場見 [`SECURITY.md`](SECURITY.md)。

> **注意——Anthropic 執行期網路安全防護。** Anthropic 的模型會套用即時防護，**預設會封鎖「漏洞利用或攻擊性安全工具開發」**——因此即使是*授權、範圍內*的工作也可能遇到並非本技能包造成的拒絕。若你從事授權的攻擊性安全工作（滲測／賞金／紅隊），可申請 Anthropic 免費、需審核的 **[Cyber Verification Program (CVP)](https://claude.com/form/cyber-use-case)**，為合法雙用途工作調整防護。（大規模資料外洩與勒索軟體開發仍被禁止，且*不可*調整。）詳見 [Anthropic — 即時網路安全防護](https://support.claude.com/en/articles/14604842-real-time-cyber-safeguards-on-claude)。

---

## 文件

| 文件 | 內容 |
|---|---|
| [`README.md`](README.md) / [`README.zh-TW.md`](README.zh-TW.md) | 總覽、快速開始、範圍、技能摘要（英 / 繁中） |
| [`INSTALL.md`](INSTALL.md) | 完整設定，含 Burp MCP 整合與選用技能重建器 |
| [`USAGE.md`](USAGE.md) | 工作流程逐步說明 · 決策樹 · 實例委任 |
| [`docs/新功能-繁中.md`](docs/新功能-繁中.md) | 本分支新增 4 項能力的繁中說明 |
| [`docs/architecture.md`](docs/architecture.md) | 6 階段架構 · 技能對階段對應 · 委任組成 |
| [`docs/cbh-cli.md`](docs/cbh-cli.md) | `cbh` CLI — 編排 recon + classify + triage + report 的原生執行器 |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | PR 準則 · 技能品質標準 · 範圍 |
| [`SECURITY.md`](SECURITY.md) | 授權使用立場 · 負責任揭露 · 排除項目 |
| [`LICENSE`](LICENSE) | MIT |
| [`LICENSE-CONTENT`](LICENSE-CONTENT) | CC BY 4.0（技能方法論、字典、文件） |

---

## 授權條款

本專案採雙重授權：

- **程式碼**（Python 輔助程式、shell 腳本）— [MIT](LICENSE)。
- **內容**（技能方法論、字典、regex 目錄、嚴重度評量表、文件）— [創用 CC 姓名標示 4.0 國際](LICENSE-CONTENT)（CC BY 4.0）。

界線說明：**`*.py`、`*.sh` 及其他原始碼檔為 MIT；`*.md` 文件、字典、regex 目錄與評量表為 CC BY 4.0。**

可自由重用內容——包含商業用途——只要標示 **Sachin Sharma / Claude-BugHunter** 並連回本 repository。上游技能的標示見 [`NOTICE`](NOTICE)。

---

> *「給 Claude 對的技能，它就不再只是聊天機器人，而成為一名操作員。」*
