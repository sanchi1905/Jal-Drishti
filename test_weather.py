"""
Test script to verify weather integration is working
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.data_fusion import get_live_weather_data
import numpy as np

print("=" * 60)
print("🌊 JAL-DRISHTI WEATHER INTEGRATION TEST")
print("=" * 60)
print()

print("📡 Fetching live weather data from Open-Meteo API...")
print("   Region: Arabian Sea (10-25°N, 60-75°E)")
print("   Grid: 10x10 sample points")
print()

weather_data = get_live_weather_data(lat_range=(10, 25), lon_range=(60, 75), grid_points=10)

if weather_data is not None:
    print()
    print("✅ SUCCESS! Weather data retrieved successfully")
    print()
    print(f"📊 Wave Height Statistics:")
    print(f"   Average: {np.mean(weather_data):.2f} meters")
    print(f"   Maximum: {np.max(weather_data):.2f} meters")
    print(f"   Minimum: {np.min(weather_data):.2f} meters")
    print()
    print("🗺️ Weather Grid (Wave Heights in meters):")
    print(weather_data)
    print()
    print("🎯 Integration Status: ACTIVE ✓")
    print("   Your routes will now avoid high-wave areas!")
else:
    print()
    print("❌ FAILED: Could not retrieve weather data")
    print("   Falling back to simulated weather")
    print()
    print("🔍 Troubleshooting:")
    print("   - Check internet connection")
    print("   - Verify Open-Meteo API is accessible")
    print("   - Check firewall settings")

print()
print("=" * 60)
