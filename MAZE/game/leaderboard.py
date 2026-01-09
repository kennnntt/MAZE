import json
import os

class Leaderboard:
    def __init__(self, path='scores.json'):
        self.path = path
        self.scores = self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
        return []

    def add_score(self, seconds):
        entry = {'time': round(seconds, 3)}
        self.scores.append(entry)
        # keep sorted descending (longer survival first)
        self.scores.sort(key=lambda e: e['time'], reverse=True)
        # keep top 20
        self.scores = self.scores[:20]
        self._save()

    def _save(self):
        try:
            with open(self.path, 'w', encoding='utf-8') as f:
                json.dump(self.scores, f, indent=2)
        except Exception:
            pass

    def top(self, n=5):
        return self.scores[:n]
