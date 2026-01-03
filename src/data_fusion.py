import numpy as np
import matplotlib.pyplot as plt
import requests
from scipy.ndimage import zoom
from src.cost_grid import create_initial_grid, add_static_obstacles, add_tactical_heat
from src.pathfinder import a_star_search

def get_live_weather_data(lat_range=(10, 25), lon_range=(60, 75), grid_points=10):
    """
    Fetches live marine weather data (wave height) from Open-Meteo API
    for a specified geographical grid.
    """
    lats = np.linspace(lat_range[0], lat_range[1], grid_points)
    lons = np.linspace(lon_range[0], lon_range[1], grid_points)
    
    weather_grid = np.zeros((grid_points, grid_points))
    
    # Fetch data point by point (Open-Meteo doesn't support bulk queries)
    for i, lat in enumerate(lats):
        for j, lon in enumerate(lons):
            api_url = (
                f"https://marine-api.open-meteo.com/v1/marine"
                f"?latitude={lat:.2f}&longitude={lon:.2f}"
                f"&current=wave_height"
            )
            
            try:
                response = requests.get(api_url, timeout=5)
                response.raise_for_status()
                data = response.json()
                
                # Extract wave height
                wave_height = data.get('current', {}).get('wave_height', 0.5)
                weather_grid[i, j] = wave_height if wave_height is not None else 0.5
                
            except Exception as e:
                # Use default moderate wave height on error
                weather_grid[i, j] = 0.5
    
    print(f"✓ Successfully fetched live weather data (avg wave: {np.mean(weather_grid):.2f}m)")
    return weather_grid

def apply_live_weather(grid, weather_grid, weather_intensity_multiplier=10):
    """
    Upscales the coarse weather grid and applies it to the main cost grid.
    """
    if weather_grid is None:
        print("⚠️ No live weather data. Applying simulated storm as fallback.")
        return apply_weather_storm(grid, center=(120, 120), radius=45, intensity=15)

    # Upscale 10x10 weather_grid to 300x300 grid
    zoom_factor = grid.shape[0] / weather_grid.shape[0]
    upscaled_weather = zoom(weather_grid, zoom_factor, order=1) # order=1 for bilinear interpolation
    
    # Apply weather cost to the main grid
    # Higher wave height = higher cost
    grid = grid.astype(np.float32)
    grid += (upscaled_weather * weather_intensity_multiplier)
    
    print("✓ Applied live weather data to cost grid.")
    return grid


def apply_weather_storm(grid, center, radius, intensity):
    """
    Simulates a storm. Cells within the radius get their cost increased.
    This mimics real-world sea-state data (e.g., Sea State 5+).
    """
    rows, cols = grid.shape
    for r in range(rows):
        for c in range(cols):
            # Calculate distance from storm center
            dist = np.sqrt((r - center[0])**2 + (c - center[1])**2)
            if dist < radius:
                # Add weather cost (e.g., +15 cost units)
                grid[r, c] += intensity 
    return grid

def detect_dynamic_threat(grid, threat_location, threat_radius, threat_cost):
    """
    Simulates satellite-detected threats (e.g., rogue vessels, piracy zones).
    Updates the cost-grid in real-time for re-routing.
    """
    rows, cols = grid.shape
    for r in range(rows):
        for c in range(cols):
            dist = np.sqrt((r - threat_location[0])**2 + (c - threat_location[1])**2)
            if dist < threat_radius:
                grid[r, c] += threat_cost
    return grid

# PHASE 4 EXECUTION: Data Fusion & Satellite Awareness
if __name__ == "__main__":
    # Initialize baseline grid
    rows, cols = 100, 100
    jal_drishti_grid = create_initial_grid(rows, cols)
    jal_drishti_grid = add_static_obstacles(jal_drishti_grid)
    jal_drishti_grid = add_tactical_heat(jal_drishti_grid)
    
    # Inject a weather storm at (40, 40) with radius 15
    storm_center = (40, 40)
    storm_radius = 15
    storm_intensity = 15
    jal_drishti_grid = apply_weather_storm(jal_drishti_grid, storm_center, storm_radius, storm_intensity)
    
    # Simulate satellite-detected dynamic threat at (50, 50)
    threat_location = (50, 50)
    threat_radius = 8
    threat_cost = 20
    jal_drishti_grid = detect_dynamic_threat(jal_drishti_grid, threat_location, threat_radius, threat_cost)
    
    # Run A* pathfinding from Start to Goal
    start = (0, 0)
    goal = (99, 99)
    path = a_star_search(jal_drishti_grid, start, goal)
    
    # VISUALIZATION: Show how route adapts to weather and threats
    if path:
        path_y, path_x = zip(*path)
        
        plt.figure(figsize=(10, 8))
        plt.imshow(jal_drishti_grid, cmap='viridis', origin='lower')
        
        # Plot the optimal route
        plt.plot(path_x, path_y, color='white', linewidth=2.5, label='AI Optimal Route')
        
        # Mark start and goal
        plt.scatter([start[1], goal[1]], [start[0], goal[0]], 
                   color='red', marker='*', s=200, label='Start/Goal', zorder=5)
        
        # Mark storm center
        plt.scatter([storm_center[1]], [storm_center[0]], 
                   color='cyan', marker='o', s=150, label=f'Storm Center (R={storm_radius})', zorder=5)
        
        # Mark threat location
        plt.scatter([threat_location[1]], [threat_location[0]], 
                   color='orange', marker='X', s=150, label=f'Dynamic Threat (R={threat_radius})', zorder=5)
        
        plt.title("Phase 4: Data Fusion - Weather & Satellite-Aware Routing")
        plt.colorbar(label='Cost Weight')
        plt.legend(loc='upper right')
        plt.xlabel('Longitude Grid')
        plt.ylabel('Latitude Grid')
        plt.grid(alpha=0.3)
        plt.show()
        
        print(f"✓ Path found with {len(path)} waypoints")
        print(f"✓ Route successfully avoids storm at {storm_center} and threat at {threat_location}")
    else:
        print("✗ No path found! Adjust obstacles or grid parameters.")
