# Jal-Drishti: AI-Powered Maritime Route Optimization

Jal-Drishti is an AI-powered tactical navigation system designed to provide optimal, real-time maritime route planning. It leverages the A* pathfinding algorithm, realistic route smoothing, and a dynamic cost grid to help naval commanders make informed decisions, balancing safety, efficiency, and mission objectives in the Arabian Sea.

![Jal-Drishti Dashboard](./jal-drishti-dashboard/src/logo-jaldrishti.png)

---

## ✨ Key Features

- **Intelligent A* Pathfinding**: Core routing engine uses the A* algorithm with a proper Euclidean distance heuristic, ensuring mathematically optimal paths on open water.
- **Three Tactical Risk Profiles**:
    - **Safety-First**: Prioritizes avoiding all known and simulated threats.
    - **Fuel-Efficient**: Finds a shorter, more cost-effective route, accepting some calculated risk.
    - **Stealth**: Avoids high-traffic zones and other detection risks.
- **Realistic Route Smoothing**: Raw A* output is processed using **Catmull-Rom splines** to generate smooth, navigable curves that reflect actual ship movement.
- **Interactive Tactical Dashboard**: A React and Leaflet-based UI provides a night-mode-themed command interface for visualizing routes, threats, and key performance metrics.
- **Simulated Real-Time Rerouting**: The system can simulate a new threat and demonstrate its ability to calculate a new optimal route in under a second.
- **Route Comparison**: Instantly compare all three risk profiles on the map, with side-by-side analysis of distance, cost, and time.

---

## 🔧 Technical Deep Dive: The Journey to Realistic Routing

This project evolved significantly to overcome common issues in pathfinding simulations. These improvements demonstrate a deep understanding of the problem domain.

1.  **From Manhattan to Euclidean Heuristic**: We initially used a Manhattan distance heuristic, which produced suboptimal zigzag routes because it doesn't account for diagonal movement. We corrected this by implementing a **Euclidean distance** heuristic, which is correct for calculating the shortest path in any direction across open water.

2.  **Higher Resolution Grid**: The initial 100x100 grid (16.7km per cell) was too coarse for accurate navigation. The grid was upgraded to **300x300** (5.5km per cell), providing 3x better resolution and more precise routes.

3.  **Realistic Obstacle Mapping**: Instead of random placeholders, obstacles were updated to represent the real coastlines of the Arabian Sea (India, Pakistan, Oman), ensuring routes realistically navigate around landmasses.

4.  **From Zigzags to Smooth Curves**: A* naturally produces jagged, cell-by-cell paths. To fix this, we implemented a `route_smoother.py` module that applies **Catmull-Rom splines** to the A* waypoints, producing the kind of smooth, realistic curves a real vessel would follow.

---

## ⚙️ System Architecture

The project is composed of three main parts:

```
Project Jal-Drishti/
├── src/                    # Core Python pathfinding engine
│   ├── cost_grid.py        # Grid & obstacle generation
│   ├── pathfinder.py       # A* algorithm implementation
│   ├── route_smoother.py   # Catmull-Rom spline smoothing
│   └── data_fusion.py      # Simulated threat/weather data
├── api/                    # Flask REST API
│   └── app.py              # API endpoints to control the backend
└── jal-drishti-dashboard/  # React Frontend
    └── src/
        └── App.js          # Main dashboard UI component
```

---

## 🚀 How to Run the Project

#### Prerequisites
- Node.js 16+ and npm
- Python 3.11+
- Git

#### 1. Start the Backend API

```bash
# Navigate to the project root
cd "Project Jal-Drishti"

# Activate Python virtual environment
# On Windows
.venv\Scripts\activate
# On macOS/Linux
# source .venv/bin/activate

# Install Python dependencies
cd api
pip install -r requirements.txt

# Start the Flask server
python app.py
```
The backend will now be running at `http://localhost:5000`.

#### 2. Start the Frontend Dashboard

Open a **new terminal**:
```bash
# Navigate to the dashboard directory
cd "Project Jal-Drishti\jal-drishti-dashboard"

# Install Node.js dependencies
npm install

# Start the React development server
npm start
```
The dashboard will automatically open in your browser at `http://localhost:3000`.

---

## 🔌 API Endpoints

The Flask API exposes several endpoints to control the pathfinding engine.

- `GET /api/health`: Health check for the backend service.
- `POST /api/route`: The main endpoint to calculate a route.
    - **Body**: `{ "risk_profile": "safety-first", "start": [0, 0], "goal": [299, 299] }`
- `POST /api/compare`: Calculates and returns all three route profiles at once.
- `POST /api/threat/detect`: Simulates a new threat and returns a new rerouted path.

---

## 🔮 Future Work & Current Limitations

This project currently uses **simulated data** for demonstration purposes. The architecture is ready for the following future enhancements:

- **Real-Time Data Integration**:
  - **Weather**: Integrate a live weather source like the OpenWeatherMap Marine API.
  - **Vessel Traffic**: Incorporate AIS data from sources like MarineTraffic.
  - **Satellite Feeds**: Use NASA FIRMS for fire/thermal anomaly detection.
- **Advanced Mapping Data**:
  - **Coastlines**: Load real coastline data from GeoJSON or Shapefiles instead of approximating them.
  - **Bathymetry**: Integrate ocean depth data (e.g., from GEBCO) to add shallow water avoidance as a cost factor.
- **Advanced AI**:
  - Implement ML models to predict future threat locations based on historical data.
  - Use reinforcement learning to train routing models based on operational feedback.