[![PyPI version](https://shields.io)](https://pypi.org/project/linise/)

# ⚡ LinISE — Linux Interactive Shell Environment

**A PowerShell ISE-inspired command explorer, visual flag builder, and step-by-step AI command tutor built for Linux terminals.**

LinISE bridges the gap for Windows users, IT students, and cybersecurity beginners transitioning from PowerShell ISE's structured `Show-Command` pane to the Linux CLI.

## ✨ Key Features
- **Auto-Distro Detection:** Automatically detects **Kali Linux**, **Parrot OS**, or standard Linux distributions and tailors command categories accordingly.
- **Visual Flag Builder:** Browse installed tools and toggle curated or auto-parsed `--help` flags as clickable cards to assemble complex commands live.
- **AI Co-Pilot & Guided Missions:** Includes built-in step-by-step beginner walkthroughs plus a Bring-Your-Own-Key (BYOK) Gemini translator that converts plain English into runnable commands with flag explanations.
- **Multi-Line Script Editor:** Append assembled commands directly into a `.sh` script editor, save executable scripts, and run them in-app.
- **Interactive Shell & Safety Guardrails:** Drop into a native interactive shell (`↗ Interactive Shell`) for `sudo` or interactive tools, with automatic border alerts for destructive commands.

## 🚀 Quick Installation

```bash
pipx install linise  # or: pip install linise
linise
```

*(Recommended: Run inside **Windows Terminal**, **Alacritty**, or any modern TrueColor terminal emulator for full Obsidian theme rendering.)*

## 📦 Custom & Pro Mission Packs (v0.2.0+)
Extend LinISE's **AI Co-Pilot & Wizard** with custom step-by-step walkthroughs by dropping `.json` mission packs into `~/.linise/missions/` and clicking **🔄 Reload Mission Packs**. See `examples/sample_mission_pack.json` for the schema.
