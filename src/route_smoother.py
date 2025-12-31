"""
Route Smoothing Module for Jal-Drishti
Converts grid-based A* paths into smooth maritime routes using Catmull-Rom splines
"""
import numpy as np
from typing import List, Tuple

def catmull_rom_spline(points: List[Tuple[float, float]], num_interpolated: int = 10) -> List[Tuple[float, float]]:
    """
    Generate smooth curve using Catmull-Rom spline interpolation.
    
    Args:
        points: List of waypoints [(lat, lon), ...]
        num_interpolated: Number of interpolated points between each waypoint
    
    Returns:
        Smoothed path with interpolated points
    """
    if len(points) < 2:
        return points
    
    if len(points) == 2:
        # For just 2 points, return linear interpolation
        return linear_interpolate(points[0], points[1], num_interpolated)
    
    smoothed_path = []
    
    # Add first point
    smoothed_path.append(points[0])
    
    # For each segment, apply Catmull-Rom interpolation
    for i in range(len(points) - 1):
        # Get 4 control points (p0, p1, p2, p3)
        p0 = points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(len(points) - 1, i + 2)]
        
        # Interpolate between p1 and p2
        for t in range(1, num_interpolated + 1):
            t_norm = t / num_interpolated
            point = catmull_rom_point(p0, p1, p2, p3, t_norm)
            smoothed_path.append(point)
    
    return smoothed_path

def catmull_rom_point(p0: Tuple[float, float], p1: Tuple[float, float], 
                      p2: Tuple[float, float], p3: Tuple[float, float], 
                      t: float) -> Tuple[float, float]:
    """
    Calculate single point on Catmull-Rom curve.
    
    Standard Catmull-Rom formula with tension = 0.5
    """
    t2 = t * t
    t3 = t2 * t
    
    # Catmull-Rom basis functions
    lat = 0.5 * (
        (2 * p1[0]) +
        (-p0[0] + p2[0]) * t +
        (2*p0[0] - 5*p1[0] + 4*p2[0] - p3[0]) * t2 +
        (-p0[0] + 3*p1[0] - 3*p2[0] + p3[0]) * t3
    )
    
    lon = 0.5 * (
        (2 * p1[1]) +
        (-p0[1] + p2[1]) * t +
        (2*p0[1] - 5*p1[1] + 4*p2[1] - p3[1]) * t2 +
        (-p0[1] + 3*p1[1] - 3*p2[1] + p3[1]) * t3
    )
    
    return (lat, lon)

def linear_interpolate(p1: Tuple[float, float], p2: Tuple[float, float], 
                       num_points: int) -> List[Tuple[float, float]]:
    """Simple linear interpolation between two points."""
    result = []
    for i in range(num_points + 1):
        t = i / num_points
        lat = p1[0] + t * (p2[0] - p1[0])
        lon = p1[1] + t * (p2[1] - p1[1])
        result.append((lat, lon))
    return result

def smooth_route(grid_path: List[Tuple[int, int]], 
                 grid_to_latlon_func,
                 grid_shape: Tuple[int, int],
                 downsample_factor: int = 5,
                 interpolation_points: int = 8) -> List[List[float]]:
    """
    Convert grid path to smooth maritime route.
    
    Args:
        grid_path: A* path in grid coordinates [(row, col), ...]
        grid_to_latlon_func: Function to convert grid coords to lat/lon
        grid_shape: Shape of the grid (rows, cols)
        downsample_factor: Take every Nth point to reduce waypoints
        interpolation_points: Number of points to interpolate between waypoints
    
    Returns:
        Smooth path as [[lat, lon], ...]
    """
    if not grid_path or len(grid_path) < 2:
        return []
    
    # Convert grid path to lat/lon
    latlon_path = [grid_to_latlon_func(r, c, grid_shape) for r, c in grid_path]
    
    # Downsample to key waypoints (every Nth point + always include start/end)
    key_waypoints = [latlon_path[0]]  # Start
    for i in range(downsample_factor, len(latlon_path) - 1, downsample_factor):
        key_waypoints.append(latlon_path[i])
    key_waypoints.append(latlon_path[-1])  # End
    
    # Apply Catmull-Rom smoothing
    if len(key_waypoints) < 2:
        return [[p[0], p[1]] for p in latlon_path]
    
    smoothed = catmull_rom_spline(
        [(p[0], p[1]) for p in key_waypoints],
        num_interpolated=interpolation_points
    )
    
    # Convert back to [[lat, lon], ...] format
    return [[lat, lon] for lat, lon in smoothed]

def calculate_path_smoothness(path: List[Tuple[float, float]]) -> float:
    """
    Calculate path smoothness metric (lower = smoother).
    Based on cumulative angular changes.
    """
    if len(path) < 3:
        return 0.0
    
    total_angle_change = 0.0
    
    for i in range(1, len(path) - 1):
        # Vectors: (p[i-1] -> p[i]) and (p[i] -> p[i+1])
        v1 = (path[i][0] - path[i-1][0], path[i][1] - path[i-1][1])
        v2 = (path[i+1][0] - path[i][0], path[i+1][1] - path[i][1])
        
        # Calculate angle between vectors
        v1_mag = np.sqrt(v1[0]**2 + v1[1]**2)
        v2_mag = np.sqrt(v2[0]**2 + v2[1]**2)
        
        if v1_mag > 0 and v2_mag > 0:
            cos_angle = (v1[0]*v2[0] + v1[1]*v2[1]) / (v1_mag * v2_mag)
            cos_angle = np.clip(cos_angle, -1.0, 1.0)
            angle = np.arccos(cos_angle)
            total_angle_change += abs(angle)
    
    return total_angle_change
