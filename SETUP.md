# Chinese Papers Q&A Generator - Setup Guide

Complete setup instructions for building and running the IGCSE Traditional Chinese Q&A Generator system on a new device.

## System Overview

This is a local, browser-accessible system that:
- Fits Chinese passages to ~200 characters
- Generates 10-13 IGCSE-style Traditional Chinese Q&A pairs
- Uses Ollama (local LLM) for text generation
- Provides a web-based UI for passage editing, generation, and export

## Prerequisites

### Required Software

1. **Python 3.10 or higher**
   - Download from: https://www.python.org/downloads/
   - Ensure `python` and `pip` are in your PATH

2. **Ollama**
   - Download from: https://ollama.ai/
   - Install and verify: `ollama --version`
   - Pull the Chinese model: `ollama pull qwen3:8b`
   - Verify model: `ollama list` (should show `qwen3:8b`)

3. **Git** (optional, for version control)
   - Download from: https://git-scm.com/downloads

### System Requirements

- **OS**: Windows, macOS, or Linux
- **RAM**: Minimum 8GB (16GB recommended for Ollama)
- **Storage**: ~10GB free space (for Python packages, Ollama model, and project files)
- **Network**: Not required after initial setup (fully offline capable)

## Project Structure

```
chinesePapers/
├── backend/                    # FastAPI backend application
│   ├── main.py                # FastAPI app entry point
│   ├── routes/                # API route handlers
│   │   ├── profiles.py        # Style profile management
│   │   ├── passage_fitting.py # Passage fitting endpoint
│   │   ├── qa_generation.py   # Q&A generation endpoint
│   │   └── qa_validation.py   # Validation and repair endpoint
│   ├── passage_fitter.py      # Text normalization and cropping
│   ├── llm_compressor.py      # LLM-based passage compression
│   ├── qa_generator.py        # Q&A generation logic
│   ├── qa_prompt_builder.py   # Prompt construction
│   ├── qa_validator.py        # Q&A validation rules
│   ├── qa_repair.py           # LLM-based repair logic
│   ├── style_profile_validator.py  # Style profile validation
│   └── excel_to_json.py       # Excel to JSON converter
├── schemas/                    # Pydantic data models
│   ├── style_profile.py       # Style profile schema
│   └── qa_output.py           # Q&A output schema
├── frontend/                   # Web UI (vanilla JavaScript)
│   ├── index.html             # Main HTML page
│   ├── app.js                 # Frontend JavaScript logic
│   └── styles.css             # CSS styling
├── data/                       # Data files
│   ├── profiles/              # Style profile JSON files
│   │   └── style_rules.json   # Canonical style profile
│   └── examples/              # Example files
├── requirements.txt            # Python dependencies
├── .gitignore                 # Git ignore rules
├── README.md                  # Project overview
├── systemStructure.md         # System architecture documentation
├── todo.md                    # Project task list
└── SETUP.md                   # This file
```

## Installation Steps

### Step 1: Clone or Copy Project Files

If using Git:
```bash
git clone <repository-url>
cd chinesePapers
```

Or copy the entire project directory to your new device.

### Step 2: Create Python Virtual Environment

**Windows (PowerShell):**
```powershell
cd "c:\path\to\chinesePapers"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**
```bash
cd /path/to/chinesePapers
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Python Dependencies

With virtual environment activated:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This installs:
- **fastapi** - Web framework
- **uvicorn[standard]** - ASGI server
- **pydantic** - Data validation
- **httpx** - HTTP client for Ollama API
- **requests** - HTTP library
- **pandas** - Data manipulation
- **openpyxl** - Excel file handling
- **python-multipart** - File upload support
- **loguru** - Logging (optional)
- **diskcache** - Caching (optional)
- **sqlmodel** - Database ORM (optional)
- **opencc** - Chinese conversion (optional)
- **jieba** - Chinese text segmentation (optional)

### Step 4: Verify Ollama Setup

Ensure Ollama is running and the model is available:

```bash
# Check Ollama is running
ollama list

# If qwen3:8b is not listed, pull it:
ollama pull qwen3:8b

# Test Ollama API (should return JSON)
curl http://localhost:11434/api/tags
```

**Default Ollama Configuration:**
- Host: `http://localhost:11434`
- Model: `qwen3:8b`

If Ollama runs on a different host/port, you'll need to update `backend/qa_generator.py` and `backend/llm_compressor.py`.

### Step 5: Verify Project Structure

Ensure all required files exist:

```bash
# Check key files exist
ls backend/main.py
ls frontend/index.html
ls data/profiles/style_rules.json
ls requirements.txt
```

### Step 6: Test Installation

Run a quick test to verify everything works:

