# 安裝指南（繁體中文）

> **語言：** [English](INSTALL.md) · **繁體中文**（英文版為正式版本，如有出入以英文版為準）

Claude-BugHunter 技能包的逐步設定。

## 前置需求

- **Claude Code** — 由 https://claude.ai/download 安裝
- **macOS、Linux 或 Windows** — macOS/Linux 用 bash 安裝器；Windows 用原生 PowerShell 安裝器
- **Python 3.9+** — 供 `cbh` CLI 執行器使用（含本分支新增的 `cbh coverage` / `cbh replay` / `cbh retest` 子指令）

### 選用（建議但非必要）

- **Burp Suite** Professional 或 Community — https://portswigger.net/burp。`cbh --burp` 會把流量導過 Burp 代理。沒有 Burp 時，CLI 以純 curl 模式執行，一切仍可運作。
- **Burp MCP Server**（BApp Store 擴充）— 在 Claude Code 中加入對話式獵捕。Burp Pro 之上的選用層，沒 Burp 可略過。
- **`subfinder`**（ProjectDiscovery）— 改善被動子網域列舉。沒有時 `cbh recon` 退回僅用 crt.sh。
- **Java** — 若你安裝 Burp MCP 則需要。

### 選擇你的運作模式

| 模式 | 你需要什麼 | 最適合 |
|---|---|---|
| **純 Curl** | 只要 Python 3.9+ | 快速獵捕、腳本自動化、無 GUI |
| **Burp 代理**（`cbh --burp`） | 加上 Burp Suite Pro/Community | 所有 `cbh` 流量記錄在 Burp；一鍵送 Repeater |
| **Burp MCP**（對話式） | Burp Pro + MCP 擴充 + Claude Code MCP 設定 | Claude Code 內最大化 LLM 驅動流程 |

三種模式皆為一等支援。技能 + CLI 在三者行為一致——依你已裝什麼、偏好怎麼工作來選。

## Step 1 — Clone 本 repo

```bash
# macOS / Linux
mkdir -p ~/security-research && cd ~/security-research

# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "$HOME\security-research"
cd "$HOME\security-research"

# both
git clone https://github.com/elementalsouls/Claude-BugHunter.git
cd Claude-BugHunter
```

## Step 2 — 執行安裝器

```bash
# macOS / Linux
bash scripts/install.sh

# Windows (PowerShell)
pwsh ./scripts/install.ps1
```

> repo 內含 `.gitattributes`，會對 shell 與 PowerShell 腳本強制 LF 換行，因此**全新 clone 在各平台都能乾淨安裝**。若你的**既有** checkout 已帶入 CRLF（在此 `.gitattributes` 之前 clone），被 CRLF 破壞的腳本會在執行前以 `syntax error` 中止且無法自修。安全做法是**clone 到新目錄**，並保留舊 checkout 直到你備份或遷移本地變更。此處避免用 `git add --renormalize . && git checkout .` 修復：`git checkout .` 會丟棄未提交的工作區變更，`--renormalize` 會 stage 每個被追蹤檔——僅在你已提交或 stash 的乾淨工作區上使用。

