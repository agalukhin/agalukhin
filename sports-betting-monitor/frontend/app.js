// API Configuration
const API_URL = 'http://localhost:8000/api';

// Global state
let currentTab = 'opportunities';
let currentBetFilter = 'all';
let allBets = [];

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    console.log('Sports Betting Monitor initialized');
    refreshAll();

    // Auto refresh every 30 seconds
    setInterval(refreshAll, 30000);

    // Setup bet form
    document.getElementById('betForm').addEventListener('submit', handleBetSubmit);
    document.getElementById('betStake').addEventListener('input', updatePotentialWin);
});

// Tab management
function showTab(tabName) {
    currentTab = tabName;

    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');

    // Update tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tabName}-tab`).classList.add('active');

    // Load data for the tab
    if (tabName === 'opportunities') {
        loadOpportunities();
    } else if (tabName === 'matches') {
        loadMatches();
    } else if (tabName === 'bets') {
        loadBets();
    }
}

// Refresh all data
async function refreshAll() {
    console.log('Refreshing all data...');
    await Promise.all([
        loadStats(),
        loadOpportunities(),
        loadMatches(),
        loadBets()
    ]);
}

// Load statistics
async function loadStats() {
    try {
        const response = await fetch(`${API_URL}/stats`);
        const stats = await response.json();

        document.getElementById('liveMatchesCount').textContent = stats.live_matches || 0;
        document.getElementById('activeBetsCount').textContent = stats.pending_bets || 0;
        document.getElementById('opportunitiesCount').textContent = stats.active_opportunities || 0;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Load opportunities
async function loadOpportunities() {
    try {
        const response = await fetch(`${API_URL}/opportunities?is_active=true`);
        const opportunities = await response.json();

        // Separate by type
        const initialOpps = opportunities.filter(o => o.opportunity_type === 'initial_bet');
        const hedgeOpps = opportunities.filter(o => o.opportunity_type === 'hedge_opportunity');

        renderInitialOpportunities(initialOpps);
        renderHedgeOpportunities(hedgeOpps);
    } catch (error) {
        console.error('Error loading opportunities:', error);
    }
}

// Render initial opportunities
function renderInitialOpportunities(opportunities) {
    const container = document.getElementById('initialOpportunities');

    if (opportunities.length === 0) {
        container.innerHTML = '<p class="no-data">No initial opportunities found</p>';
        return;
    }

    container.innerHTML = opportunities.map(opp => `
        <div class="opportunity-card initial">
            <div class="opportunity-header">
                <span class="opportunity-type initial">Initial Bet</span>
                <span class="odd-value">${opp.current_odd.toFixed(2)}</span>
            </div>
            <div class="match-info">
                Match ID: ${opp.match_external_id}
            </div>
            <div class="market-info">
                <strong>${formatMarketType(opp.market_type)}</strong> ${opp.market_value}
            </div>
            <button class="btn-place-bet" onclick='openBetModal(${JSON.stringify(opp)}, "initial")'>
                Place Initial Bet
            </button>
        </div>
    `).join('');
}

// Render hedge opportunities
function renderHedgeOpportunities(opportunities) {
    const container = document.getElementById('hedgeOpportunities');

    if (opportunities.length === 0) {
        container.innerHTML = '<p class="no-data">No hedge opportunities found</p>';
        return;
    }

    container.innerHTML = opportunities.map(opp => `
        <div class="opportunity-card hedge">
            <div class="opportunity-header">
                <span class="opportunity-type hedge">Hedge Opportunity</span>
                <span class="odd-value">${opp.current_odd.toFixed(2)}</span>
            </div>
            <div class="match-info">
                Match ID: ${opp.match_external_id}
            </div>
            <div class="market-info">
                <strong>${formatMarketType(opp.market_type)}</strong> ${opp.market_value}
            </div>
            ${opp.profit_potential ? `
                <div class="profit-info">
                    <span class="profit-label">Guaranteed Profit:</span>
                    <span class="profit-value">+${opp.profit_potential.toFixed(2)}</span>
                </div>
                <div class="profit-info">
                    <span class="profit-label">Suggested Stake:</span>
                    <span class="profit-value">${opp.suggested_stake.toFixed(2)}</span>
                </div>
            ` : ''}
            <button class="btn-place-bet" onclick='openBetModal(${JSON.stringify(opp)}, "hedge")'>
                Place Hedge Bet
            </button>
        </div>
    `).join('');
}

// Load matches
async function loadMatches() {
    try {
        const response = await fetch(`${API_URL}/matches?status=live`);
        const matches = await response.json();

        renderMatches(matches);
    } catch (error) {
        console.error('Error loading matches:', error);
    }
}

// Render matches
function renderMatches(matches) {
    const container = document.getElementById('matchesList');

    if (matches.length === 0) {
        container.innerHTML = '<p class="no-data">No live matches</p>';
        return;
    }

    container.innerHTML = matches.map(match => `
        <div class="match-card ${match.status}">
            <div class="team">${match.home_team}</div>
            <div class="match-center">
                <div class="match-status">${match.status}</div>
                <div class="match-league">${match.league}</div>
                <div class="match-league">${formatDateTime(match.start_time)}</div>
            </div>
            <div class="team">${match.away_team}</div>
        </div>
    `).join('');
}

// Load bets
async function loadBets() {
    try {
        const response = await fetch(`${API_URL}/bets`);
        allBets = await response.json();

        filterBets(currentBetFilter);
    } catch (error) {
        console.error('Error loading bets:', error);
    }
}

// Filter bets
function filterBets(status) {
    currentBetFilter = status;

    // Update filter buttons
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');

    // Filter bets
    let filtered = allBets;
    if (status !== 'all') {
        filtered = allBets.filter(bet => bet.status === status);
    }

    renderBets(filtered);
}

// Render bets
function renderBets(bets) {
    const container = document.getElementById('betsList');

    if (bets.length === 0) {
        container.innerHTML = '<p class="no-data">No bets found</p>';
        return;
    }

    container.innerHTML = bets.map(bet => `
        <div class="bet-card ${bet.status}">
            <div class="bet-header">
                <div>
                    <strong>${formatMarketType(bet.market_type)}</strong> ${bet.market_value}
                    <div style="color: #6c757d; font-size: 12px; margin-top: 4px;">
                        Match: ${bet.match_external_id}
                    </div>
                </div>
                <span class="bet-status ${bet.status}">${bet.status}</span>
            </div>

            <div class="bet-details">
                <div class="bet-detail">
                    <div class="bet-detail-label">Type</div>
                    <div class="bet-detail-value">${bet.bet_type}</div>
                </div>
                <div class="bet-detail">
                    <div class="bet-detail-label">Stake</div>
                    <div class="bet-detail-value">${bet.stake.toFixed(2)}</div>
                </div>
                <div class="bet-detail">
                    <div class="bet-detail-label">Odds</div>
                    <div class="bet-detail-value">${bet.odd_value.toFixed(2)}</div>
                </div>
                <div class="bet-detail">
                    <div class="bet-detail-label">Potential Win</div>
                    <div class="bet-detail-value" style="color: #10b981;">
                        ${bet.potential_win.toFixed(2)}
                    </div>
                </div>
                <div class="bet-detail">
                    <div class="bet-detail-label">Placed</div>
                    <div class="bet-detail-value">${formatDateTime(bet.placed_at)}</div>
                </div>
            </div>

            ${bet.notes ? `
                <div style="margin-top: 15px; padding: 10px; background: #f8f9fa; border-radius: 8px; font-size: 14px;">
                    <strong>Notes:</strong> ${bet.notes}
                </div>
            ` : ''}

            ${bet.status === 'pending' ? `
                <div style="margin-top: 15px; display: flex; gap: 10px;">
                    <button onclick="updateBetStatus(${bet.id}, 'won')" class="btn-place-bet" style="background: #10b981;">
                        Mark as Won
                    </button>
                    <button onclick="updateBetStatus(${bet.id}, 'lost')" class="btn-place-bet" style="background: #ef4444;">
                        Mark as Lost
                    </button>
                </div>
            ` : ''}
        </div>
    `).join('');
}

// Open bet modal
function openBetModal(opportunity, betType) {
    const modal = document.getElementById('betModal');
    modal.classList.add('active');

    // Set form values
    document.getElementById('betMatchId').value = opportunity.match_external_id;
    document.getElementById('betType').value = betType;
    document.getElementById('betMarketType').value = opportunity.market_type;
    document.getElementById('betMarketValue').value = opportunity.market_value;
    document.getElementById('betOddValue').value = opportunity.current_odd;

    // Set display info
    document.getElementById('modalTitle').textContent =
        betType === 'initial' ? 'Place Initial Bet' : 'Place Hedge Bet';

    document.getElementById('betMatchInfo').innerHTML =
        `Match ID: <strong>${opportunity.match_external_id}</strong>`;

    document.getElementById('betInfo').innerHTML = `
        <strong>${formatMarketType(opportunity.market_type)}</strong> ${opportunity.market_value}<br>
        Odds: <strong style="color: #667eea;">${opportunity.current_odd.toFixed(2)}</strong>
    `;

    // Set suggested stake for hedge
    if (betType === 'hedge' && opportunity.suggested_stake) {
        document.getElementById('betStake').value = opportunity.suggested_stake.toFixed(2);
        updatePotentialWin();
    } else {
        document.getElementById('betStake').value = '';
        document.getElementById('potentialWin').textContent = '0.00';
    }
}

// Close bet modal
function closeBetModal() {
    const modal = document.getElementById('betModal');
    modal.classList.remove('active');
    document.getElementById('betForm').reset();
}

// Update potential win
function updatePotentialWin() {
    const stake = parseFloat(document.getElementById('betStake').value) || 0;
    const odd = parseFloat(document.getElementById('betOddValue').value) || 0;
    const potentialWin = stake * odd;

    document.getElementById('potentialWin').textContent = potentialWin.toFixed(2);
}

// Handle bet form submit
async function handleBetSubmit(e) {
    e.preventDefault();

    const formData = new FormData(e.target);
    const betData = {
        match_external_id: formData.get('match_external_id'),
        bet_type: formData.get('bet_type'),
        market_type: formData.get('market_type'),
        market_value: parseFloat(formData.get('market_value')),
        odd_value: parseFloat(formData.get('odd_value')),
        stake: parseFloat(formData.get('stake')),
        notes: formData.get('notes') || null
    };

    try {
        const response = await fetch(`${API_URL}/bets`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(betData)
        });

        if (response.ok) {
            alert('Bet placed successfully!');
            closeBetModal();
            refreshAll();
        } else {
            const error = await response.json();
            alert(`Error: ${error.detail || 'Failed to place bet'}`);
        }
    } catch (error) {
        console.error('Error placing bet:', error);
        alert('Error placing bet. Please try again.');
    }
}

// Update bet status
async function updateBetStatus(betId, status) {
    if (!confirm(`Are you sure you want to mark this bet as ${status}?`)) {
        return;
    }

    try {
        const response = await fetch(`${API_URL}/bets/${betId}`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                status: status,
                settled_at: new Date().toISOString()
            })
        });

        if (response.ok) {
            alert(`Bet marked as ${status}`);
            loadBets();
        } else {
            alert('Error updating bet status');
        }
    } catch (error) {
        console.error('Error updating bet:', error);
        alert('Error updating bet. Please try again.');
    }
}

// Utility functions
function formatMarketType(marketType) {
    const types = {
        'total_over': 'Total Over',
        'total_under': 'Total Under',
        'home_win': 'Home Win',
        'away_win': 'Away Win',
        'draw': 'Draw'
    };
    return types[marketType] || marketType;
}

function formatDateTime(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}
