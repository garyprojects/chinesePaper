/** Main application JavaScript for Chinese Papers Q&A Generator */

const API_BASE = window.location.origin;

// State management
const state = {
    currentProfile: null,
    selectedModel: null,
    modelsProfile: null,
    originalPassage: '',
    fittedPassage: null,
    qaSet: null,
    currentStep: 'passage', // 'profile', 'passage', 'generate', 'results'
};

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

function initializeApp() {
    loadModels();
    loadProfiles();
    setupEventListeners();
    updateUI();
}

/** Fallback model list when API fails (from data/models.json). No Ollama connection. */
const FALLBACK_MODELS = [
    { id: 'qwen3:8b', name: 'Qwen3 8B' },
    { id: 'glm-4.7-flash:latest', name: 'GLM-4.7 Flash' },
];

function setModelSelectOptions(select, models, defaultModel) {
    if (!select || !models || models.length === 0) return;
    select.innerHTML = '';
    const defaultId = defaultModel || (models[0]?.id);
    models.forEach((m) => {
        const option = document.createElement('option');
        option.value = m.id;
        option.textContent = m.name || m.id;
        option.title = m.description || '';
        if (m.id === defaultId) {
            option.selected = true;
            state.selectedModel = m.id;
        }
        select.appendChild(option);
    });
    if (!state.selectedModel && models.length > 0) {
        state.selectedModel = models[0].id;
    }
    select.addEventListener('change', (e) => {
        state.selectedModel = e.target.value;
    });
}

async function loadModels() {
    const select = document.getElementById('modelSelect');
    if (!select) return;

    try {
        const response = await fetch(`${API_BASE}/models/`);
        const data = await response.json();

        if (response.ok && data.models && Array.isArray(data.models) && data.models.length > 0) {
            state.modelsProfile = data;
            setModelSelectOptions(select, data.models, data.default_model);
            return;
        }
        // Non-OK or empty: use fallback so we never stay on "載入中..."
        console.warn('Models API returned no list, using fallback:', response.status, data);
        setModelSelectOptions(select, FALLBACK_MODELS, 'qwen3:8b');
    } catch (error) {
        console.error('Failed to load models:', error);
        setModelSelectOptions(select, FALLBACK_MODELS, 'qwen3:8b');
    }
}

function getSelectedModel() {
    const select = document.getElementById('modelSelect');
    return (select?.value || state.selectedModel || 'qwen3:8b');
}

function setupEventListeners() {
    // Profile selection
    document.getElementById('profileSelect')?.addEventListener('change', handleProfileSelect);
    document.getElementById('excelUpload')?.addEventListener('change', handleExcelUpload);
    document.getElementById('validateProfileBtn')?.addEventListener('click', handleValidateProfile);

    // Passage editor
    document.getElementById('passageInput')?.addEventListener('input', handlePassageInput);
    document.getElementById('fitPassageBtn')?.addEventListener('click', handleFitPassage);
    document.getElementById('targetRangeMin')?.addEventListener('input', updateCharCounter);
    document.getElementById('targetRangeMax')?.addEventListener('input', updateCharCounter);

    // Generation
    document.getElementById('questionCount')?.addEventListener('change', updateGenerationParams);
    document.getElementById('temperature')?.addEventListener('input', (e) => {
        updateGenerationParams();
        const tempValue = document.getElementById('temperatureValue');
        if (tempValue) {
            tempValue.textContent = e.target.value;
        }
    });
    document.getElementById('generateBtn')?.addEventListener('click', handleGenerateQA);

    // Results
    document.getElementById('validateRepairBtn')?.addEventListener('click', handleValidateRepair);
    document.getElementById('exportJsonBtn')?.addEventListener('click', () => exportQA('json'));
    document.getElementById('exportCsvBtn')?.addEventListener('click', () => exportQA('csv'));
    document.getElementById('exportExcelBtn')?.addEventListener('click', () => exportQA('excel'));

    // Navigation
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.addEventListener('click', (e) => {
            const step = e.target.dataset.step;
            if (step) {
                state.currentStep = step;
                updateUI();
            }
        });
    });
}

