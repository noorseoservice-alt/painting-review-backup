# Setting up on a new computer (for Claude)

This repo (public since 2026-12-26) holds the whole Painting Review process: rules, scripts, code and the two voices. The user gives you this link after losing the old Mac. Talk to them in simple Bengali. Ask before each download, and let the user do every login.

Needs a Mac with Apple Silicon (M1 or newer): the voice tool uses MLX, and the code uses macOS fonts. 8 GB of RAM works.

## 1. Get the files
- Sign in with the GitHub tool (`gh auth login`), then clone the repo. Old location: `/Volumes/Noor SSD/01 Clients/Painting Review`. Older notes also say `~/Downloads/Painting Review`: same folder.
- Copy `Project files/backup/claude-memory/*.md` to this project's Claude memory folder (`~/.claude/projects/<project path with dashes>/memory/`).
- Read `CLAUDE.md`, then the rulebook and the files it names.

## 2. Install the tools
| Tool | For | How |
|---|---|---|
| Apple Command Line Tools | git, Python 3.9 | `xcode-select --install` |
| Python env `~/.venvs/whisper` (was 3.9.6) | picture drawing, video build, Whisper word times; includes ffmpeg through imageio-ffmpeg | `python3 -m venv ~/.venvs/whisper`, then `~/.venvs/whisper/bin/pip install -r "Project files/backup/requirements-whisper.txt"` |
| Python env `~/.venvs/busbo-tts` (was 3.11.15, from Blender 4.5's own Python) | Qwen voices | any Python 3.11: make the env, then install `requirements-busbo-tts.txt` the same way |
| Qwen3-TTS model | speaking | downloads itself on first use, only if `HF_HUB_OFFLINE=1` is left out that first time. Needed: `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit`. `VoiceDesign-6bit` and `CustomVoice-6bit` only for new voices |
| Whisper model `small.en` | word times | downloads itself on first use |

If an exact version in a requirements file is gone, use the nearest one and test. There is no ffmpeg or Homebrew on the old Mac: the code finds ffmpeg inside imageio-ffmpeg.

## 3. What is NOT in this repo
- Finished videos, voice recordings, painting pictures, thumbnails.
- Background music. Download it again from the YouTube Audio Library (user logs in), artist Density & Time, into `Project files/assets/music/`, with these exact names:
  `Frame-Dragging`, `Red Shift`, `LEVEL`, `Rapid Unscheduled Disassembly`, `AETHER`, `Laniakea`, `False Vacuum Decay`, `EBB`, each followed by ` - Density & Time.mp3`.
- Old videos cannot be rendered again without their pictures and voice files. New videos can be made with the same process.

## 4. Start a new video
- Newest engine to copy: `Project files/death-of-socrates/work/` (see its `HANDOVER.md`). The state of everything: `Project files/START HERE - for a new chat.md`.
- Voices: `Project files/qwen-tts/README.md`. `voices/woman.wav` and `voices/man.wav` keep the voices the same.
- Test first: one short dialogue, then one still frame, then a 360p sample.
- Heavy jobs: start with `nice -n 10`, at most 2 workers, and check free memory first (wait if under 20%).

## 5. Sending a new backup
`zsh "Project files/backup/backup.sh"`. It does not run by itself: run it after rules or code change.
