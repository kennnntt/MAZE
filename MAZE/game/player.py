import math
import pygame
from game.map import TILE_SIZE

class Player:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.angle = 0.0  # degrees
        self.radius = 10
        self.speed = 150.0  # pixels per second
        self.rot_speed = 120.0  # degrees per second

    def update(self, keys, dt, game_map):
        # rotation (camera)
        if keys[pygame.K_LEFT]:
            self.angle -= self.rot_speed * dt
        if keys[pygame.K_RIGHT]:
            self.angle += self.rot_speed * dt

        rad = math.radians(self.angle)
        cos = math.cos(rad)
        sin = math.sin(rad)

        vx = 0.0
        vy = 0.0
        if keys[pygame.K_w]:
            vx += cos * self.speed * dt
            vy += sin * self.speed * dt
        if keys[pygame.K_s]:
            vx -= cos * self.speed * dt
            vy -= sin * self.speed * dt
        if keys[pygame.K_a]:
            vx += sin * self.speed * dt
            vy += -cos * self.speed * dt
        if keys[pygame.K_d]:
            vx += -sin * self.speed * dt
            vy += cos * self.speed * dt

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
        cx = int(self.x)
        cy = int(self.y)
        rad = math.radians(self.angle)
        # triangle pointing in facing direction
        p1 = (cx + math.cos(rad) * self.radius * 2, cy + math.sin(rad) * self.radius * 2)
        p2 = (cx + math.cos(rad + 2.5) * self.radius, cy + math.sin(rad + 2.5) * self.radius)
        p3 = (cx + math.cos(rad - 2.5) * self.radius, cy + math.sin(rad - 2.5) * self.radius)
        pygame.draw.polygon(surface, (200, 40, 40), [p1, p2, p3])
        pygame.draw.circle(surface, (40, 40, 200), (cx, cy), 2)
