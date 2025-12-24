import numpy as np
import matplotlib.pyplot as plt
from src.pathfinder import a_star_search

def create_initial_grid(rows: int, cols: int):
    """
    Initializes a basic grid with a uniform cost of 1 (clear water).
    """
    # 1.0 represents the base "cost" of moving 1 unit
    return np.ones((rows, cols))

def add_static_obstacles(grid: np.ndarray):
    """
    Simulates landmasses or permanent restricted zones.
    """
    # Example: Adding a 'landmass' block (Coastal area simulation)
    # In a real scenario, you'd pull this from a GeoJSON/GIS file.
    grid[20:50, 0:30] = 999  # Large landmass on the left
    grid[70:80, 60:90] = 999 # Island/Restricted zone
    return grid

def add_tactical_heat(grid: np.ndarray):
    """
    Adds higher costs for tactical risk zones (e.g., piracy or high-traffic areas).
    """
    # A 'Medium Risk' zone adds extra cost to the pathfinding
    grid[10:30, 60:80] += 5  # Moderate risk area
    return grid

if __name__ == "__main__":
    # EXECUTION
    rows, cols = 100, 100
    jal_drishti_grid = create_initial_grid(rows, cols)
    jal_drishti_grid = add_static_obstacles(jal_drishti_grid)
    jal_drishti_grid = add_tactical_heat(jal_drishti_grid)

    # PATHFINDING
    start = (0, 0)
    goal = (99, 99)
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
