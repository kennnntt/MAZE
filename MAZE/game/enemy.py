import math
import pygame
from game.map import TILE_SIZE

class Enemy:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.radius = 12
        self.speed = 200.0  # pixels per second

    def update(self, player, dt, game_map):
        # move toward player with simple collision against walls
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)
        if dist == 0:
            return
        nx = dx / dist
        ny = dy / dist
        vx = nx * self.speed * dt
        vy = ny * self.speed * dt
        self.move(vx, vy, game_map)

    def move(self, vx, vy, game_map):
        newx = self.x + vx
        newy = self.y + vy
        if not self._is_wall(newx, self.y, game_map):
            self.x = newx
        if not self._is_wall(self.x, newy, game_map):
            self.y = newy

    def _is_wall(self, x, y, game_map):
        gx = int(x // TILE_SIZE)
        gy = int(y // TILE_SIZE)
        if gy < 0 or gy >= len(game_map) or gx < 0 or gx >= len(game_map[0]):
            return True
        return game_map[gy][gx] == 1

    def draw(self, surface):
        pygame.draw.circle(surface, (40, 200, 40), (int(self.x), int(self.y)), self.radius)