// Profile Management
async function loadProfiles() {
    try {
        const response = await fetch(`${API_BASE}/profiles/`);
        const data = await response.json();
        const select = document.getElementById('profileSelect');
        if (select && data.profiles) {
            select.innerHTML = '<option value="">選擇樣式配置...</option>';
            data.profiles.forEach(profile => {
                const option = document.createElement('option');
                option.value = profile;
                option.textContent = profile;
                select.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load profiles:', error);
    }
}

async function handleProfileSelect(e) {
    const profileName = e.target.value;
    if (!profileName) return;

    try {
        const response = await fetch(`${API_BASE}/profiles/${profileName}`);
        const data = await response.json();
        if (data.profile) {
            state.currentProfile = data.profile;
            showProfilePreview(data.profile);
        }
    } catch (error) {
        showError('載入配置失敗: ' + error.message);
    }
}

async function handleExcelUpload(e) {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
        showLoading('正在匯入 Excel...');
        const response = await fetch(`${API_BASE}/profiles/import`, {
            method: 'POST',
            body: formData,
        });

        const data = await response.json();
        if (response.ok) {
            showSuccess(`配置已匯入: ${data.message}`);
            await loadProfiles();
            if (data.profile) {
                showProfilePreview(data.profile);
            }
        } else {
            showError('匯入失敗: ' + data.detail);
        }
    } catch (error) {
        showError('匯入失敗: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function handleValidateProfile() {
    const fileInput = document.getElementById('profileJsonUpload');
    const file = fileInput?.files[0];
    if (!file) {
        showError('請選擇 JSON 檔案');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
        showLoading('正在驗證...');
        const response = await fetch(`${API_BASE}/profiles/validate`, {
            method: 'POST',
            body: formData,
        });

        const data = await response.json();
        if (data.valid) {
            showSuccess('配置驗證通過！');
        } else {
            showError('配置驗證失敗: ' + data.error);
        }
    } catch (error) {
        showError('驗證失敗: ' + error.message);
    } finally {
        hideLoading();
    }
}

function showProfilePreview(profile) {
    const preview = document.getElementById('profilePreview');
    if (preview) {
        preview.textContent = JSON.stringify(profile, null, 2);
        preview.style.display = 'block';
    }
}

// Passage Editor
function handlePassageInput(e) {
    state.originalPassage = e.target.value;
    updateCharCounter();
}

function updateCharCounter() {
    const input = document.getElementById('passageInput');
    const counter = document.getElementById('charCounter');
    if (input && counter) {
        const count = countChineseChars(input.value);
        const min = parseInt(document.getElementById('targetRangeMin')?.value || 180);
        const max = parseInt(document.getElementById('targetRangeMax')?.value || 220);
        
        counter.textContent = `${count} 字`;
        counter.className = count >= min && count <= max ? 'char-counter ok' : 'char-counter';
    }
}

function countChineseChars(text) {
    // Count Unicode characters (including Chinese)
    return text.length;
}

async function handleFitPassage() {
    const passage = state.originalPassage.trim();
    if (!passage) {
        showError('請輸入段落文字');
        return;
    }

    const min = parseInt(document.getElementById('targetRangeMin')?.value || 180);
    const max = parseInt(document.getElementById('targetRangeMax')?.value || 220);
    const allowLLM = document.getElementById('allowLLMCompress')?.checked ?? true;
    const registerHint = document.getElementById('registerHint')?.value || null;

    try {
        showLoading('正在調整段落長度...');
        const response = await fetch(`${API_BASE}/fit_passage/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                original_text: passage,
                target_range: [min, max],
                allow_llm_compress: allowLLM,
                register_hint: registerHint,
                model: getSelectedModel(),
            }),
        });

        const data = await response.json();
        if (response.ok) {
            state.fittedPassage = data.fitted_passage;
            showFittedPassage(data);
        } else {
            showError('調整失敗: ' + data.detail);
        }
    } catch (error) {
        showError('調整失敗: ' + error.message);
    } finally {
        hideLoading();
    }
}

function showFittedPassage(data) {
    const fittedDisplay = document.getElementById('fittedPassage');
    const fittedText = fittedDisplay?.querySelector('.passage-text');
    const diffView = document.getElementById('diffView');
    const notesDisplay = document.getElementById('fitNotes');

    if (fittedDisplay) {
        fittedDisplay.style.display = 'block';
    }
    if (fittedText) {
        fittedText.textContent = data.fitted_passage;
    }

    if (diffView) {
        diffView.innerHTML = createDiffView(state.originalPassage, data.fitted_passage);
        diffView.style.display = 'block';
    }

    if (notesDisplay && data.notes) {
        notesDisplay.innerHTML = '<strong>備註：</strong><ul>' +
            data.notes.map(note => `<li>${note}</li>`).join('') + '</ul>';
        if (data.warnings && data.warnings.length > 0) {
            notesDisplay.innerHTML += '<strong>警告：</strong><ul>' +
                data.warnings.map(w => `<li class="warning">${w}</li>`).join('') + '</ul>';
        }
        notesDisplay.style.display = 'block';
    }

    // Enable generate button
    const generateBtn = document.getElementById('generateBtn');
    if (generateBtn && data.fitted_passage) {
        generateBtn.disabled = false;
    }
}

function createDiffView(original, fitted) {
    // Simple diff visualization
    const originalWords = original.split('');
    const fittedWords = fitted.split('');
    
    // Highlight differences (simplified)
    let html = '<div class="diff-original"><strong>原文：</strong><br>';
    html += escapeHtml(original) + '</div>';
    html += '<div class="diff-fitted"><strong>調整後：</strong><br>';
    html += escapeHtml(fitted) + '</div>';
    html += `<div class="diff-stats">原文: ${original.length} 字 → 調整後: ${fitted.length} 字</div>`;
    
    return html;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Generation
function updateGenerationParams() {
    const count = document.getElementById('questionCount')?.value || 12;
    const temp = document.getElementById('temperature')?.value || 0.4;
    const tempValue = document.getElementById('temperatureValue');
    if (tempValue) {
        tempValue.textContent = temp;
    }
}

let generationStatusInterval = null;
let generationStartTime = null;

function startGenerationStatus(initialMessage) {
    const el = document.getElementById('generateStatus');
    const stepEl = document.getElementById('generateStatusStep');
    const detailEl = document.getElementById('generateStatusDetail');
    const timeEl = document.getElementById('generateStatusTime');
    if (!el || !stepEl || !timeEl) return;
    generationStartTime = Date.now();
    stepEl.textContent = initialMessage || '正在連接…';
    if (detailEl) detailEl.textContent = '';
    timeEl.textContent = '已用時：0 秒';
    el.style.display = 'block';

    generationStatusInterval = setInterval(() => {
        const sec = Math.floor((Date.now() - generationStartTime) / 1000);
        timeEl.textContent = `已用時：${sec} 秒`;
    }, 1000);
}

function updateGenerationStatus(message, detail) {
    const stepEl = document.getElementById('generateStatusStep');
    const detailEl = document.getElementById('generateStatusDetail');
    if (stepEl) stepEl.textContent = message || stepEl.textContent;
    if (detailEl) detailEl.textContent = detail || '';
}

function stopGenerationStatus() {
    if (generationStatusInterval) {
        clearInterval(generationStatusInterval);
        generationStatusInterval = null;
    }
    const el = document.getElementById('generateStatus');
    if (el) el.style.display = 'none';
}

async function handleGenerateQA() {
    if (!state.fittedPassage) {
        showError('請先調整段落長度');
        state.currentStep = 'passage';
        updateUI();
        return;
    }

    const questionCount = parseInt(document.getElementById('questionCount')?.value || 12);
    const temperature = parseFloat(document.getElementById('temperature')?.value || 0.4);
    const useCritic = document.getElementById('useCritic')?.checked || false;
    const body = {
        fitted_passage: state.fittedPassage,
        question_count: questionCount,
        temperature: temperature,
        model: getSelectedModel(),
    };

    try {
        showLoading('正在生成題目…');
        startGenerationStatus('正在連接伺服器…');

        const response = await fetch(`${API_BASE}/generate_qa/stream`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });

        if (!response.ok) {
            const err = await response.json().catch(() => ({ detail: response.statusText }));
            throw new Error(err.detail || '請求失敗');
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let data = null;

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const parts = buffer.split('\n\n');
            buffer = parts.pop() || '';
            for (const part of parts) {
                let eventType = '';
                let dataStr = '';
                for (const line of part.split('\n')) {
                    if (line.startsWith('event: ')) eventType = line.slice(7).trim();
                    else if (line.startsWith('data: ')) dataStr = line.slice(6);
                }
                if (!eventType || !dataStr) continue;
                try {
                    const payload = JSON.parse(dataStr);
                    if (eventType === 'progress') {
                        updateGenerationStatus(payload.message, payload.step ? `步驟：${payload.step}` : '');
                    } else if (eventType === 'result') {
                        data = payload;
                        break;
                    } else if (eventType === 'error') {
                        throw new Error(payload.error || payload.detail || dataStr);
                    }
                } catch (e) {
                    if (e instanceof SyntaxError) continue;
                    throw e;
                }
            }
            if (data) break;
        }

        if (data && data.qa_set) {
            state.qaSet = data.qa_set;
            if (useCritic) {
                await handleValidateRepair();
            } else {
                showResults(data.qa_set);
            }
            state.currentStep = 'results';
            updateUI();
            showSuccess(`成功生成 ${questionCount} 道題目！`);
        } else if (data && data.errors && data.errors.length) {
            showError('生成失敗: ' + data.errors.join('；'));
        } else if (!data) {
            showError('生成失敗: 未收到結果');
        }
    } catch (error) {
        showError('生成失敗: ' + (error.message || '未知錯誤'));
    } finally {
        stopGenerationStatus();
        hideLoading();
    }
}

// Results Viewer
function showResults(qaSet) {
    const resultsContainer = document.getElementById('resultsContainer');
    if (!resultsContainer) return;

    const items = qaSet.items || [];
    let html = '<table class="qa-table"><thead><tr>';
    html += '<th>ID</th><th>類型</th><th>題目</th><th>選項</th><th>答案</th><th>分數</th>';
    html += '</tr></thead><tbody>';

    items.forEach((item, idx) => {
        html += `<tr data-id="${item.id}" data-index="${idx}">`;
        html += `<td>${item.id}</td>`;
        html += `<td><small>${item.type}</small></td>`;
        html += `<td><div contenteditable="true" data-field="question" data-index="${idx}">${escapeHtml(item.question)}</div></td>`;
        html += `<td>${item.options ? item.options.map(opt => escapeHtml(opt)).join('<br>') : '-'}</td>`;
        html += `<td><div contenteditable="true" data-field="answer" data-index="${idx}">${escapeHtml(item.answer)}</div></td>`;
        html += `<td>${item.marks} 分</td>`;
        html += '</tr>';
    });

    html += '</tbody></table>';
    html += `<div class="results-summary">總分數: ${qaSet.total_marks || 'N/A'} 分 | 題目數: ${items.length}</div>`;
    
    resultsContainer.innerHTML = html;

    // Add event listeners for inline editing
    resultsContainer.querySelectorAll('[contenteditable="true"]').forEach(el => {
        el.addEventListener('blur', function() {
            const index = parseInt(this.dataset.index);
            const field = this.dataset.field;
            if (state.qaSet && state.qaSet.items[index]) {
                state.qaSet.items[index][field] = this.textContent.trim();
            }
        });
    });
}

async function handleValidateRepair() {
    if (!state.qaSet || !state.fittedPassage) {
        showError('沒有可驗證的題目');
        return;
    }

    try {
        showLoading('正在驗證和修復...');
        const response = await fetch(`${API_BASE}/validate_repair/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                qa_array: state.qaSet.items,
                passage: state.fittedPassage,
                expected_count: state.qaSet.items.length,
                use_critic: document.getElementById('useCriticResults')?.checked || false,
                model: getSelectedModel(),
            }),
        });

        const data = await response.json();
        if (response.ok) {
            if (data.is_valid) {
                showSuccess('驗證通過！');
            } else {
                showWarning(`發現 ${data.errors.length} 個錯誤，${data.warnings.length} 個警告`);
            }

            if (data.repaired_qa_set) {
                state.qaSet = data.repaired_qa_set;
                showResults(data.repaired_qa_set);
                showSuccess(`已修復 ${data.errors_fixed} 個錯誤（${data.iterations} 次迭代）`);
            }

            showValidationReport(data);
        } else {
            showError('驗證失敗: ' + data.detail);
        }
    } catch (error) {
        showError('驗證失敗: ' + error.message);
    } finally {
        hideLoading();
    }
}

function showValidationReport(data) {
    const reportDiv = document.getElementById('validationReport');
    if (!reportDiv) return;

    let html = '<h3>驗證報告</h3>';
    html += `<p>狀態: ${data.is_valid ? '✓ 有效' : '✗ 無效'}</p>`;
    
    if (data.errors && data.errors.length > 0) {
        html += '<h4>錯誤：</h4><ul>';
        data.errors.forEach(err => {
            html += `<li>${err.message} (${err.field})</li>`;
        });
        html += '</ul>';
    }

    if (data.warnings && data.warnings.length > 0) {
        html += '<h4>警告：</h4><ul>';
        data.warnings.forEach(warn => {
            html += `<li>${warn.message}</li>`;
        });
        html += '</ul>';
    }

    reportDiv.innerHTML = html;
    reportDiv.style.display = 'block';
}

// Export
async function exportQA(format) {
    if (!state.qaSet) {
        showError('沒有可匯出的題目');
        return;
    }

    try {
        // For now, client-side export
        if (format === 'json') {
            const blob = new Blob([JSON.stringify(state.qaSet, null, 2)], { type: 'application/json' });
            downloadBlob(blob, 'qa_set.json');
        } else if (format === 'csv') {
            const csv = qaSetToCSV(state.qaSet);
            const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
            downloadBlob(blob, 'qa_set.csv');
        } else if (format === 'excel') {
            showError('Excel 匯出需要後端支援（Phase 7）');
        }
    } catch (error) {
        showError('匯出失敗: ' + error.message);
    }
}

function qaSetToCSV(qaSet) {
    const items = qaSet.items || [];
    const headers = ['ID', '類型', '題目', '選項', '答案', '分數', '解析'];
    const rows = items.map(item => [
        item.id,
        item.type,
        item.question,
        item.options ? item.options.join(' | ') : '',
        item.answer,
        item.marks,
        item.explanation || '',
    ]);

    return [headers, ...rows].map(row => 
        row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(',')
    ).join('\n');
}

function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
}

