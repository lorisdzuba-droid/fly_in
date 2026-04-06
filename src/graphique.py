import pygame
from .color import colors
from .fly_in import Type, Sim
import math


class DroneMap:
    def __init__(self, sim: Sim, name: str) -> None:
        pygame.init()
        self.sim = sim
        self.bounds()
        self.screen = pygame.display.set_mode((2500, 1800),
                                              pygame.RESIZABLE)
        pygame.display.set_caption(f"Fly in: {name}")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('Arial', 14)
        self.drone_img = pygame.image.load("assets/drone.png").convert_alpha()
        self.drone_img = pygame.transform.scale(self.drone_img, (60, 60))
        self.original_back = pygame.image.load("assets/simon.jpeg").convert()
        self.original_back = self.original_back.subsurface(
            pygame.Rect(0, 100, 1700, 800))
        self.back: pygame.surface.Surface = pygame.transform.scale(
            self.original_back, (
                self.screen.get_width(), self.screen.get_height()))

        self.scale_back()
        self.time = 0.0
        self.turn = 0
        self.animations: list[dict] = []
        self.speed = 0.009
        self.offset = 0.0

    def scale_back(self) -> None:
        screen_width = self.screen.get_width()
        screen_height = self.screen.get_height()
        self.back = pygame.transform.scale(
            self.original_back, (screen_width, screen_height))

    def next_turn(self) -> None:
        self.offset = 0.0
        for p, path in enumerate(self.sim.clean_path):
            for i, hub in enumerate(path, 1):
                if hub != self.sim.start_hub.name:
                    next: str = path[i]
                    available = len(self.sim.hubs[next].current_drones)
                    if available > 0:
                        move = min(available, self.sim.move[p])
                        for drone_index in range(move):
                            drone = self.sim.hubs[next].current_drones.pop(0)
                            start_hub = self.sim.hubs[next]
                            end_hub = self.sim.hubs[hub]
                            start_pos = self.to_screen(*start_hub.coord)
                            end_pos = self.to_screen(*end_hub.coord)
                            phase = drone_index * 0.02
                            self.animations.append({
                                'drone': drone,
                                'start': start_pos,
                                'end': end_pos,
                                'progress': phase,
                                'target_hub': hub,
                                'speed': self.speed + (drone_index * 0.01)
                            })
                            self.offset += 0.1

    def update_animations(self) -> None:
        completed = []
        for anim in self.animations:
            anim['progress'] += self.speed
            if anim['progress'] >= 1.0:

                self.sim.hubs[
                    anim['target_hub']].current_drones.append(anim['drone'])
                completed.append(anim)

        for anim in completed:
            self.animations.remove(anim)

    def draw_drones(self) -> None:
        for hub in self.sim.hubs.values():
            if len(hub.current_drones) > 0:
                x, y = self.to_screen(*hub.coord)
                bob = math.sin(self.time * 2) * 10
                rect = self.drone_img.get_rect(center=(x, int(y + bob)))
                self.screen.blit(self.drone_img, rect)

        for anim in self.animations:

            progress = anim['progress']
            x = anim['start'][0] + (
                anim['end'][0] - anim['start'][0]) * progress
            y = anim['start'][1] + (
                anim['end'][1] - anim['start'][1]) * progress

            bob = math.sin(self.time * 10) * 5
            rect = self.drone_img.get_rect(center=(int(x), int(y + bob)))
            self.screen.blit(self.drone_img, rect)

    def prev_turn(self) -> None:
        for p, path in enumerate(self.sim.clean_path):
            path = path[::-1]
            for i, hub in enumerate(path, 1):
                if hub != self.sim.end_hub.name:
                    next: str = path[i]
                    available = len(self.sim.hubs[next].current_drones)
                    if available > 0:
                        move = min(available, self.sim.move[p])
                        for drone_index in range(move):
                            drone = self.sim.hubs[next].current_drones.pop(0)
                            start_hub = self.sim.hubs[next]
                            end_hub = self.sim.hubs[hub]
                            start_pos = self.to_screen(*start_hub.coord)
                            end_pos = self.to_screen(*end_hub.coord)
                            phase = drone_index * 0.02
                            self.animations.append({
                                'drone': drone,
                                'start': start_pos,
                                'end': end_pos,
                                'progress': phase,
                                'target_hub': hub,
                                'speed': self.speed + (drone_index * 0.01)
                            })
                            self.offset += 0.1

    def all_turn(self) -> None:
        with open(self.sim.output, "w") as file:
            self.file = file
            while len(self.sim.end_hub.current_drones) < self.sim.nb_drone:
                for p, path in enumerate(self.sim.clean_path):
                    for i, hub in enumerate(path, 1):
                        if hub != self.sim.start_hub.name:
                            next: str = path[i]
                            available = len(self.sim.hubs[next].current_drones)
                            if available > 0:
                                move = min(available, self.sim.move[p])
                                for _ in range(move):
                                    drone = self.sim.hubs[
                                        next].current_drones.pop(0)
                                    self.sim.hubs[
                                        hub].current_drones.append(drone)
                                    if hub.startswith("-"):
                                        self.file.write(
                                            f"{drone.id}-{next}-{hub[1:]} ")
                                    else:
                                        self.file.write(f"{drone.id}-{hub} ")
                self.file.write("\n")
            self.sim.start_hub.current_drones = self.sim.end_hub.current_drones
            self.sim.end_hub.current_drones = []

    def to_screen(self, x: int, y: int) -> tuple[int, int]:
        padding = 140
        w = self.screen.get_width() - 2 * padding
        h = self.screen.get_height() - 2 * padding
        range_x = self.max_x - self.min_x or 1
        range_y = self.max_y - self.min_y or 1
        scale = min(w / range_x, h / range_y)
        offset_x = padding + (w - range_x * scale) / 2
        offset_y = padding + (h - range_y * scale) / 2
        return (
            int(offset_x + (x - self.min_x) * scale),
            int(offset_y + (y - self.min_y) * scale))

    def bounds(self) -> None:
        all_x = [h.coord[0] for h in self.sim.hubs.values()]
        all_y = [h.coord[1] for h in self.sim.hubs.values()]
        self.min_x, self.max_x = min(all_x), max(all_x)
        self.min_y, self.max_y = min(all_y), max(all_y)

    def get_hexa(self, x: int, y: int) -> list[tuple[float, float]]:
        corners: list[tuple[float, float]] = []
        scale = 20
        corners.append((x-scale, y))
        corners.append((x-scale/2, y-scale*(math.sqrt(3)/2)))
        corners.append((x+scale/2, y-scale*(math.sqrt(3)/2)))
        corners.append((x+scale, y))
        corners.append((x+scale/2, y+scale*(math.sqrt(3)/2)))
        corners.append((x-scale/2, y+scale*(math.sqrt(3)/2)))
        return corners

    def get_diamond(self, x: int, y: int) -> list[tuple[float, float]]:
        corners: list[tuple[float, float]] = []
        scale = 10
        corners.append((x, y + scale))
        corners.append((x - scale, y))
        corners.append((x, y - scale))
        corners.append((x + scale, y))
        return corners

    def display(self) -> None:
        # draw end screen
        current_size = (self.screen.get_width(), self.screen.get_height())
        if self.back is None or self.back.get_size() != current_size:
            self.scale_back()
        if self.back is not None:
            self.screen.blit(self.back, (0, 0))

        # draw the connection lines
        for (h1, h2), (con, _) in self.sim.connect.items():
            color = (255, 255, 255)
            hub1 = self.sim.hubs[h1]
            hub2 = self.sim.hubs[h2]
            x1, y1 = self.to_screen(*hub1.coord)
            x2, y2 = self.to_screen(*hub2.coord)
            if Type.BLOCKED in con.type:
                color = colors["red"]
            if Type.PRIORITY in con.type:
                color = colors["green"]
            if Type.BLOCKED in con.type and Type.PRIORITY in con.type:
                color = (128, 64, 0)
            pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 6)
            if Type.RESTRICTED in con.type:
                color = colors["coral"]
                corners = self.get_diamond((x1 + x2)//2, (y1 + y2)//2)
                pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 6)
                pygame.draw.polygon(self.screen, colors["black"], corners, 5)
                pygame.draw.polygon(self.screen, color, corners)
            if Type.PRIORITY in con.type and Type.RESTRICTED in con.type:
                color = (128, 128, 40)
                corners = self.get_diamond((x1 + x2)//2, (y1 + y2)//2)
                pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 6)
                pygame.draw.polygon(self.screen, colors["black"], corners, 5)
                pygame.draw.polygon(self.screen, color, corners)
            if Type.RESTRICTED in con.type and Type.BLOCKED in con.type:
                color = (255, 64, 40)
                corners = self.get_diamond((x1 + x2)//2, (y1 + y2)//2)
                pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 6)
                pygame.draw.polygon(self.screen, colors["black"], corners, 5)
                pygame.draw.polygon(self.screen, color, corners)

        # draw the hubs
        for hub in self.sim.hubs.values():
            x, y = self.to_screen(*hub.coord)
            corners = self.get_hexa(x, y)
            size = 40
            if type(hub) is Sim.Hub:
                pygame.draw.polygon(
                    self.screen, colors["white"], corners, 24)
                if hub.type != Type.NORMAL:
                    if hub.type == Type.RESTRICTED:
                        pygame.draw.polygon(
                            self.screen, colors["coral"], corners, 20)
                    if hub.type == Type.BLOCKED:
                        pygame.draw.polygon(
                            self.screen, colors["red"], corners, 20)
                    if hub.type == Type.PRIORITY:
                        pygame.draw.polygon(
                            self.screen, colors["green"], corners, 20)
                    pygame.draw.polygon(
                        self.screen, colors["white"], corners, 1)
                if hub.color == "rainbow":
                    self.draw_rainbow(hub, corners)
                else:
                    pygame.draw.polygon(
                        self.screen, pygame.Color(hub.colorRGB), corners)
                    text = self.font.render(
                        f"{hub.name}: {len(hub.current_drones)}/"
                        f"{hub.max_drones}", True, (255, 255, 255))
                    self.screen.blit(
                        text, (x - text.get_width() // 2, y + size + 26))
        self.update_animations()
        self.draw_drones()
        # draw the stats
        font = pygame.font.SysFont('Arial', 32)
        text = font.render(
            "Map Stats:", True, (colors["purple"]))
        self.screen.blit(text, (20, 20))
        text = font.render(
            f"Turn: {self.turn}/{self.sim.cost}", True, (colors["purple"]))
        self.screen.blit(text, (20, 52))
        text = font.render(
            f"Path used: {len(self.sim.clean_path)}", True, (colors["purple"]))
        self.screen.blit(text, (20, 84))
        text = font.render(
            f"Speed: {(self.speed * 100):.2f}", True, (colors["purple"]))
        self.screen.blit(text, (20, 116))
        # draw the end screen
        if len(self.sim.end_hub.current_drones) == self.sim.nb_drone:
            overlay = pygame.Surface(
                (self.screen.get_width(),
                 self.screen.get_height()), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            big_font = pygame.font.SysFont('Arial', 64)
            text = big_font.render(
                f"ALL DRONES ARRIVED IN {self.sim.cost} TURNS", True,
                (0, 255, 0))
            text_rect = text.get_rect(
                center=(self.screen.get_width() // 2,
                        self.screen.get_height() // 2))
            self.screen.blit(text, text_rect)

        pygame.display.flip()

    def draw_rainbow(self, hub: Sim.Hub, corners: list) -> None:
        x, y = self.to_screen(*hub.coord)
        for r in range(30, 0, -1):
            hue = (30 - r) / 30
            color = pygame.Color(0)
            color.hsva = (hue * 360, 100, 100, 100)
            pygame.draw.polygon(self.screen, color, corners, r)
        text = self.font.render(
            f"{hub.name}: {len(hub.current_drones)}/{hub.max_drones}",
            True, (255, 255, 255))
        self.screen.blit(text, (x - text.get_width() // 2, y + 66))

    def run(self) -> None:
        running = True
        auto = False
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RIGHT:
                        if self.animations == []:
                            if self.turn < self.sim.cost:
                                self.turn += 1
                            self.next_turn()
                    if event.key == pygame.K_LEFT:
                        if self.animations == []:
                            if self.turn > 0:
                                self.turn -= 1
                            self.prev_turn()
                    if event.key == pygame.K_c and (
                         pygame.key.get_mods() & pygame.KMOD_CTRL):
                        running = False
                    if event.key == pygame.K_UP:
                        self.speed += self.speed/100 * 10
                    if event.key == pygame.K_DOWN:
                        self.speed -= self.speed/100 * 10
                    if event.key == pygame.K_KP_ENTER:
                        if auto:
                            auto = False
                        else:
                            auto = True

            if auto is True:
                if self.animations == []:
                    if self.turn < self.sim.cost:
                        self.turn += 1
                    self.next_turn()
            self.time += self.clock.tick(60) / 1000.0
            self.display()

        pygame.quit()
