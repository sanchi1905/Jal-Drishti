import logo from './logo-jaldrishti.png';
import React, { useState, useEffect, useCallback } from 'react';
import { MapContainer, TileLayer, Polyline, Marker, Popup, Circle, useMapEvents } from 'react-leaflet';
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

const API_BASE = 'http://localhost:5000/api';

// Helper function to convert map coordinates to grid coordinates
const latLonToGrid = (latlng) => {
  const lat_base = 10.0;
  const lon_base = 60.0;
  const lat_range = 15.0;
  const lon_range = 15.0;
  const grid_size = 300;

  let row = Math.floor(((latlng.lat - lat_base) / lat_range) * grid_size);
  let col = Math.floor(((latlng.lng - lon_base) / lon_range) * grid_size);

  // Clamp values to be within grid bounds
  row = Math.max(0, Math.min(row, grid_size - 1));
  col = Math.max(0, Math.min(col, grid_size - 1));

  return [row, col];
};


function MapClickHandler({ onMapClick }) {
  useMapEvents({
    click: (e) => {
      onMapClick(e.latlng);
    },
  });
  return null;
}

function App() {
  const [routeData, setRouteData] = useState(null);
  const [riskProfile, setRiskProfile] = useState('safety-first');
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [alerts, setAlerts] = useState([]);
  const [showInfo, setShowInfo] = useState(false);
  const [loading, setLoading] = useState(false);
  const [comparison, setComparison] = useState(null);
  const [showComparison, setShowComparison] = useState(false);
  const [customStart, setCustomStart] = useState(null);
  const [customGoal, setCustomGoal] = useState(null);
  const [waypointMode, setWaypointMode] = useState(false);
  const [threatMode, setThreatMode] = useState(false);

  const mapCenter = [17.5, 67.5];

  const addAlert = useCallback((message) => {
    const newAlert = {
      id: Date.now(),
      message,
      timestamp: new Date().toLocaleTimeString(),
    };
    setAlerts((alerts) => [newAlert, ...alerts].slice(0, 5));
  }, []);

  const fetchRouteFromBackend = useCallback(async (profile) => {
    setLoading(true);
    setRiskProfile(profile);
    
    try {
      const response = await fetch(`${API_BASE}/route`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          risk_profile: profile,
          start: [0, 0],
          goal: [299, 299] // Use 300x300 grid coordinates
        })
      });
      
      const data = await response.json();
      
      if (data.status === 'success') {
        setRouteData(data);
        addAlert(`✓ Route calculated in ${data.calc_time_ms}ms for ${profile.toUpperCase()} mode`);
      } else {
        addAlert(`✗ Error: ${data.message}`);
      }
    } catch (error) {
      console.error('API Error:', error);
      addAlert('✗ Backend connection failed. Using sample data.');
      // Fallback to sample data
      setRouteData({
        path: [[10.0, 60.0], [13.0, 63.0], [17.0, 67.5], [21.5, 72.5], [25.0, 75.0]],
        waypoints: 5,
        distance_nm: 450,
        fuel_cost_inr: 8100000,
        estimated_time_hours: 25,
        calc_time_ms: 0,
        threats: [{ position: [14.0, 64.0], type: 'Rogue Vessel', severity: 'high' }],
        storms: [{ position: [16.5, 67.0], radius: 50000, intensity: 'Sea State 6' }]
      });
    }
    
    setLoading(false);
  }, [addAlert]);

  // Fetch route from backend on component mount
  useEffect(() => {
    fetchRouteFromBackend('safety-first');
  }, [fetchRouteFromBackend]);

  const compareAllRoutes = async () => {
    setLoading(true);
    addAlert('🔄 Comparing all risk profiles...');
    
    try {
      const response = await fetch(`${API_BASE}/route/compare`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          start: [60, 80],  // Mumbai coast
          goal: [240, 180]  // Near Muscat
        })
      });
      
      const data = await response.json();
      
      if (data.status === 'success') {
        setComparison(data.routes);
        setShowComparison(true);
        addAlert('✓ Route comparison complete');
      }
    } catch (error) {
      addAlert('✗ Comparison failed');
    }
    
    setLoading(false);
  };

  const exportRoute = async (format) => {
    if (!routeData || !routeData.path) return;
    
    try {
      const response = await fetch(`${API_BASE}/route/export`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          path: routeData.path,
          format: format
        })
      });
      
      const data = await response.json();
      
      if (data.status === 'success') {
        const blob = new Blob([data.data], { type: 'text/plain' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = data.filename;
        a.click();
        addAlert(`✓ Route exported as ${format.toUpperCase()}`);
      }
    } catch (error) {
      addAlert('✗ Export failed');
    }
  };

  const simulateThreatDetection = async () => {
    addAlert('⚠️ SATELLITE ALERT: New threat detected at map center');
    setLoading(true);
    
    try {
      const response = await fetch(`${API_BASE}/threat/detect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          location: [150, 130],  // Mid-Arabian Sea
          start: [60, 80],
          goal: [240, 180]
        })
      });
      
      const data = await response.json();
      
      if (data.status === 'success') {
        setRouteData(prevData => ({ ...prevData, path: data.new_path, threats: [...prevData.threats, data.threat] }));
        addAlert('✓ Route automatically recalculated to avoid threat');
      }
    } catch (error) {
      console.error('Threat detection error:', error);
      addAlert('✗ Threat simulation failed');
    }
    setLoading(false);
  };

  const addCustomThreat = async (latlng) => {
    const gridCoords = latLonToGrid(latlng);
    addAlert(`⚠️ Adding custom threat at [${latlng.lat.toFixed(2)}°N, ${latlng.lng.toFixed(2)}°E]`);
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE}/threat/detect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          location: gridCoords,
          start: [60, 80],
          goal: [240, 180]
        })
      });
      
      const data = await response.json();
      
      if (data.status === 'success') {
        setRouteData(prevData => ({ ...prevData, path: data.new_path, threats: [...prevData.threats, data.threat] }));
        addAlert('✓ Route automatically recalculated for custom threat');
      } else {
        addAlert(`✗ Failed to add threat: ${data.message}`);
      }
    } catch (error) {
      console.error('Custom threat error:', error);
      addAlert('✗ Failed to add custom threat.');
    }
    setLoading(false);
    setThreatMode(false); // Disable threat mode after adding one
  }

  const fetchCustomRoute = async (start, goal) => {
    setLoading(true);
    addAlert('🔄 Calculating route with custom waypoints...');
    
    try {
      const response = await fetch(`${API_BASE}/route/custom`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          start: [start.lat, start.lng],
          goal: [goal.lat, goal.lng]
        })
      });
      
      const data = await response.json();
      
      if (data.status === 'success') {
        setRouteData(data);
        addAlert(`✓ Custom route calculated in ${data.calc_time_ms}ms`);
      } else {
        addAlert(`✗ Error: ${data.message}`);
      }
    } catch (error) {
      console.error('API Error:', error);
      addAlert('✗ Backend connection failed.');
    }
    
    setLoading(false);
  };

  const handleMapClick = (latlng) => {
    if (waypointMode) {
      if (!customStart) {
        setCustomStart(latlng);
        addAlert(`Start point set: [${latlng.lat.toFixed(2)}°N, ${latlng.lng.toFixed(2)}°E]`);
      } else if (!customGoal) {
        setCustomGoal(latlng);
        addAlert(`Goal point set: [${latlng.lat.toFixed(2)}°N, ${latlng.lng.toFixed(2)}°E]`);
        setWaypointMode(false);
        fetchCustomRoute(customStart, latlng);
      }
    } else if (threatMode) {
      addCustomThreat(latlng);
    }
  };

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0
    }).format(amount);
  };

  return (
    <div className="App">
      <header className="tactical-header" style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: '#0a192f', color: '#fff', padding: '1.5rem 2rem 1.5rem 2rem', marginBottom: '1.5rem'}}>
        <div style={{display: 'flex', alignItems: 'center'}}>
          <img src={logo} alt="Jal-Drishti Logo" style={{width: '120px', height: '120px', marginRight: '1.5rem', objectFit: 'contain', filter: 'drop-shadow(0 0 10px #222)'}} />
          <div style={{display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
            <h1 style={{margin: 0, fontSize: '2.4rem', letterSpacing: '2px', display: 'flex', alignItems: 'center'}}>JAL-DRISHTI</h1>
            <p className="subtitle" style={{margin: 0, color: '#ffd700', fontWeight: 500}}>Tactical Maritime Navigation System</p>
          </div>
        </div>
        <div style={{display: 'flex', alignItems: 'center', gap: '1.5rem'}}>
          <button 
            onClick={() => setShowInfo(true)} 
            style={{background: '#00bfff', color: '#fff', border: 'none', padding: '0.7rem 1.2rem', borderRadius: '6px', cursor: 'pointer', fontSize: '0.95rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem'}}
            title="Learn how the AI system works"
          >
            ℹ️ How It Works
          </button>
          <div className="status-indicator">
            <span className={`status-dot ${loading ? 'loading' : 'ready'}`}></span>
            <span>{loading ? 'CALCULATING...' : 'SYSTEM READY'}</span>
          </div>
        </div>
      </header>

      <div className="dashboard-container">
        <aside className="control-panel">
          <div className="panel-section">
            <h3>RISK PROFILE</h3>
            <div className="button-group">
              <button
                className={`risk-btn ${riskProfile === 'fuel-efficient' ? 'active' : ''}`}
                onClick={() => fetchRouteFromBackend('fuel-efficient')}
                disabled={loading}
                title="Optimize route for minimum fuel consumption (15% cost savings, accepts higher risk)"
              >
                ⚡ FUEL EFFICIENT
              </button>
              <button
                className={`risk-btn ${riskProfile === 'safety-first' ? 'active' : ''}`}
                onClick={() => fetchRouteFromBackend('safety-first')}
                disabled={loading}
                title="Maximum threat avoidance with standard fuel consumption"
              >
                🛡️ SAFETY FIRST
              </button>
              <button
                className={`risk-btn ${riskProfile === 'stealth' ? 'active' : ''}`}
                onClick={() => fetchRouteFromBackend('stealth')}
                disabled={loading}
                title="Avoid high-traffic zones for covert operations (10% fuel increase)"
              >
                🔒 STEALTH MODE
              </button>
            </div>
          </div>

          <div className="panel-section">
            <h3>MAP LAYERS</h3>
            <label className="toggle-label" title="Toggle threat zones and storm visualization on the map">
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
            <button className="action-btn" onClick={simulateThreatDetection} title="Simulate satellite detection of new maritime threat and auto-reroute">
              🛰️ Simulate Threat Detection
            </button>
            <button className="action-btn" onClick={compareAllRoutes} title="Compare distance, fuel cost, and time across all three risk profiles">
              📊 Compare All Routes
            </button>
            <button
              className={`action-btn ${waypointMode ? 'active' : ''}`}
              onClick={() => {
                setWaypointMode(!waypointMode);
                setThreatMode(false);
                setCustomStart(null);
                setCustomGoal(null);
                addAlert(waypointMode ? '✓ Waypoint mode disabled' : '📍 Click map to set start point');
              }}
              title="Click on map to set custom start and end points for route calculation"
            >
              {waypointMode ? '✓ Custom Waypoints' : '📍 Set Custom Waypoints'}
            </button>
            <button
              className={`action-btn ${threatMode ? 'active' : ''}`}
              onClick={() => {
                setThreatMode(!threatMode);
                setWaypointMode(false);
                addAlert(threatMode ? '✓ Threat mode disabled' : '☣️ Click map to add a threat');
              }}
            >
              {threatMode ? '✓ Add Custom Threat' : '☣️ Add Custom Threat'}
            </button>
          </div>

          <div className="panel-section">
            <h3>EXPORT</h3>
            <div className="button-group">
              <button className="export-btn" onClick={() => exportRoute('gpx')}>
                📥 Export GPX
              </button>
              <button className="export-btn" onClick={() => exportRoute('csv')}>
                📥 Export CSV
              </button>
              <button className="export-btn" onClick={() => exportRoute('kml')}>
                📥 Export KML
              </button>
            </div>
          </div>

          <div className="panel-section">
            <h3>PERFORMANCE METRICS</h3>
            {routeData && (
              <div className="metrics-grid">
                <div className="metric-card">
                  <span className="metric-label">Calc Time</span>
                  <span className="metric-value">{routeData.calc_time_ms || 0}ms</span>
                </div>
                <div className="metric-card">
                  <span className="metric-label">Distance</span>
                  <span className="metric-value">{routeData.distance_nm || 0} NM</span>
                </div>
                <div className="metric-card">
                  <span className="metric-label">Est. Time</span>
                  <span className="metric-value">{routeData.estimated_time_hours || 0}h</span>
                </div>
                <div className="metric-card">
                  <span className="metric-label">Fuel Cost</span>
                  <span className="metric-value fuel-cost">
                    {routeData.fuel_cost_inr ? formatCurrency(routeData.fuel_cost_inr) : 'N/A'}
                  </span>
                </div>
              </div>
            )}
          </div>

          <div className="panel-section">
            <h3>ROUTE INFO</h3>
            {routeData && (
              <div className="route-stats">
                <div className="stat">
                  <span className="stat-label">Waypoints:</span>
                  <span className="stat-value">{routeData.waypoints || 0}</span>
                </div>
                <div className="stat">
                  <span className="stat-label">Active Threats:</span>
                  <span className="stat-value">{routeData.threats?.length || 0}</span>
                </div>
                <div className="stat">
                  <span className="stat-label">Weather Events:</span>
                  <span className="stat-value">{routeData.storms?.length || 0}</span>
                </div>
              </div>
            )}
          </div>
        </aside>

        <main className="map-container">
          {routeData ? (
            <MapContainer
              center={mapCenter}
              zoom={7}
              style={{ height: '100%', width: '100%', cursor: threatMode || waypointMode ? 'crosshair' : '' }}
              whenCreated={map => map.invalidateSize()}
            >
              <TileLayer
                url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                attribution='&copy; OpenStreetMap contributors &copy; CARTO'
              />
              <MapClickHandler onMapClick={handleMapClick} />

              {/* Main Route */}
              {routeData.path && (
                <Polyline
                  positions={routeData.path}
                  color="#00ff00"
                  weight={4}
                  opacity={0.9}
                />
              )}

              {/* Comparison Routes */}
              {showComparison && comparison && comparison.map((route, idx) => (
                <Polyline
                  key={idx}
                  positions={route.path}
                  color={idx === 0 ? '#ffff00' : idx === 1 ? '#00ffff' : '#ff00ff'}
                  weight={2}
                  opacity={0.6}
                />
              ))}

              {/* Start/End Markers */}
              {routeData.path && routeData.path.length > 0 && (
                <>
                  <Marker position={routeData.path[0]}>
                    <Popup>
                      <strong>START POINT</strong><br />
                      Coordinates: {routeData.path[0].join(', ')}
                    </Popup>
                  </Marker>
                  <Marker position={routeData.path[routeData.path.length - 1]}>
                    <Popup>
                      <strong>DESTINATION</strong><br />
                      Coordinates: {routeData.path[routeData.path.length - 1].join(', ')}
                    </Popup>
                  </Marker>
                </>
              )}

              {/* Custom Waypoints */}
              {customStart && (
                <Marker position={customStart}>
                  <Popup>Custom Start Point</Popup>
                </Marker>
              )}
              {customGoal && (
                <Marker position={customGoal}>
                  <Popup>Custom Goal Point</Popup>
                </Marker>
              )}

              {/* Threats */}
              {showHeatmap && routeData.threats && routeData.threats.map((threat, idx) => (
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
                    <strong>⚠️ {threat.type}</strong><br />
                    Severity: {threat.severity.toUpperCase()}<br />
                    Position: {threat.position.join(', ')}
                  </Popup>
                </Circle>
              ))}

              {/* Storms */}
              {showHeatmap && routeData.storms && routeData.storms.map((storm, idx) => (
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
                    <strong>🌊 Weather System</strong><br />
                    Intensity: {storm.intensity}<br />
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
          
          {showComparison && comparison && (
            <div className="comparison-panel">
              <h3>📊 ROUTE COMPARISON</h3>
              <table className="comparison-table">
                <thead>
                  <tr>
                    <th>Profile</th>
                    <th>Distance</th>
                    <th>Fuel Cost</th>
                    <th>Time</th>
                  </tr>
                </thead>
                <tbody>
                  {comparison.map((route, idx) => (
                    <tr key={idx}>
                      <td>{route.profile}</td>
                      <td>{route.distance_nm} NM</td>
                      <td>{formatCurrency(route.fuel_cost_inr)}</td>
                      <td>{route.estimated_time_hours}h</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </aside>
      </div>
      
      {showInfo && (
        <div className="info-modal-overlay" onClick={() => setShowInfo(false)}>
          <div className="info-modal" onClick={(e) => e.stopPropagation()}>
            <button className="info-modal-close" onClick={() => setShowInfo(false)}>×</button>
            <h2>🧠 How Jal-Drishti AI Works</h2>
            <div className="info-content">
              <div className="info-section">
                <h3>🎯 Intelligent Pathfinding</h3>
                <p>Uses A* search algorithm with Euclidean heuristic to compute optimal maritime routes in complex environments. The AI dynamically calculates the most efficient path while avoiding obstacles and threats.</p>
              </div>
              <div className="info-section">
                <h3>⚠️ Adaptive Threat Detection</h3>
                <p>Integrates real-world obstacle data and environmental factors. The system identifies and avoids landmasses, restricted zones, and adverse weather conditions using data fusion algorithms.</p>
              </div>
              <div className="info-section">
                <h3>📈 Data-Driven Decision Making</h3>
                <p>Employs a high-resolution 300×300 cost grid with Catmull-Rom spline smoothing to generate realistic, navigable routes. Each cell represents 5.5km for accurate navigation planning.</p>
              </div>
              <div className="info-section">
                <h3>🔄 Real-Time Adaptation</h3>
                <p>Continuously monitors for new threats via satellite feeds and automatically recalculates routes in sub-2-second response time, ensuring operational safety and efficiency.</p>
              </div>
              <div className="info-section">
                <h3>🎮 Risk Profiles</h3>
                <ul>
                  <li><strong>Fuel-Efficient:</strong> Minimizes fuel costs (15% savings), tolerates moderate risk</li>
                  <li><strong>Safety-First:</strong> Maximum threat avoidance, standard fuel consumption</li>
                  <li><strong>Stealth:</strong> Avoids high-traffic zones for covert ops (10% fuel increase)</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}
      
      <footer className="jaldrishti-footer">
        Created by <b>Sanchi Sisodia</b> & <b>Shreya</b>
      </footer>
    </div>
  );
}

export default App;
