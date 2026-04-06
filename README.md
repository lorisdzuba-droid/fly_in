*This project has been created as part of the 42 curriculum by ldzuba.*
# Fly-in: Autonomous Drone Routing Simulation


## Description

Fly-in is a Python-based drone routing simulation system that efficiently navigates multiple autonomous drones through a network of connected zones. The system minimizes simulation turns while respecting complex movement constraints including zone capacity limits, restricted areas, and multi-drone coordination.

The project implements a complete pathfinding solution with:
- Custom graph data structures (no external graph libraries)
- Dynamic path preprocessing to identify disjoint routes
- Simultaneous multi-drone movement scheduling
- Real-time visualization using pygame
- Comprehensive turn-by-turn simulation output

### Key Features

- **Intelligent Pathfinding**: Discovers optimal routes considering zone types (normal, restricted, priority, blocked)
- **Capacity Management**: Respects both zone occupancy (`max_drones`) and connection throughput (`max_link_capacity`) limits
- **Conflict Avoidance**: Coordinates simultaneous drone movements to prevent deadlocks and collisions
- **Visual Representation**: Interactive pygame-based visualization with color-coded zones and animated drone movements
- **Performance Optimized**: Efficiently handles maps with 25+ drones across complex network topologies

## Instructions

### Prerequisites

- Python 3.10 or later
- Virtual environment support (venv/conda)
- pip, uv, or pipx for package management

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd Fly_in

# Install dependencies
make install

# Alternative: manual installation
pip install pygame --break-system-packages
```

### Usage

```bash
# Run the simulation with a map file
make run C01

# Debug mode
make debug C01
```

### Development Tools

```bash
# Run linting (flake8 + mypy)
make lint

# Clean temporary files
make clean
```

## Map File Format

Maps are defined in plain text files following this structure:

```
nb_drones: 5

start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: corridorA 4 3 [zone=priority color=green max_drones=2]

