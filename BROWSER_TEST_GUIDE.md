# Browser Testing Guide

## Server Status
✅ Server is running at: `http://127.0.0.1:8000/`

## Quick Test Steps

### 1. Open Browser
Navigate to: **http://127.0.0.1:8000/**

You should see the Chinese Papers Q&A Generator interface with navigation tabs.

### 2. Test Profile Management (樣式配置)
- **Select Profile**: Click the dropdown - should show "style_rules" profile
- **Load Canonical**: The profile should load automatically showing JSON preview
- **Upload Excel**: Try uploading an Excel file (if you have one) - should import and validate

### 3. Test Passage Editor (段落編輯)
- Click "段落編輯" tab
- **Input Text**: Paste a Chinese passage (classical or modern)
- **Character Counter**: Should update in real-time showing character count
- **Adjust Range**: Change min/max values (default 180-220)
- **Click "調整段落長度"**: Should show fitted passage and diff view
- **Check Notes**: Should display method used and any warnings

### 4. Test Generation (生成題目)
- Click "生成題目" tab
- **Select Count**: Choose 10, 11, 12, or 13 questions
- **Adjust Temperature**: Use slider (0.1-1.0, default 0.4)
- **Click "生成題目"**: 
  - ⚠️ Requires Ollama running
  - Will take 10-30 seconds
  - Should show loading message
  - Results appear in "結果檢視" tab

### 5. Test Results Viewer (結果檢視)
- After generation, view results table
- **Inline Editing**: Click on question/answer cells to edit
- **Validate & Repair**: Click button to validate and optionally repair
- **View Report**: Check validation report for errors/warnings

### 6. Test Export
- **Export JSON**: Downloads qa_set.json
- **Export CSV**: Downloads qa_set.csv
- **Print Preview**: Opens formatted print view

## Expected Behavior

### ✅ Working Features (No Ollama Required)
- Profile selection and preview
- Passage input and character counting
- Passage fitting (heuristic mode)
- Diff view
- Results table display
- Inline editing
- JSON/CSV export
- Print preview

### ⚠️ Requires Ollama Running
- LLM compression (if passage >240 chars)
- Q&A generation
- Validation repair with LLM

## Troubleshooting

### Server Not Responding
```powershell
# Check if server is running
Get-Process python | Where-Object {$_.Path -like "*chinesePapers*"}

# Restart server
cd "c:\Users\gary\chinesePapers"
$env:PYTHONPATH="c:\Users\gary\chinesePapers"
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend Not Loading
- Check browser console (F12) for errors
- Verify static files are accessible: http://127.0.0.1:8000/static/app.js
- Check server logs for errors

### API Errors
- Check browser Network tab (F12 → Network)
- Verify endpoint URLs match backend routes
- Check server terminal for Python errors

### Ollama Connection Issues
- Verify Ollama is running: `ollama list`
- Check Ollama API: `curl http://localhost:11434/api/tags`
- Generation will fail gracefully with error message

## Test Sample Passage

Use this classical Chinese passage for testing:

```
昔者莊周夢為胡蝶，栩栩然胡蝶也，自喻適志與！不知周也。
俄然覺，則蘧蘧然周也。不知周之夢為胡蝶與，胡蝶之夢為周與？
周與胡蝶，則必有分矣。此之謂物化。
夫大塊載我以形，勞我以生，佚我以老，息我以死。
故善吾生者，乃所以善吾死也。
```

This passage is ~100 characters. Repeat it 2-3 times to test fitting functionality.

## Browser Compatibility

Tested/Expected to work:
- ✅ Chrome/Edge (Chromium)
- ✅ Firefox
- ✅ Safari

Features used:
- Fetch API
- ES6+ JavaScript
- CSS Grid/Flexbox
- ContentEditable

## Next Steps After Testing

1. **Phase 7**: Add backend exporters (Excel, PDF)
2. **Phase 8**: Add session persistence
3. **Phase 9**: Advanced features (model selection, streaming)
4. **Phase 10**: Performance optimization
5. **Phase 11**: Domain validation with teachers
6. **Phase 12**: Documentation and packaging
