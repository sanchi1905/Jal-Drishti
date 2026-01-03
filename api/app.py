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
from src.data_fusion import apply_live_weather, get_live_weather_data, detect_dynamic_threat
from src.route_smoother import smooth_route

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Global grid state - UPGRADED TO 300x300
current_grid = None
weather_data_cache = None
weather_data_timestamp = 0

def initialize_grid():
    """Initialize the tactical cost grid - UPGRADED to 300x300 for accuracy"""
    global current_grid
    rows, cols = 300, 300  # 5km per cell resolution
    current_grid = create_initial_grid(rows, cols)
    current_grid = add_static_obstacles(current_grid)
    current_grid = add_tactical_heat(current_grid)
    return current_grid

def get_cached_weather_data():
    """Fetch weather data, with caching to avoid excessive API calls."""
    global weather_data_cache, weather_data_timestamp
    
    # Cache for 10 minutes
    if time.time() - weather_data_timestamp > 600:
        weather_data_cache = get_live_weather_data()
        weather_data_timestamp = time.time()
    
    return weather_data_cache

def grid_coords_to_latlon(row, col, grid_shape):
    """
    Convert grid coordinates to lat/lon for display on map.
    Maps grid (0,0) -> (10.0, 60.0) and (299,299) -> (25.0, 75.0)
    Covers Arabian Sea / Indian Ocean region.
    """
    lat_base = 10.0
    lon_base = 60.0
    lat_range = 15.0
    lon_range = 15.0
    
    lat = lat_base + (row / grid_shape[0]) * lat_range
    lon = lon_base + (col / grid_shape[1]) * lon_range
    return [lat, lon]

