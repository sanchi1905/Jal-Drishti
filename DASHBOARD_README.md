# Jal-Drishti Tactical Dashboard

## Phase 5: Full-Stack Tactical Maritime Navigation System

### 🚢 System Overview

The Jal-Drishti Tactical Dashboard is a web-based interface for naval commanders to visualize and interact with AI-powered route optimization in real-time.

### 📋 Features Implemented

#### Frontend (React.js + Leaflet.js)
- ✅ **Navy Night-Mode Theme** - High-contrast UI optimized for bridge operations
- ✅ **Interactive Map** - Real-time visualization on dark-themed nautical charts
- ✅ **Risk Profile Toggles** - Switch between Fuel-Efficient, Safety-First, and Stealth modes
- ✅ **Threat Heatmap Layer** - Semi-transparent overlay showing cost-grid zones
- ✅ **Real-time Alert System** - Notification panel for satellite-detected threats
- ✅ **Route Statistics** - Live waypoint count, threat count, weather events

#### Backend (Python Flask API)
- ✅ **RESTful API** - Serves pathfinding data to frontend
- ✅ **Dynamic Re-routing** - Under 2-second recalculation on threat detection
- ✅ **Grid Coordinate Conversion** - Maps grid to real lat/lon (Indian Ocean region)
- ✅ **Risk Profile Processing** - Modifies cost-grid based on selected mode

### 🚀 Quick Start Guide

#### Prerequisites
- Node.js 16+ and npm
- Python 3.11+
- Git

#### Step 1: Clone Repository
```bash
cd "c:\Users\Asus\Downloads\Project Jal-Drishti"
```

#### Step 2: Start Backend API
```bash
# Activate Python virtual environment
.venv\Scripts\activate

# Install Flask dependencies
cd api
pip install -r requirements.txt

# Start Flask server
python app.py
```
Backend will run on: `http://localhost:5000`

#### Step 3: Start Frontend Dashboard
Open a **new terminal**:
```bash
cd "c:\Users\Asus\Downloads\Project Jal-Drishti\jal-drishti-dashboard"

# Install dependencies (if not already done)
npm install

# Start React development server
npm start
```
Dashboard will open at: `http://localhost:3000`

### 🎯 Using the Dashboard

#### Control Panel (Left Sidebar)
1. **Risk Profile Buttons**
   - Click to switch between routing strategies
   - Active profile is highlighted in green

2. **Map Layers Toggle**
   - Enable/disable threat heatmap overlay

3. **Simulate Threat Detection**
   - Click to test real-time re-routing capability
   - Watch alerts appear in real-time panel

#### Map View (Center)
- **Green Line**: AI-optimized route
- **Red Circles**: High-severity threats
- **Orange Circles**: Medium-severity threats
- **Blue Circles**: Weather systems/storms
- **Markers**: Start/destination points

#### Alert Panel (Right Sidebar)
- Displays last 5 system alerts
- Timestamps for each event
- Real-time threat notifications

### 🛠️ Technical Architecture

```
Project Jal-Drishti/
├── src/                        # Python pathfinding engine
│   ├── cost_grid.py           # Phase 2: Grid initialization
│   ├── pathfinder.py          # Phase 3: A* algorithm
│   └── data_fusion.py         # Phase 4: Weather & threats
├── api/                        # Flask REST API
│   ├── app.py                 # API endpoints
│   └── requirements.txt       # Python dependencies
└── jal-drishti-dashboard/     # React frontend
    ├── src/
    │   ├── App.js             # Main dashboard component
    │   └── App.css            # Navy night-mode styling
    └── package.json           # Node dependencies
```

### 🔌 API Endpoints

#### `GET /api/health`
Health check for backend service

#### `GET /api/initialize`
Initialize tactical cost-grid

#### `POST /api/route`
Calculate optimal route
```json
{
  "risk_profile": "safety-first",
  "start": [0, 0],
  "goal": [99, 99]
}
```

#### `POST /api/threat/detect`
Simulate satellite threat detection and re-route
```json
{
  "location": [50, 50],
  "start": [0, 0],
  "goal": [99, 99]
}
```

### 🎨 Design Specifications

- **Primary Color**: Navy Blue (#001f3f)
- **Accent Color**: Cyan (#00bfff)
- **Success Indicator**: Green (#00ff00)
- **Alert Color**: Orange (#ff6600)
- **Threat Color**: Red (#ff0000)

### 📊 Performance Metrics

- **Re-routing Time**: < 2 seconds (as per requirements)
- **Grid Resolution**: 100x100 cells
- **Geographic Coverage**: Indian Ocean (8°N-20°N, 68°E-85°E)
- **Simultaneous Threat Tracking**: Unlimited

### 🔐 Deployment Notes

For production deployment:
1. Build React app: `npm run build`
2. Serve static files from Flask
3. Enable HTTPS for secure communication
4. Configure environment variables for API endpoints
5. Set up proper authentication for bridge systems

### 📝 Future Enhancements

- Integration with real satellite feeds (ISRO NavIC)
- AIS (Automatic Identification System) data overlay
- Historical route analysis
- Multi-vessel coordination
- Export routes to ECDIS format

### 👥 Contributors

Developed for Naval Innovathon 2025

---

**Status**: Phase 5 Complete ✅
**Last Updated**: December 24, 2025
