import math
from game.map import TILE_SIZE, GAME_MAP

class Raycaster:
    def __init__(self, fov=60):
        self.fov = fov  # degrees
        self.max_depth = 2000
        self.render_width = 160  # reduced resolution for performance

    def cast_rays(self, player_x, player_y, player_angle, width):
        """
        Cast rays from player perspective and return wall distances for each column.
        Returns list of distances that will be scaled to screen width.
        """
        rays = []
        half_fov = self.fov / 2
        angle_step = self.fov / self.render_width

        for col in range(self.render_width):
            # ray angle relative to player
            ray_angle_offset = -half_fov + col * angle_step
            ray_angle = player_angle + ray_angle_offset
            ray_rad = math.radians(ray_angle)

            # cast ray
            dist = self._cast_single_ray(player_x, player_y, ray_rad)
            rays.append(dist)

        return rays

    def _cast_single_ray(self, x, y, angle):
        """Cast a single ray and return distance to wall."""
        start_x, start_y = x, y
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        step = 2.0  # pixel step size

        for _ in range(int(self.max_depth / step)):
            x += cos_a * step
            y += sin_a * step

            if self._is_wall(x, y):
                return math.hypot(x - start_x, y - start_y)

        return self.max_depth

    def _is_wall(self, x, y):
        """Check if position hits a wall."""
        gx = int(x // TILE_SIZE)
        gy = int(y // TILE_SIZE)
        if gy < 0 or gy >= len(GAME_MAP) or gx < 0 or gx >= len(GAME_MAP[0]):
            return True
        return GAME_MAP[gy][gx] == 1
