"""Música de fondo del parcheador (SPEC 10; copiado del parcheador de FF2).

Reproduce un MP3 en bucle con MCI de Windows (winmm.dll vía ctypes), sin
dependencias externas. Fuera de Windows o si falla, queda en silencio.
"""
import ctypes
import sys

ALIAS = "sagabgm"


class Music:
    def __init__(self, path):
        self.ok = False
        self.playing = False
        if sys.platform != "win32":
            return
        try:
            self._mci = ctypes.windll.winmm.mciSendStringW
        except (AttributeError, OSError):
            return
        self.ok = self._send(f'open "{path}" type mpegvideo alias {ALIAS}')

    def _send(self, cmd):
        return self._mci(cmd, None, 0, None) == 0

    def play(self):
        if self.ok and self._send(f"play {ALIAS} repeat"):
            self.playing = True

    def stop(self):
        if self.ok and self._send(f"pause {ALIAS}"):
            self.playing = False

    def toggle(self):
        self.stop() if self.playing else self.play()
        return self.playing

    def close(self):
        if self.ok:
            self._send(f"close {ALIAS}")
            self.ok = self.playing = False