def latLonToGrid(latlon):
    """
    Convert lat/lon coordinates to grid coordinates.
    Inverse of grid_coords_to_latlon.
    """
    lat_base = 10.0
    lon_base = 60.0
    lat_range = 15.0
    lon_range = 15.0
    grid_size = 300
    
    lat, lon = latlon
    row = int(((lat - lat_base) / lat_range) * grid_size)
    col = int(((lon - lon_base) / lon_range) * grid_size)
    
    # Clamp to grid bounds
    row = max(0, min(row, grid_size - 1))
    col = max(0, min(col, grid_size - 1))
    
    return (row, col)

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
    """Calculate optimal route based on risk profile - NOW WITH LIVE WEATHER"""
    global current_grid
    
    start_time = time.time()
    
    if current_grid is None:
        current_grid = initialize_grid()
    
    data = request.json
    risk_profile = data.get('risk_profile', 'safety-first')
    # Default route: Mumbai to Muscat (Arabian Sea) - in water
    start = tuple(data.get('start', [60, 80]))  # ~14°N, 64°E (off Mumbai coast)
    goal = tuple(data.get('goal', [240, 180]))  # ~22°N, 69°E (near Muscat)
    
    # Create a copy for route calculation
    route_grid = current_grid.copy()
    
    # Fetch and apply live weather data
    weather_data = get_cached_weather_data()
    route_grid = apply_live_weather(route_grid, weather_data)
    
    # Apply risk profile modifications
    if risk_profile == 'fuel-efficient':
        route_grid = route_grid * 0.7
    elif risk_profile == 'stealth':
        route_grid[120:180, 120:180] += 10
    
    # Calculate path using improved A*
    path = a_star_search(route_grid, start, goal)
    
    calc_time = (time.time() - start_time) * 1000
    
    if path:
        path_latlon_smooth = smooth_route(
            path, grid_coords_to_latlon, route_grid.shape,
            downsample_factor=8, interpolation_points=6
        )
        path_latlon_raw = [grid_coords_to_latlon(r, c, route_grid.shape) for r, c in path]
        
        distance_nm = calculate_route_distance(path_latlon_smooth)
        fuel_cost = calculate_fuel_cost(distance_nm, risk_profile)
        
        # Find heaviest storm spot for visualization
        storms_for_display = []
        if weather_data is not None:
            max_wave_idx = np.unravel_index(np.argmax(weather_data), weather_data.shape)
            # Convert 10x10 grid index to 300x300 grid index
            storm_center_row = int(max_wave_idx[0] * 30)
            storm_center_col = int(max_wave_idx[1] * 30)
            storms_for_display.append({
                'position': grid_coords_to_latlon(storm_center_row, storm_center_col, route_grid.shape),
                'radius': 50000,
                'intensity': f'{weather_data.max()}m waves'
            })

        return jsonify({
            'status': 'success',
            'path': path_latlon_smooth,
            'path_raw': path_latlon_raw[:50],
            'waypoints': len(path_latlon_smooth),
            'risk_profile': risk_profile,
            'calc_time_ms': round(calc_time, 2),
            'distance_nm': round(distance_nm, 2),
            'fuel_cost_inr': round(fuel_cost, 2),
            'estimated_time_hours': round(distance_nm / 18, 1),
            'grid_resolution': f'{route_grid.shape[0]}x{route_grid.shape[1]}',
            'improvements': 'Live Weather + Euclidean A* + Route Smoothing',
            'threats': [
                {'position': grid_coords_to_latlon(105, 135, route_grid.shape), 'type': 'Rogue Vessel', 'severity': 'high'},
                {'position': grid_coords_to_latlon(180, 210, route_grid.shape), 'type': 'Piracy Zone', 'severity': 'medium'}
            ],
            'storms': storms_for_display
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
    threat_location = tuple(data.get('location', [150, 150]))
    
    current_grid = detect_dynamic_threat(current_grid, threat_location, 24, 20)
    
    start = tuple(data.get('start', [0, 0]))
    goal = tuple(data.get('goal', [299, 299]))
    
    # Recalculate route using the modified main grid
    route_grid = current_grid.copy()
    weather_data = get_cached_weather_data()
    route_grid = apply_live_weather(route_grid, weather_data)
    
    path = a_star_search(route_grid, start, goal)
    
    if path:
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

@app.route('/api/route/custom', methods=['POST'])
def api_calculate_custom_route():
    """Calculate optimal route based on custom start and goal"""
    global current_grid
    
    start_time = time.time()
    
    if current_grid is None:
        current_grid = initialize_grid()
    
    data = request.json
    start_latlon = data.get('start')
    goal_latlon = data.get('goal')
    
    start = latLonToGrid(start_latlon)
    goal = latLonToGrid(goal_latlon)
    
    # Create a copy for route calculation
    route_grid = current_grid.copy()
    
    # Fetch and apply live weather data
    weather_data = get_cached_weather_data()
    route_grid = apply_live_weather(route_grid, weather_data)
    
    # Calculate path using improved A*
    path = a_star_search(route_grid, start, goal)
    
    calc_time = (time.time() - start_time) * 1000
    
    if path:
        path_latlon_smooth = smooth_route(
            path, grid_coords_to_latlon, route_grid.shape,
            downsample_factor=8, interpolation_points=6
        )
        path_latlon_raw = [grid_coords_to_latlon(r, c, route_grid.shape) for r, c in path]
        
        distance_nm = calculate_route_distance(path_latlon_smooth)
        fuel_cost = calculate_fuel_cost(distance_nm, 'safety-first') # Assuming default profile for custom routes
        
        # Find heaviest storm spot for visualization
        storms_for_display = []
        if weather_data is not None:
            max_wave_idx = np.unravel_index(np.argmax(weather_data), weather_data.shape)
            # Convert 10x10 grid index to 300x300 grid index
            storm_center_row = int(max_wave_idx[0] * 30)
            storm_center_col = int(max_wave_idx[1] * 30)
            storms_for_display.append({
                'position': grid_coords_to_latlon(storm_center_row, storm_center_col, route_grid.shape),
                'radius': 50000,
                'intensity': f'{weather_data.max()}m waves'
            })

        return jsonify({
            'status': 'success',
            'path': path_latlon_smooth,
            'path_raw': path_latlon_raw[:50],
            'waypoints': len(path_latlon_smooth),
            'risk_profile': 'custom',
            'calc_time_ms': round(calc_time, 2),
            'distance_nm': round(distance_nm, 2),
            'fuel_cost_inr': round(fuel_cost, 2),
            'estimated_time_hours': round(distance_nm / 18, 1),
            'grid_resolution': f'{route_grid.shape[0]}x{route_grid.shape[1]}',
            'improvements': 'Live Weather + Euclidean A* + Route Smoothing',
            'threats': [
                {'position': grid_coords_to_latlon(105, 135, route_grid.shape), 'type': 'Rogue Vessel', 'severity': 'high'},
                {'position': grid_coords_to_latlon(180, 210, route_grid.shape), 'type': 'Piracy Zone', 'severity': 'medium'}
            ],
            'storms': storms_for_display
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'No path found',
            'calc_time_ms': round(calc_time, 2)
        }), 404

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'operational',
        'service': 'Jal-Drishti Backend API',
        'version': '1.1.0-live-weather'
    })

@app.route('/api/route/compare', methods=['POST'])
def api_compare_routes():
    """Compare all three risk profiles - NOW WITH LIVE WEATHER"""
    global current_grid
    
    if current_grid is None:
        current_grid = initialize_grid()
    
    data = request.json
    start = tuple(data.get('start', [0, 0]))
    goal = tuple(data.get('goal', [299, 299]))
    
    profiles = ['fuel-efficient', 'safety-first', 'stealth']
    comparison = []
    
    weather_data = get_cached_weather_data()
    
    for profile in profiles:
        start_time = time.time()
        route_grid = current_grid.copy()
        route_grid = apply_live_weather(route_grid, weather_data)
        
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
        'improvements': 'Live Weather + Euclidean A* + 300x300 Grid'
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
    print("✨ Now with live weather integration!")
    print("📍 API will be available at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
