# MAZE — Simple 2D Maze (Pygame)

This is a minimal starter for a 2D maze game using Pygame.

Controls:
- `W A S D`: move (forward/back/strafe)
- Left / Right Arrow: rotate camera (player)

Files:
- [main.py](main.py) — entry point
- [requirements.txt](requirements.txt)
- [game/map.py](game/map.py) — hardcoded map + tile size
- [game/player.py](game/player.py) — player movement & rendering

Install:
```powershell
python -m pip install -r requirements.txt
```

Run:
```powershell
python main.py
```

Next: I added a basic top-down rendering and collision. Tell me if you want a first-person feel (raycasting) or objectives added next.