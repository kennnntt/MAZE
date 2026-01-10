import sys
import time
import math
import random
import pygame
from game.map import GAME_MAP, TILE_SIZE
from game.player import Player
from game.enemy import Enemy
from game.leaderboard import Leaderboard
from game.raycaster import Raycaster
import os

pygame.init()
try:
    pygame.mixer.init()
except Exception:
    pass
print('pygame.mixer.get_init() =', pygame.mixer.get_init())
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
enemies = [Enemy(25 * TILE_SIZE + TILE_SIZE // 2, 20 * TILE_SIZE + TILE_SIZE // 2)]
leaderboard = Leaderboard('scores.json')
raycaster = Raycaster(fov=70)
# difficulty params
for e in enemies:
    e.base_speed = e.speed
    e.max_speed = 400

# load enemy sprite and sounds (optional)
# assets live under the `game/assets` folder
assets_dir = os.path.join(os.path.dirname(__file__), 'game', 'assets')
enemy_sprite_path = os.path.join(assets_dir, 'enemy.png')
if os.path.exists(enemy_sprite_path):
    try:
        enemy_sprite = pygame.image.load(enemy_sprite_path).convert_alpha()
        print('Loaded enemy sprite:', enemy_sprite_path)
    except Exception:
        enemy_sprite = None
        enemy_sprite = None
        print('Failed to load enemy sprite:', enemy_sprite_path)
else:
    enemy_sprite = None

if enemy_sprite is None:
    # create fallback sprite (red circle)
    s = 64
    surf = pygame.Surface((s, s), pygame.SRCALPHA)
    pygame.draw.circle(surf, (200, 30, 30), (s//2, s//2), s//2)
    pygame.draw.circle(surf, (255, 120, 120), (s//2, s//2), s//2 - 6)
    enemy_sprite = surf

enemy_sprite_orig_size = enemy_sprite.get_size()

# spawn flags for this run
spawned_30 = False
spawned_beat = False

# intro flag
show_intro = True

# caught animation state defaults
caught_anim_active = False
caught_anim_start = 0.0
caught_anim_duration = 2.0
caught_score_recorded = False
# popups for spawn notifications
popups = []  # list of (text, expiry_time)

def add_popup(text, duration=2.5):
    popups.append((text, time.time() + duration))

# optional spawn sound
spawn_sound = None
spawn_sound_path = os.path.join(assets_dir, 'spawn.wav')
if os.path.exists(spawn_sound_path):
    try:
        spawn_sound = pygame.mixer.Sound(spawn_sound_path)
        print('Loaded spawn sound:', spawn_sound_path)
    except Exception:
        spawn_sound = None
        print('Failed to load spawn sound:', spawn_sound_path)

# caught sound
caught_sound = None
caught_sound_path = os.path.join(assets_dir, 'caught.wav')
if os.path.exists(caught_sound_path):
    try:
        caught_sound = pygame.mixer.Sound(caught_sound_path)
        print('Loaded caught sound:', caught_sound_path)
    except Exception:
        caught_sound = None
        print('Failed to load caught sound:', caught_sound_path)

# attempt to load goodbye sound (used for final caught)
goodbye_sound = None
goodbye_path = os.path.join(assets_dir, 'goodbye.wav')
if os.path.exists(goodbye_path):
    try:
        goodbye_sound = pygame.mixer.Sound(goodbye_path)
        print('Loaded goodbye sound:', goodbye_path)
    except Exception:
        goodbye_sound = None
        print('Failed to load goodbye sound:', goodbye_path)

# achievement (2-minute) sound
achievement_sound = None
achievement_path = os.path.join(assets_dir, 'achievement_2min.wav')
if os.path.exists(achievement_path):
    try:
        achievement_sound = pygame.mixer.Sound(achievement_path)
        print('Loaded achievement sound:', achievement_path)
    except Exception:
        achievement_sound = None
        print('Failed to load achievement sound:', achievement_path)

# played flags
played_2min = False

def find_random_spawn():
    empties = []
    for gy, row in enumerate(GAME_MAP):
        for gx, cell in enumerate(row):
            if cell == 0:
                # center of tile
                empties.append((gx * TILE_SIZE + TILE_SIZE // 2, gy * TILE_SIZE + TILE_SIZE // 2))
    if not empties:
        return start_px, start_py
    return random.choice(empties)


def draw_3d(surface, rays, player_x, player_y, player_angle, enemies_list):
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
    
    # check enemies and draw sprites for visible ones
    player_angle_deg = player_angle % 360
    half_fov = raycaster.fov / 2
    any_warning = False
    for en in enemies_list:
        dx = en.x - player_x
        dy = en.y - player_y
        enemy_dist = math.hypot(dx, dy)
        enemy_angle = math.degrees(math.atan2(dy, dx))
        angle_diff = (enemy_angle - player_angle_deg) % 360
        if angle_diff > 180:
            angle_diff = 360 - angle_diff

        if enemy_dist < 600 and angle_diff < 60:
            any_warning = True

        # billboard draw
        diff_signed = ((enemy_angle - player_angle_deg + 540) % 360) - 180
        if abs(diff_signed) <= half_fov:
            rays_count = len(rays)
            ray_idx = int((diff_signed + half_fov) / (raycaster.fov) * rays_count)
            ray_idx = max(0, min(rays_count - 1, ray_idx))
            if enemy_dist < rays[ray_idx]:
                screen_x = width // 2 + int((diff_signed / half_fov) * (width // 2))
                scale = max(0.2, min(3.0, 350.0 / max(1.0, enemy_dist)))
                sw = int(enemy_sprite_orig_size[0] * scale)
                sh = int(enemy_sprite_orig_size[1] * scale)
                ssurf = pygame.transform.smoothscale(enemy_sprite, (sw, sh))
                sx = int(screen_x - sw // 2)
                sy = int((height // 2) - sh // 2)
                surface.blit(ssurf, (sx, sy))

    if any_warning:
        # simple warning if any enemy is close
        warning = font.render("ENEMIES NEAR!", True, (255, 50, 50))
        surface.blit(warning, (width // 2 - warning.get_width() // 2, height - 60))

    # draw popups (top center)
    nowt = time.time()
    y = 10
    remaining = []
    for text, expiry in popups:
        if expiry > nowt:
            t_surf = font.render(text, True, (255, 220, 180))
            surface.blit(t_surf, (width // 2 - t_surf.get_width() // 2, y))
            y += t_surf.get_height() + 6
            remaining.append((text, expiry))
    popups[:] = remaining


def draw_intro(surface):
    w, h = surface.get_size()
    surface.fill((10, 10, 10))
    title = "MAZE: Job Hunt"
    lines = [
        "Backstory:",
        "You need to apply for a job / training. The 'job application' will chase you.",
        "Survive as long as you can. Enemies (applications) spawn over time.",
        "Controls: W A S D to move, Left/Right arrows to look, R to restart.",
        "Press Enter to start"
    ]
    title_s = pygame.font.SysFont(None, 48).render(title, True, (240, 200, 80))
    surface.blit(title_s, (w//2 - title_s.get_width()//2, 80))
    y = 160
    for line in lines:
        ls = font.render(line, True, (220, 220, 220))
        
        surface.blit(ls, (w//2 - ls.get_width()//2, y))
        y += ls.get_height() + 12


def draw_minimap(surface, player_obj, enemies_list, game_map):
    """Draw a small top-down minimap in the upper-right corner."""
    map_h = len(game_map)
    map_w = len(game_map[0]) if map_h > 0 else 0
    if map_w == 0 or map_h == 0:
        return

    # configuration
    margin = 12
    max_width = 260
    # pick tile pixel size so whole map fits
    tile_px = max(3, min(12, max_width // map_w))
    minimap_w = tile_px * map_w
    minimap_h = tile_px * map_h

    x0 = WIDTH - minimap_w - margin
    y0 = margin

    msurf = pygame.Surface((minimap_w, minimap_h), pygame.SRCALPHA)
    msurf.fill((10, 10, 10, 180))

    # draw tiles
    for gy, row in enumerate(game_map):
        for gx, cell in enumerate(row):
            rect = pygame.Rect(gx * tile_px, gy * tile_px, tile_px, tile_px)
            if cell == 1:
                pygame.draw.rect(msurf, (40, 40, 40), rect)
            else:
                pygame.draw.rect(msurf, (140, 140, 140), rect)

    # draw grid border
    pygame.draw.rect(msurf, (200, 200, 200), (0, 0, minimap_w, minimap_h), 1)

    # draw enemies
    for en in enemies_list:
        ex = int((en.x / TILE_SIZE) * tile_px)
        ey = int((en.y / TILE_SIZE) * tile_px)
        pygame.draw.circle(msurf, (200, 40, 40), (ex, ey), max(2, tile_px // 2))

    # draw player on minimap (triangle showing facing)
    px = (player_obj.x / TILE_SIZE) * tile_px
    py = (player_obj.y / TILE_SIZE) * tile_px
    pxi = int(px)
    pyi = int(py)
    pygame.draw.circle(msurf, (60, 180, 255), (pxi, pyi), max(3, tile_px // 2))
    # facing line
    ang = math.radians(player_obj.angle)
    nx = math.cos(ang)
    ny = math.sin(ang)
    lx = int(pxi + nx * tile_px * 1.5)
    ly = int(pyi + ny * tile_px * 1.5)
    pygame.draw.line(msurf, (255, 255, 255), (pxi, pyi), (lx, ly), 2)

    surface.blit(msurf, (x0, y0))





def format_time(t):
    return f"{int(t)}.{int((t-int(t))*1000):03d}s"


def game_loop():
    global spawned_30, spawned_beat, caught_anim_active, caught_anim_start, caught_anim_duration, caught_score_recorded, played_2min, show_intro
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

        # handle intro screen
        if show_intro:
            draw_intro(screen)
            pygame.display.flip()
            if keys[pygame.K_RETURN] or keys[pygame.K_SPACE]:
                show_intro = False
                start_time = time.time()
                played_2min = False
                spawned_30 = False
                spawned_beat = False
                popups.clear()
            continue

        # time and dynamic difficulty
        now = time.time()
        if not caught:
            elapsed = now - start_time
            # gradually increase enemy speed with time (capped)
            for e in enemies:
                e.speed = min(e.max_speed, e.base_speed + elapsed * 1.8)
            player.update(keys, dt, GAME_MAP)
            for e in enemies:
                e.update(player, dt, GAME_MAP)
        else:
            # keep elapsed frozen after caught
            pass

        # check caught against any enemy
        caught_now = False
        for e in enemies:
            dist = math.hypot(player.x - e.x, player.y - e.y)
            if not caught and dist <= (player.radius + e.radius + 2):
                caught_now = True
                break
        if not caught and caught_now:
            caught = True
            # start caught animation; save score after animation completes
            caught_anim_active = True
            caught_anim_start = now
            caught_score_recorded = False
            # play goodbye if available, otherwise fallback
            if goodbye_sound:
                goodbye_sound.play()
            elif caught_sound:
                caught_sound.play()

        # spawn logic: at 30s and when beating top score
        top_scores = leaderboard.top(1)
        top_time = top_scores[0]['time'] if top_scores else 0
        if not caught:
            # spawn after 30s once
            if not spawned_30 and elapsed >= 30.0:
                sx, sy = find_random_spawn()
                new_e = Enemy(sx, sy)
                new_e.base_speed = new_e.speed
                new_e.max_speed = 400
                enemies.append(new_e)
                add_popup("A job application appeared!", 3.0)
                if spawn_sound:
                    spawn_sound.play()
                spawned_30 = True
            # 50-second achievement sound
            if not played_2min and elapsed >= 50.0:
                if achievement_sound:
                    achievement_sound.play()
                add_popup("50-second milestone!", 3.0)
                played_2min = True
            # spawn when current run surpasses top score (once)
            if not spawned_beat and top_time > 0 and elapsed > top_time:
                sx, sy = find_random_spawn()
                new_e = Enemy(sx, sy)
                new_e.base_speed = new_e.speed
                new_e.max_speed = 400
                enemies.append(new_e)
                add_popup("You impressed HR — more applications spawned!", 3.5)
                if spawn_sound:
                    spawn_sound.play()
                spawned_beat = True

        # restart
        if keys[pygame.K_r] and caught:
            # reset positions and enemies
            player.x, player.y = start_px, start_py
            enemies[:] = [Enemy(25 * TILE_SIZE + TILE_SIZE // 2, 20 * TILE_SIZE + TILE_SIZE // 2)]
            for e in enemies:
                e.base_speed = e.speed
                e.max_speed = 400
            start_time = time.time()
            caught = False
            show_leaderboard = False
            spawned_30 = False
            spawned_beat = False
            # caught animation state
            caught_anim_active = False
            caught_anim_start = 0.0
            caught_anim_duration = 2.0
            caught_score_recorded = False

        screen.fill((30, 30, 30))
        
        # cast rays and render 3D view
        rays = raycaster.cast_rays(player.x, player.y, player.angle, WIDTH)
        draw_3d(screen, rays, player.x, player.y, player.angle, enemies)

        # caught animation overlay (enemy sprite transitions to center)
        if caught_anim_active:
            t = time.time()
            p = (t - caught_anim_start) / caught_anim_duration
            if p > 1.0:
                p = 1.0
            # darken background progressively
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, int(180 * p)))
            screen.blit(overlay, (0, 0))

            # draw scaling enemy sprite centered
            scale = 0.3 + p * 3.0
            sw = int(enemy_sprite_orig_size[0] * scale)
            sh = int(enemy_sprite_orig_size[1] * scale)
            ssurf = pygame.transform.smoothscale(enemy_sprite, (sw, sh))
            sx = WIDTH // 2 - sw // 2
            sy = HEIGHT // 2 - sh // 2
            screen.blit(ssurf, (sx, sy))

            # fade-in message when nearly complete
            if p >= 0.6:
                msg = "mag apply kana bro"
                alpha = int(255 * ((p - 0.6) / 0.4))
                text_surf = font.render(msg, True, (255, 220, 200))
                # apply alpha by drawing onto temp surface
                temp = pygame.Surface(text_surf.get_size(), pygame.SRCALPHA)
                temp.blit(text_surf, (0, 0))
                temp.set_alpha(alpha)
                screen.blit(temp, (WIDTH // 2 - text_surf.get_width() // 2, HEIGHT // 2 + sh // 2 + 10))

            # finish animation
            if p >= 1.0:
                caught_anim_active = False
                if not caught_score_recorded:
                    # final popup and sound
                    add_popup("apply kana bro", 4.0)
                    if goodbye_sound:
                        goodbye_sound.play()
                    leaderboard.add_score(elapsed)
                    show_leaderboard = True
                    caught_score_recorded = True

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

        # draw minimap in upper-right
        draw_minimap(screen, player, enemies, GAME_MAP)

        pygame.display.flip()


if __name__ == '__main__':
    game_loop()
