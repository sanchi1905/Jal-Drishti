from flask import Flask, jsonify, request
from flask_cors import CORS
import numpy as np
from src.cost_grid import create_initial_grid, add_static_obstacles, add_tactical_heat
from src.pathfinder import a_star_search
from src.data_fusion import apply_weather_storm, detect_dynamic_threat

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Global grid state
current_grid = None

def initialize_grid():
    """Initialize the tactical cost grid"""
    global current_grid
    rows, cols = 100, 100
    current_grid = create_initial_grid(rows, cols)
    current_grid = add_static_obstacles(current_grid)
    current_grid = add_tactical_heat(current_grid)
    return current_grid

def grid_coords_to_latlon(row, col, grid_shape):
    """
    Convert grid coordinates to lat/lon for display on map.
    Maps grid (0,0) -> (10.0, 60.0) and (99,99) -> (25.0, 75.0)
    Covers Arabian Sea / Indian Ocean region.
    """
    lat_base = 10.0  # Starting Latitude (Bottom)
    lng_base = 60.0  # Starting Longitude (Left)
    lat_scale = 15.0 / grid_shape[0]  # 10°N to 25°N (15 degree range)
    lng_scale = 15.0 / grid_shape[1]  # 60°E to 75°E (15 degree range)
    
    lat = lat_base + (row * lat_scale)
    lon = lng_base + (col * lng_scale)
    return [lat, lon]

@app.route('/api/initialize', methods=['GET'])
def api_initialize():
    """Initialize the tactical grid"""
    grid = initialize_grid()
    return jsonify({
        'status': 'success',
        'message': 'Grid initialized',
        'grid_size': grid.shape
    })

@app.route('/api/route', methods=['POST'])
def api_calculate_route():
    """Calculate optimal route based on risk profile"""
    global current_grid
    
    if current_grid is None:
        current_grid = initialize_grid()
    
    data = request.json
    risk_profile = data.get('risk_profile', 'safety-first')
    start = tuple(data.get('start', [0, 0]))
    goal = tuple(data.get('goal', [99, 99]))
    
    # Create a copy for route calculation
    route_grid = current_grid.copy()
    
    # Apply weather (simulated)
    storm_center = (40, 40)
    route_grid = apply_weather_storm(route_grid, storm_center, 15, 15)
    
    # Apply risk profile modifications
    if risk_profile == 'fuel-efficient':
        # Minimize distance, accept higher risk
        route_grid = route_grid * 0.7
    elif risk_profile == 'stealth':
        # Avoid high-traffic areas (increase cost of certain zones)
        route_grid[40:60, 40:60] += 10
    
    # Calculate path
    path = a_star_search(route_grid, start, goal)
    
    if path:
        # Convert to lat/lon coordinates
        path_latlon = [grid_coords_to_latlon(r, c, route_grid.shape) for r, c in path]
        
        return jsonify({
            'status': 'success',
            'path': path_latlon,
            'waypoints': len(path),
            'risk_profile': risk_profile,
            'threats': [
                {
                    'position': grid_coords_to_latlon(35, 45, route_grid.shape),
                    'type': 'Rogue Vessel',
                    'severity': 'high'
                },
                {
                    'position': grid_coords_to_latlon(60, 70, route_grid.shape),
                    'type': 'Piracy Zone',
                    'severity': 'medium'
                }
            ],
            'storms': [
                {
                    'position': grid_coords_to_latlon(40, 40, route_grid.shape),
                    'radius': 50000,
                    'intensity': 'Sea State 6'
                }
            ]
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'No path found'
        }), 404

@app.route('/api/threat/detect', methods=['POST'])
def api_detect_threat():
    """Simulate satellite threat detection and re-routing"""
    global current_grid
    
    data = request.json
    threat_location = tuple(data.get('location', [50, 50]))
    
    # Update grid with new threat
    current_grid = detect_dynamic_threat(current_grid, threat_location, 8, 20)
    
    # Recalculate route
    start = tuple(data.get('start', [0, 0]))
    goal = tuple(data.get('goal', [99, 99]))
    path = a_star_search(current_grid, start, goal)
    
    if path:
        path_latlon = [grid_coords_to_latlon(r, c, current_grid.shape) for r, c in path]
        return jsonify({
            'status': 'success',
            'message': 'Threat detected, route recalculated',
            'new_path': path_latlon,
            'threat': {
                'position': grid_coords_to_latlon(*threat_location, current_grid.shape),
                'type': 'Satellite Detected Threat',
                'severity': 'high'
            }
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'Unable to find alternate route'
        }), 404

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'operational',
        'service': 'Jal-Drishti Backend API',
        'version': '1.0.0'
    })

if __name__ == '__main__':
    print("🚢 Jal-Drishti Backend API Starting...")
    print("📍 API will be available at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
