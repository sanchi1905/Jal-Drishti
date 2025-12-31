from flask import Flask, jsonify, request
from flask_cors import CORS
import numpy as np
import sys
import os
import time

# Add parent directory to path to import from src/
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.cost_grid import create_initial_grid, add_static_obstacles, add_tactical_heat
from src.pathfinder import a_star_search
from src.data_fusion import apply_weather_storm, detect_dynamic_threat
from src.route_smoother import smooth_route

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Global grid state - UPGRADED TO 300x300
current_grid = None

def initialize_grid():
    """Initialize the tactical cost grid - UPGRADED to 300x300 for accuracy"""
    global current_grid
    rows, cols = 300, 300  # 5km per cell resolution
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

def calculate_route_distance(path_latlon):
    """Calculate total route distance in nautical miles using Haversine formula"""
    from math import radians, sin, cos, sqrt, atan2
    
    total_distance = 0
    for i in range(len(path_latlon) - 1):
        lat1, lon1 = radians(path_latlon[i][0]), radians(path_latlon[i][1])
        lat2, lon2 = radians(path_latlon[i+1][0]), radians(path_latlon[i+1][1])
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        # Earth radius in nautical miles (3440.065 NM)
        distance = 3440.065 * c
        total_distance += distance
    
    return total_distance

def calculate_fuel_cost(distance_nm, risk_profile):
    """Calculate estimated fuel cost in INR"""
    # Average fuel consumption: 0.3 tons per NM for destroyer-class vessel
    # Marine fuel oil cost: ~₹60,000 per ton (approximate)
    base_fuel_per_nm = 0.3
    fuel_price_per_ton = 60000
    
    # Adjust based on risk profile
    if risk_profile == 'fuel-efficient':
        multiplier = 0.85  # 15% savings
    elif risk_profile == 'stealth':
        multiplier = 1.1   # 10% increase due to slower speeds
    else:  # safety-first
        multiplier = 1.0
    
    fuel_tons = distance_nm * base_fuel_per_nm * multiplier
    return fuel_tons * fuel_price_per_ton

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
    """Calculate optimal route based on risk profile - NOW WITH SMOOTH PATHS"""
    global current_grid
    
    start_time = time.time()
    
    if current_grid is None:
        current_grid = initialize_grid()
    
    data = request.json
    risk_profile = data.get('risk_profile', 'safety-first')
    start = tuple(data.get('start', [0, 0]))
    goal = tuple(data.get('goal', [299, 299]))  # Updated for 300x300 grid
    
    # Create a copy for route calculation
    route_grid = current_grid.copy()
    
    # Apply weather (simulated)
    storm_center = (120, 120)  # Scaled for 300x300 grid
    route_grid = apply_weather_storm(route_grid, storm_center, 45, 15)  # Scaled radius
    
    # Apply risk profile modifications
    if risk_profile == 'fuel-efficient':
        # Minimize distance, accept higher risk
        route_grid = route_grid * 0.7
    elif risk_profile == 'stealth':
        # Avoid high-traffic areas (increase cost of certain zones)
        route_grid[120:180, 120:180] += 10  # Scaled for 300x300
    
    # Calculate path using improved A*
    path = a_star_search(route_grid, start, goal)
    
    calc_time = (time.time() - start_time) * 1000  # Convert to milliseconds
    
    if path:
        # Apply route smoothing for realistic maritime paths
        path_latlon_smooth = smooth_route(
            path, 
            grid_coords_to_latlon, 
            route_grid.shape,
            downsample_factor=8,  # Take every 8th point
            interpolation_points=6  # Smooth interpolation
        )
        
        # Also keep raw path for comparison
        path_latlon_raw = [grid_coords_to_latlon(r, c, route_grid.shape) for r, c in path]
        
        # Calculate route distance (simplified Haversine)
        distance_nm = calculate_route_distance(path_latlon_smooth)
        fuel_cost = calculate_fuel_cost(distance_nm, risk_profile)
        
        return jsonify({
            'status': 'success',
            'path': path_latlon_smooth,  # SMOOTHED path for display
            'path_raw': path_latlon_raw[:50],  # Raw A* path (limited for performance)
            'waypoints': len(path_latlon_smooth),
            'risk_profile': risk_profile,
            'calc_time_ms': round(calc_time, 2),
            'distance_nm': round(distance_nm, 2),
            'fuel_cost_inr': round(fuel_cost, 2),
            'estimated_time_hours': round(distance_nm / 18, 1),  # Assuming 18 knots average
            'grid_resolution': f'{route_grid.shape[0]}x{route_grid.shape[1]}',
            'improvements': 'Euclidean heuristic + Route smoothing + Realistic obstacles',
            'threats': [
                {
                    'position': grid_coords_to_latlon(105, 135, route_grid.shape),
                    'type': 'Rogue Vessel',
                    'severity': 'high'
                },
                {
                    'position': grid_coords_to_latlon(180, 210, route_grid.shape),
                    'type': 'Piracy Zone',
                    'severity': 'medium'
                }
            ],
            'storms': [
                {
                    'position': grid_coords_to_latlon(120, 120, route_grid.shape),
                    'radius': 50000,
                    'intensity': 'Sea State 6'
                }
            ]
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'No path found',
            'calc_time_ms': round(calc_time, 2)
        }), 404

