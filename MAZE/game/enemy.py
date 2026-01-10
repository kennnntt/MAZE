import math
import random
import pygame
from game.map import TILE_SIZE, GAME_MAP

class Enemy:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.radius = 12
        self.speed = 200.0  # pixels per second
        # behavior state
        self.state = 'roam'  # 'roam' or 'chase'
        self.base_speed = self.speed
        self.max_speed = self.speed * 2.0
        self.roam_target = None
        self.roam_change_interval = 4.0 + random.random() * 3.0
        self.roam_timer = 0.0
        self.detection_radius = 220.0

    def update(self, player, dt, game_map):
        # decide state based on distance to player
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)

        # hysteresis: chase when within detection_radius, roam otherwise
        if dist <= self.detection_radius:
            self.state = 'chase'
        else:
            # small chance to stay chasing briefly if close recently
            if self.state == 'chase' and dist <= self.detection_radius * 1.2:
                self.state = 'chase'
            else:
                self.state = 'roam'

        if self.state == 'chase':
            # chase player more directly but a bit slower for balance
            target_dx = dx
            target_dy = dy
            target_dist = dist
            if target_dist == 0:
                return
            nx = target_dx / target_dist
            ny = target_dy / target_dist
            current_speed = self.base_speed * 0.95
            current_speed = min(current_speed, getattr(self, 'max_speed', current_speed))
            vx = nx * current_speed * dt
            vy = ny * current_speed * dt
            self.move(vx, vy, game_map)
        else:
            # roaming: pick a roam target and move toward it with faster speed
            self.roam_timer += dt
            if self.roam_target is None or self.roam_timer >= self.roam_change_interval:
                self._pick_roam_target()
                self.roam_timer = 0.0
                self.roam_change_interval = 3.0 + random.random() * 4.0

            tx, ty = self.roam_target
            rdx = tx - self.x
            rdy = ty - self.y
            rdist = math.hypot(rdx, rdy)
            if rdist < 6.0:
                # reached target — pick a new one next tick
                self.roam_target = None
            else:
                nx = rdx / rdist
                ny = rdy / rdist
                current_speed = self.base_speed * 1.5
                current_speed = min(current_speed, getattr(self, 'max_speed', current_speed))
                vx = nx * current_speed * dt
                vy = ny * current_speed * dt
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

    def _pick_roam_target(self):
        empties = []
        for gy, row in enumerate(GAME_MAP):
            for gx, cell in enumerate(row):
                if cell == 0:
                    empties.append((gx * TILE_SIZE + TILE_SIZE // 2, gy * TILE_SIZE + TILE_SIZE // 2))
        if not empties:
            self.roam_target = (self.x, self.y)
            return
        self.roam_target = random.choice(empties)

    def draw(self, surface):
        pygame.draw.circle(surface, (40, 200, 40), (int(self.x), int(self.y)), self.radius)
