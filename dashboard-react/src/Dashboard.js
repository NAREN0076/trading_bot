// Dashboard.js
import React, { useState, useEffect } from 'react';
import './Dashboard.css';

function Dashboard() {
  // State = data that changes over time
  const [botStatus, setBotStatus] = useState({
    running: true,
    currentTime: '--:--:--',
    totalTrades: 0,
    todayPnl: 0,
    winRate: 0
  });

  const [position, setPosition] = useState(null);
  const [loading, setLoading] = useState(true);

  // Fetch data from Python backend
  const fetchData = async () => {
    try {
      // This will connect to your Flask backend
      const response = await fetch('http://localhost:5000/api/dashboard');
      const data = await response.json();
      
      setBotStatus(data.status);
      setPosition(data.position);
      setLoading(false);
    } catch (error) {
      console.log('Using demo data (backend not connected yet)');
      
      // Demo data for now (until we connect backend)
      setBotStatus({
        running: true,
        currentTime: new Date().toLocaleTimeString(),
        totalTrades: 15,
        todayPnl: 45.50,
        winRate: 66.7
      });
      
      setPosition({
        strike: 108000,
        callEntry: 650,
        callCurrent: 620,
        callPnl: 4.6,
        putEntry: 680,
        putCurrent: 700,
        putPnl: -2.9,
        totalPnl: 10,
        timeToExpiry: '3h 27m'
      });
      
      setLoading(false);
    }
  };

  // Run once when component loads, then every 5 seconds
  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval); // Cleanup
  }, []);

  // Loading screen
  if (loading) {
    return (
      <div className="dashboard loading">
        <div className="spinner"></div>
        <p>Loading dashboard...</p>
      </div>
    );
  }

  return (
    <div className="dashboard">
      {/* Header */}
      <header className="dashboard-header">
        <h1>🤖 Trading Bot Dashboard</h1>
        <div className={`status-badge ${botStatus.running ? 'running' : 'stopped'}`}>
          <div className="status-dot"></div>
          {botStatus.running ? 'Bot Running' : 'Bot Stopped'}
        </div>
      </header>

      {/* Metrics Cards */}
      <div className="metrics-grid">
        <div className="metric-card">
          <h3>Today's P&L</h3>
          <div className={`metric-value ${botStatus.todayPnl > 0 ? 'positive' : 'negative'}`}>
            ${botStatus.todayPnl.toFixed(2)}
          </div>
          <div className="metric-subtitle">+3.5%</div>
        </div>

        <div className="metric-card">
          <h3>Total Trades</h3>
          <div className="metric-value">{botStatus.totalTrades}</div>
          <div className="metric-subtitle">Last 30 days</div>
        </div>

        <div className="metric-card">
          <h3>Win Rate</h3>
          <div className="metric-value">{botStatus.winRate}%</div>
          <div className="metric-subtitle">10 wins / 5 losses</div>
        </div>

        <div className="metric-card">
          <h3>Current Time</h3>
          <div className="metric-value" style={{fontSize: '24px'}}>
            {botStatus.currentTime}
          </div>
          <div className="metric-subtitle">IST</div>
        </div>
      </div>

      {/* Current Position */}
      {position && (
        <div className="position-section">
          <h2>📊 Current Position - Live</h2>
          <div className="position-grid">
            {/* Strike Card */}
            <div className="position-card">
              <h3>📍 Strike Price</h3>
              <div className="strike-value">${position.strike.toLocaleString()}</div>
              <div className="strike-subtitle">
                BTC Spot: ${(position.strike - 11).toLocaleString()}
              </div>
            </div>

            {/* Call Card */}
            <div className="position-card">
              <h3>📞 Call Option</h3>
              <div className="position-details">
                <div className="detail-row">
                  <span>Entry:</span>
                  <span>${position.callEntry}</span>
                </div>
                <div className="detail-row">
                  <span>Current:</span>
                  <span>${position.callCurrent}</span>
                </div>
                <div className="detail-row pnl">
                  <span>P&L:</span>
                  <span className={position.callPnl > 0 ? 'positive' : 'negative'}>
                    {position.callPnl > 0 ? '+' : ''}{position.callPnl}%
                  </span>
                </div>
              </div>
            </div>

            {/* Put Card */}
            <div className="position-card">
              <h3>📈 Put Option</h3>
              <div className="position-details">
                <div className="detail-row">
                  <span>Entry:</span>
                  <span>${position.putEntry}</span>
                </div>
                <div className="detail-row">
                  <span>Current:</span>
                  <span>${position.putCurrent}</span>
                </div>
                <div className="detail-row pnl">
                  <span>P&L:</span>
                  <span className={position.putPnl > 0 ? 'positive' : 'negative'}>
                    {position.putPnl > 0 ? '+' : ''}{position.putPnl}%
                  </span>
                </div>
              </div>
            </div>

            {/* Total Card */}
            <div className="position-card total-card">
              <h3>💰 Total Position</h3>
              <div className={`total-pnl ${position.totalPnl > 0 ? 'positive' : 'negative'}`}>
                ${position.totalPnl.toFixed(2)}
              </div>
              <div className="position-info">
                🛡️ Stop Loss: 50% (Active)<br/>
                ⏰ Expiry: {position.timeToExpiry}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Action Buttons */}
      <div className="actions">
        <button className="btn btn-primary" onClick={() => alert('Starting bot...')}>
          ▶️ Start Bot
        </button>
        <button className="btn btn-danger" onClick={() => alert('Stopping bot...')}>
          ⏸️ Stop Bot
        </button>
        <button className="btn btn-secondary" onClick={() => alert('Force closing...')}>
          ❌ Force Close All
        </button>
        <button className="btn btn-secondary" onClick={fetchData}>
          🔄 Refresh
        </button>
      </div>

      {/* Live Logs */}
      <div className="logs-section">
        <h2>📋 Live Logs</h2>
        <div className="logs-container">
          <div className="log-entry">
            <span className="log-timestamp">[10:00:15]</span>
            <span className="log-message success">✅ SHORT STRADDLE OPENED</span>
          </div>
          <div className="log-entry">
            <span className="log-timestamp">[10:00:16]</span>
            <span className="log-message info">Strike: $108,000</span>
          </div>
          <div className="log-entry">
            <span className="log-timestamp">[10:00:17]</span>
            <span className="log-message success">✅ Call Entry: $650.00</span>
          </div>
          <div className="log-entry">
            <span className="log-timestamp">[10:00:18]</span>
            <span className="log-message success">✅ Put Entry: $680.00</span>
          </div>
          <div className="log-entry">
            <span className="log-timestamp">[10:01:00]</span>
            <span className="log-message info">📊 Call: $620 | P&L: +4.6%</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;