// UI Helpers
function updateUI() {
    // Show/hide sections based on current step
    document.querySelectorAll('.section').forEach(section => {
        section.style.display = 'none';
    });

    const currentSection = document.getElementById(`${state.currentStep}Section`);
    if (currentSection) {
        currentSection.style.display = 'block';
    }

    // Update nav tabs
    document.querySelectorAll('.nav-tab').forEach(tab => {
        if (tab.dataset.step === state.currentStep) {
            tab.classList.add('active');
        } else {
            tab.classList.remove('active');
        }
    });
}

function showLoading(message) {
    const loading = document.getElementById('loading');
    if (loading) {
        loading.textContent = message || '處理中...';
        loading.style.display = 'block';
    }
}

function hideLoading() {
    const loading = document.getElementById('loading');
    if (loading) {
        loading.style.display = 'none';
    }
}

function showError(message) {
    showMessage(message, 'error');
}

function showSuccess(message) {
    showMessage(message, 'success');
}

function showWarning(message) {
    showMessage(message, 'warning');
}

function showMessage(message, type) {
    const messageDiv = document.getElementById('message');
    if (messageDiv) {
        messageDiv.textContent = message;
        messageDiv.className = `message ${type}`;
        messageDiv.style.display = 'block';
        setTimeout(() => {
            messageDiv.style.display = 'none';
        }, 5000);
    }
}

