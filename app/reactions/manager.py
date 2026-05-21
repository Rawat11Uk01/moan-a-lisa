"""Reaction selection, combo/rage modes, and category mapping."""

from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set

from app.audio.importer import list_imported_files
from app.audio.player import AudioPlayer
from app.config.defaults import CATEGORIES
from app.utils.paths import sounds_dir

logger = logging.getLogger("punishment_detector.reactions")

# SFW comic popup lines (no explicit content)
POPUP_LINES = {
    "funny": ["Ouch!", "Hey!", "Bonk!", "Bruh!", "Stop that!"],
    "anime": ["Nani?!", "Mou!", "Yabai!", "Uwaa!"],
    "robot": ["ERROR", "IMPACT_DETECTED", "OW_UNIT", "RECALIBRATING"],
    "dramatic": ["How dare!", "Impossible!", "The pain!"],
    "sarcastic": ["Really?", "Again?", "Wow. Just wow."],
    "combo": ["COMBO!", "Triple bonk!", "Stop the combo!"],
    "rage": ["RAGE MODE!", "ENOUGH!", "MAXIMUM BONK"],
}

ANIMATION_MAP = {
    "funny": "shocked",
    "anime": "dizzy",
    "robot": "glitch",
    "dramatic": "crying",
    "sarcastic": "angry",
    "combo": "shocked",
    "rage": "angry",
}


@dataclass
class ReactionEvent:
    sound_path: Path
    category: str
    animation: str
    popup_text: str
    is_combo: bool = False
    is_rage: bool = False


class ReactionManager:
    """Picks and plays reactions with combo/rage/idle logic."""

    def __init__(
        self,
        player: AudioPlayer,
        config_getter: Callable[[str], object],
        on_reaction: Callable[[ReactionEvent], None],
    ) -> None:
        self._player = player
        self._get = config_getter
        self._on_reaction = on_reaction
        self._trigger_times: List[float] = []
        self._rage_until = 0.0
        self._sound_cache: Dict[str, List[Path]] = {}
        self._reload_sounds()

    def _reload_sounds(self) -> None:
        self._sound_cache.clear()
        base = sounds_dir()
        for cat in CATEGORIES + ("combo",):
            folder = base / cat if cat != "combo" else base / "funny"
            if cat == "combo":
                folder = base / "dramatic"
            files = list(folder.glob("*.wav")) + list(folder.glob("*.mp3"))
            self._sound_cache[cat] = files
        imported = list_imported_files()
        if imported:
            self._sound_cache["imported"] = imported

    def reload(self) -> None:
        self._reload_sounds()

    def _enabled_categories(self) -> List[str]:
        cats = self._get("categories_enabled")
        if not isinstance(cats, list) or not cats:
            return list(CATEGORIES)
        return [c for c in cats if c in CATEGORIES]

    def _weight(self, path: Path) -> float:
        weights = self._get("sound_weights")
        if isinstance(weights, dict):
            key = str(path)
            if key in weights:
                return float(weights[key])
            key = path.name
            if key in weights:
                return float(weights[key])
        return 1.0

    def _pick_sound(self, pool: List[str]) -> Optional[tuple[Path, str]]:
        candidates: List[tuple[Path, str, float]] = []
        for cat in pool:
            for p in self._sound_cache.get(cat, []):
                if p.exists():
                    candidates.append((p, cat, self._weight(p)))
        if "imported" in self._sound_cache:
            for p in self._sound_cache["imported"]:
                if p.exists():
                    candidates.append((p, "funny", self._weight(p)))
        if not candidates:
            return None
        paths, cats, weights = zip(*candidates)
        chosen = random.choices(paths, weights=weights, k=1)[0]
        idx = paths.index(chosen)
        return chosen, cats[idx]

    def _record_trigger(self) -> None:
        now = time.monotonic()
        self._trigger_times.append(now)
        self._trigger_times = [t for t in self._trigger_times if now - t < 15.0]

    def _is_combo(self) -> bool:
        if not self._get("combo_mode"):
            return False
        now = time.monotonic()
        recent = [t for t in self._trigger_times if now - t < 5.0]
        return len(recent) >= 3

    def _enter_rage(self) -> bool:
        if not self._get("rage_mode"):
            return False
        now = time.monotonic()
        if len(self._trigger_times) >= 8:
            self._rage_until = now + 10.0
            return True
        return time.monotonic() < self._rage_until

    def trigger(self, manual: bool = False) -> Optional[ReactionEvent]:
        self._record_trigger()
        is_rage = self._enter_rage()
        is_combo = self._is_combo() and not manual

        if is_rage:
            pick_pool = ["dramatic", "robot"]
            category = "rage"
        elif is_combo:
            pick_pool = ["funny", "anime", "dramatic"]
            category = "combo"
        else:
            pick_pool = self._enabled_categories()
            category = random.choice(pick_pool) if pick_pool else "funny"

        picked = self._pick_sound(pick_pool)
        if not picked:
            logger.warning("No sounds available for reaction")
            return None

        path, cat = picked
        animation = ANIMATION_MAP.get(category, ANIMATION_MAP.get(cat, "shocked"))
        lines = POPUP_LINES.get(category, POPUP_LINES.get(cat, ["Bonk!"]))
        popup = random.choice(lines)

        pitch = bool(self._get("pitch_shift_enabled"))
        vol = self._get("volume")
        if isinstance(vol, int):
            self._player.set_volume(vol)

        if self._player.play_file(path, pitch_shift=pitch):
            event = ReactionEvent(
                sound_path=path,
                category=cat,
                animation=animation,
                popup_text=popup,
                is_combo=is_combo,
                is_rage=is_rage,
            )
            self._on_reaction(event)
            return event
        return None

    def play_idle(self) -> None:
        if not self._get("idle_voice") or self._player.is_playing():
            return
        pool = self._enabled_categories()
        picked = self._pick_sound(pool)
        if picked:
            path, _ = picked
            vol = self._get("volume")
            base = int(vol) if isinstance(vol, int) else 80
            self._player.set_volume(max(10, int(base * 0.35)))
            self._player.play_file(path, pitch_shift=False)
            self._player.set_volume(base)
