from typing import Dict, Any
from enum import Enum
from re import fullmatch
from .color import colors


class Type(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class InvalidDataError(ValueError):
    pass


class Sim():

    def __init__(self, file: str) -> None:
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
        drone_id = 1

        def __init__(self) -> None:
            self.id = f"D{self.drone_id}"
            Sim.Drone.drone_id += 1

    class Connection():
        def __init__(self, info: str, seen_con: set) -> None:
            self.max_link_capacity = 1
            self.seen_con = seen_con
            self.type = [Type.NORMAL]
            self.give_info(info)

        def give_info(self, info: str) -> None:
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
            return (f"Capacity {self.max_link_capacity}\n")

    class Hub():

        def __init__(self, info: str, seen_names: set) -> None:
            self.type = Type("normal")
            self.color = "none"
            self.max_drones: int = 1
            self.current_drones: list[Sim.Drone] = []
            self.seen_names = seen_names
            self.color_map = colors
            self.give_info(info)
            self.neighbour: list[str] = []

        def give_info(self, info: str) -> None:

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
            if self.color not in self.color_map:
                self.colorRGB = self.color_map["orchid"]
            else:
                self.colorRGB = self.color_map[self.color]

        def check_info(self) -> None:
            if not self.color.isalpha():
                raise InvalidDataError(f"{self.color} is not a valide word")
            if self.max_drones < 1:
                raise InvalidDataError(
                    f"{self.name} must accept at least 1 drone")
            self.check_color()

        def __repr__(self) -> str:
            return (f"{self.coord} {self.type} {self.color}\n")

    class Restricted_con():
        def __init__(self, max_drone: int,
                     max_link: int, coord1: tuple, coord2: tuple):
            self.max_drones = max_drone
            self.current_drones: list[Sim.Drone] = []
            x1, y1 = coord1
            x2, y2 = coord2
            self.coord = tuple((((x1 + x2)/2), ((y1 + y2)/2)))
            self.max_link_capacity = max_link
            self.type = None

    def restricted_connections(self) -> None:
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
        for hub in self.hubs:
            for connection in self.connect:
                c1, c2 = connection
                if hub == c1:
                    self.hubs[hub].neighbour.append(c2)
                if hub == c2:
                    self.hubs[hub].neighbour.append(c1)

    def ft_parsing(self, file: str) -> None:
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
