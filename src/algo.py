from .fly_in import Type
import copy
from collections import Counter
from .fly_in import Sim


class Algo():
    @staticmethod
    def calculate_total_cost(sim: Sim) -> None:
        drone = sim.nb_drone
        moves = sum(sim.move)
        # the drones starts on start so we substract its cost
        size = sim.path_cost - 1
        if moves != 0:
            sim.cost = (drone + moves - 1) // moves + size
        else:
            raise ValueError("This maze is impossible to solve")

    @staticmethod
    def calculate_move(sim: Sim) -> None:
        for path in sim.clean_path:
            move = 0
            hub: str
            for pos, hub in enumerate(path, 1):
                if hub != sim.end_hub.name and not hub.startswith("-"):
                    next: str = path[pos]
                    tmp = None
                    if not next.startswith("-"):
                        sorted_con = sorted((hub, next))
                        tmp = min(sim.hubs[hub].max_drones, sim.connect[
                            (sorted_con[0], sorted_con[1])][
                                0].max_link_capacity)
                    if tmp:
                        if move == 0:
                            move = tmp
                        else:
                            move = min(move, tmp)
            sim.move.append(move)
        Algo.calculate_total_cost(sim)

    @staticmethod
    def prep_path(sim: Sim) -> None:
        raw_path = sim.path
        if len(raw_path) > 2:
            chunks = [raw_path[i] for i in range(0, len(raw_path), 3)]
            middles = [chunk[1:-1] for chunk in chunks]
            disjoint_groups: list[list[int]] = []
            for i, path in enumerate(middles):
                for j, path2 in enumerate(middles):
                    if i != j and not set(path) & set(path2):
                        disjoint_groups.append([i, j])
            index_count: Counter = Counter()
            for i, j in disjoint_groups:
                index_count[i] += 1
            if disjoint_groups:
                index_counted = [
                    index for index, _ in index_count.most_common()]
                clean_path = []
                for most_common_index in index_counted:
                    clean_path.append(middles[most_common_index])
                for i, path in enumerate(clean_path):
                    for j, path2 in enumerate(clean_path):
                        if i != j and set(path) & set(path2):
                            clean_path.remove(path2)
                clean_path = [[sim.start_hub.name] + path + [
                    sim.end_hub.name] for path in clean_path]
            else:
                clean_path = [raw_path[0]]
        else:
            clean_path = [raw_path[0]]
        sim.path_cost = raw_path[1]
        final_path_clean = []
        for path in clean_path:
            final_path: list = []
            j = 0
            for i, hub in enumerate(path):
                if sim.hubs[hub].type == Type.RESTRICTED and sim.hubs[
                     hub].name != sim.start_hub.name:
                    con = tuple(sorted((hub, path[i-1])))
                    final_path.insert(i+j, f"-{hub}")
                    j += 1
                    sim.hubs[f"-{hub}"] = sim.Restricted_con(sim.hubs[
                        hub].max_drones, sim.connect[con][0].max_link_capacity,
                        sim.hubs[path[i-1]].coord, sim.hubs[hub].coord)
                final_path.append(hub)
            final_path_clean.append(final_path)
        sim.clean_path = final_path_clean
        Algo.calculate_move(sim)

    @staticmethod
    def find_path(sim: Sim, position: str, path: list) -> None:
        for hub in sim.hubs[position].neighbour:
            if hub not in path[0] and sim.hubs[hub].type != Type.BLOCKED:
                tmp = copy.deepcopy(path)
                tmp[0].append(hub)
                if sim.hubs[hub].type == Type.RESTRICTED:
                    tmp[1] += 1
                elif sim.hubs[hub].type == Type.PRIORITY:
                    tmp[2] += 1
                tmp[1] += 1
                if hub == sim.end_hub.name:
                    if sim.path[1] > tmp[1]:
                        sim.path = tmp
                    elif sim.path[1] == tmp[1] and sim.path[2] < tmp[2]:
                        sim.path = tmp
                    elif sim.path[1] == tmp[1] and sim.path[2] == tmp[2]:
                        sim.path += tmp
                else:
                    Algo.find_path(sim, hub, tmp)
