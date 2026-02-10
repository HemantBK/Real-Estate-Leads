// TruLeads Real Estate - Frontend Logic

const API_BASE = '/api/v1';
let currentJobId = null;
let currentLeads = [];

// DOM elements
const searchForm = document.getElementById('searchForm');
const searchBtn = document.getElementById('searchBtn');
const progressSection = document.getElementById('progressSection');
const progressBar = document.getElementById('progressBar');
const progressText = document.getElementById('progressText');
const resultsSection = document.getElementById('resultsSection');
const resultsBody = document.getElementById('resultsBody');
const resultCount = document.getElementById('resultCount');
const messageBox = document.getElementById('messageBox');
const exportCsvBtn = document.getElementById('exportCsvBtn');

// Autocomplete elements
const locationInput = document.getElementById('location');
const autocompleteDropdown = document.getElementById('autocompleteDropdown');
let acDebounceTimer = null;
let acActiveIndex = -1;
let acSuggestions = [];

// --- Event Listeners ---

searchForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    closeAutocomplete();
    await startSearch();
});

exportCsvBtn.addEventListener('click', () => {
    if (currentJobId) {
        window.location.href = `${API_BASE}/export/csv?job_id=${currentJobId}`;
    }
});

// ========== LOCATION AUTOCOMPLETE ==========

locationInput.addEventListener('input', (e) => {
    const query = e.target.value.trim();
    clearTimeout(acDebounceTimer);

    if (query.length < 2) {
        closeAutocomplete();
        return;
    }

    // Debounce: wait 300ms after user stops typing
    acDebounceTimer = setTimeout(() => fetchSuggestions(query), 300);
});

locationInput.addEventListener('keydown', (e) => {
    if (autocompleteDropdown.classList.contains('hidden')) return;

    const items = autocompleteDropdown.querySelectorAll('.autocomplete-item');

    if (e.key === 'ArrowDown') {
        e.preventDefault();
        acActiveIndex = Math.min(acActiveIndex + 1, items.length - 1);
        highlightItem(items);
    } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        acActiveIndex = Math.max(acActiveIndex - 1, 0);
        highlightItem(items);
    } else if (e.key === 'Enter' && acActiveIndex >= 0) {
        e.preventDefault();
        selectSuggestion(acSuggestions[acActiveIndex]);
    } else if (e.key === 'Escape') {
        closeAutocomplete();
    }
});

// Close dropdown when clicking outside
document.addEventListener('click', (e) => {
    if (!e.target.closest('.autocomplete-wrapper')) {
        closeAutocomplete();
    }
});

async function fetchSuggestions(query) {
    // Show loading
    autocompleteDropdown.innerHTML = '<div class="autocomplete-loading">Searching...</div>';
    autocompleteDropdown.classList.remove('hidden');
    locationInput.classList.add('has-dropdown');

    try {
        const response = await fetch(`${API_BASE}/location/autocomplete?q=${encodeURIComponent(query)}`);
        const data = await response.json();
        acSuggestions = data.suggestions || [];
        acActiveIndex = -1;

        if (acSuggestions.length === 0) {
            autocompleteDropdown.innerHTML = '<div class="autocomplete-loading">No US cities found</div>';
            return;
        }

        renderSuggestions(acSuggestions, query);
    } catch (error) {
        autocompleteDropdown.innerHTML = '<div class="autocomplete-loading">Error loading suggestions</div>';
    }
}

function renderSuggestions(suggestions, query) {
    autocompleteDropdown.innerHTML = '';

    suggestions.forEach((s, index) => {
        const item = document.createElement('div');
        item.className = 'autocomplete-item';
        item.innerHTML = `
            <div class="loc-icon">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/>
                    <circle cx="12" cy="10" r="3"/>
                </svg>
            </div>
            <div class="loc-text">
                <div class="loc-main">${highlightMatch(esc(s.main), query)}</div>
                <div class="loc-secondary">${esc(s.secondary)}</div>
            </div>
        `;
        item.addEventListener('click', () => selectSuggestion(s));
        item.addEventListener('mouseenter', () => {
            acActiveIndex = index;
            highlightItem(autocompleteDropdown.querySelectorAll('.autocomplete-item'));
        });
        autocompleteDropdown.appendChild(item);
    });
}

function selectSuggestion(suggestion) {
    // Extract "City, State" from the full description
    // Google returns like "Austin, TX, USA" — we want "Austin, TX"
    let value = suggestion.full || '';
    // Remove ", USA" suffix
    value = value.replace(/,\s*USA\s*$/i, '').trim();
    locationInput.value = value;
    closeAutocomplete();
    locationInput.focus();
}

function closeAutocomplete() {
    autocompleteDropdown.classList.add('hidden');
    autocompleteDropdown.innerHTML = '';
    locationInput.classList.remove('has-dropdown');
    acActiveIndex = -1;
    acSuggestions = [];
}

function highlightItem(items) {
    items.forEach((el, i) => {
        el.classList.toggle('active', i === acActiveIndex);
    });
    // Scroll active item into view
    if (acActiveIndex >= 0 && items[acActiveIndex]) {
        items[acActiveIndex].scrollIntoView({ block: 'nearest' });
    }
}

function highlightMatch(text, query) {
    if (!query) return text;
    const regex = new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
    return text.replace(regex, '<mark>$1</mark>');
}

// ========== END AUTOCOMPLETE ==========

// --- Core Functions ---