**Windows (PowerShell):**
```powershell
cd "c:\path\to\chinesePapers"
$env:PYTHONPATH="c:\path\to\chinesePapers"
.\.venv\Scripts\python -c "from backend.main import app; print('✓ Backend imports OK')"
```

**macOS/Linux:**
```bash
cd /path/to/chinesePapers
export PYTHONPATH=/path/to/chinesePapers
source .venv/bin/activate
python -c "from backend.main import app; print('✓ Backend imports OK')"
```

## Running the System

### Start the Development Server

#### Local Access Only (Default)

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

#### Network Access (Allow Other Devices on Same Network)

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

- **Windows**: `ipconfig | findstr IPv4` (look for IP under your active adapter, e.g., `192.168.1.100`)
- **macOS**: `ipconfig getifaddr en0` or `ifconfig | grep "inet " | grep -v 127.0.0.1`
- **Linux**: `hostname -I` or `ip addr show | grep "inet " | grep -v 127.0.0.1`

**Firewall Configuration:**

**Windows:**
- Open Windows Defender Firewall → Advanced Settings → Inbound Rules → New Rule
- Port → TCP → Specific local ports: `8000` → Allow → Apply to all profiles
- Or PowerShell (as Administrator): `New-NetFirewallRule -DisplayName "Chinese Papers Q&A Generator" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow`

**macOS:**
- System Settings → Network → Firewall → Options → Add Python to allowed apps
- Or via Terminal: `sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /path/to/python`

**Linux (ufw):**
- `sudo ufw allow 8000/tcp`

### Access the Application

**Local Access:**
- **Web UI**: `http://127.0.0.1:8000/` or `http://localhost:8000/`
- **Health Check**: `http://127.0.0.1:8000/health`
- **API Docs**: `http://127.0.0.1:8000/docs`

**Network Access (from other devices):**
- **Web UI**: `http://YOUR_LOCAL_IP:8000/` (e.g., `http://192.168.1.100:8000`)
- **Health Check**: `http://YOUR_LOCAL_IP:8000/health`
- **API Docs**: `http://YOUR_LOCAL_IP:8000/docs`

**Note:** Replace `YOUR_LOCAL_IP` with the IP address found using the commands above.

### Running Multiple Services Simultaneously

If port 8000 is already in use by another service (e.g., another web application), you can run the Chinese Papers Q&A Generator on a different port to allow both services to run simultaneously.

#### Step 1: Check Port Availability

Before starting, verify that your chosen port is available:

**Windows:**
```powershell
# Check if port 8001 is available
netstat -an | findstr :8001
# If no output, port is available. If you see LISTENING, port is in use.
```

**macOS/Linux:**
```bash
# Check if port 8001 is available
lsof -i :8001
# If no output, port is available. If you see a process, port is in use.
```

#### Step 2: Choose an Available Port

Common port alternatives:
- **8001** - Recommended (next sequential)
- **8002** - Alternative
- **8080** - Common web development port
- **8888** - Alternative

**Note:** Avoid well-known ports (80, 443, 22, etc.) unless you have specific requirements.

#### Step 3: Start on Custom Port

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

Replace `8001` with your chosen port number.

#### Step 4: Update Firewall Rules

**Windows (PowerShell as Administrator):**
```powershell
# Replace 8001 with your chosen port
New-NetFirewallRule -DisplayName "Chinese Papers Q&A Generator" -Direction Inbound -LocalPort 8001 -Protocol TCP -Action Allow
```

**macOS/Linux:**
```bash
# Replace 8001 with your chosen port
sudo ufw allow 8001/tcp
```

#### Step 5: Access Both Services

- **Existing service**: `http://YOUR_LOCAL_IP:8000/` (or whatever port it uses)
- **Chinese Papers Q&A Generator**: `http://YOUR_LOCAL_IP:8001/` (or your chosen port)

Both services will be accessible simultaneously from the same device and network.

**Example:**
- Service A: `http://172.19.136.38:8000/`
- Chinese Papers: `http://172.19.136.38:8001/`

### Production Deployment

For production, use a production ASGI server:

```bash
# Using gunicorn with uvicorn workers
pip install gunicorn
gunicorn backend.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Or using uvicorn directly (production mode)
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Configuration

### Environment Variables (Optional)

Create a `.env` file in the project root (not currently implemented, but planned):

```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT=300
LOG_LEVEL=INFO
```

### Default Settings

- **Ollama Host**: `http://localhost:11434` (set in `backend/qa_generator.py` and `backend/llm_compressor.py`)
- **Ollama Model**: `qwen3:8b` (set in `backend/qa_generator.py`)
- **Timeout**: 300 seconds (set in `backend/qa_generator.py`)
- **Port**: 8000 (set in uvicorn command)

### Models Profile

Available Ollama models are defined in `data/models.json`:

