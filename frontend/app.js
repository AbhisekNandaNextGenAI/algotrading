// WebSocket Connection
const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const wsUrl = `${wsProtocol}//${window.location.host}/ws`;
let socket;

// State
let activeSymbol = "BTC-USDT";
let currentPrice = 0;

// Tab Navigation
document.querySelectorAll('.nav-item').forEach(button => {
    button.addEventListener('click', () => {
        // Remove active class from all buttons
        document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
        // Add active to clicked
        button.classList.add('active');

        // Hide all views (if multiple views existed, but currently we mostly have one dashboard-view? 
        // NOTE: The HTML structure had <div id="dashboard-view" class="view active">.
        // We probably need a mechanism to hide/show views if we had more. 
        // For now, I'll assume we only have 'dashboard-view' implemented fully in HTML.
        // If user expects switching, I should create the other views or at least placeholders.

        const tab = button.dataset.tab;
        console.log("Switching to", tab);

        // Simple View Switching Logic (Assuming IDs like 'dashboard-view', 'strategies-view')
        // We only have 'dashboard-view' in HTML currently.
        // I will dynamically update content or verify if I need to add more HTML.
        // For 'strategies', we might want to show the full list?
        // Let's implement basic toggling if IDs exist, else alert.
        alert(`Switched to ${tab} (Views not fully implemented yet)`);
    });
});


// State


function connect() {
    socket = new WebSocket(wsUrl);

    socket.onopen = () => {
        const status = document.getElementById('connection-status');
        if (status) {
            status.innerText = 'Connected';
            status.classList.add('connected');
        }
    };

    socket.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        handleMessage(msg);
    };

    socket.onclose = () => {
        const status = document.getElementById('connection-status');
        if (status) {
            status.innerText = 'Disconnected';
            status.classList.remove('connected');
        }
        setTimeout(connect, 3000);
    };
}

function handleMessage(msg) {
    if (msg.type === 'TICKER') {
        // Filter by active symbol
        if (msg.data.symbol !== activeSymbol) return;

        const price = msg.data.price;
        currentPrice = price;
        const tickerEl = document.getElementById('ticker-price');
        if (tickerEl) tickerEl.innerText = `$${price.toFixed(2)}`;

        const detailPrice = document.getElementById('detail-price');
        if (detailPrice) detailPrice.innerText = `$${price.toFixed(2)}`;
    }
    else if (msg.type === 'TRADE') {
        addTradeLog(msg.data);
    }
    else if (msg.type === 'WALLET_INFO') {
        updateWalletUI(msg.data);
    }
}

function updateWalletUI(data) {
    const balanceEl = document.getElementById('wallet-balance');
    const detailBalanceEl = document.getElementById('detail-balance');

    if (balanceEl) balanceEl.innerText = `$${data.balance.toFixed(2)}`;
    if (detailBalanceEl) detailBalanceEl.innerText = `$${data.balance.toFixed(2)}`;

    const tbody = document.getElementById('positions-body');
    if (!tbody) return;

    tbody.innerHTML = '';

    if (data.positions.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="padding: 8px; text-align: center; color: #777;">No active positions</td></tr>';
        return;
    }

    data.positions.forEach(pos => {
        const tr = document.createElement('tr');
        tr.style.borderBottom = '1px solid #333';
        const pnlColor = pos.un_pnl >= 0 ? '#00c853' : '#ff3d00';
        const side = pos.qty > 0 ? 'LONG' : 'SHORT';

        tr.innerHTML = `
            <td style="padding: 8px;">${pos.symbol}</td>
            <td style="padding: 8px; color: ${pos.qty > 0 ? '#00c853' : '#ff3d00'}">${side}</td>
            <td style="padding: 8px;">${Math.abs(pos.qty).toFixed(4)}</td>
            <td style="padding: 8px;">${pos.entry_price.toFixed(2)}</td>
            <td style="padding: 8px; color: ${pnlColor}">${pos.un_pnl.toFixed(2)}</td>
        `;
        tbody.appendChild(tr);
    });
}

function addTradeLog(trade) {
    const list = document.getElementById('trades-list');
    if (!list) return;

    const div = document.createElement('div');
    div.className = `trade-item ${trade.side.toLowerCase()}`;
    div.innerHTML = `
        <span>${trade.side.toUpperCase()} ${trade.symbol}</span>
        <span>${trade.qty.toFixed(4)} @ ${trade.price.toFixed(2)}</span>
    `;
    list.prepend(div);
    if (list.children.length > 20) list.lastChild.remove();
}

// Strategy Control
const startBtn = document.getElementById('start-strat-btn');
if (startBtn) {
    startBtn.addEventListener('click', async () => {
        if (currentPrice <= 0) {
            alert("Waiting for market data... Please wait for a valid price.");
            return;
        }

        const typeEl = document.getElementById('quick-strat-type');
        const type = typeEl ? typeEl.value : 'grid';

        const config = {
            symbol: "BTC-USDT",
            lower_price: currentPrice * 0.95,
            upper_price: currentPrice * 1.05,
            amount_per_grid: 100
        };

        try {
            const res = await fetch('/strategies/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ type, config })
            });
            const data = await res.json();
            if (data.status === 'started') {
                refreshStrategies();
            } else {
                alert("Error starting strategy: " + (data.error || "Unknown"));
            }
        } catch (e) {
            console.error("Start Strategy Error:", e);
        }
    });
}

async function refreshStrategies() {
    try {
        const res = await fetch('/strategies');
        const strategies = await res.json();
        const list = document.getElementById('strategies-list');
        if (!list) return;

        list.innerHTML = '';

        if (strategies.length === 0) {
            list.innerHTML = '<div class="empty-state">No strategies running</div>';
            return;
        }

        strategies.forEach(s => {
            const isActive = s.metrics ? s.metrics.active : s.active; // Handle different potential structures
            const div = document.createElement('div');
            div.className = `strategy-item ${isActive ? 'active' : 'stopped'}`;
            // Style for stopped
            if (!isActive) {
                div.style.opacity = '0.5';
                div.style.borderLeft = '3px solid #555';
            } else {
                div.style.borderLeft = '3px solid var(--accent)';
            }

            div.innerHTML = `
                <div>
                    <strong>${s.type}</strong>
                    <span class="strategy-badge">${s.id.substr(0, 6)}</span>
                    ${!isActive ? '<span style="font-size:0.8em;color:#aaa;margin-left:5px;">(STOPPED)</span>' : ''}
                </div>
                ${isActive ? `<button onclick="stopStrategy('${s.id}')" style="background:var(--danger);border:none;color:white;padding:5px 10px;border-radius:4px;cursor:pointer;">Stop</button>` : ''}
            `;
            list.appendChild(div);
        });
    } catch (e) {
        console.error("Refresh Strategies Error:", e);
    }
}

// Global for inline onclick
window.stopStrategy = function (id) {
    fetch(`/strategies/${id}/stop`, { method: 'POST' }).then(refreshStrategies);
}

// Symbol Switching
const symbolSelector = document.getElementById('symbol-selector');
if (symbolSelector) {
    symbolSelector.addEventListener('change', (e) => {
        activeSymbol = e.target.value;
        // Reset displayed data
        const tickerEl = document.getElementById('ticker-price');
        if (tickerEl) tickerEl.innerText = "Loading...";
        console.log("Switched to", activeSymbol);

        // Notify backend if needed (optional, currently backend broadcasts all)
    });
}


// Init
connect();
setInterval(refreshStrategies, 2000); // Poll list
