from sys import argv
from src.fly_in import Sim
from src.graphique import DroneMap
from src.algo import Algo


def main() -> None:
    """Execute complete drone routing simulation workflow.

    Orchestrates the following steps:
    1. Parse map file to build zone network (Sim initialization)
    2. Run pathfinding algorithm to discover routes
    3. Preprocess paths for parallel drone coordination
    4. Reverse paths for backward traversal (visualization requirement)
    5. Initialize pygame visualization system
    6. Generate complete turn-by-turn simulation output
    7. Run interactive graphical simulation

    The pathfinding starts from start_hub with initial state:
    - Path: [start_hub_name]
    - Cost: 0 turns
    - Priority count: 0

    Paths are reversed after preprocessing because the visualization
    system expects backward traversal from end to start.

    Command-line Arguments:
        argv[1]: Path to map file containing zone network definition.

    Raises:
        BaseException: Catches all exceptions during execution and prints
            error messages. This includes:
            - InvalidDataError: Map file parsing/validation errors
            - ValueError: Impossible maze or simulation errors
            - FileNotFoundError: Missing map file
            - pygame errors: Visualization or resource loading issues

    Output:
        - Prints error messages to stdout if exceptions occur
        - Writes turn-by-turn simulation to output.txt
        - Displays interactive pygame window with controls:
            * RIGHT arrow: Advance one turn
            * LEFT arrow: Rewind one turn
            * UP arrow: Increase animation speed
            * DOWN arrow: Decrease animation speed
            * KEYPAD ENTER: Toggle auto-advance mode
            * CTRL+C: Quit simulation
    """
    try:
        sim = Sim(argv[1])
        Algo.find_path(sim, sim.start_hub.name, [[sim.start_hub.name], 0, 0])
        Algo.prep_path(sim)
        for i in range(len(sim.clean_path)):
            sim.clean_path[i] = sim.clean_path[i][::-1]
        drone_map = DroneMap(sim, argv[1])
        drone_map.all_turn()
        drone_map.run()
    except BaseException as e:
        print(e)


if __name__ == "__main__":
    main()
