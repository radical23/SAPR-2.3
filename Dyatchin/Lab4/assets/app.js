// Состояние приложения
let currentPage = 1;
let totalPages = 1;

// DOM-элементы
const vsCurrencySelect = document.getElementById('vs_currency');
const minMarketCapInput = document.getElementById('min_market_cap');
const orderSelect = document.getElementById('order');
const perPageSelect = document.getElementById('per_page');
const searchBtn = document.getElementById('search-btn');

const summarySection = document.getElementById('summary');
const resultsSection = document.getElementById('results');
const errorBox = document.getElementById('error');

const totalCountEl = document.getElementById('total-count');
const topCoinEl = document.getElementById('top-coin');
const tbody = document.getElementById('crypto-tbody');

const prevBtn = document.getElementById('prev-btn');
const nextBtn = document.getElementById('next-btn');
const pageInfo = document.getElementById('page-info');

// Форматирование чисел
function formatNumber(num) {
    if (num === null || num === undefined) return '—';
    if (num >= 1e12) return (num / 1e12).toFixed(2) + 'T';
    if (num >= 1e9) return (num / 1e9).toFixed(2) + 'B';
    if (num >= 1e6) return (num / 1e6).toFixed(2) + 'M';
    if (num >= 1e3) return (num / 1e3).toFixed(2) + 'K';
    return num.toFixed(2);
}

function formatPrice(num) {
    if (num === null || num === undefined) return '—';
    if (num < 0.01) return '$' + num.toFixed(6);
    if (num < 1) return '$' + num.toFixed(4);
    return '$' + num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// Загрузка данных с API
async function loadCrypto(page = 1) {
    currentPage = page;

    const params = new URLSearchParams({
        vs_currency: vsCurrencySelect.value,
        min_market_cap: minMarketCapInput.value || 0,
        order: orderSelect.value,
        page: currentPage,
        per_page: perPageSelect.value
    });

    try {
        const resp = await fetch(`/api/crypto?${params.toString()}`);
        const data = await resp.json();

        if (!resp.ok) {
            showError(data.detail || `Ошибка ${resp.status}`);
            return;
        }

        hideError();
        renderSummary(data);
        renderTable(data.coins);
        renderPagination(data);
    } catch (err) {
        showError('Не удалось подключиться к серверу: ' + err.message);
    }
}

function renderSummary(data) {
    summarySection.classList.remove('hidden');
    totalCountEl.textContent = data.total_count;

    if (data.top_coin) {
        topCoinEl.textContent = `${data.top_coin.name} (${data.top_coin.symbol}) — ${formatPrice(data.top_coin.price)}`;
    } else {
        topCoinEl.textContent = '—';
    }
}

function renderTable(coins) {
    resultsSection.classList.remove('hidden');
    tbody.innerHTML = '';

    if (coins.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#888;">Ничего не найдено</td></tr>';
        return;
    }

    coins.forEach((c, idx) => {
        const tr = document.createElement('tr');

        const changeClass = c.change_24h_percent >= 0 ? 'change-positive' : 'change-negative';
        const changeSign = c.change_24h_percent >= 0 ? '+' : '';
        const changeText = c.change_24h_percent !== null && c.change_24h_percent !== undefined
            ? `${changeSign}${c.change_24h_percent.toFixed(2)}%`
            : '—';

        tr.innerHTML = `
            <td>${c.rank ?? '—'}</td>
            <td><strong>${c.name}</strong></td>
            <td>${c.symbol}</td>
            <td>${formatPrice(c.price)}</td>
            <td>${formatNumber(c.market_cap)}</td>
            <td>${formatNumber(c.volume_24h)}</td>
            <td class="${changeClass}">${changeText}</td>
        `;
        tbody.appendChild(tr);
    });
}

function renderPagination(data) {
    // total_count — это количество после фильтрации на текущей странице,
    const perPage = parseInt(perPageSelect.value, 10);
    // Если на текущей странице меньше per_page записей — это последняя страница
    if (data.coins.length < perPage) {
        totalPages = currentPage;
    } else {
        // Иначе считаем, что есть ещё хотя бы одна страница
        totalPages = currentPage + 1;
    }

    pageInfo.textContent = `Страница ${currentPage}`;
    prevBtn.disabled = currentPage <= 1;
    nextBtn.disabled = currentPage >= totalPages;
}

function showError(message) {
    errorBox.textContent = '⚠️ ' + message;
    errorBox.classList.remove('hidden');
}

function hideError() {
    errorBox.classList.add('hidden');
}


searchBtn.addEventListener('click', () => loadCrypto(1));

prevBtn.addEventListener('click', () => {
    if (currentPage > 1) loadCrypto(currentPage - 1);
});

nextBtn.addEventListener('click', () => {
    if (currentPage < totalPages) loadCrypto(currentPage + 1);
});


loadCrypto(1);