// Export print preview
document.getElementById('exportPrintBtn')?.addEventListener('click', () => {
    if (!state.qaSet || !state.fittedPassage) {
        showError('沒有可列印的內容');
        return;
    }
    
    const printWindow = window.open('', '_blank');
    const items = state.qaSet.items || [];
    
    let html = `
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>閱讀理解題目</title>
        <style>
            body { font-family: "Microsoft JhengHei", Arial, sans-serif; padding: 40px; max-width: 800px; margin: 0 auto; }
            .passage { border: 1px solid #ccc; padding: 20px; margin-bottom: 30px; line-height: 1.8; }
            .question { margin-bottom: 20px; }
            .question-number { font-weight: bold; margin-bottom: 8px; }
            .options { margin-left: 20px; }
            .answer { margin-top: 10px; padding: 10px; background: #f0f0f0; }
        </style>
    </head>
    <body>
        <h1>閱讀理解題目</h1>
        <div class="passage">${escapeHtml(state.fittedPassage)}</div>
    `;
    
    items.forEach(item => {
        html += `<div class="question">`;
        html += `<div class="question-number">${item.question}</div>`;
        if (item.options) {
            html += `<div class="options">${item.options.map(opt => escapeHtml(opt)).join('<br>')}</div>`;
        }
        html += `<div class="answer"><strong>答案：</strong>${escapeHtml(item.answer)}</div>`;
        html += `</div>`;
    });
    
    html += `</body></html>`;
    printWindow.document.write(html);
    printWindow.document.close();
    printWindow.print();
});
