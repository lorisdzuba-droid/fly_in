from sys import argv
from .fly_in import Sim
from .graphique import DroneMap
from .algo import Algo


def main() -> None:
    try:
        sim = Sim(argv[1])
        if sim is None:
            raise ValueError("Unexpected Sim error")
        Algo.find_path(sim, sim.start_hub.name, [[sim.start_hub.name], 0, 0])
        Algo.prep_path(sim)

        for i in range(len(sim.clean_path)):
            sim.clean_path[i] = sim.clean_path[i][::-1]
        drone_map = DroneMap(sim, argv[1])
        if drone_map is None:
            raise ValueError("Unexpected Map error")
        drone_map.all_turn()
        drone_map.run()
    except BaseException as e:
        print(e)


if __name__ == "__main__":
    main()
