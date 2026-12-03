import os
import pygame


class AudioManager:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.music_dir = os.path.join(base_dir, "assets", "sounds", "music")
        self.sfx_dir = os.path.join(base_dir, "assets", "sounds", "sfx")

        if not pygame.mixer.get_init():
            pygame.mixer.init()

        self.music_volume = 0.55
        self.sfx_volume = 0.75
        pygame.mixer.music.set_volume(self.music_volume)

        self._sfx = {}
        self._current_music = None

        self._looping_channels = {}
        self._channels = [pygame.mixer.Channel(i) for i in range(8)]
        self._next_channel = 0

        self._cooldown = {}
        self._default_cd_ms = 80

    def _music_path(self, filename: str) -> str:
        return os.path.join(self.music_dir, filename)

    def _sfx_path(self, filename: str) -> str:
        return os.path.join(self.sfx_dir, filename)

    def play_music(self, filename: str, fade_ms: int = 400):
        if not filename:
            return
        if self._current_music == filename and pygame.mixer.music.get_busy():
            return

        path = self._music_path(filename)
        if not os.path.exists(path):
            print(f"[AUDIO] Missing music: {path}")
            return

        try:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.fadeout(fade_ms)
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(self.music_volume)
            pygame.mixer.music.play(-1)
            self._current_music = filename
        except Exception as e:
            print(f"[AUDIO] Music play failed: {filename} -> {e}")

    def _load_sfx(self, filename: str):
        if filename in self._sfx:
            return self._sfx[filename]

        path = self._sfx_path(filename)
        if not os.path.exists(path):
            print(f"[AUDIO] Missing sfx: {path}")
            self._sfx[filename] = None
            return None

        try:
            snd = pygame.mixer.Sound(path)
            snd.set_volume(self.sfx_volume)
            self._sfx[filename] = snd
            return snd
        except Exception as e:
            print(f"[AUDIO] SFX load failed: {filename} -> {e}")
            self._sfx[filename] = None
            return None

    def play_sfx(self, filename: str, cooldown_ms: int = None):
        if not filename:
            return

        now = pygame.time.get_ticks()
        cd = self._default_cd_ms if cooldown_ms is None else cooldown_ms
        last = self._cooldown.get(filename, -999999)
        if now - last < cd:
            return
        self._cooldown[filename] = now

        snd = self._load_sfx(filename)
        if snd is None:
            return

        try:
            snd.play()
        except Exception as e:
            print(f"[AUDIO] SFX play failed: {filename} -> {e}")

    def loop_sfx(self, filename: str, enable: bool):
        if not filename:
            return

        if enable:
            if filename in self._looping_channels:
                ch_id = self._looping_channels[filename]
                ch = pygame.mixer.Channel(ch_id)
                if ch.get_busy():
                    return

            snd = self._load_sfx(filename)
            if snd is None:
                return

            ch_id = self._next_channel
            ch = self._channels[ch_id]
            self._next_channel = (self._next_channel + 1) % len(self._channels)

            try:
                ch.play(snd, loops=-1)
                self._looping_channels[filename] = ch_id
            except Exception as e:
                print(f"[AUDIO] loop_sfx failed: {filename} -> {e}")
        else:
            if filename in self._looping_channels:
                ch_id = self._looping_channels.pop(filename)
                try:
                    pygame.mixer.Channel(ch_id).stop()
                except Exception:
                    pass