這會複製：
- 全部 85 技能 → `~/.claude/skills/`（macOS/Linux）或 `%USERPROFILE%\.claude\skills\`（Windows）
- 全部 16 斜線指令 → `~/.claude/commands/`
- `hunt` 骨架工具 → macOS/Linux 為 `~/.claude/scripts/hunt.sh`（由 `.zshrc`/`.bashrc` source）；Windows 為 `~\.claude\scripts\hunt.ps1`（由 PowerShell `$PROFILE` dot-source）

同名的既有技能會備份到 `~/.claude/install-backups/<timestamp>/`——在 skills/commands 目錄**之外**，因此備份不會被當成重複技能載入。重複執行不具破壞性。

### 在其他執行環境上執行（OpenCode · Codex · Hermes · Google AntiGravity）

技能是標準 Agent Skills，因此也能在 Claude Code 之外執行：

```bash
# macOS / Linux
./scripts/install.sh --all          # 也安裝到 ~/.agents/skills (Codex/OpenCode)、~/.hermes/skills (Hermes)、~/.gemini/config/skills (AntiGravity)
./scripts/install.sh --agents       # 僅 Codex + OpenCode
./scripts/install.sh --hermes       # 僅 Hermes
./scripts/install.sh --antigravity  # 僅 Google AntiGravity
./scripts/install.sh --agents --burp-mcp   # 同時把你的 Burp MCP 接到這些環境
```

```powershell
# Windows (PowerShell)
pwsh ./scripts/install.ps1 -All          # Codex + OpenCode + Hermes + Google AntiGravity
pwsh ./scripts/install.ps1 -Agents       # 僅 Codex + OpenCode
pwsh ./scripts/install.ps1 -Hermes       # 僅 Hermes
pwsh ./scripts/install.ps1 -AntiGravity  # 僅 Google AntiGravity
pwsh ./scripts/install.ps1 -Agents -BurpMcp   # 同時把你的 Burp MCP 接到這些環境
```

斜線指令、外掛市集與 `/hunt` 引擎僅限 Claude Code；其他環境取得技能知識 + Burp MCP。完整細節與各環境 MCP 片段：[`docs/multi-harness.md`](docs/multi-harness.md)。

## Step 3 —（選用）設定 Burp MCP

**沒有 Burp Suite Pro 可略過此步。** 技能包在純 curl 模式下運作良好（`cbh recon target.com` 等）。日後採用 Burp 時再設定。

在 Burp Suite：
1. 前往 **Extensions** → **BApp Store** → 搜尋 "MCP Server" → Install
2. 確認 **Output** 分頁顯示：`Started MCP server on 127.0.0.1:9876`
3. 記下它解壓 proxy JAR 的路徑（通常 `~/.BurpSuite/mcp-proxy/mcp-proxy-all.jar`）

在你的終端機：

```bash
# macOS / Linux
claude mcp add burp -s user -- java -jar ~/.BurpSuite/mcp-proxy/mcp-proxy-all.jar
```

```powershell
# Windows (PowerShell)
claude mcp add burp -s user -- java -jar "$HOME\.BurpSuite\mcp-proxy\mcp-proxy-all.jar"
```

在新的 `claude` session 中驗證：

```
/mcp
```

你應看到 `burp · ✓ connected`。

## Step 4 —（選用）從上游更新 vendored 技能

技能包內含 shuvonsec 技能的凍結快照。要從上游拉最新並重新打包：

```bash
# macOS / Linux
chmod +x scripts/install-community-skills.sh
./scripts/install-community-skills.sh

# Windows (PowerShell)
pwsh ./scripts/install-community-skills.ps1
```

這會把 `shuvonsec/claude-bug-bounty` clone 到 `~/security-research/community-skills/` 並執行其安裝器。想要更新的獵捕模式時有用；首次設定不需要。

> **Windows 注意：** 上游 `shuvonsec/claude-bug-bounty` 自帶 bash 安裝器。`install-community-skills.ps1` 會在有 Git-for-Windows `bash` 時透過它執行，否則略過（並提示）。請安裝 Git for Windows（https://git-scm.com）。

## Step 5 —（選用）設定技能重建器

若你想週期性地從最新揭露的 HackerOne 報告重建 `hunt-*` 各類別技能：

```bash
cd ~/security-research
git clone https://github.com/shuvonsec/public-skills-builder.git
cd public-skills-builder

# 需 Python 3.10+ — macOS 用 Homebrew
brew install python@3.12
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt 2>/dev/null || pip install anthropic httpx pydantic requests

