import heapq
from typing import List, Tuple, Optional, cast
import numpy as np

def a_star_search(grid: np.ndarray, start: Tuple[int, int], goal: Tuple[int, int]) -> Optional[List[Tuple[int, int]]]:
    """
    Modified A* algorithm for Project Jal-Drishti.
    Calculates path based on cumulative 'Cost Weights'.
    """
    rows, cols = grid.shape
    # Priority queue for A* (cost, current_node)
    open_set: List[Tuple[float, Tuple[int, int]]] = []
    heapq.heappush(open_set, (0, start))
    
    # Track where we came from and the current cost to reach each cell
    came_from = {}
    g_score = {start: 0}

    while open_set:
        # Get the cell with the lowest estimated total cost
        _, current = heapq.heappop(open_set)

        if current == goal:
            # Reconstruct the path if we reached the end
            path: List[Tuple[int, int]] = []
            while current in came_from:
                path.append(current)
                current = cast(Tuple[int, int], came_from[current])
            return path[::-1]

        # Check all 8 directions (including diagonals for sea travel)
        for dx, dy in [(0,1), (1,0), (0,-1), (-1,0), (1,1), (1,-1), (-1,1), (-1,-1)]:
            neighbor = (current[0] + dx, current[1] + dy)
            
            if 0 <= neighbor[0] < rows and 0 <= neighbor[1] < cols:
                # Calculate movement cost: Higher grid value = harder to pass
                tentative_g_score = g_score[current] + grid[neighbor[0], neighbor[1]]

                if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g_score
                    # Heuristic: Simple straight-line distance to goal
                    f_score = tentative_g_score + abs(neighbor[0]-goal[0]) + abs(neighbor[1]-goal[1])
                    heapq.heappush(open_set, (f_score, neighbor))

    return None # No path found (e.g., blocked by land)
