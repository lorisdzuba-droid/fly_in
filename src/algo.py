from .fly_in import Type, Sim
import copy
from collections import Counter


class Algo():
    """Static utility class for pathfinding and route optimization algorithms.

    This class provides methods to discover paths from start to end hub,
    extract disjoint path groups for parallel routing, calculate bottleneck
    capacities, and compute total simulation costs.

    All methods are static and operate on a Sim instance passed as parameter.
    """
    @staticmethod
    def calculate_total_cost(sim: Sim) -> None:
        """Calculate the total number of simulation turns required.

        Computes the minimum turns needed to route all drones from start to
        end hub based on discovered paths, movement capacities, and path costs.

        The formula accounts for:
        - Number of drones to route
        - Bottleneck capacities (minimum drones per turn across all paths)
        - Base path length (turn cost from zone types)

        Args:
            sim: Simulation instance containing drone count, path data, and
                capacity information.

        Raises:
            ValueError: If no valid paths exist (sum of moves is zero),
                indicating an unsolvable maze.

        Side Effects:
            Sets sim.cost to the calculated total turn count.
        """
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
        """Calculate bottleneck capacity for each cleaned path.

        For each path, determines the minimum capacity across all segments
        by comparing zone occupancy limits and connection throughput limits.
        This bottleneck determines how many drones can traverse the path
        simultaneously per turn.

        The capacity calculation considers:
        - max_drones for each zone
        - max_link_capacity for each connection
        - Takes minimum across entire path

        Args:
            sim: Simulation instance with cleaned paths and hub/connection
            data.

        Side Effects:
            Appends capacity values to sim.move list (one per path).
            Calls calculate_total_cost() to update sim.cost.
        """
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
        """Preprocess discovered paths for parallel drone routing.

        Performs multi-stage path preparation:
        1. Extracts disjoint path segments (non-overlapping middle sections)
        2. Ranks paths by connectivity to identify best parallel routes
        3. Inserts intermediate nodes for restricted zone 2-turn movements
        4. Creates virtual hub entries for connections to restricted zones

        The disjoint extraction process:
        - Splits paths into chunks of 3 nodes (start, middle, end)
        - Identifies middle segments with no shared nodes
        - Builds groups ranked by number of disjoint connections
        - Removes paths with overlapping nodes within selected group

        Restricted zone handling:
        - Creates intermediate nodes named "-{hub_name}"
        - Positions at midpoint between source and restricted hub
        - Inherits capacity from both zone and connection

        Args:
            sim: Simulation instance with discovered path data in sim.path.

        Side Effects:
            - Sets sim.clean_path to list of preprocessed route lists
            - Sets sim.path_cost to the base path turn cost
            - Creates virtual hub entries in sim.hubs for restricted
            connections
            - Calls calculate_move() to compute capacity and total cost
        """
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
        """Recursively discover all valid paths from current position to
        end hub.

        Uses depth-first search (DFS) to explore the zone network, tracking
        path cost and priority zone count. Maintains the best path(s) found
        based on turn cost, breaking ties by priority zone usage.

        Path structure: [node_list, total_cost, priority_count]
        - node_list: Ordered hub names from start to current position
        - total_cost: Sum of turn costs (normal=1, restricted=2)
        - priority_count: Count of priority zones in path (for tie-breaking)

        Selection criteria (in order):
        1. Minimum total turn cost
        2. Maximum priority zone count (if costs equal)
        3. Store all paths if cost and priority match

        Args:
            sim: Simulation instance containing hub network and path storage.
            position: Name of current hub being explored.
            path: Current path state [nodes, cost, priority] being built.

        Side Effects:
            Updates sim.path with best discovered path(s) when reaching
            end hub.
            Recursively explores all valid neighbors not yet in current path.

        Note:
            Skips blocked zones and already-visited nodes in current path.
            Does not modify sim.path for intermediate (non-terminal) positions.
        """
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
