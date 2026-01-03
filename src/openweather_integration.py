"""
OpenWeatherMap Integration for Jal-Drishti
Fetches real-time marine weather: wind speed, wave height, temperature
"""
import numpy as np
import requests
from scipy.ndimage import zoom

# Get your free API key at: https://openweathermap.org/api
OPENWEATHER_API_KEY = "YOUR_API_KEY_HERE"  # Replace with actual key

def get_openweather_marine_data(lat_range=(10, 25), lon_range=(60, 75), grid_points=10):
    """
    Fetch marine weather data from OpenWeatherMap API.
    Returns wind speed and wave data for route cost calculation.
    """
    lats = np.linspace(lat_range[0], lat_range[1], grid_points)
    lons = np.linspace(lon_range[0], lon_range[1], grid_points)
    
    wind_grid = np.zeros((grid_points, grid_points))
    wave_grid = np.zeros((grid_points, grid_points))
    
    for i, lat in enumerate(lats):
        for j, lon in enumerate(lons):
            try:
                # Current weather API
                url = (
                    f"https://api.openweathermap.org/data/2.5/weather"
                    f"?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=metric"
                )
                
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                data = response.json()
                
                # Extract wind speed (m/s)
                wind_speed = data.get('wind', {}).get('speed', 0)
                wind_grid[i, j] = wind_speed
                
                # OpenWeather doesn't provide waves in free tier
                # Estimate wave height from wind speed (rough approximation)
                wave_grid[i, j] = wind_speed * 0.15  # Very rough estimate
                
            except Exception as e:
                print(f"Warning: Could not fetch weather for ({lat:.2f}, {lon:.2f}): {e}")
                wind_grid[i, j] = 5.0  # Default moderate wind
                wave_grid[i, j] = 0.75  # Default small waves
    
    print(f"✓ OpenWeatherMap: Avg wind {np.mean(wind_grid):.1f} m/s, avg waves {np.mean(wave_grid):.2f} m")
    
    return {
        'wind_speed': wind_grid,
        'wave_height': wave_grid,
        'combined_hazard': wind_grid * 0.5 + wave_grid * 3.0  # Weight waves more heavily
    }


def apply_openweather_to_grid(grid, weather_data, intensity_multiplier=5):
    """
    Apply OpenWeatherMap data to the cost grid.
    Higher winds/waves = higher navigation cost.
    """
    if weather_data is None:
        print("⚠️ No OpenWeather data available.")
        return grid
    
    combined_hazard = weather_data['combined_hazard']
    
    # Upscale to match grid size (300x300)
    zoom_factor = grid.shape[0] / combined_hazard.shape[0]
    upscaled_hazard = zoom(combined_hazard, zoom_factor, order=1)
    
    grid = grid.astype(np.float32)
    grid += (upscaled_hazard * intensity_multiplier)
    
    print("✓ Applied OpenWeatherMap data to navigation grid.")
    return grid
