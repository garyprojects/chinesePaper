# Quick Start — Chinese Papers Q&A Generator

## Prerequisites

- Python 3.10+ with virtual environment and dependencies installed (see `SETUP.md`)
- Ollama running with `qwen3:8b` model (`ollama pull qwen3:8b`)

---

## 0. Check Port Availability (If Port 8000 is in Use)

If port 8000 is already in use (e.g., another service is running), use a different port (8001, 8002, 8080, etc.).

**Check if a port is available:**

**Windows:**
```powershell
netstat -an | findstr :8001
# If no output, port is available. If you see LISTENING, port is in use.
```

**macOS/Linux:**
```bash
lsof -i :8001
# If no output, port is available. If you see a process, port is in use.
```

**Choose an available port** (common alternatives: 8001, 8002, 8080, 8888)

---

## 1. Start the Server

### Running on Custom Port (When Port 8000 is in Use)

If port 8000 is already in use, use `--port` to specify a different port:

**Windows (PowerShell):**
```powershell
cd "c:\path\to\chinesePapers"
$env:PYTHONPATH="c:\path\to\chinesePapers"
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001
```

**macOS/Linux:**
```bash
cd /path/to/chinesePapers
export PYTHONPATH=/path/to/chinesePapers
source .venv/bin/activate
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001
```

**Access:** `http://127.0.0.1:8001/` (local) or `http://YOUR_LOCAL_IP:8001/` (network)

**Note:** Replace `8001` with your chosen port number. Update firewall rules accordingly (see Firewall Configuration below).

### For Local Access Only (Default)

**Windows (PowerShell):**
```powershell
cd "c:\path\to\chinesePapers"
$env:PYTHONPATH="c:\path\to\chinesePapers"
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

**macOS/Linux:**
```bash
cd /path/to/chinesePapers
export PYTHONPATH=/path/to/chinesePapers
source .venv/bin/activate
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000/** in your browser.

### For Network Access (Other Devices on Same Network)

**Windows (PowerShell):**
```powershell
cd "c:\path\to\chinesePapers"
$env:PYTHONPATH="c:\path\to\chinesePapers"
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

**macOS/Linux:**
```bash
cd /path/to/chinesePapers
export PYTHONPATH=/path/to/chinesePapers
source .venv/bin/activate
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

**Find Your Local IP Address:**

**Windows:**
```powershell
ipconfig | findstr IPv4
# Look for the IP under your active network adapter (e.g., 192.168.1.100)
```

**macOS/Linux:**
```bash
# macOS
ipconfig getifaddr en0
# or
ifconfig | grep "inet " | grep -v 127.0.0.1

# Linux
hostname -I
# or
ip addr show | grep "inet " | grep -v 127.0.0.1
```

**Access from Other Devices:**
- On the server machine: **http://127.0.0.1:8000/** or **http://localhost:8000/**
- On other devices: **http://YOUR_LOCAL_IP:8000/** (e.g., `http://192.168.1.100:8000`)

**Firewall Configuration:**

**Windows:**
1. Open Windows Defender Firewall → Advanced Settings
2. Inbound Rules → New Rule
3. Port → TCP → Specific local ports: `8000` (or your custom port, e.g., `8001`)
4. Allow the connection → Apply to all profiles → Name: "Chinese Papers Q&A Generator"

Or via PowerShell (run as Administrator):
```powershell
# For default port 8000
New-NetFirewallRule -DisplayName "Chinese Papers Q&A Generator" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow

# For custom port (e.g., 8001)
New-NetFirewallRule -DisplayName "Chinese Papers Q&A Generator" -Direction Inbound -LocalPort 8001 -Protocol TCP -Action Allow
```

**macOS:**
```bash
# Allow port through firewall (if firewall is enabled)
# Replace 8000 with your port number (e.g., 8001)
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /path/to/python
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --unblockapp /path/to/python
```

**Linux (ufw):**
```bash
# Replace 8000 with your port number (e.g., 8001)
sudo ufw allow 8000/tcp
```

---

## 2. Use the System

Work through four tabs in order:

### Tab 1: 樣式配置 (Style Configuration)

- **Select an LLM model** (e.g. `qwen3:8b` or `glm-4.7-flash`) — used for passage compression, Q&A generation, and repair. The list is loaded from `data/models.json`.
- **Select** a style profile (e.g. `style_rules`) — the default is preloaded.
- *(Optional)* Import an Excel profile or validate a JSON profile.

### Tab 2: 段落編輯 (Paragraph Editor)

1. **Paste** your Chinese passage into the text area.
2. Set **target length** (default 180–220 characters).
3. **Optional:** Enable "允許使用 LLM 壓縮" for long passages.
4. Click **「調整段落長度」** to fit the passage to ~200 characters.
5. The fitted passage is used for question generation.

### Tab 3: 生成題目 (Generate Questions)

1. **Select** number of questions (10–13, default 12).
2. **Set temperature** (0.3–0.4 for consistent format, 0.6–0.8 for more variety).
3. *(Optional)* Check **「使用自我檢查 (Critic Pass)」** to auto-validate after generation.
4. Click **「生成題目」** and wait for the result.
5. Results appear in the **結果檢視** tab.

### Tab 4: 結果檢視 (Results View)

- **View/edit** questions and answers in the table.
- Click **「驗證與修復」** to validate and optionally repair the Q&A set.
- **Export** as JSON, CSV, or Excel, or use **「列印預覽」** for printing.

---

## 3. Typical Workflow

```
樣式配置 → 段落編輯（輸入 → 調整長度）→ 生成題目 → 結果檢視（檢視 → 匯出）
```

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Port 8000 already in use | Use `--port 8001` (or another available port) in the uvicorn command. Check port availability first (see section 0 above). |
| "請先完成「段落編輯」步驟" | Go to 段落編輯 tab, paste a passage, and run 調整段落長度. |
| Ollama connection error | Run `ollama list` to confirm Ollama is running and `qwen3:8b` is available. |
| Generation fails (500) | Check server logs; truncation can be retried automatically by the system. |
| Cannot access from network | Check firewall rules for your chosen port (not just 8000). |