@app.route('/api/threat/detect', methods=['POST'])
def api_detect_threat():
    """Simulate satellite threat detection and re-routing"""
    global current_grid
    
    data = request.json
    threat_location = tuple(data.get('location', [150, 150]))  # Scaled for 300x300
    
    # Update grid with new threat
    current_grid = detect_dynamic_threat(current_grid, threat_location, 24, 20)  # Scaled radius
    
    # Recalculate route
    start = tuple(data.get('start', [0, 0]))
    goal = tuple(data.get('goal', [299, 299]))
    path = a_star_search(current_grid, start, goal)
    
    if path:
        # Apply smoothing
        path_latlon = smooth_route(path, grid_coords_to_latlon, current_grid.shape)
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

@app.route('/api/route/compare', methods=['POST'])
def api_compare_routes():
    """Compare all three risk profiles - WITH IMPROVEMENTS"""
    global current_grid
    
    if current_grid is None:
        current_grid = initialize_grid()
    
    data = request.json
    start = tuple(data.get('start', [0, 0]))
    goal = tuple(data.get('goal', [299, 299]))
    
    profiles = ['fuel-efficient', 'safety-first', 'stealth']
    comparison = []
    
    for profile in profiles:
        start_time = time.time()
        route_grid = current_grid.copy()
        route_grid = apply_weather_storm(route_grid, (120, 120), 45, 15)
        
        if profile == 'fuel-efficient':
            route_grid = route_grid * 0.7
        elif profile == 'stealth':
            route_grid[120:180, 120:180] += 10
        
        path = a_star_search(route_grid, start, goal)
        calc_time = (time.time() - start_time) * 1000
        
        if path:
            path_latlon = smooth_route(path, grid_coords_to_latlon, route_grid.shape)
            distance_nm = calculate_route_distance(path_latlon)
            fuel_cost = calculate_fuel_cost(distance_nm, profile)
            
            comparison.append({
                'profile': profile,
                'path': path_latlon,
                'waypoints': len(path_latlon),
                'distance_nm': round(distance_nm, 2),
                'fuel_cost_inr': round(fuel_cost, 2),
                'estimated_time_hours': round(distance_nm / 18, 1),
                'calc_time_ms': round(calc_time, 2)
            })
    
    return jsonify({
        'status': 'success',
        'routes': comparison,
        'improvements': 'Euclidean A* + Route Smoothing + 300x300 Grid'
    })

@app.route('/api/route/export', methods=['POST'])
def api_export_route():
    """Export route in various formats"""
    data = request.json
    path = data.get('path', [])
    format_type = data.get('format', 'gpx')
    
    if format_type == 'gpx':
        gpx_data = generate_gpx(path)
        return jsonify({'status': 'success', 'data': gpx_data, 'filename': 'jal_drishti_route.gpx'})
    elif format_type == 'csv':
        csv_data = generate_csv(path)
        return jsonify({'status': 'success', 'data': csv_data, 'filename': 'jal_drishti_route.csv'})
    elif format_type == 'kml':
        kml_data = generate_kml(path)
        return jsonify({'status': 'success', 'data': kml_data, 'filename': 'jal_drishti_route.kml'})
    else:
        return jsonify({'status': 'error', 'message': 'Unsupported format'}), 400

def generate_gpx(path):
    """Generate GPX XML format"""
    gpx = '<?xml version="1.0" encoding="UTF-8"?>\n'
    gpx += '<gpx version="1.1" creator="Jal-Drishti">\n'
    gpx += '  <rte>\n'
    gpx += '    <name>Jal-Drishti Optimal Route</name>\n'
    for i, point in enumerate(path):
        gpx += f'    <rtept lat="{point[0]}" lon="{point[1]}">\n'
        gpx += f'      <name>WP{i+1}</name>\n'
        gpx += '    </rtept>\n'
    gpx += '  </rte>\n'
    gpx += '</gpx>'
    return gpx

def generate_csv(path):
    """Generate CSV format"""
    csv = 'Waypoint,Latitude,Longitude\n'
    for i, point in enumerate(path):
        csv += f'{i+1},{point[0]},{point[1]}\n'
    return csv

def generate_kml(path):
    """Generate KML format for Google Earth"""
    kml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    kml += '<kml xmlns="http://www.opengis.net/kml/2.2">\n'
    kml += '  <Document>\n'
    kml += '    <name>Jal-Drishti Route</name>\n'
    kml += '    <Placemark>\n'
    kml += '      <name>Optimal Naval Route</name>\n'
    kml += '      <LineString>\n'
    kml += '        <coordinates>\n'
    for point in path:
        kml += f'          {point[1]},{point[0]},0\n'
    kml += '        </coordinates>\n'
    kml += '      </LineString>\n'
    kml += '    </Placemark>\n'
    kml += '  </Document>\n'
    kml += '</kml>'
    return kml

if __name__ == '__main__':
    print("🚢 Jal-Drishti Backend API Starting...")
    print("📍 API will be available at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
