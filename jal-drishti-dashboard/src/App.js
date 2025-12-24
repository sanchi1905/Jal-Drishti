import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Polyline, Marker, Popup, Circle } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './App.css';

// Fix for default marker icons in React-Leaflet
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: require('leaflet/dist/images/marker-icon-2x.png'),
  iconUrl: require('leaflet/dist/images/marker-icon.png'),
  shadowUrl: require('leaflet/dist/images/marker-shadow.png'),
});

function App() {
  const [routeData, setRouteData] = useState(null);
  const [riskProfile, setRiskProfile] = useState('safety-first');
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(false);

  // Simulated map center (Indian Ocean region)
  const mapCenter = [15.0, 75.0];
  
  // Sample route data (in real implementation, this comes from backend)
  const sampleRoute = {
    path: [
      [15.0, 75.0],
      [15.5, 75.5],
      [16.0, 76.0],
      [16.5, 76.8],
      [17.0, 77.5],
      [17.8, 78.0],
      [18.5, 78.5],
      [19.0, 79.0],
    ],
    threats: [
      { position: [16.2, 76.3], type: 'Rogue Vessel', severity: 'high' },
      { position: [17.5, 77.8], type: 'Piracy Zone', severity: 'medium' },
    ],
    storms: [
      { position: [16.8, 77.2], radius: 50000, intensity: 'Sea State 6' },
    ],
  };

  useEffect(() => {
    // Simulate loading route data
    setTimeout(() => {
      setRouteData(sampleRoute);
    }, 1000);
  }, []);

  const fetchRoute = async (profile) => {
    setLoading(true);
    setRiskProfile(profile);
    
    // Simulate API call to Python backend
    setTimeout(() => {
      addAlert(`Route recalculated for ${profile.toUpperCase()} mode`);
      setLoading(false);
    }, 1500);
  };

  const addAlert = (message) => {
    const newAlert = {
      id: Date.now(),
      message,
      timestamp: new Date().toLocaleTimeString(),
    };
    setAlerts([newAlert, ...alerts].slice(0, 5)); // Keep last 5 alerts
  };

  const simulateThreatDetection = () => {
    addAlert('⚠️ SATELLITE ALERT: New threat detected at coordinates [17.2, 77.5]');
    setTimeout(() => {
      addAlert('✓ Route automatically recalculated to avoid threat');
    }, 2000);
  };

  return (
    <div className="App">
      {/* Header */}
      <header className="tactical-header">
        <div className="header-content">
          <h1>⚓ JAL-DRISHTI</h1>
          <p className="subtitle">Tactical Maritime Navigation System</p>
        </div>
        <div className="status-indicator">
          <span className={`status-dot ${loading ? 'loading' : 'ready'}`}></span>
          <span>{loading ? 'CALCULATING...' : 'SYSTEM READY'}</span>
        </div>
      </header>

      <div className="dashboard-container">
        {/* Control Panel */}
        <aside className="control-panel">
          <div className="panel-section">
            <h3>RISK PROFILE</h3>
            <div className="button-group">
              <button
                className={`risk-btn ${riskProfile === 'fuel-efficient' ? 'active' : ''}`}
                onClick={() => fetchRoute('fuel-efficient')}
              >
                ⚡ FUEL EFFICIENT
              </button>
              <button
                className={`risk-btn ${riskProfile === 'safety-first' ? 'active' : ''}`}
                onClick={() => fetchRoute('safety-first')}
              >
                🛡️ SAFETY FIRST
              </button>
              <button
                className={`risk-btn ${riskProfile === 'stealth' ? 'active' : ''}`}
                onClick={() => fetchRoute('stealth')}
              >
                🔒 STEALTH MODE
              </button>
            </div>
          </div>

          <div className="panel-section">
            <h3>MAP LAYERS</h3>
            <label className="toggle-label">
              <input
                type="checkbox"
                checked={showHeatmap}
                onChange={(e) => setShowHeatmap(e.target.checked)}
              />
              <span>Threat Heatmap</span>
            </label>
          </div>

          <div className="panel-section">
            <h3>ACTIONS</h3>
            <button className="action-btn" onClick={simulateThreatDetection}>
              🛰️ Simulate Threat Detection
            </button>
          </div>

          <div className="panel-section">
            <h3>ROUTE INFO</h3>
            {routeData && (
              <div className="route-stats">
                <div className="stat">
                  <span className="stat-label">Waypoints:</span>
                  <span className="stat-value">{routeData.path.length}</span>
                </div>
                <div className="stat">
                  <span className="stat-label">Active Threats:</span>
                  <span className="stat-value">{routeData.threats.length}</span>
                </div>
                <div className="stat">
                  <span className="stat-label">Weather Events:</span>
                  <span className="stat-value">{routeData.storms.length}</span>
                </div>
              </div>
            )}
          </div>
        </aside>

        {/* Map Container */}
        <main className="map-container">
          {routeData ? (
            <MapContainer
              center={mapCenter}
              zoom={7}
              style={{ height: '100%', width: '100%' }}
            >
              <TileLayer
                url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
              />

              {/* Optimal Route */}
              <Polyline
                positions={routeData.path}
                color="#00ff00"
                weight={3}
                opacity={0.8}
              />

              {/* Start Marker */}
              <Marker position={routeData.path[0]}>
                <Popup>
                  <strong>START POINT</strong>
                  <br />
                  Coordinates: {routeData.path[0].join(', ')}
                </Popup>
              </Marker>

              {/* End Marker */}
              <Marker position={routeData.path[routeData.path.length - 1]}>
                <Popup>
                  <strong>DESTINATION</strong>
                  <br />
                  Coordinates: {routeData.path[routeData.path.length - 1].join(', ')}
                </Popup>
              </Marker>

              {/* Threats */}
              {showHeatmap && routeData.threats.map((threat, idx) => (
                <Circle
                  key={`threat-${idx}`}
                  center={threat.position}
                  radius={20000}
                  pathOptions={{
                    color: threat.severity === 'high' ? '#ff0000' : '#ff6600',
                    fillColor: threat.severity === 'high' ? '#ff0000' : '#ff6600',
                    fillOpacity: 0.3,
                  }}
                >
                  <Popup>
                    <strong>⚠️ {threat.type}</strong>
                    <br />
                    Severity: {threat.severity.toUpperCase()}
                    <br />
                    Position: {threat.position.join(', ')}
                  </Popup>
                </Circle>
              ))}

              {/* Weather Storms */}
              {showHeatmap && routeData.storms.map((storm, idx) => (
                <Circle
                  key={`storm-${idx}`}
                  center={storm.position}
                  radius={storm.radius}
                  pathOptions={{
                    color: '#00bfff',
                    fillColor: '#00bfff',
                    fillOpacity: 0.2,
                  }}
                >
                  <Popup>
                    <strong>🌊 Weather System</strong>
                    <br />
                    Intensity: {storm.intensity}
                    <br />
                    Position: {storm.position.join(', ')}
                  </Popup>
                </Circle>
              ))}
            </MapContainer>
          ) : (
            <div className="loading-screen">
              <div className="spinner"></div>
              <p>Loading tactical map...</p>
            </div>
          )}
        </main>

        {/* Alert Box */}
        <aside className="alert-panel">
          <h3>🚨 REAL-TIME ALERTS</h3>
          <div className="alert-list">
            {alerts.length > 0 ? (
              alerts.map((alert) => (
                <div key={alert.id} className="alert-item">
                  <span className="alert-time">{alert.timestamp}</span>
                  <span className="alert-message">{alert.message}</span>
                </div>
              ))
            ) : (
              <p className="no-alerts">No active alerts</p>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export default App;
