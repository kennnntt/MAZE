import sys
import time
import math
import pygame
from game.map import GAME_MAP, TILE_SIZE
from game.player import Player
from game.enemy import Enemy
from game.leaderboard import Leaderboard
from game.raycaster import Raycaster

pygame.init()
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
print(f"Game running at {WIDTH}x{HEIGHT} (fullscreen)")
pygame.display.set_caption('MAZE — First Person')
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 28)

# place player near an open cell
start_px = 3 * TILE_SIZE + TILE_SIZE // 2
start_py = 3 * TILE_SIZE + TILE_SIZE // 2
player = Player(start_px, start_py)
enemy = Enemy(25 * TILE_SIZE + TILE_SIZE // 2, 20 * TILE_SIZE + TILE_SIZE // 2)
leaderboard = Leaderboard('scores.json')
raycaster = Raycaster(fov=70)


def draw_3d(surface, rays, player_x, player_y, player_angle, enemy_x, enemy_y):
    """Draw first-person 3D view using raycasting."""
    width = surface.get_width()
    height = surface.get_height()
    
    # draw ceiling (dark blue)
    pygame.draw.rect(surface, (20, 30, 60), (0, 0, width, height // 2))
    
    # draw floor (dark green)
    pygame.draw.rect(surface, (40, 60, 20), (0, height // 2, width, height // 2))
    
    # draw walls with color variation
    col_width = max(1, width // len(rays))
    for col, dist in enumerate(rays):
        if dist < 1:
            dist = 1
        
        # wall height inversely proportional to distance
        wall_height = min(height, int(height * 100 / max(1, dist)))
        wall_top = (height - wall_height) // 2
        
        # color based on distance (fog effect) with vibrant base color
        brightness = max(30, 255 - min(225, dist / 3))
        
        # alternate wall colors (red/orange tint with distance variation)
        base_r = 200 + int(30 * math.sin(col / 20))
        base_g = 100 + int(50 * math.cos(col / 25))
        base_b = 80
        
        color_r = int(base_r * brightness / 255)
        color_g = int(base_g * brightness / 255)
        color_b = int(base_b * brightness / 255)
        
        color = (max(20, color_r), max(20, color_g), max(20, color_b))
        
        rect = pygame.Rect(col * col_width, wall_top, col_width + 1, wall_height)
        pygame.draw.rect(surface, color, rect)
        
        # add vertical line for definition
        pygame.draw.line(surface, (50, 50, 50), (col * col_width, wall_top), (col * col_width, wall_top + wall_height), 1)
    
    # check if enemy is visible and close
    dx = enemy_x - player_x
    dy = enemy_y - player_y
    enemy_dist = math.hypot(dx, dy)
    enemy_angle = math.degrees(math.atan2(dy, dx))
    player_angle_deg = player_angle % 360
    angle_diff = (enemy_angle - player_angle_deg) % 360
    if angle_diff > 180:
        angle_diff = 360 - angle_diff
    
    # if enemy is in front and reasonably close, show warning
    if enemy_dist < 600 and angle_diff < 60:
        warning = font.render(f"ENEMY NEAR! ({int(enemy_dist)}px)", True, (255, 50, 50))
        surface.blit(warning, (width // 2 - warning.get_width() // 2, height - 60))


def draw_minimap(surface, player_x, player_y, player_angle, enemy_x, enemy_y):
    """Draw minimap in top-right corner."""
    minimap_size = 180
    minimap_x = surface.get_width() - minimap_size - 10
    minimap_y = 10
    tile_scale = minimap_size / max(len(GAME_MAP[0]), len(GAME_MAP))
    
    # background
    pygame.draw.rect(surface, (10, 10, 10), (minimap_x, minimap_y, minimap_size, minimap_size))
    pygame.draw.rect(surface, (100, 100, 100), (minimap_x, minimap_y, minimap_size, minimap_size), 2)
    
    # draw map tiles
    for gy, row in enumerate(GAME_MAP):
        for gx, cell in enumerate(row):
            mx = minimap_x + gx * tile_scale
            my = minimap_y + gy * tile_scale
            
            if cell == 1:  # wall
                color = (80, 80, 80)
            else:  # empty
                color = (30, 30, 30)
            
            pygame.draw.rect(surface, color, (mx, my, tile_scale, tile_scale))
            pygame.draw.rect(surface, (50, 50, 50), (mx, my, tile_scale, tile_scale), 1)
    
    # draw player
    px = minimap_x + (player_x / TILE_SIZE) * tile_scale
    py = minimap_y + (player_y / TILE_SIZE) * tile_scale
    pygame.draw.circle(surface, (0, 255, 0), (int(px), int(py)), 4)
    
    # draw player direction
    angle_rad = math.radians(player_angle)
    dir_length = 12
    end_x = px + math.cos(angle_rad) * dir_length
    end_y = py + math.sin(angle_rad) * dir_length
    pygame.draw.line(surface, (0, 255, 0), (px, py), (end_x, end_y), 2)
    
    # draw enemy
    ex = minimap_x + (enemy_x / TILE_SIZE) * tile_scale
    ey = minimap_y + (enemy_y / TILE_SIZE) * tile_scale
    pygame.draw.circle(surface, (255, 0, 0), (int(ex), int(ey)), 4)


def format_time(t):
    return f"{int(t)}.{int((t-int(t))*1000):03d}s"


def game_loop():
    caught = False
    start_time = time.time()
    show_leaderboard = False

    while True:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        keys = pygame.key.get_pressed()

        if not caught:
            player.update(keys, dt, GAME_MAP)
            enemy.update(player, dt, GAME_MAP)

        # check caught
        dist = math.hypot(player.x - enemy.x, player.y - enemy.y)
        if not caught and dist <= (player.radius + enemy.radius + 2):
            caught = True
            elapsed = time.time() - start_time
            leaderboard.add_score(elapsed)
            show_leaderboard = True

        # restart
        if keys[pygame.K_r] and caught:
            # reset positions
            player.x, player.y = start_px, start_py
            enemy.x, enemy.y = 25 * TILE_SIZE + TILE_SIZE // 2, 20 * TILE_SIZE + TILE_SIZE // 2
            start_time = time.time()
            caught = False
            show_leaderboard = False

        screen.fill((30, 30, 30))
        
        # cast rays and render 3D view
        rays = raycaster.cast_rays(player.x, player.y, player.angle, WIDTH)
        draw_3d(screen, rays, player.x, player.y, player.angle, enemy.x, enemy.y)
        draw_minimap(screen, player.x, player.y, player.angle, enemy.x, enemy.y)

        # HUD: timer
        if not caught:
            elapsed = time.time() - start_time
        timer_surf = font.render(f"Survive: {format_time(elapsed)}", True, (255, 255, 255))
        screen.blit(timer_surf, (10, 10))

        if caught:
            msg = font.render("Caught! Press R to restart", True, (255, 200, 50))
            screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, 10))

        if show_leaderboard:
            # draw top scores
            top = leaderboard.top(5)
            bx = WIDTH - 260
            by = 40
            pygame.draw.rect(screen, (20, 20, 20), (bx - 10, by - 10, 250, 28 + 22 * len(top)))
            header = font.render("Leaderboard (top)", True, (220, 220, 220))
            screen.blit(header, (bx, by))
            for i, entry in enumerate(top):
                line = font.render(f"{i+1}. {entry['time']}s", True, (200, 200, 200))
                screen.blit(line, (bx, by + 22 * (i + 1)))

        pygame.display.flip()


if __name__ == '__main__':
    game_loop()
