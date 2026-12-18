# 🤖 Robo Speaker

Desktop text-to-speech app with voice input. Built with Python, pyttsx3 and CustomTkinter.

## Features
- Speak, Stop, Clear, Play, and Save as MP3 or WAV
- Voice selection, speed and volume controls
- Microphone dictation and voice commands
- Saved text history, dark and light themes
- Shortcuts: `Ctrl+Enter` speaks, `Esc` stops

## Setup (Windows PowerShell)
Install Python 3.12 from python.org, unzip the project, then:

```powershell
cd robo-speaker
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Run tests with `python -m pytest -v`.

## Voice commands
Press **Talk or command** and say only the command: "speak", "stop", "clear",
"save", "play", "dark mode" or "light mode". Anything else is typed into the box.
The mic listens once per press, and pressing it stops current playback.

## Languages
The voice list shows voices installed on your PC. Add more in
Settings > Time & language > Speech, then restart. Some Windows voices are not
exposed to pyttsx3, so a newly installed one may not appear. A voice must match
the text's language (Urdu text needs an Urdu voice).
The microphone language list is separate and does not install voices.

## UI preview (text sketch)
```
 🤖 Robo Speaker                                  [● Dark mode]
+--------------------------------------+------------------------+
| Hello, I am your Robo Speaker.       | Voice    [Zira      v] |
|                                      | Speed    ----●----     |
|                                      | Volume   -------●-     |
| [Speak][Stop][Clear][Play][Save]     | Mic lang [English   v] |
|               <| ) ) )               | [Talk or command]      |
|             Speaking...              | History                |
+--------------------------------------+------------------------+
```

## Troubleshooting
- **No voice input:** allow microphone access for desktop apps. Recognition uses
  Google's web service, so it needs internet and sends your audio to Google.
- **PyAudio install fails:** use Python 3.12.
- **History:** stored as plain text in `output/history.json`.
- Speech generation works offline. The app is written for Windows.

## Structure
`main.py` (UI), `config.py`, `modules/` (speech, voices, audio, microphone),
`tests/`, `output/`, `assets/`.
