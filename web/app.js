/**
 * YouTube Downloader Pro - Main Application Logic
 * Senior Full-Stack Engineering Standard (Vanilla ES6 Modular Architecture)
 */

document.addEventListener('DOMContentLoaded', () => {
    // UI Element References
    const elements = {
        urlInput: document.getElementById('url-input'),
        btnPaste: document.getElementById('btn-paste'),
        btnClear: document.getElementById('btn-clear'),
        btnParse: document.getElementById('btn-parse'),
        inputError: document.getElementById('input-error'),
        
        metadataSection: document.getElementById('metadata-section'),
        metaThumbnail: document.getElementById('meta-thumbnail'),
        metaDuration: document.getElementById('meta-duration'),
        metaTitle: document.getElementById('meta-title'),
        metaChannel: document.getElementById('meta-channel'),
        metaViews: document.getElementById('meta-views'),
        formatPillsContainer: document.getElementById('format-pills-container'),
        btnStartDownload: document.getElementById('btn-start-download'),
        
        progressSection: document.getElementById('progress-section'),
        progressStage: document.getElementById('progress-stage'),
        progressFilename: document.getElementById('progress-filename'),
        progressPct: document.getElementById('progress-pct'),
        progressBarFill: document.getElementById('progress-bar-fill'),
        metricSpeed: document.getElementById('metric-speed'),
        metricEta: document.getElementById('metric-eta'),
        metricSize: document.getElementById('metric-size'),
        progressCompleteFooter: document.getElementById('progress-complete-footer'),
        btnSaveFile: document.getElementById('btn-save-file'),

        historyListContainer: document.getElementById('history-list-container'),
        btnRefreshHistory: document.getElementById('btn-refresh-history'),
        btnClearHistory: document.getElementById('btn-clear-history'),

        ffmpegStatusText: document.getElementById('ffmpeg-status-text'),
        ffmpegBadge: document.getElementById('ffmpeg-badge'),
        btnThemeToggle: document.getElementById('btn-theme-toggle'),
        toastContainer: document.getElementById('toast-container'),
    };

    // State Management
    let currentMetadata = null;
    let selectedQuality = "Best Quality";
    let activeEventSource = null;
    let pollTimer = null;

    // --- 1. Event Listeners ---
    elements.btnPaste.addEventListener('click', handlePasteClipboard);
    elements.btnClear.addEventListener('click', handleClearInput);
    elements.urlInput.addEventListener('input', handleInputChange);
    elements.btnParse.addEventListener('click', handleParseUrl);
    elements.btnStartDownload.addEventListener('click', handleStartDownload);
    elements.btnRefreshHistory.addEventListener('click', loadHistory);
    elements.btnClearHistory.addEventListener('click', clearHistory);
    elements.btnThemeToggle.addEventListener('click', toggleTheme);

    // Initial Setup
    loadHistory();

    // --- 2. Input & URL Validation ---
    async function handlePasteClipboard() {
        try {
            const text = await navigator.clipboard.readText();
            if (text) {
                elements.urlInput.value = text.trim();
                handleInputChange();
                handleParseUrl();
            }
        } catch (err) {
            showToast("Clipboard access denied or unavailable.", "error");
        }
    }

    function handleClearInput() {
        elements.urlInput.value = '';
        handleInputChange();
        elements.metadataSection.classList.add('hidden');
        elements.progressSection.classList.add('hidden');
    }

    function handleInputChange() {
        const val = elements.urlInput.value.trim();
        if (val.length > 0) {
            elements.btnClear.classList.remove('hidden');
            elements.btnPaste.classList.add('hidden');
        } else {
            elements.btnClear.classList.add('hidden');
            elements.btnPaste.classList.remove('hidden');
            elements.inputError.classList.add('hidden');
        }
    }

    function isValidYouTubeUrl(url) {
        if (!url) return false;
        const clean = url.trim().toLowerCase();
        return clean.includes("youtube.com") || clean.includes("youtu.be") || clean.startsWith("http");
    }

    // --- 3. Metadata Extraction API ---
    async function handleParseUrl() {
        const url = elements.urlInput.value.trim();
        if (!isValidYouTubeUrl(url)) {
            elements.inputError.classList.remove('hidden');
            return;
        }
        elements.inputError.classList.add('hidden');
        
        setParseLoading(true);

        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 15000);

        try {
            const response = await fetch('/api/parse', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url }),
                signal: controller.signal
            });
            clearTimeout(timeoutId);

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || 'Failed to fetch video metadata.');
            }

            const data = await response.json();
            currentMetadata = data;
            renderMetadata(data);
            showToast("Video metadata & sizes loaded!", "success");
        } catch (err) {
            clearTimeout(timeoutId);
            if (err.name === 'AbortError') {
                showToast("Fetch request timed out. Please try again.", "error");
            } else {
                showToast(err.message || "Failed to fetch video info.", "error");
            }
        } finally {
            setParseLoading(false);
        }
    }

    function setParseLoading(isLoading) {
        if (isLoading) {
            elements.btnParse.disabled = true;
            elements.btnParse.innerHTML = `<i class="ri-loader-4-line spin"></i> <span>Fetching...</span>`;
        } else {
            elements.btnParse.disabled = false;
            elements.btnParse.innerHTML = `<i class="ri-search-line"></i> <span>Fetch Info</span>`;
        }
    }

    function renderMetadata(data) {
        elements.metaTitle.textContent = data.title || "Unknown Title";
        elements.metaChannel.textContent = data.uploader || "Unknown Channel";
        elements.metaDuration.textContent = data.duration_formatted || "00:00";
        elements.metaViews.textContent = (data.view_count || 0).toLocaleString() + " views";
        
        if (data.thumbnail) {
            elements.metaThumbnail.src = data.thumbnail;
        }

        // Render Resolution & Estimated Size Pill Options
        elements.formatPillsContainer.innerHTML = '';
        const formatOpts = data.format_options || [];

        if (formatOpts.length > 0) {
            selectedQuality = formatOpts[0].label;
            formatOpts.forEach((opt, idx) => {
                const pill = document.createElement('button');
                pill.className = `pill ${idx === 0 ? 'active' : ''} ${opt.type === 'audio' ? 'pill-audio' : ''}`;
                pill.innerHTML = `${escapeHtml(opt.label)}`;
                pill.addEventListener('click', () => {
                    document.querySelectorAll('.format-pills .pill').forEach(p => p.classList.remove('active'));
                    pill.classList.add('active');
                    selectedQuality = opt.label;
                });
                elements.formatPillsContainer.appendChild(pill);
            });
        } else {
            const fallbackQualities = data.preset_qualities || ["Best Quality", "1080p", "720p", "Audio Only (MP3)"];
            selectedQuality = fallbackQualities[0];
            fallbackQualities.forEach((q, idx) => {
                const pill = document.createElement('button');
                pill.className = `pill ${idx === 0 ? 'active' : ''}`;
                pill.textContent = q;
                pill.addEventListener('click', () => {
                    document.querySelectorAll('.format-pills .pill').forEach(p => p.classList.remove('active'));
                    pill.classList.add('active');
                    selectedQuality = q;
                });
                elements.formatPillsContainer.appendChild(pill);
            });
        }

        // FFmpeg status update
        if (data.has_ffmpeg) {
            elements.ffmpegStatusText.textContent = "FFmpeg Active (4K)";
            elements.ffmpegBadge.style.color = "var(--accent-green)";
        } else {
            elements.ffmpegStatusText.textContent = "FFmpeg Missing (720p Max)";
            elements.ffmpegBadge.style.color = "var(--accent-yellow)";
        }

        elements.metadataSection.classList.remove('hidden');
    }

    // --- 4. Asynchronous Download & Real-Time Progress Telemetry ---
    async function handleStartDownload() {
        const url = elements.urlInput.value.trim();
        if (!url) return;

        setDownloadLoading(true);
        elements.progressSection.classList.remove('hidden');
        elements.progressCompleteFooter.classList.add('hidden');
        resetProgressDisplay();

        try {
            const response = await fetch('/api/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    url: url,
                    quality: selectedQuality
                })
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Download request failed.');
            }

            const { job_id } = await response.json();
            startTelemetryTracking(job_id);

        } catch (err) {
            showToast(err.message, "error");
            setDownloadLoading(false);
        }
    }

    function startTelemetryTracking(jobId) {
        if (activeEventSource) {
            activeEventSource.close();
        }
        if (pollTimer) {
            clearInterval(pollTimer);
        }

        let isJobFinished = false;

        const processUpdate = (data) => {
            if (!data || isJobFinished) return;
            updateProgressUI(data);

            if (data.status === 'completed') {
                isJobFinished = true;
                cleanupTracking();
                setDownloadLoading(false);
                showToast("Download completed successfully!", "success");

                elements.btnSaveFile.href = `/api/file/${jobId}`;
                elements.btnSaveFile.setAttribute("download", data.filename || "video");
                elements.progressCompleteFooter.classList.remove('hidden');
                
                loadHistory();
            } else if (data.status === 'failed') {
                isJobFinished = true;
                cleanupTracking();
                setDownloadLoading(false);
                showToast(data.error || "Download failed.", "error");
            }
        };

        const cleanupTracking = () => {
            if (activeEventSource) activeEventSource.close();
            if (pollTimer) clearInterval(pollTimer);
        };

        // 1. SSE Stream
        try {
            activeEventSource = new EventSource(`/api/stream/${jobId}`);
            const handleSseMsg = (event) => {
                try {
                    const raw = event.data;
                    const data = typeof raw === 'string' ? JSON.parse(raw) : raw;
                    processUpdate(data);
                } catch (e) {
                    console.error("SSE parse error", e);
                }
            };
            activeEventSource.onmessage = handleSseMsg;
            activeEventSource.addEventListener('update', handleSseMsg);
        } catch (e) {
            console.error("SSE Init error", e);
        }

        // 2. High-speed 300ms Backup Telemetry Ticker
        pollTimer = setInterval(async () => {
            if (isJobFinished) return;
            try {
                const res = await fetch(`/api/job/${jobId}`);
                if (res.ok) {
                    const jobData = await res.json();
                    processUpdate(jobData);
                }
            } catch (e) {
                // Ignore transient network poll errors
            }
        }, 350);
    }

    function resetProgressDisplay() {
        elements.progressBarFill.style.width = '0%';
        elements.progressPct.textContent = '0.0%';
        elements.metricSpeed.textContent = '0 B/s';
        elements.metricEta.textContent = '00:00';
        elements.metricSize.textContent = '0 B / 0 B';
        elements.progressStage.textContent = 'Downloading';
        elements.progressFilename.textContent = currentMetadata ? currentMetadata.title : 'Processing...';
    }

    function updateProgressUI(data) {
        const pct = data.percentage || 0;
        elements.progressBarFill.style.width = `${pct}%`;
        elements.progressPct.textContent = `${pct.toFixed(1)}%`;
        elements.metricSpeed.textContent = data.speed_str || '0 B/s';
        elements.metricEta.textContent = data.eta_str || '00:00';
        elements.metricSize.textContent = `${data.downloaded_str || '0 B'} / ${data.total_str || '0 B'}`;
        
        if (data.filename) {
            elements.progressFilename.textContent = data.filename;
        }

        if (data.status === 'downloading') {
            elements.progressStage.textContent = 'Downloading';
            elements.progressStage.style.background = 'rgba(59, 130, 246, 0.15)';
            elements.progressStage.style.color = 'var(--primary-color)';
        } else if (data.status === 'processing') {
            elements.progressStage.textContent = 'Merging Streams';
            elements.progressStage.style.background = 'rgba(245, 158, 11, 0.15)';
            elements.progressStage.style.color = 'var(--accent-yellow)';
        } else if (data.status === 'completed') {
            elements.progressStage.textContent = 'Ready';
            elements.progressStage.style.background = 'rgba(16, 185, 129, 0.15)';
            elements.progressStage.style.color = 'var(--accent-green)';
        }
    }

    function setDownloadLoading(isDownloading) {
        elements.btnStartDownload.disabled = isDownloading;
        if (isDownloading) {
            elements.btnStartDownload.innerHTML = `<i class="ri-loader-4-line spin"></i> <span>Processing...</span>`;
        } else {
            elements.btnStartDownload.innerHTML = `<i class="ri-download-cloud-2-line"></i> <span>Start Download</span>`;
        }
    }

    // --- 5. Download History Management ---
    async function loadHistory() {
        try {
            const resp = await fetch('/api/history');
            if (!resp.ok) return;
            const history = await resp.json();
            renderHistory(history);
        } catch (e) {
            console.error("Error loading history", e);
        }
    }

    async function clearHistory() {
        try {
            await fetch('/api/history', { method: 'DELETE' });
            renderHistory([]);
            showToast("History cleared.", "info");
        } catch (e) {
            showToast("Failed to clear history.", "error");
        }
    }

    function renderHistory(history) {
        elements.historyListContainer.innerHTML = '';
        if (!history || history.length === 0) {
            elements.historyListContainer.innerHTML = `
                <div class="empty-state">
                    <i class="ri-inbox-line"></i>
                    <p>No downloads in history yet.</p>
                </div>
            `;
            return;
        }

        history.forEach(item => {
            const card = document.createElement('div');
            card.className = 'history-item';
            card.innerHTML = `
                <div class="hist-info">
                    <div class="hist-title">${escapeHtml(item.title || 'Unknown Title')}</div>
                    <div class="hist-meta">
                        <span><i class="ri-price-tag-3-line"></i> ${escapeHtml(item.quality || 'Best')}</span> &bull; 
                        <span><i class="ri-file-line"></i> ${escapeHtml(item.filesize || '0 B')}</span> &bull; 
                        <span><i class="ri-time-line"></i> ${escapeHtml(item.timestamp || '')}</span>
                    </div>
                </div>
            `;
            elements.historyListContainer.appendChild(card);
        });
    }

    // --- 6. Helper & Toast Utilities ---
    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        
        let icon = 'ri-information-line';
        if (type === 'success') icon = 'ri-checkbox-circle-line';
        if (type === 'error') icon = 'ri-error-warning-line';

        toast.innerHTML = `<i class="${icon}"></i> <span>${escapeHtml(message)}</span>`;
        elements.toastContainer.appendChild(toast);

        setTimeout(() => {
            toast.remove();
        }, 4000);
    }

    function toggleTheme() {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', newTheme);
        elements.btnThemeToggle.innerHTML = newTheme === 'light' ? `<i class="ri-sun-line"></i>` : `<i class="ri-moon-line"></i>`;
    }

    function escapeHtml(str) {
        return str.replace(/[&<>'"]/g, 
            tag => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[tag] || tag)
        );
    }
});