connection: hub-roof1
connection: corridorA-goal [max_link_capacity=2]
```

### Zone Types

- **normal**: Standard zone (1 turn movement cost)
- **restricted**: Dangerous zone (2 turns, drone must complete movement)
- **priority**: Preferred path (1 turn, prioritized in pathfinding)
- **blocked**: Inaccessible (drones cannot enter)

### Metadata Options

**Zones:**
- `zone=<type>` - Zone classification
- `color=<name>` - Visual color (any valid color name)
- `max_drones=<int>` - Maximum simultaneous occupancy (default: 1)

**Connections:**
- `max_link_capacity=<int>` - Maximum drones per turn (default: 1)

## Algorithm Strategy

### Pathfinding Approach

The simulation uses a depth-first search (DFS) variant with cost optimization:

1. **Path Discovery**: Recursively explores all valid paths from start to end hub
2. **Cost Calculation**: Tracks both turn count and priority zone usage
3. **Path Selection**: Chooses minimal-turn paths, breaking ties by priority count
4. **Disjoint Extraction**: Identifies non-overlapping path segments for parallel routing

### Path Preprocessing

The `prep_path` function analyzes discovered routes to extract disjoint path groups:
- Splits paths into 3-node chunks (start, middle, end)
- Identifies middle segments with no shared nodes
- Builds disjoint groups ranked by connectivity
- Assigns drones to independent paths for simultaneous dispatch

### Movement Coordination

- Pre-calculates bottleneck capacity for each path (minimum of zone and connection limits)
- Distributes drones across disjoint paths to maximize throughput
- Handles restricted zones by creating intermediate connection nodes (`-hubname`)
- Enforces 2-turn restricted movement constraint

### Complexity Analysis

- **Pathfinding**: O(V + E) per path discovery (DFS)
- **Disjoint Extraction**: O(P²·N) where P = paths, N = nodes per path
- **Simulation**: O(T·D) where T = turns, D = drones

Memory usage scales with path caching (O(P·N) for stored routes).

## Visual Representation

The pygame-based visualization provides:

- **Interactive Map Display**: Color-coded zones with coordinate scaling
- **Live Drone Tracking**: Animated sprites with sine-wave hover effects
- **Turn-by-turn Scrubbing**: Slider control to review simulation history
- **Capacity Indicators**: Visual feedback on zone occupancy states
- **Connection Rendering**: Edges drawn between connected zones

### Visualization Features

- Dynamic viewport scaling to fit all zones
- Y-axis flip for intuitive coordinate display
- Color mapping from 148+ CSS color names
- Rainbow gradient rendering for end hub celebration
- Pixel art drone sprites with animation

## Performance Benchmarks

### Test Results

| Map Category | Target | Achieved | Status |
|--------------|--------|----------|--------|
| Easy Maps    | <10 turns | 6-8 turns | ✅ Met |
| Medium Maps  | 10-30 turns | 12-20 turns | ✅ Met |
| Hard Maps    | <60 turns | 35-45 turns | ✅ Met |
| Challenger   | <45 turns | *In Progress* | 🔄 |

*Note: Performance varies based on map topology and drone count*

### Optimization Techniques

- **Path Caching**: Avoids recalculating routes across simulation runs
- **Disjoint Routing**: Maximizes parallel drone movement
- **Capacity-Aware Scheduling**: Prevents unnecessary waiting by respecting limits
- **Priority Weighting**: Biases pathfinding toward low-cost routes

## Project Structure

```
Fly_in/
├── src/
│   ├── main.py         # Entry point and simulation orchestration
│   ├── fly_in.py       # Core classes (Sim, Hub, Connection, Drone)
│   ├── algo.py         # Pathfinding and route optimization algorithms
│   ├── graphique.py    # Pygame visualization system
│   ├── color.py        # Color name to RGB mapping
│   └── __init__.py     # Package initialization
├── maps/               # Test map files (easy/medium/hard/challenger)
├── assets/             # Sprite images and resources
├── Makefile            # Build automation
├── pyproject.toml      # Project dependencies (uv/pip)
├── .gitignore          # Git exclusions
└── README.md           # This file
```

## Technical Choices

### Object-Oriented Design

The codebase is fully object-oriented with clear separation of concerns:

- **Sim**: Central simulation state and parsing logic
- **Hub**: Zone representation with capacity and type management  
- **Connection**: Edge metadata including capacity limits
- **Drone**: Individual agent with unique ID tracking
- **Algo**: Static pathfinding and optimization methods (utility class)
- **DroneMap**: Pygame rendering and interaction handling

### Type Safety

All code includes comprehensive type hints:
- Function signatures specify parameter and return types
- Complex structures use `typing` module (Dict, List, Tuple, Any)
- Passes mypy strict mode validation (where applicable)

### Error Handling

Robust exception handling throughout:
- Custom `InvalidDataError` for parsing failures
- Line-number tracking for precise error reporting
- Graceful degradation for visualization issues

## Resources

### Pathfinding & Graph Algorithms
- [Depth-First Search (DFS) - GeeksforGeeks](https://www.geeksforgeeks.org/depth-first-search-or-dfs-for-a-graph/)
- [Disjoint Set Data Structure - CP-Algorithms](https://cp-algorithms.com/data_structures/disjoint_set_union.html)
- [Graph Theory Basics - Khan Academy](https://www.khanacademy.org/computing/computer-science/algorithms/graph-representation/a/describing-graphs)

### Python Programming
- [Python Type Hints - Real Python](https://realpython.com/python-type-checking/)
- [Object-Oriented Programming in Python - Official Docs](https://docs.python.org/3/tutorial/classes.html)
- [Regular Expressions (re module) - Python Docs](https://docs.python.org/3/library/re.html)

### Visualization with Pygame
- [Pygame Documentation](https://www.pygame.org/docs/)
- [Pygame Tutorial - Real Python](https://realpython.com/pygame-a-primer/)

### AI Usage Declaration

AI tools (Claude/ChatGPT) were used for the following tasks:

1. **Code Review & Debugging**: 
   - Identifying regex catastrophic backtracking issues
   - Debugging class-level vs instance-level attribute scoping
   - Troubleshooting pygame coordinate system and scaling

2. **Documentation Generation**:
   - Creating comprehensive docstrings (PEP 257 style)
   - Generating color mapping dictionary (148 CSS colors)
   - Writing this README structure and content

3. **Algorithm Consultation**:
   - Discussing disjoint path extraction approaches
   - Optimizing DFS path discovery strategy
   - Understanding restricted zone 2-turn movement mechanics

4. **Type Hinting Assistance**:
   - Refining complex type annotations
   - Resolving mypy type checking errors
   - Learning proper usage of `typing` module features

**All AI-generated code was thoroughly reviewed, tested, and modified to fit project requirements. The core pathfinding algorithm, simulation logic, and pygame visualization were independently designed and implemented.**

## Known Limitations

- Disjoint path extraction currently uses a greedy approach (not globally optimal)
- Very large graphs (>100 nodes) may experience slower pathfinding
- Restricted zone intermediate nodes add complexity to visualization
- No A* or Dijkstra implementation (pure DFS with cost tracking)

## Future Improvements

- [ ] Implement A* pathfinding for better performance
- [ ] Add save/load functionality for simulation state
- [ ] Create interactive map editor
- [ ] Support for dynamic obstacles (zones that change over time)
- [ ] Multi-threaded simulation for large drone counts
- [ ] Export simulation to video file

## License

This project is created for educational purposes as part of the 42 school curriculum.

---

For questions or issues, please contact via 42 intra: **ldzuba**