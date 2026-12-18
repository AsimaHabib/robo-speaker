"""Robo Speaker: CustomTkinter user interface."""
import json
import multiprocessing
import queue
import shutil
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

import config as c
from modules.audio_manager import Player, save_audio
from modules.speaker import Cancelled, Speaker, SpeechError, validate
from modules.speech_recognition import listen, parse_command
from modules.voice_manager import list_voices


class RoboSpeakerApp(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=c.BG)
        self.title("Robo Speaker")
        self.geometry("1000x680")
        self.minsize(860, 620)
        self.speaker, self.player = Speaker(), Player()
        self.voices = {v.label: v.id for v in list_voices()}
        self.temp = Path(tempfile.mkdtemp(prefix="robo_"))
        self.events = queue.Queue()  # worker threads -> UI thread
        self.last_audio = None
        self.listening = False
        self.working = False
        self.frame_no = 0
        self.history = self._load_history()
        self._build()
        self._show_history()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Control-Return>", lambda _e: self.speak())
        self.bind("<Escape>", lambda _e: self.stop())
        self.after(100, self._tick)

    # ---------- layout ----------
    def _card(self, parent, **grid):
        frame = ctk.CTkFrame(parent, fg_color=c.CARD, corner_radius=14)
        frame.grid(sticky="nsew", padx=8, pady=8, **grid)
        return frame

    def _button(self, parent, text, command, color=c.BLUE):
        return ctk.CTkButton(parent, text=text, command=command, height=38,
                             width=90, fg_color=color)

    def _label(self, parent, text):
        label = ctk.CTkLabel(parent, text=text, text_color=c.TEXT, anchor="w")
        label.pack(fill="x", padx=14, pady=(8, 0))
        return label

    def _build(self):
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text="🤖 Robo Speaker", text_color=c.TEXT,
                     font=("Segoe UI", 26, "bold")).grid(
                         row=0, column=0, sticky="w", padx=18, pady=10)
        ctk.set_appearance_mode("dark")
        self.theme = ctk.CTkSwitch(self, text="Dark mode", text_color=c.TEXT,
                                   command=self._toggle_theme)
        self.theme.select()
        self.theme.grid(row=0, column=1, sticky="e", padx=18)

        left = self._card(self, row=1, column=0)
        self.text = ctk.CTkTextbox(left, font=("Segoe UI", 16), wrap="word")
        self.text.pack(fill="both", expand=True, padx=14, pady=14)
        bar = ctk.CTkFrame(left, fg_color="transparent")
        bar.pack(fill="x", padx=10)
        buttons = [("▶ Speak", self.speak, c.GREEN), ("■ Stop", self.stop, c.RED),
                   ("✖ Clear", self.clear, c.BLUE), ("♪ Play", self.play, c.BLUE),
                   ("💾 Save", self.save, c.GREEN)]
        for column, (name, command, color) in enumerate(buttons):
            bar.grid_columnconfigure(column, weight=1)
            self._button(bar, name, command, color).grid(
                row=0, column=column, padx=4, sticky="ew")
        self.canvas = tk.Canvas(left, height=90, highlightthickness=0)
        self.canvas.pack(fill="x", padx=14, pady=(10, 0))
        self.status = self._label(left, "Ready")
        self.status.configure(anchor="center")
        self.status.pack_configure(pady=(0, 10))

        right = self._card(self, row=1, column=1)
        self._label(right, "Voice")
        names = list(self.voices) or ["System default"]
        self.voice = ctk.CTkOptionMenu(right, values=names, dynamic_resizing=False)
        self.voice.pack(fill="x", padx=14)
        self.rate_label = self._label(right, "")
        self.rate = ctk.CTkSlider(right, from_=80, to=300, command=self._sliders,
                                  progress_color=c.GREEN)
        self.rate.set(c.DEFAULT_RATE)
        self.rate.pack(fill="x", padx=14)
        self.volume_label = self._label(right, "")
        self.volume = ctk.CTkSlider(right, from_=0, to=1, command=self._sliders,
                                    progress_color=c.GREEN)
        self.volume.set(c.DEFAULT_VOLUME)
        self.volume.pack(fill="x", padx=14)
        self._sliders()
        self._label(right, "Microphone language")
        self.language = ctk.CTkOptionMenu(right, values=list(c.LANGUAGES))
        self.language.pack(fill="x", padx=14)
        self.mic = self._button(right, "🎤 Talk or command", self.listen)
        self.mic.pack(fill="x", padx=14, pady=10)
        self._label(right, "History (click to reuse)")
        self.history_box = ctk.CTkScrollableFrame(right, height=120)
        self.history_box.pack(fill="both", expand=True, padx=14, pady=4)
        self._button(right, "Clear history", self.clear_history).pack(pady=8)

    # ---------- actions ----------
    def speak(self):
        self._generate(self._play_result)

    def save(self):
        name = filedialog.asksaveasfilename(
            initialdir=c.OUTPUT_DIR, initialfile="speech.mp3",
            defaultextension=".mp3",
            filetypes=[("MP3", "*.mp3"), ("WAV", "*.wav")])
        if not name:
            return

        def done(path):
            save_audio(path, Path(name))
            self.last_audio = path
            self._set_status(f"Saved {Path(name).name}")

        self._generate(done)

    def _generate(self, on_done):
        try:
            text = validate(self.text.get("1.0", "end"), c.MAX_CHARS)
        except SpeechError as error:
            return self._set_status(str(error))
        self.stop()
        job = self.speaker.job
        args = (job, text, self.temp / f"{job}.wav",
                self.voices.get(self.voice.get()),
                int(self.rate.get()), round(self.volume.get(), 2))
        self.working = True
        self._set_status("Generating speech...")
        self._remember(text)

        def finished(path):
            if job == self.speaker.job:
                self.working = False
                on_done(path)

        self._background(lambda: self.speaker.synthesize(*args), finished, job)

    def _play_result(self, path):
        self.last_audio = path
        self.play()

    def play(self):
        if not self.last_audio:
            return self._set_status("Nothing to play yet. Press Speak first.")
        try:
            self.player.play(self.last_audio)
            self._set_status("Speaking...")
        except Exception as error:  # e.g. no audio output device
            self._set_status(f"Playback failed: {error}")

    def stop(self):
        self.speaker.stop()
        self.player.stop()
        self.working = False
        self._set_status("Stopped")

    def clear(self):
        self.stop()
        self.text.delete("1.0", "end")
        self._set_status("Ready")

    def listen(self):
        if self.listening:
            return
        self.stop()  # avoid the mic hearing our own voice
        self.listening = True
        self.mic.configure(state="disabled", text="Listening...")
        self._set_status("Listening... speak now")
        language = c.LANGUAGES[self.language.get()]
        self._background(lambda: listen(language), self._heard)

    def _heard(self, phrase):
        self._mic_ready()
        command = parse_command(phrase)
        if not command:
            self.text.insert("end", phrase + " ")
            return self._set_status("Added your words")
        self._set_status(f"Command: {command}")
        if command in ("dark", "light"):
            self.theme.select() if command == "dark" else self.theme.deselect()
            self._toggle_theme()
        else:
            getattr(self, command)()

    # ---------- background work ----------
    def _background(self, work, on_done, job=None):
        def run():
            try:
                self.events.put((on_done, work(), None, job))
            except Cancelled:
                pass
            except Exception as error:
                self.events.put((on_done, None, error, job))

        threading.Thread(target=run, daemon=True).start()

    def _tick(self):
        """Handle worker results and animate the speaker."""
        while not self.events.empty():
            on_done, result, error, job = self.events.get()
            try:
                if job is not None and job != self.speaker.job:
                    continue  # stale result
                if error:
                    raise error
                on_done(result)
            except Exception as problem:
                self.working = False
                if job is None:
                    self._mic_ready()
                self._set_status(str(problem))
        if self.status.cget("text") == "Speaking..." and not self.player.busy:
            self._set_status("Ready")
        self._animate()
        self.after(100, self._tick)

    def _animate(self):
        mode = 1 if ctk.get_appearance_mode() == "Dark" else 0
        self.canvas.delete("all")
        self.canvas.configure(bg=c.CARD[mode])
        x, y = self.canvas.winfo_width() // 2, 45
        active = self.player.busy or self.working
        self.frame_no += active
        self.canvas.create_polygon(
            x - 30, y - 12, x - 16, y - 12, x, y - 28, x, y + 28,
            x - 16, y + 12, x - 30, y + 12, fill=c.GREEN if active else c.BLUE)
        waves = self.frame_no % 3 + 1 if active else 1
        for i in range(1, waves + 1):
            r = 13 * i
            self.canvas.create_arc(x - r, y - r, x + r, y + r, start=-45,
                                   extent=90, style="arc", width=3,
                                   outline=c.GREEN if i % 2 else c.BLUE)

    # ---------- helpers ----------
    def _mic_ready(self):
        self.listening = False
        self.mic.configure(state="normal", text="🎤 Talk or command")

    def _set_status(self, message):
        self.status.configure(text=message)

    def _sliders(self, _value=None):
        self.rate_label.configure(text=f"Speed: {int(self.rate.get())} wpm")
        self.volume_label.configure(
            text=f"Volume: {int(self.volume.get() * 100)}% (next Speak)")

    def _toggle_theme(self):
        ctk.set_appearance_mode("dark" if self.theme.get() else "light")

    def _load_history(self):
        try:
            data = json.loads(c.HISTORY_FILE.read_text(encoding="utf-8"))
            return [t for t in data if isinstance(t, str)][:c.MAX_HISTORY]
        except (OSError, ValueError, TypeError):
            return []

    def _write_history(self):
        try:
            c.OUTPUT_DIR.mkdir(exist_ok=True)
            c.HISTORY_FILE.write_text(json.dumps(self.history), encoding="utf-8")
        except OSError as error:
            print(f"History not saved: {error}")
        self._show_history()

    def _remember(self, text):
        self.history = [text] + [t for t in self.history if t != text]
        del self.history[c.MAX_HISTORY:]
        self._write_history()

    def clear_history(self):
        self.history = []
        self._write_history()

    def _show_history(self):
        for widget in self.history_box.winfo_children():
            widget.destroy()
        for item in self.history:
            short = " ".join(item.split())[:38]
            ctk.CTkButton(
                self.history_box, text=short, anchor="w",
                fg_color="transparent", text_color=c.TEXT,
                command=lambda t=item: self._reuse(t)).pack(fill="x")

    def _reuse(self, item):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", item)

    def _close(self):
        self.stop()
        shutil.rmtree(self.temp, ignore_errors=True)
        self.destroy()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    RoboSpeakerApp().mainloop()
