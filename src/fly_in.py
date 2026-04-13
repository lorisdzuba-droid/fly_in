from typing import Dict, Any
from enum import Enum
from re import fullmatch
from src.color import colors


class Type(Enum):
    """Zone type enumeration defining movement behavior and costs.

    Attributes:
        NORMAL: Standard zone with 1-turn movement cost (default).
        BLOCKED: Inaccessible zone that drones cannot enter or pass through.
        RESTRICTED: Dangerous zone requiring 2 turns to traverse.
        PRIORITY: Preferred zone with 1-turn cost, prioritized in pathfinding.
    """
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class InvalidDataError(ValueError):
    """Custom exception raised for map file parsing and validation errors.

    Inherits from ValueError to maintain compatibility with standard
    exception handling while providing semantic clarity for data issues.
    """
    pass


class Sim():
    """Main simulation class managing zone network and drone routing state.

    Handles parsing of map files, construction of the zone graph, storage
    of discovered paths, and tracking of simulation progress.

    The simulation maintains:
    - Zone network (hubs and connections)
    - Drone fleet and their positions
    - Discovered paths and cleaned routes
    - Cost and capacity calculations

    Attributes:
        nb_drone: Total number of drones to route.
        hubs: Dictionary mapping hub names to Hub/Restricted_con instances.
        connect: Dictionary of connections keyed by sorted (hub1, hub2) tuples.
        seen_con: Set tracking parsed connections to detect duplicates.
        seen_names: Set tracking hub names to enforce uniqueness.
        start_hub: Reference to the starting Hub instance.
        end_hub: Reference to the ending Hub instance.
        path: Best discovered path structure [nodes, cost, priority].
        move: List of bottleneck capacities for each cleaned path.
        output: Output filename for turn-by-turn simulation results.
        cost: Total simulation turns required.
        path_cost: Base turn cost of optimal path.
        clean_path: Preprocessed routes ready for simulation.
    """
    def __init__(self, file: str) -> None:
        """Initialize simulation by parsing map file.

        Args:
            file: Path to map file containing zone network definition.

        Raises:
            InvalidDataError: If map file contains syntax or validation errors.
            FileNotFoundError: If specified file does not exist.
        """
        self.nb_drone = 0
        self.hubs: dict = {}
        self.connect: dict[tuple[str, str], tuple[Sim.Connection, int]] = {}
        self.seen_con: set[str] = set()
        self.seen_names: set[str] = set()
        self.ft_parsing(file)
        self.path: list[Any] = [[], 299, 0]
        self.move: list[int] = []
        self.output = "output.txt"
        self.cost = 0
        self.path_cost = 0
        self.clean_path: list[list[str]] = []

    class Drone():
        """Individual drone agent with auto-incrementing unique identifier.

        Uses class-level counter to assign sequential IDs to each drone
        instance (D1, D2, D3, etc.).

        Class Attributes:
            drone_id: Shared counter for generating unique IDs.

        Attributes:
            id: String identifier in format "D{number}".
        """
        drone_id = 1

        def __init__(self) -> None:
            """Create drone with next available ID and increment counter."""
            self.id = f"D{self.drone_id}"
            Sim.Drone.drone_id += 1

    class Connection():
        """Edge between two zones with throughput capacity metadata.

        Represents a bidirectional connection allowing drone movement.
        Tracks maximum simultaneous usage and inherits types from connected
        hubs.

        Attributes:
            max_link_capacity: Maximum drones traversing per turn (default: 1).
            seen_con: Reference to simulation's connection tracking set.
            type: List of Type enums inherited from connected hubs.
            con: Tuple of (hub1_name, hub2_name) in sorted order.
        """
        def __init__(self, info: str, seen_con: set) -> None:
            """Parse connection definition and validate syntax.

            Args:
                info: Connection string in format:
                    "<hub1>-<hub2> [max_link_capacity=N]"
                seen_con: Set to track and prevent duplicate connections.

            Raises:
                InvalidDataError: If syntax is invalid, connection is
                duplicate,
                    or capacity is not a positive integer.
            """
            self.max_link_capacity = 1
            self.seen_con = seen_con
            self.type = [Type.NORMAL]
            self.give_info(info)

        def give_info(self, info: str) -> None:
            """Extract and validate connection data from parsed string.

            Parses hub names and optional capacity metadata. Enforces
            connection uniqueness and validates capacity values.

            Args:
                info: Stripped connection definition string.

            Raises:
                InvalidDataError: For syntax errors, duplicates, invalid
                    metadata format, or non-positive capacity values.

            Side Effects:
                Adds connection tuple to seen_con set.
                Sets self.con to sorted (hub1, hub2) tuple.
                Sets self.max_link_capacity from metadata if present.
            """
            info = info.strip()
            c = fullmatch(r'([^\s-]+)-([^\s-]+)(?:\s+\[([^\[\]]+)\])?', info)
            if not c:
                raise InvalidDataError(f"{info}: Does not follow the "
                                       f"definiton 'connection: "
                                       f"<name1>-<name2> [metadata]'")
            sorted_list = sorted((c.group(1), c.group(2)))
            hub_con: tuple[str, str] = (sorted_list[0], sorted_list[1])
            if hub_con in self.seen_con:
                raise InvalidDataError("Invalide connection duplicate")
            else:
                self.seen_con.add(hub_con)
            if c.group(3):
                capacity: str = c.group(3)
                if capacity:
                    capacity = capacity.strip()
                    if capacity.startswith("max_link_capacity="):
                        try:
                            self.max_link_capacity = int(
                                capacity.split("=", 1)[1])
                        except Exception:
                            raise InvalidDataError(
                                "Metadata must be [max_link_capacity=int]")
                        if self.max_link_capacity < 1:
                            raise InvalidDataError(
                                "max_link_capacity must"
                                " be a positive interger")
                    else:
                        raise InvalidDataError("Invalide connection metadata")
            self.con: tuple[str, str] = hub_con

        @staticmethod
        def check_connection(connect: Dict, hub: set) -> None:
            """Validate that all connections reference existing hubs.

            Args:
                connect: Dictionary of connections to validate.
                hub: Set of valid hub names.

            Raises:
                InvalidDataError: If connection references non-existent hub
                    or connects a hub to itself.
            """
            for h1, h2 in connect.keys():
                if h1 == h2:
                    raise InvalidDataError(
                        f'Line {connect[h1, h2][1]}: No connection '
                        f'from a hub to itself')
                if h1 not in hub or h2 not in hub:
                    raise InvalidDataError(
                        f"Line {connect[h1, h2][1]}: Connection with "
                        f"a hub that doesn't exist yet")

        def __repr__(self) -> str:
            """Return string representation showing capacity."""
            return (f"Capacity {self.max_link_capacity}\n")

    class Hub():
        """Zone node with type, capacity, coordinates, and visual properties.

        Represents a location in the zone network where drones can move.
        Tracks occupancy, enforces capacity limits, and stores metadata for
        visualization and pathfinding.

        Attributes:
            type: Zone classification (Type enum).
            color: Visual color name for rendering.
            colorRGB: Resolved RGB tuple from color name.
            max_drones: Maximum simultaneous occupancy.
            current_drones: List of Drone instances currently at this hub.
            seen_names: Reference to simulation's name tracking set.
            color_map: Dictionary mapping color names to RGB tuples.
            name: Unique identifier for this hub.
            coord: (x, y) integer coordinate tuple.
            neighbour: List of directly connected hub names.
        """
        def __init__(self, info: str, seen_names: set) -> None:
            """Parse hub definition and initialize with defaults.

            Args:
                info: Hub string in format:
                    "<name> <x> <y> [zone=TYPE color=NAME max_drones=N]"
                seen_names: Set to track and enforce unique hub names.

            Raises:
                InvalidDataError: For syntax errors, duplicate names, invalid
                    coordinates, forbidden characters, or bad metadata.
            """
            self.type = Type("normal")
            self.color = "none"
            self.max_drones: int = 1
            self.current_drones: list[Sim.Drone] = []
            self.seen_names = seen_names
            self.color_map = colors
            self.give_info(info)
            self.neighbour: list[str] = []

        def give_info(self, info: str) -> None:
            """Extract and validate hub data from parsed string.

            Parses name, coordinates, and optional metadata tags. Enforces
            name uniqueness, validates coordinate types, and processes
            zone type, color, and capacity settings.

            Args:
                info: Stripped hub definition string.

            Raises:
                InvalidDataError: For syntax errors, duplicate names, dashes
                    in names, duplicate metadata tags, or invalid values.

            Side Effects:
                Adds name to seen_names set.
                Sets all hub attributes from parsed data.
                Calls check_info() for final validation.
            """
            info = info.strip()
            m = fullmatch(r'(\S+)\s+(-?\d+)\s+(-?\d+)(?:\s+(\[[^\[\]]+\]))?',
                          info)
            if not m:
                raise InvalidDataError(
                    "does not follow: <name> <x> <y> [metadata]")
            self.name = m.group(1)
            self.coord = (int(m.group(2)), int(m.group(3)))
            data = m.group(4) or ""
            if self.name not in self.seen_names:
                self.seen_names.add(self.name)
            else:
                raise InvalidDataError(
                    f"Name {self.name}: can not be given to multiple hubs")
            for c in self.name:
                if "-" in c or c.isspace():
                    raise InvalidDataError("No '-' are allowed in a hub name")
            data = data.split()
            seen = set()

            for i in data:
                if "zone=" in i:
                    if "zone" in seen:
                        raise InvalidDataError("zone provided more than once")
                    self.type = Type(i.split("=", 1)[1].strip("[]"))
                    seen.add("zone")
                elif "color=" in i:
                    if "color" in seen:
                        raise InvalidDataError("color provided more than once")
                    self.color = i.split("=", 1)[1].strip("[]")
                    seen.add("color")
                elif "max_drones=" in i:
                    if "max_drones" in seen:
                        raise InvalidDataError(
                            "max_drones provided more than once")
                    self.max_drones = int(i.split("=", 1)[1].strip("[]"))
                    seen.add("max_drones")
                else:
                    raise InvalidDataError(f"Invalid metadata provided: {i}")
            self.check_info()

        def check_color(self) -> None:
            """Resolve color name to RGB tuple using color map.

            Falls back to orchid color if specified name not found.

            Side Effects:
                Sets self.colorRGB to resolved RGB tuple.
            """
            if self.color not in self.color_map:
                self.colorRGB = self.color_map["orchid"]
            else:
                self.colorRGB = self.color_map[self.color]

        def check_info(self) -> None:
            """Validate hub metadata after parsing.

            Raises:
               InvalidDataError: If color is not alphabetic or max_drones < 1.

            Side Effects:
                Calls check_color() to resolve RGB value.
            """
            if not self.color.isalpha():
                raise InvalidDataError(f"{self.color} is not a valide word")
            if self.max_drones < 1:
                raise InvalidDataError(
                    f"{self.name} must accept at least 1 drone")
            self.check_color()

        def __repr__(self) -> str:
            """Return string representation showing coordinates,
            type, color."""
            return (f"{self.coord} {self.type} {self.color}\n")

    class Restricted_con():
        """Virtual intermediate node for 2-turn restricted zone movements.

        Created dynamically during path preprocessing to represent drones
        in transit to restricted zones. Positioned at midpoint between
        source and destination hubs.

        Attributes:
            max_drones: Inherited capacity from destination restricted zone.
            current_drones: List of drones currently in transit.
            coord: Midpoint coordinates between source and destination.
            max_link_capacity: Inherited from connection to restricted zone.
            type: Always None (not a real hub).
        """
        def __init__(self, max_drone: int,
                     max_link: int, coord1: tuple, coord2: tuple):
            """Create intermediate node at midpoint of connection.

            Args:
                max_drone: Capacity inherited from destination hub.
                max_link: Capacity inherited from connection.
                coord1: (x, y) coordinates of source hub.
                coord2: (x, y) coordinates of destination hub.
            """
            self.max_drones = max_drone
            self.current_drones: list[Sim.Drone] = []
            x1, y1 = coord1
            x2, y2 = coord2
            self.coord = tuple((((x1 + x2)/2), ((y1 + y2)/2)))
            self.max_link_capacity = max_link
            self.type = None

    def restricted_connections(self) -> None:
        """Propagate zone types to connected edges.

        Adds type flags to connections based on the types of hubs they link.
        A connection inherits BLOCKED, PRIORITY, or RESTRICTED if either
        endpoint has that type.

        Side Effects:
            Appends Type enums to connection.type lists for affected edges.
        """
        for h1, h2 in self.connect.keys():
            hub1 = self.hubs[h1]
            hub2 = self.hubs[h2]
            if hub1.type == Type.BLOCKED or hub2.type == Type.BLOCKED:
                self.connect[(h1, h2)][0].type.append(Type.BLOCKED)
            if hub1.type == Type.PRIORITY or hub2.type == Type.PRIORITY:
                self.connect[(h1, h2)][0].type.append(Type.PRIORITY)
            if hub1.type == Type.RESTRICTED or hub2.type == Type.RESTRICTED:
                self.connect[(h1, h2)][0].type.append(Type.RESTRICTED)

    def map(self) -> None:
        """Build adjacency lists for all hubs from connection data.

        Populates the neighbour list for each hub by iterating through
        all connections and adding bidirectional references.

        Side Effects:
            Appends hub names to neighbour lists of connected hubs.
        """
        for hub in self.hubs:
            for connection in self.connect:
                c1, c2 = connection
                if hub == c1:
                    self.hubs[hub].neighbour.append(c2)
                if hub == c2:
                    self.hubs[hub].neighbour.append(c1)

    def ft_parsing(self, file: str) -> None:
        """Parse map file and construct zone network.

        Reads file line-by-line, filtering comments and blank lines, then
        processes definitions in order:
        1. nb_drones count (required first line)
        2. start_hub and end_hub (exactly one of each required)
        3. Regular hub definitions
        4. Connection definitions

        Validates syntax and semantics throughout parsing, tracking line
        numbers for precise error reporting.

        Args:
            file: Path to map file.

        Raises:
            InvalidDataError: For any syntax, validation, or structural errors.
                Error messages include line numbers and specific issues.
            FileNotFoundError: If file does not exist.

        Side Effects:
            Populates self.hubs with Hub instances.
            Populates self.connect with Connection instances.
            Sets self.start_hub and self.end_hub.
            Sets self.nb_drone.
            Creates initial drone fleet in start_hub.
            Calls restricted_connections() and map() to finalize network.
        """
        with open(file, "r") as text:
            lines = []
            for real_i, line in enumerate(text, start=1):
                stripped = line.strip()
                if not stripped.startswith("#") and stripped != "":
                    lines.append((real_i, stripped))
        real_i, first_line = lines[0]
        if "nb_drones:" in first_line:
            try:
                self.nb_drone = int(first_line.split(':')[1].strip())
                lines.pop(0)
                if self.nb_drone < 1:
                    raise InvalidDataError
            except Exception:
                raise InvalidDataError(
                    f"Line {real_i}: invalide nb_drone must be a positive int")
        else:
            raise InvalidDataError(
                f"Line {real_i} nb_drones: int must be the first line")

        flag_start = []
        flag_end = []
        for real_i, line in lines:
            try:
                if line.startswith("start_hub: "):
                    line = line.split(':', 1)[1]
                    self.start_hub = self.Hub(line, self.seen_names)
                    self.start_hub.max_drones = int(self.nb_drone)
                    for _ in range(int(self.nb_drone)):
                        self.start_hub.current_drones.append(self.Drone())
                    self.hubs[self.start_hub.name] = self.start_hub
                    flag_start.append(real_i)
                elif line.startswith("end_hub: "):
                    line = line.split(':', 1)[1]
                    self.end_hub = self.Hub(line, self.seen_names)
                    self.end_hub.max_drones = int(self.nb_drone)
                    self.hubs[self.end_hub.name] = self.end_hub
                    flag_end.append(real_i)
                elif line.startswith("hub: "):
                    line = line.split(':', 1)[1]
                    hub = self.Hub(line, self. seen_names)
                    self.hubs[hub.name] = hub
                elif line.startswith("connection: "):
                    line = line.split(':', 1)[1]
                    conn = self.Connection(line, self.seen_con)
                    self.connect[conn.con] = (conn, real_i)
                else:
                    raise InvalidDataError("Not a Hub or a Connection")
            except (InvalidDataError, ValueError) as e:
                raise InvalidDataError(f"Line {real_i}: {e}") from e
            self.Connection.check_connection(self.connect, self.seen_names)
        if len(flag_end) != 1:
            raise InvalidDataError(
                f"Line {flag_end}: You must only have one end_hub")
        if len(flag_start) != 1:
            raise InvalidDataError(
                f"Line {flag_start}: You must only have one start_hub")
        self.restricted_connections()
        self.map()
