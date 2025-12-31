import numpy as np
import matplotlib.pyplot as plt
from src.pathfinder import a_star_search

def create_initial_grid(rows: int, cols: int):
    """
    Initializes a basic grid with a uniform cost of 1 (clear water).
    UPDATED: Now supports higher resolution grids (300x300)
    """
    # 1.0 represents the base "cost" of moving 1 unit
    return np.ones((rows, cols))

def add_static_obstacles(grid: np.ndarray):
    """
    REALISTIC Arabian Sea obstacles based on actual geography.
    Covers: Indian west coast, Pakistan, UAE/Oman, Sri Lanka
    Grid mapping: (0,0) = 10°N,60°E to (299,299) = 25°N,75°E
    """
    rows, cols = grid.shape
    
    # INDIAN WEST COAST (Gujarat to Kerala)
    # Approximate coastline from 10°N to 25°N along 72-77°E
    indian_coast_lon_start = int((72 - 60) / 15 * cols)  # ~160
    indian_coast_lon_end = int((77 - 60) / 15 * cols)    # ~226
    
    # Gujarat coast (22-25°N)
    grid[int((22-10)/15*rows):rows, indian_coast_lon_start:] = 999
    
    # Maharashtra-Goa coast (15-22°N)
    grid[int((15-10)/15*rows):int((22-10)/15*rows), int((73-60)/15*cols):] = 999
    
    # Kerala-Karnataka coast (10-15°N)
    grid[0:int((15-10)/15*rows), int((74-60)/15*cols):] = 999
    
    # PAKISTAN COAST (Karachi region: 24-25°N, 66-68°E)
    pak_lat_start = int((24-10)/15*rows)
    pak_lat_end = rows
    pak_lon_start = int((66-60)/15*cols)
    pak_lon_end = int((68-60)/15*cols)
    grid[pak_lat_start:pak_lat_end, pak_lon_start:pak_lon_end] = 999
    
    # UAE/OMAN COAST (22-25°N, 54-60°E)
    uae_lat_start = int((22-10)/15*rows)
    uae_lon_start = 0
    uae_lon_end = int((60-60)/15*cols)  # Left edge
    grid[uae_lat_start:, uae_lon_start:max(1, uae_lon_end)] = 999
    
    # SRI LANKA (6-10°N, 79.5-82°E) - Partially visible
    # Only northern tip visible in our grid
    sri_lanka_lon = int((80-60)/15*cols)
    if sri_lanka_lon < cols:
        grid[0:int((10-10)/15*rows)+10, sri_lanka_lon:min(cols, sri_lanka_lon+30)] = 999
    
    # SHALLOW WATER ZONES (higher cost, not impassable)
    # Gulf of Kutch (23°N, 69°E)
    kutch_r = int((23-10)/15*rows)
    kutch_c = int((69-60)/15*cols)
    grid[max(0,kutch_r-10):min(rows,kutch_r+10), max(0,kutch_c-10):min(cols,kutch_c+10)] += 5
    
    return grid

def add_tactical_heat(grid: np.ndarray):
    """
    Adds higher costs for tactical risk zones (e.g., piracy or high-traffic areas).
    """
    # A 'Medium Risk' zone adds extra cost to the pathfinding
    grid[10:30, 60:80] += 5  # Moderate risk area
    return grid

if __name__ == "__main__":
    # EXECUTION - UPGRADED TO 300x300 for better accuracy
    rows, cols = 300, 300
    jal_drishti_grid = create_initial_grid(rows, cols)
    jal_drishti_grid = add_static_obstacles(jal_drishti_grid)
    jal_drishti_grid = add_tactical_heat(jal_drishti_grid)

    # PATHFINDING
    start = (0, 0)
    goal = (299, 299)
    path = a_star_search(jal_drishti_grid, start, goal)

    # VISUALIZATION
    if path:
        # Convert path to X and Y coordinates for plotting
        path_y, path_x = zip(*path)
        
        plt.figure(figsize=(8, 6))  # type: ignore
        plt.imshow(jal_drishti_grid, cmap='viridis', origin='lower')  # type: ignore
        # Plot the path in red or white so it stands out
        plt.plot(path_x, path_y, color='white', linewidth=2, label='AI Optimal Route')  # type: ignore
        plt.scatter([start[1], goal[1]], [start[0], goal[0]], color='red', marker='*', s=100)  # type: ignore # Mark Start/End
        plt.title("Jal-Drishti: Final Pathfinding Result")  # type: ignore
        plt.legend()  # type: ignore
        plt.show()  # type: ignore
    else:
        print("No path found! The goal might be surrounded by land (Yellow).")