async function startSearch() {
    const formData = collectFormData();

    // Validate
    if (!formData.location.trim()) {
        alert('Please enter a location');
        return;
    }

    // UI state
    searchBtn.disabled = true;
    searchBtn.textContent = 'Searching...';
    showProgress('Searching for leads...');
    hideResults();

    try {
        const response = await fetch(`${API_BASE}/search/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(formData),
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Search failed');
        }

        const result = await response.json();
        currentJobId = result.job_id;

        if (result.status === 'completed') {
            handleSearchComplete(result);
        } else if (result.status === 'running') {
            // Poll for results
            updateProgress(20, 'Search running in background...');
            pollForResults(result.job_id);
        } else if (result.status === 'failed') {
            handleSearchError(result.message || 'Search failed');
        }
    } catch (error) {
        handleSearchError(error.message);
    }
}

async function pollForResults(jobId) {
    let attempts = 0;
    const maxAttempts = 120; // 10 minutes max
    const interval = 5000; // 5 seconds

    const poll = async () => {
        attempts++;
        if (attempts > maxAttempts) {
            handleSearchError('Search timed out. Try a smaller quantity.');
            return;
        }

        try {
            const response = await fetch(`${API_BASE}/search/${jobId}`);
            const result = await response.json();

            if (result.status === 'completed') {
                handleSearchComplete(result);
                return;
            } else if (result.status === 'failed') {
                handleSearchError(result.message || 'Search failed');
                return;
            }

            // Still running
            const pct = Math.min(20 + (attempts / maxAttempts) * 70, 90);
            updateProgress(pct, `Searching... (${result.leads_found || 0} leads found so far)`);
            setTimeout(poll, interval);
        } catch (error) {
            handleSearchError('Lost connection to server');
        }
    };

    setTimeout(poll, interval);
}

function handleSearchComplete(result) {
    currentLeads = result.leads || [];
    hideProgress();
    showResults(currentLeads, result.message);
    searchBtn.disabled = false;
    searchBtn.textContent = 'Search for Leads';
}

function handleSearchError(message) {
    hideProgress();
    showMessage(message, 'error');
    resultsSection.classList.remove('hidden');
    searchBtn.disabled = false;
    searchBtn.textContent = 'Search for Leads';
}

// --- UI Helpers ---

function collectFormData() {
    const leadType = document.querySelector('input[name="lead_type"]:checked').value;
    const location = document.getElementById('location').value;
    const radius = parseInt(document.getElementById('radius').value);
    const quantity = parseInt(document.getElementById('quantity').value);

    return {
        lead_type: leadType,
        location: location,
        radius_miles: radius,
        quantity: quantity,
        sources: ['craigslist', 'google_places'],
    };
}

function showProgress(text) {
    progressSection.classList.remove('hidden');
    progressBar.style.width = '10%';
    progressText.textContent = text;
}

function updateProgress(pct, text) {
    progressBar.style.width = `${pct}%`;
    if (text) progressText.textContent = text;
}

function hideProgress() {
    progressSection.classList.add('hidden');
    progressBar.style.width = '0%';
}

function showResults(leads, message) {
    resultsSection.classList.remove('hidden');
    resultCount.textContent = `(${leads.length} leads found)`;

    if (message) {
        showMessage(message, 'warning');
    } else {
        messageBox.classList.add('hidden');
    }

    renderTable(leads);
}

function hideResults() {
    resultsSection.classList.add('hidden');
    messageBox.classList.add('hidden');
    resultsBody.innerHTML = '';
}

function showMessage(text, type) {
    messageBox.textContent = text;
    messageBox.classList.remove('hidden');
    messageBox.style.background = type === 'error' ? '#FEE2E2' : '#FEF3C7';
    messageBox.style.borderColor = type === 'error' ? '#EF4444' : '#F59E0B';
    messageBox.style.color = type === 'error' ? '#991B1B' : '#92400E';
}

function renderTable(leads) {
    resultsBody.innerHTML = '';

    if (!leads.length) {
        resultsBody.innerHTML = `
            <tr>
                <td colspan="11" style="text-align:center;padding:2rem;color:#64748B;">
                    No leads found. Try a different location or broader radius.
                </td>
            </tr>`;
        return;
    }

    leads.forEach(lead => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td title="${esc(lead.name)}">${esc(lead.name || '-')}</td>
            <td>${esc(lead.phone || '-')}</td>
            <td>${esc(lead.email || '-')}</td>
            <td title="${esc(lead.property_address)}">${esc(lead.property_address || '-')}</td>
            <td>${formatPropertyType(lead.property_type)}</td>
            <td>${formatPrice(lead.listing_price)}</td>
            <td>${formatIntent(lead.intent_signal)}</td>
            <td>${urgencyBadge(lead.urgency)}</td>
            <td>${scoreDisplay(lead.quality_score)}</td>
            <td>${esc(lead.source || '-')}</td>
            <td title="${esc(lead.ai_summary)}">${esc(lead.ai_summary || '-')}</td>
        `;
        resultsBody.appendChild(row);
    });
}

// --- Formatters ---

function esc(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function formatPrice(price) {
    if (!price) return '-';
    return '$' + Number(price).toLocaleString();
}

function formatPropertyType(type) {
    if (!type || type === 'unknown') return '-';
    return type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

function formatIntent(signal) {
    if (!signal || signal === 'general') return '-';
    return signal.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

function urgencyBadge(urgency) {
    if (!urgency) return '-';
    const cls = {
        high: 'badge-high',
        medium: 'badge-medium',
        low: 'badge-low',
    }[urgency] || 'badge-medium';
    return `<span class="badge ${cls}">${urgency}</span>`;
}

function scoreDisplay(score) {
    if (score === undefined || score === null) return '-';
    const color = score >= 70 ? '#10B981' : score >= 40 ? '#F59E0B' : '#EF4444';
    return `
        <span class="score-bar">
            <span class="score-fill" style="width:${score}%;background:${color}"></span>
        </span>
        ${score}
    `;
}
