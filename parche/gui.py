"""Ventana del parcheador: Parchear / Léeme / Salir (SPEC 10; copiado del parcheador de FF2)."""
import os
import queue
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import aplicar  # noqa: E402
import musica  # noqa: E402

TITLE = "Makai Toushi SaGa — Traducción al español v1.0"
DONATE_URL = "https://paypal.me/sauloloDev"


class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.worker = None
        root.title(TITLE)
        try:
            root.iconbitmap(default=aplicar.resource("icono.ico"))
        except tk.TclError:
            pass  # sin icono (p. ej. icono.ico aún no generado)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.quit)

        frame = ttk.Frame(root, padding=20)
        frame.pack(fill="both", expand=True)
        try:
            self.title_img = tk.PhotoImage(file=aplicar.resource("titulo_380.png"))
            ttk.Label(frame, image=self.title_img).pack(pady=(0, 8))
        except tk.TclError:  # sin imagen: título en texto
            ttk.Label(frame, text="Makai Toushi SaGa", font=("Segoe UI", 16, "bold")).pack()
        ttk.Label(frame, text="WonderSwan Color — Traducción al español v1.0").pack(pady=(0, 15))

        self.buttons = []
        for text, cmd in (("Parchear", self.patch), ("Léeme", self.readme), ("Salir", self.quit)):
            b = ttk.Button(frame, text=text, command=cmd, width=24)
            b.pack(pady=4)
            self.buttons.append(b)

        self.bar = ttk.Progressbar(frame, length=320, maximum=1000)
        self.bar.pack(pady=(15, 4))
        self.status = ttk.Label(frame, text="Elige «Parchear» para empezar.")
        self.status.pack()

        # Música de fondo: empieza sola; botón pequeño arriba a la derecha
        self.music = musica.Music(aplicar.resource("saga_sound.mp3"))
        if self.music.ok:
            self.music_btn = ttk.Button(root, width=10, command=self.toggle_music)
            self.music_btn.place(relx=1.0, x=-6, y=6, anchor="ne")
            self.music.play()
            self.update_music_btn()

    # ------------------------------------------------------------ Parchear
    def patch(self):
        src = filedialog.askopenfilename(
            parent=self.root, title="Elige la ROM de Makai Toushi SaGa (WonderSwan Color)",
            filetypes=[("ROM de WonderSwan Color", "*.wsc *.ws"), ("Todos los archivos", "*.*")])
        if not src:
            return
        base, _ = os.path.splitext(os.path.basename(src))
        dst = filedialog.asksaveasfilename(
            parent=self.root, title="Guardar la ROM traducida como",
            initialdir=os.path.dirname(src), initialfile=f"{base} (Español).wsc",
            defaultextension=".wsc", filetypes=[("ROM de WonderSwan Color", "*.wsc")])
        if not dst:
            return
        self.set_busy(True)
        self.bar["value"] = 0
        self.worker = threading.Thread(target=self.run, args=(src, dst), daemon=True)
        self.worker.start()
        self.root.after(100, self.poll)

    def run(self, src, dst):
        try:
            aplicar.apply_patch(src, dst, lambda x, text: self.events.put(("progress", x, text)))
            self.events.put(("ok", dst))
        except aplicar.PatchError as e:
            self.events.put(("error", str(e)))
        except Exception as e:  # error inesperado (disco, permisos…)
            self.events.put(("error", f"Error inesperado: {e}"))

    def poll(self):
        try:
            while True:
                ev = self.events.get_nowait()
                if ev[0] == "progress":
                    self.bar["value"] = int(ev[1] * 1000)
                    self.status["text"] = ev[2]
                elif ev[0] == "ok":
                    self.set_busy(False)
                    self.status["text"] = "¡Listo!"
                    messagebox.showinfo(TITLE, f"ROM traducida creada:\n\n{ev[1]}", parent=self.root)
                    return
                else:
                    self.set_busy(False)
                    self.bar["value"] = 0
                    self.status["text"] = "No se pudo parchear."
                    messagebox.showerror(TITLE, ev[1], parent=self.root)
                    return
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def set_busy(self, busy):
        for b in self.buttons:
            b["state"] = "disabled" if busy else "normal"

    # ------------------------------------------------------------ Léeme
    def readme(self):
        try:
            with open(aplicar.resource("LEEME.txt"), encoding="utf-8") as f:
                text = f.read()
        except OSError:
            text = "No se encuentra LEEME.txt."
        win = tk.Toplevel(self.root)
        win.title("Léeme")
        win.geometry("640x520")
        win.transient(self.root)

        # Pie: logo redondo + «Hecho por Saulolo» y debajo el correo
        footer = ttk.Frame(win, padding=8)
        footer.pack(side="bottom", fill="x")
        inner = ttk.Frame(footer)
        inner.pack()
        try:
            self.logo = tk.PhotoImage(file=aplicar.resource("logo_saul_48.png"))
            logo = ttk.Label(inner, image=self.logo, cursor="hand2")
            logo.pack(side="left", padx=(0, 8))
            logo.bind("<Button-1>", lambda e: webbrowser.open(DONATE_URL))
        except tk.TclError:
            pass
        texts = ttk.Frame(inner)
        texts.pack(side="left")
        line1 = ttk.Frame(texts)
        line1.pack(anchor="w")
        ttk.Label(line1, text="Hecho por", padding=0).pack(side="left")
        ttk.Label(line1, text="Saulolo", font=("Segoe UI", 9, "bold"), padding=0).pack(side="left", padx=3)
        ttk.Label(texts, text="saulolo@gmail.com", foreground="#555555", padding=0).pack(anchor="w")
        try:
            self.paypal = tk.PhotoImage(file=aplicar.resource("paypal_18.png"))
        except tk.TclError:
            self.paypal = ""  # sin icono: queda solo el texto
        donate = ttk.Label(texts, text=" Invítame una Poción", image=self.paypal, compound="left",
                           foreground="#003087", font=("Segoe UI", 9, "bold underline"),
                           cursor="hand2", padding=(0, 3, 0, 0))
        donate.pack(anchor="w")
        donate.bind("<Button-1>", lambda e: webbrowser.open(DONATE_URL))

        box = tk.Text(win, wrap="word", font=("Consolas", 10), padx=10, pady=10)
        scroll = ttk.Scrollbar(win, command=box.yview)
        box["yscrollcommand"] = scroll.set
        scroll.pack(side="right", fill="y")
        box.pack(side="left", fill="both", expand=True)
        box.insert("1.0", text)
        box["state"] = "disabled"

    # ------------------------------------------------------------ Música
    def toggle_music(self):
        self.music.toggle()
        self.update_music_btn()

    def update_music_btn(self):
        self.music_btn["text"] = "⏸ Música" if self.music.playing else "▶ Música"

    # ------------------------------------------------------------ Salir
    def quit(self):
        if self.worker and self.worker.is_alive():
            if not messagebox.askyesno(TITLE, "Se está creando la ROM. ¿Salir de todos modos?\n"
                                              "El archivo incompleto puede quedar en disco.",
                                       parent=self.root):
                return
        self.music.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