```json
{
  "ollama_host": "http://localhost:11434",
  "default_model": "qwen3:8b",
  "models": [
    { "id": "qwen3:8b", "name": "Qwen3 8B", "description": "..." },
    { "id": "glm-4.7-flash:latest", "name": "GLM-4.7 Flash", "description": "..." }
  ]
}
```

Add or remove models by editing this file. The selected model is used for passage compression, Q&A generation, and validation/repair.

### Style Profile

The canonical style profile is located at:
- `data/profiles/style_rules.json`

To import a new style profile from Excel:
1. Use the web UI: "樣式配置" tab → Upload Excel file
2. Or use the API: `POST /profiles/import` with Excel file

## API Endpoints

### Health Check
- `GET /health` - Returns `{"status": "ok"}`

### Style Profiles
- `GET /profiles/` - List all style profiles
- `GET /profiles/canonical` - Get canonical style profile
- `GET /profiles/{name}` - Get specific profile
- `POST /profiles/import` - Import profile from Excel
- `POST /profiles/validate` - Validate JSON profile

### Passage Fitting
- `POST /fit_passage/` - Fit passage to ~200 characters
  - Request: `{"passage": "...", "target_length": 200, "use_llm": true}`
  - Response: `{"fitted_passage": "...", "original_length": ..., "fitted_length": ...}`

### Q&A Generation
- `POST /generate_qa/` - Generate Q&A pairs
  - Request: `{"passage": "...", "question_count": 12, "temperature": 0.4, "style_profile_name": null}`
  - Response: `{"qa_set": {...}, "raw_response": "...", "errors": [], "warnings": []}`

### Q&A Validation & Repair
- `POST /validate_repair/` - Validate and repair Q&A set
  - Request: `{"qa_set": {...}, "auto_repair": true, "critic_pass": false}`
  - Response: `{"qa_set": {...}, "is_valid": true, "errors": [], "repairs_applied": []}`

## Troubleshooting

### Issue: ModuleNotFoundError

**Solution**: Ensure `PYTHONPATH` includes the project root:
```bash
# Windows PowerShell
$env:PYTHONPATH="c:\path\to\chinesePapers"

# macOS/Linux
export PYTHONPATH=/path/to/chinesePapers
```

### Issue: Ollama Connection Error

**Solution**: 
1. Verify Ollama is running: `ollama list`
2. Check Ollama host/port in `backend/qa_generator.py`
3. Test Ollama API: `curl http://localhost:11434/api/tags`

### Issue: Port Already in Use

**Solution**: Use a different port with the `--port` flag:

**Windows:**
```powershell
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001
```

**macOS/Linux:**
```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001
```

**Check port availability first:**
- **Windows**: `netstat -an | findstr :8001`
- **macOS/Linux**: `lsof -i :8001`

If the port is in use, try another port (8002, 8080, 8888, etc.).

**Important:** Update firewall rules for your chosen port (see "Running Multiple Services Simultaneously" section above).

### Issue: JSON Parsing Errors

**Solution**: The system includes robust JSON parsing and retry logic. If issues persist:
1. Check Ollama model is responding correctly
2. Increase `max_tokens` in `backend/qa_generator.py` if responses are truncated
3. Check logs for detailed error messages

### Issue: Frontend Not Loading

**Solution**: 
1. Verify `frontend/` directory exists
2. Check browser console for errors
3. Ensure static files are being served (check `backend/main.py`)

## Development Workflow

1. **Start Ollama** (if not running as service)
2. **Activate virtual environment**
3. **Start development server** with `--reload` flag
4. **Open browser** to `http://127.0.0.1:8000/`
5. **Make changes** - server auto-reloads on code changes
6. **Check logs** in terminal for errors

## Testing

Run individual test files:

```bash
# Test profile validation
python backend/test_profile_validation.py

# Test passage fitting
python backend/test_passage_fitting.py

# Test Q&A generation
python backend/test_qa_generation.py

# Test Q&A validation
python backend/test_qa_validation.py

# Test API endpoints
python test_browser_endpoints.py
```

## Package Versions

Current dependencies (as of setup):
- Python: 3.10+
- FastAPI: Latest
- Uvicorn: Latest
- Pydantic: Latest
- Ollama: Latest
- Model: qwen3:8b

To check installed versions:
```bash
pip list
```

## Additional Resources

- **System Architecture**: See `systemStructure.md`
- **Project Tasks**: See `todo.md`
- **Progress Summary**: See `PROGRESS_SUMMARY.md`
- **Browser Testing Guide**: See `BROWSER_TEST_GUIDE.md`

## Support

For issues or questions:
1. Check error messages in terminal logs
2. Review API documentation at `http://127.0.0.1:8000/docs`
3. Check browser console for frontend errors
4. Verify all prerequisites are installed correctly

---

**Last Updated**: February 2026
**System Version**: 0.1.0