# 設定 API keys
cp .env.example .env
# 編輯 .env：
#   ANTHROPIC_API_KEY=sk-ant-...
#   H1_API_KEY=your_h1_username:your_h1_token
```

> **重要**：Anthropic API 與 Claude Max 是分開的計費系統。Max 給你 Claude Code 存取；API 按 token 計費。要跑這個生成器需兩把 key（API key 於 `console.anthropic.com/billing`）。

執行生成器：

```bash
python3 public_skills_builder.py --source h1-public --program shopify --limit 200
```

其他揭露報告數高的 H1 計畫：`gitlab`、`hackerone`、`mail-ru`、`valve`、`uber`、`twitter`。生成器會在 `skills/` 產出扁平 `.md` 檔——你需在安裝到 `~/.claude/skills/` 前，把每個包成自己的資料夾結構（`hunt-name/SKILL.md`）。

### public-skills-builder 已知問題

| 問題 | 修正 |
|---|---|
| `unsupported operand type: str \| None` | Python <3.10 — 以 Homebrew 裝 3.12 |
| `Filter parameters must contain at least one program handle` | 加 `--program <handle>` |
| `Could not fetch ngalongc/bug-bounty-reference` | 硬編碼 `master` 分支 URL — 修改腳本先試 `main` |

## Step 6 — 煙霧測試

在任一資料夾開新 `claude` session：

```bash
claude
```

試一個 hunt 類別觸發測試：

```
I have a reflected user input that's rendered into the page HTML — testing for XSS. What payloads should I try?
```

預期：Claude 觸發 `hunt-xss` 並帶你走偵測模式 + payload。

試驗證流程：

```
/triage
```

然後描述一個假設 finding。預期：Claude 跑 7 題關卡。

試委任骨架：

```bash
hunt acme-test
ls ~/Targets/acme-test/
```

預期：完整資料夾，含 `CLAUDE.md`、`scope.md`、`findings/`、`evidence/`、`submissions.txt`、`notes.md`、`.gitignore`。

三項煙霧測試都通過，你就設定好了。

（選用）試本分支新增的確定性子指令：

```bash
cbh coverage ~/Targets/acme-test        # 覆蓋率矩陣（委任尚無 surface 時會提示先跑 recon/hunt）
cbh --help                              # 應列出 coverage / replay / retest
```

## Step 7 — 清理

刪除測試目標：

```bash
# macOS / Linux
rm -rf ~/Targets/acme-test

# Windows (PowerShell)
Remove-Item -Recurse -Force "$HOME\Targets\acme-test"
```

然後去找真實計畫實戰。完整工作流程見 [USAGE.md](USAGE.md)（繁中：[USAGE.zh-TW.md](USAGE.zh-TW.md)）。

## 疑難排解

| 症狀 | 可能原因 | 修正 |
|---|---|---|
| `/mcp` 沒顯示 burp | Burp 未執行，或擴充未載入 | 重開 Burp，確認 Extensions 分頁 MCP Server 已勾「Loaded」 |
| `hunt: command not found`（macOS/Linux） | Shell 未載入 `source` 行 | 重啟終端，或 `source ~/.zshrc` |
| `hunt` 無法辨識（Windows） | PowerShell 未載入 profile | 開新 PowerShell 視窗，或 `. $PROFILE`；確認執行原則為 `RemoteSigned` 或更寬鬆（`Get-ExecutionPolicy -List`） |
| 技能未如預期觸發 | description 欄關鍵字不符 | 在提示中明確提到 bug 類別（如「I'm testing IDOR on this endpoint」） |
| `burp - get_proxy_history_regex` 回空 | 該目標在 Burp 的 proxy 歷史為空 | 先透過 Burp 瀏覽目標以填入歷史 |
| Step 5 Python 建置錯誤 | 用了系統 Python 3.9 | macOS：用 Homebrew Python 3.12；Windows：用 python.org 官方安裝器或 `py -3.12 -m venv .venv` |

## 解除安裝

安裝器會寫下它放了什麼的 manifest（於 `~/.claude/.skill-manifests/claude-bughunter.txt`）。移除該足跡——且**僅**該足跡：

```bash
# macOS / Linux
bash scripts/install.sh --uninstall

# Windows (PowerShell)
pwsh ./scripts/install.ps1 -Uninstall
```

這會移除技能包的技能、斜線指令、`hunt.sh`/`hunt.ps1` 腳本，及其 shell-rc source 行。額外的執行環境副本僅在安裝器記錄過才移除。姊妹技能包 [Claude-OSINT](https://github.com/elementalsouls/Claude-OSINT) 的 `offensive-osint` 與 `osint-methodology` 若仍被其 manifest 宣稱擁有則**保留**，因此解除其一不會破壞另一。（`~/.claude/install-backups/` 下的安裝備份會原地保留；想刪自行手動刪。）

若你改以**外掛**安裝：`/plugin uninstall claude-bughunter@elementalsouls`。

若你接了 Burp MCP，另行移除：`claude mcp remove burp`。
