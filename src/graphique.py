from src.color import colors
from src.fly_in import Type, Sim
import math
import pygame


class DroneMap:
    """Interactive pygame visualization for drone simulation.

    Manages the complete rendering pipeline including zone drawing, connection
    lines, drone sprites, animations, and user interface elements. Provides
    keyboard controls for navigating through simulation turns.

    The coordinate system:
    - Map coordinates: Integer (x, y) from map file
    - Screen coordinates: Scaled and padded pixel positions
    - Y-axis is NOT flipped (pygame default: Y increases downward)

    Attributes:
        sim: Reference to Sim instance with zone network and drone state.
        screen: Pygame display surface (resizable 2500x1800 default).
        clock: Pygame clock for frame rate control (60 FPS).
        font: Arial 14pt font for zone labels.
        drone_img: Loaded and scaled drone sprite image (60x60 pixels).
        original_back: Original background image (simon.jpeg subsection).
        back: Scaled background image matching current screen size.
        time: Accumulated time for animation sine waves.
        turn: Current simulation turn being displayed.
        animations: List of active drone movement animations.
        speed: Animation interpolation speed (0.009 = slow, higher = faster).
        offset: Staggering offset for multiple simultaneous animations.
        min_x, max_x, min_y, max_y: Bounding box of all hub coordinates.
    """
    def __init__(self, sim: Sim, name: str) -> None:
        """Initialize pygame visualization system.

        Sets up display window, loads assets, calculates coordinate bounds,
        and prepares the rendering pipeline.

        Args:
            sim: Simulation instance containing zone network and state.
            name: Map filename to display in window title.

        Side Effects:
            - Initializes pygame subsystem
            - Creates 2500x1800 resizable window
            - Loads drone.png and simon.jpeg from assets/ directory
            - Calculates coordinate bounds from all hubs
            - Scales background to initial window size

        Note:
            Requires assets/drone.png and assets/simon.jpeg to exist.
            Will raise pygame errors if files are missing.
        """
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
        """Rescale background image to match current window dimensions.

        Called during initialization and whenever the window is resized.
        Maintains background image coverage across entire viewport.

        Side Effects:
            Updates self.back with newly scaled background surface.
        """
        screen_width = self.screen.get_width()
        screen_height = self.screen.get_height()
        self.back = pygame.transform.scale(
            self.original_back, (screen_width, screen_height))

    def next_turn(self) -> None:
        """Advance simulation one turn forward with animations.

        Processes all drone movements for the next turn by:
        1. Iterating through each path in reversed clean_path
        2. Moving drones from current positions to next hubs
        3. Creating smooth interpolation animations
        4. Respecting path-specific move capacities

        The function creates animation dictionaries for each moving drone
        with staggered start times to visualize multiple simultaneous
        movements clearly.

        Animation structure:
        {
            'drone': Drone instance,
            'start': (x, y) screen coordinates,
            'end': (x, y) screen coordinates,
            'progress': 0.0-1.0 interpolation value,
            'target_hub': destination hub name,
            'speed': base speed + stagger offset
        }

        Side Effects:
            - Removes drones from source hub current_drones lists
            - Creates animations in self.animations
            - Increments self.offset for visual staggering
            - Does NOT add drones to target hubs (done in update_animations)

        Note:
            Paths must be reversed (end-to-start) for this traversal.
            Uses path indices to look up move capacity in sim.move.
        """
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
        """Update all active animations and finalize completed movements.

        Increments progress for each animation, and when an animation reaches
        100% completion (progress >= 1.0):
        1. Adds drone to target hub's current_drones list
        2. Removes animation from active list

        This ensures drones are only added to hubs once their visual
        movement is complete, maintaining consistency between rendered
        state and logical state.

        Side Effects:
            - Increments animation progress values
            - Appends drones to target hub current_drones
            - Removes completed animations from self.animations
        """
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
        """Render all drones as animated sprites.

        Draws two categories of drones:
        1. Static drones at hubs: Single sprite with sine-wave bobbing
        2. Moving drones: Interpolated positions with faster bobbing

        Bobbing animation:
        - Static: sin(time * 2) * 10 pixels (slow, large)
        - Moving: sin(time * 10) * 5 pixels (fast, small)

        Uses self.time which accumulates every frame for smooth motion.

        Side Effects:
            Blits drone sprites to self.screen at calculated positions.

        Note:
            Only renders one sprite per hub even if multiple drones present.
            Moving drones render individually during interpolation.
        """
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
        """Rewind simulation one turn backward with animations.

        Identical logic to next_turn() but traverses paths in forward
        direction (start-to-end) to reverse movements.

        Side Effects:
            - Removes drones from current positions
            - Creates backward movement animations
            - Increments self.offset for staggering

        Note:
            Reverses the reversed paths (double reversal = forward).
        """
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
        """Execute complete simulation and write output file.

        Runs the full simulation from start to end without animation,
        writing turn-by-turn movements to output.txt in the format:

        D1-hub1 D2-hub2 D3-hub1
        D1-hub3 D2-hub4
        ...

        Where each line represents one turn, and each entry shows a drone
        moving to a destination hub. Restricted zone connections are
        formatted as "D1-source-destination" to show the 2-turn movement.

        After completion, resets drone positions for visualization:
        - Moves all drones from end_hub back to start_hub
        - Clears end_hub current_drones list

        This allows the visualization to replay the simulation from the
        beginning using next_turn()/prev_turn().

        Side Effects:
            - Creates/overwrites output.txt
            - Modifies drone positions in all hubs
            - Writes formatted turn output to file

        Output Format:
            Each line: space-separated "DroneID-HubName" entries
            Restricted: "DroneID-SourceHub-DestHub" for 2-turn movements
            Trailing space after each entry, newline after each turn
        """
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
                                            f"{drone.id}-{next}-{hub[1:]}")
                                        print(f"{drone.id}-{next}-{hub[1:]}",
                                              end="")
                                    else:
                                        self.file.write(f"{drone.id}-{hub} ")
                                        print(f"{drone.id}-{hub} ", end="")
                self.file.write("\n")
                print()
            self.sim.start_hub.current_drones = self.sim.end_hub.current_drones
            self.sim.end_hub.current_drones = []

    def to_screen(self, x: int, y: int) -> tuple[int, int]:
        """Convert map coordinates to screen pixel coordinates.

        Applies scaling and centering to fit all hubs within the viewport
        with padding. Maintains aspect ratio by choosing the smaller of
        width and height scale factors.

        Coordinate transformation:
        1. Calculate available space (screen - 2*padding)
        2. Determine scale from coordinate ranges
        3. Center smaller dimension
        4. Apply scale and offset

        Args:
            x: Map x-coordinate (from hub.coord[0]).
            y: Map y-coordinate (from hub.coord[1]).

        Returns:
            Tuple of (screen_x, screen_y) in pixel coordinates.

        Note:
            Padding of 140 pixels on all sides ensures hubs don't touch edges.
            Handles degenerate cases (all hubs at same x or y) with 'or 1'.
        """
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
        """Calculate bounding box of all hub coordinates.

        Finds minimum and maximum x and y values across all hubs to
        determine the coordinate space that needs to be displayed.

        Side Effects:
            Sets self.min_x, self.max_x, self.min_y, self.max_y.

        Note:
            Called once during initialization before rendering.
            Does not account for virtual Restricted_con nodes which
            are created after parsing.
        """
        all_x = [h.coord[0] for h in self.sim.hubs.values()]
        all_y = [h.coord[1] for h in self.sim.hubs.values()]
        self.min_x, self.max_x = min(all_x), max(all_x)
        self.min_y, self.max_y = min(all_y), max(all_y)

    def get_hexa(self, x: int, y: int) -> list[tuple[float, float]]:
        """Generate hexagon corner coordinates centered at (x, y).

        Creates a flat-topped hexagon with 20-pixel radius for zone rendering.
        Corners are ordered clockwise starting from left-center.

        Hexagon geometry:
        - Flat top/bottom (horizontal edges)
        - Side length: 20 pixels
        - Height: 20 * sqrt(3) ≈ 34.64 pixels

        Args:
            x: Center x-coordinate in screen pixels.
            y: Center y-coordinate in screen pixels.

        Returns:
            List of 6 (x, y) tuples defining hexagon corners.

        Corner order:
            0: Left-center
            1: Top-left
            2: Top-right
            3: Right-center
            4: Bottom-right
            5: Bottom-left
        """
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
        """Generate diamond (rotated square) corners centered at (x, y).

        Creates a 10-pixel radius diamond for marking restricted zone
        connections. Oriented with points at cardinal directions.

        Args:
            x: Center x-coordinate in screen pixels.
            y: Center y-coordinate in screen pixels.

        Returns:
            List of 4 (x, y) tuples defining diamond corners.

        Corner order:
            0: Bottom (y+scale)
            1: Left (x-scale)
            2: Top (y-scale)
            3: Right (x+scale)
        """
        corners: list[tuple[float, float]] = []
        scale = 10
        corners.append((x, y + scale))
        corners.append((x - scale, y))
        corners.append((x, y - scale))
        corners.append((x + scale, y))
        return corners

    def display(self) -> None:
        """Render complete frame including background, zones, connections,
        drones, and UI.

        Rendering order (back to front):
        1. Background image (scaled to window)
        2. Connection lines (white/red/green/coral based on type)
        3. Zone hexagons (colored by zone type and metadata)
        4. Drone sprites (static and animated)
        5. Statistics overlay (turn count, path count, speed)
        6. Victory screen (if all drones arrived)

        Connection colors:
        - White: Normal
        - Red: Blocked
        - Green: Priority
        - Coral: Restricted (with diamond marker)
        - Mixed colors for combinations

        Zone rendering:
        - White outline (24px thick)
        - Inner fill based on zone type:
            * Coral: Restricted
            * Red: Blocked
            * Green: Priority
        - Custom color or rainbow effect from metadata
        - Label showing "name: current/max" drones

        Side Effects:
            - Updates self.back if window was resized
            - Calls update_animations() to progress movements
            - Blits all visual elements to self.screen
            - Calls pygame.display.flip() to present frame

        Note:
            Frame rate controlled by self.clock.tick(60) in run() loop.
        """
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
        """Render hub with rainbow gradient effect using HSV color cycling.

        Creates concentric hexagon outlines with colors cycling through
        the HSV hue spectrum. Used for special "rainbow" color metadata.

        The effect:
        - 30 layers from outer (r=30) to inner (r=1)
        - Hue cycles 0°-360° from outer to inner
        - Full saturation and value (bright, vivid colors)

        Args:
            hub: Hub instance with color="rainbow".
            corners: Pre-calculated hexagon corners (unused, redundant param).

        Side Effects:
            Draws 30 concentric hexagons with HSV-based rainbow colors.
            Renders white text label below hexagon.

        Note:
            The corners parameter is not actually used - the function
            recalculates screen position internally. This is a design flaw.
        """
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
        """Execute main event loop with keyboard controls and auto-play.

        Runs at 60 FPS, processing user input and rendering frames until
        the window is closed or Ctrl+C is pressed.

        Keyboard Controls:
            RIGHT: Advance to next turn (if animations complete)
            LEFT: Rewind to previous turn (if animations complete)
            UP: Increase animation speed by 10%
            DOWN: Decrease animation speed by 10%
            CTRL+C: Quit simulation
            KEYPAD ENTER: Toggle auto-advance mode

        Auto-play mode:
            When enabled, automatically advances turns once animations
            complete, creating a continuous playback effect.

        Side Effects:
            - Increments self.time for animation sine waves
            - Calls next_turn()/prev_turn() based on input
            - Updates self.speed from keyboard
            - Calls display() every frame
            - Quits pygame on exit

        Note:
            Animations block turn changes - must complete before
            next_turn()/prev_turn() will trigger.
        """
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
