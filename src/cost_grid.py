import numpy as np
import matplotlib.pyplot as plt

def create_initial_grid(rows, cols):
    """
    Initializes a basic grid with a uniform cost of 1 (clear water).
    """
    # 1.0 represents the base "cost" of moving 1 unit
    return np.ones((rows, cols))

def add_static_obstacles(grid):
    """
    Simulates landmasses or permanent restricted zones.
    """
    # Example: Adding a 'landmass' block (Coastal area simulation)
    # In a real scenario, you'd pull this from a GeoJSON/GIS file.
    grid[20:50, 0:30] = 999  # Large landmass on the left
    grid[70:80, 60:90] = 999 # Island/Restricted zone
    return grid

def add_tactical_heat(grid):
    """
    Adds higher costs for tactical risk zones (e.g., piracy or high-traffic areas).
    """
    # A 'Medium Risk' zone adds extra cost to the pathfinding
    grid[10:30, 60:80] += 5  # Moderate risk area
    return grid

# EXECUTION
rows, cols = 100, 100
jal_drishti_grid = create_initial_grid(rows, cols)
jal_drishti_grid = add_static_obstacles(jal_drishti_grid)
jal_drishti_grid = add_tactical_heat(jal_drishti_grid)

# VISUALIZATION
plt.figure(figsize=(8, 6))
plt.title("Project Jal-Drishti: Tactical Cost-Grid")
plt.imshow(jal_drishti_grid, cmap='viridis', origin='lower')
plt.colorbar(label='Cost Weight')
plt.show()
