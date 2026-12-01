import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path
from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import (
    Header, Footer, Input, ListView, ListItem, Label,
    Static, Button, Checkbox, Select, TabbedContent, TabPane, TextArea
)

PROFILE_DIR = Path(__file__).parent / "profiles"
CONFIG_FILE = Path.home() / ".linise_config.json"

GUIDED_MISSIONS = {
    "none": {"label": "Choose a beginner step-by-step walkthrough...", "cmd": "", "guide": "Pick a mission above to see a plain-English breakdown of every step and flag."},
    "recon_hosts": {"label": "1. Network Recon: Find live devices on my Wi-Fi/LAN", "cmd": "nmap -sn 192.168.1.0/24", "guide": "[b]Goal:[/b] Discover active devices on your local subnet without scanning ports.\n\n[b]Step 1:[/b] [cyan]nmap[/cyan] — Industry-standard network scanner.\n[b]Step 2:[/b] [green]-sn[/green] — Ping Scan mode (checks live hosts only).\n[b]Step 3:[/b] [yellow]192.168.1.0/24[/yellow] — Scans .1 through .254."},
    "web_dirs": {"label": "2. Web Audit: Find hidden folders on a website", "cmd": "gobuster dir -u http://testphp.vulnweb.com -w /usr/share/wordlists/dirb/common.txt", "guide": "[b]Goal:[/b] Discover hidden directories like /admin on a web server.\n\n[b]Step 1:[/b] [cyan]gobuster dir[/cyan] — Directory brute-force mode.\n[b]Step 2:[/b] [green]-u http://...[/green] — Target URL.\n[b]Step 3:[/b] [yellow]-w /usr/share/wordlists/...[/yellow] — Common folder wordlist."},
    "find_files": {"label": "3. Linux Basics: Find recently modified config files", "cmd": "find /etc -name '*.conf' -mtime -7 2>/dev/null", "guide": "[b]Goal:[/b] Locate .conf files modified in the last 7 days.\n\n[b]Step 1:[/b] [cyan]find /etc[/cyan] — Search inside /etc.\n[b]Step 2:[/b] [green]-name '*.conf' -mtime -7[/green] — Filter by extension and age.\n[b]Step 3:[/b] [yellow]2>/dev/null[/yellow] — Hide 'Permission denied' noise."},
    "sys_ports": {"label": "4. Troubleshooting: Check open network ports", "cmd": "ss -tulnp", "guide": "[b]Goal:[/b] List all listening TCP/UDP ports and their programs.\n\n[b]Flags:[/b] [green]-t[/green] (TCP), [green]-u[/green] (UDP), [green]-l[/green] (Listening), [green]-n[/green] (Numeric ports), [green]-p[/green] (Process name)."}
}

MISSIONS_DIR = Path.home() / ".linise" / "missions"

def load_all_missions():
    missions = dict(GUIDED_MISSIONS)
    MISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    for jf in sorted(MISSIONS_DIR.glob("*.json")):
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                missions.update(data)
        except Exception:
            continue
    return missions

def detect_distro_profile():
    distro_key = "generic"
    try:
        content = Path("/etc/os-release").read_text(encoding="utf-8").lower()
        if "kali" in content:
            distro_key = "kali"
        elif "parrot" in content:
            distro_key = "parrot"
    except FileNotFoundError:
        pass
    return json.loads((PROFILE_DIR / f"{distro_key}.json").read_text(encoding="utf-8"))

def get_installed_commands():
    commands = set()
    for path_dir in os.environ.get("PATH", "").split(":"):
        if path_dir.startswith("/mnt/") or not os.path.isdir(path_dir):
            continue
        try:
            for item in os.listdir(path_dir):
                full_path = os.path.join(path_dir, item)
                if os.access(full_path, os.X_OK) and not os.path.isdir(full_path):
                    commands.add(item)
        except PermissionError:
            continue
    return sorted(commands)

def parse_help_flags(cmd):
    flags = []
    try:
        res = subprocess.run([cmd, "--help"], capture_output=True, text=True, timeout=2)
        text = res.stdout or res.stderr or ""
        pattern = re.compile(r"^\s*(-\w(?:,\s*--[\w-]+)?|--[\w-]+)\s+(.+)$", re.MULTILINE)
        seen = set()
        for match in pattern.finditer(text):
            flag_token = match.group(1).split(",")[0].strip()
            desc = match.group(2).strip()[:75]
            if flag_token not in seen and len(flag_token) <= 20:
                seen.add(flag_token)
                flags.append({"flag": flag_token, "desc": desc})
            if len(flags) >= 20:
                break
    except Exception:
        pass
    return flags
class LinISE(App):
    CSS = """
    Screen { background: #0d1117; color: #e6edf3; }
    Header { background: #161b22; color: #58a6ff; text-style: bold; border-bottom: tall #30363d; }
    Footer { background: #161b22; color: #8b949e; }
    #top-workspace { height: 1fr; margin: 1 1 0 1; }
    #sidebar { width: 36; background: #161b22; border: round #30363d; border-title-color: #58a6ff; border-title-style: bold; padding: 1; margin-right: 1; }
    #sidebar:focus-within { border: round #58a6ff; }
    #right-panel { width: 1fr; background: #161b22; border: round #30363d; border-title-color: #3fb950; border-title-style: bold; padding: 0 1; }
    #right-panel:focus-within { border: round #3fb950; }
    Select, Input { margin-bottom: 1; }
    Input { background: #0d1117; border: round #30363d; color: #e6edf3; padding: 0 1; }
    Input:focus { border: round #58a6ff; }
    ListView { background: #0d1117; border: round #21262d; padding: 0 1; }
    ListItem { padding: 0 1; }
    ListItem.--highlight { background: #1f6feb; color: #ffffff; text-style: bold; }
    #flag-scroll, #doc-scroll, #ai-scroll { padding: 1; height: 1fr; }
    .section-title { text-style: bold; margin-bottom: 1; color: #79c0ff; }
    Checkbox { background: #0d1117; border: round #21262d; margin-bottom: 1; padding: 0 1; width: 1fr; }
    Checkbox:hover { border: round #388bfd; }
    Checkbox.-on { border: round #3fb950; background: #12261e; }
    TextArea { background: #0d1117; border: round #30363d; height: 1fr; margin: 1 0; }
    #script-actions, #ai-actions, #action-row { height: 3; align: left middle; }
    #ai-explanation { background: #0d1117; border: round #30363d; padding: 1; margin-top: 1; color: #e6edf3; }
    #builder-dock { height: auto; background: #161b22; border: round #d29922; border-title-color: #e3b341; border-title-style: bold; margin: 1; padding: 1; }
    #cmd-input { border: round #d29922; color: #ffa657; text-style: bold; margin-bottom: 0; }
    Button { margin-right: 1; min-width: 18; }
    #cmd-output { height: 8; background: #010409; border: round #30363d; color: #3fb950; padding: 1; margin-top: 1; overflow-y: auto; }
    """
    BINDINGS = [("ctrl+q", "quit", "Quit"), ("ctrl+r", "run_cmd", "Run Command")]

    def __init__(self):
        super().__init__()
        self.profile = detect_distro_profile()
        self.title = f"LinISE — {self.profile['distro_name']} Edition"
        self.all_commands = get_installed_commands()
        self.current_cmd = ""
        self.selected_flags = []
        self.current_category = "ALL"
        self.missions = load_all_missions()

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        categories = [("All Installed Commands", "ALL")] + [(c, c) for c in self.profile.get("categories", {}).keys()]
        with Horizontal(id="top-workspace"):
            with Vertical(id="sidebar"):
                yield Select(categories, value="ALL", id="category-select")
                yield Input(placeholder="Filter commands...", id="search-box")
                yield ListView(id="cmd-list")
            with Vertical(id="right-panel"):
                with TabbedContent():
                    with TabPane("Visual Flag Builder", id="tab-flags"):
                        with VerticalScroll(id="flag-scroll"):
                            yield Static("Select a command on the left to load its visual flag builder.", id="flag-header", classes="section-title")
                            yield Input(placeholder="Target / Arguments...", id="target-input")
                            yield Vertical(id="checkbox-container")
                    with TabPane("✨ AI Co-Pilot & Wizard", id="tab-ai"):
                        with VerticalScroll(id="ai-scroll"):
                            yield Static("Step-by-Step Beginner Missions (Built-In)", classes="section-title")
                            yield Select([(v["label"], k) for k, v in self.missions.items()], value="none", id="mission-select")
                            yield Button("🔄 Reload Mission Packs (~/.linise/missions)", id="reload-missions-btn", variant="default")
                            yield Static("AI Plain-English Command Generator (Gemini API)", classes="section-title")
                            yield Input(placeholder="Paste Gemini API Key (saved to ~/.linise_config.json)...", password=True, id="api-key-input")
                            yield Input(placeholder="Ask in plain English (e.g. 'scan 10.10.10.5 for open SSH and HTTP ports')...", id="ai-prompt-input")
                            with Horizontal(id="ai-actions"):
                                yield Button("✨ Generate & Explain", id="ai-gen-btn", variant="success")
                                yield Button("Save API Key", id="save-key-btn", variant="default")
                            yield Static(GUIDED_MISSIONS["none"]["guide"], id="ai-explanation")
                    with TabPane("Script Editor (.sh)", id="tab-script"):
                        yield TextArea("#!/bin/bash\n# Build commands visually and click '+ Append to Script'\n", language="bash", id="script-editor")
                        with Horizontal(id="script-actions"):
                            yield Button("▶ Run Script", id="run-script-btn", variant="success")
                            yield Button("Save as linise_script.sh", id="save-script-btn", variant="primary")
                    with TabPane("Quick Docs (TLDR)", id="tab-docs"):
                        with VerticalScroll(id="doc-scroll"):
                            yield Static("Command documentation will appear here.", id="doc-view")
        with Vertical(id="builder-dock"):
            yield Input(placeholder="Live assembled command...", id="cmd-input")
            with Horizontal(id="action-row"):
                yield Button("▶ Run Command (Ctrl+R)", id="run-btn", variant="success")
                yield Button("Clear Flags", id="clear-btn", variant="warning")
                yield Button("+ Append to Script", id="append-script-btn", variant="primary")
                yield Button("↗ Interactive Shell", id="interactive-btn", variant="default")
            yield Static("Terminal output ready...", id="cmd-output")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#sidebar").border_title = "⚡ COMMAND EXPLORER"
        self.query_one("#right-panel").border_title = "🛠 WORKSPACE & INSPECTOR"
        self.query_one("#builder-dock").border_title = "🚀 LIVE COMMAND CONSOLE"
        if CONFIG_FILE.exists():
            try:
                self.query_one("#api-key-input", Input).value = json.loads(CONFIG_FILE.read_text()).get("gemini_api_key", "")
            except Exception:
                pass
        self.refresh_command_list()

    def refresh_command_list(self) -> None:
        query = self.query_one("#search-box", Input).value.lower()
        pool = self.all_commands if self.current_category == "ALL" else self.profile["categories"].get(self.current_category, [])
        filtered = [c for c in pool if query in c.lower()][:250]
        list_view = self.query_one("#cmd-list", ListView)
        list_view.clear()
        for cmd in filtered:
            list_view.append(ListItem(Label(cmd), name=cmd))

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "category-select":
            self.current_category = str(event.value)
            self.refresh_command_list()
        elif event.select.id == "mission-select":
            mission = self.missions.get(str(event.value), self.missions["none"])
            self.query_one("#ai-explanation", Static).update(mission["guide"])
            if mission["cmd"]:
                self.query_one("#cmd-input", Input).value = mission["cmd"]

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search-box":
            self.refresh_command_list()
        elif event.input.id == "target-input":
            self.rebuild_command_string()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        cmd = event.item.name
        self.current_cmd = cmd
        self.selected_flags = []
        target_input = self.query_one("#target-input", Input)
        target_input.value = ""
        curated = self.profile.get("curated_flags", {}).get(cmd)
        container = self.query_one("#checkbox-container", Vertical)
        container.remove_children()
        header = self.query_one("#flag-header", Static)
        if curated:
            header.update(f"Curated Builder: {cmd}")
            target_input.placeholder = curated.get("target_label", "Target / Arguments...")
            flags_data = curated.get("flags", [])
        else:
            header.update(f"Auto-Parsed Flags: {cmd}")
            target_input.placeholder = f"Arguments or file path for {cmd}..."
            flags_data = parse_help_flags(cmd)
        if not flags_data:
            container.mount(Static("No standard flags detected. Type arguments in the box above."))
        else:
            for item in flags_data:
                container.mount(Checkbox(f"{item['flag']}  —  {item['desc']}", name=item["flag"]))
        self.rebuild_command_string()
        self.load_docs(cmd)

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        flag = event.checkbox.name
        if event.value and flag not in self.selected_flags:
            self.selected_flags.append(flag)
        elif not event.value and flag in self.selected_flags:
            self.selected_flags.remove(flag)
        self.rebuild_command_string()

    def rebuild_command_string(self) -> None:
        if not self.current_cmd:
            return
        parts = [self.current_cmd] + self.selected_flags
        target = self.query_one("#target-input", Input).value.strip()
        if target:
            parts.append(target)
        full_cmd = " ".join(parts)
        self.query_one("#cmd-input", Input).value = full_cmd
        danger = any(x in full_cmd for x in ["rm -rf", "mkfs", "dd if=", "chmod 777", "> /dev/"])
        dock = self.query_one("#builder-dock")
        dock.border_title = "⚠️ CAUTION: DESTRUCTIVE COMMAND" if danger else "🚀 LIVE COMMAND CONSOLE"

    def load_docs(self, cmd: str) -> None:
        doc_view = self.query_one("#doc-view", Static)
        try:
            res = subprocess.run(["tldr", cmd], capture_output=True, text=True, timeout=2)
            if res.returncode == 0 and res.stdout.strip():
                doc_view.update(f"[b]TLDR Cheat Sheet: {cmd}[/b]\n\n{res.stdout}")
                return
        except Exception:
            pass
        try:
            help_res = subprocess.run([cmd, "--help"], capture_output=True, text=True, timeout=2)
            out = help_res.stdout or help_res.stderr or "No quick help available."
            doc_view.update(f"[b]--help Output: {cmd}[/b]\n\n{out[:4000]}")
        except Exception as e:
            doc_view.update(f"Could not load help for {cmd}: {e}")

    def action_run_cmd(self) -> None:
        cmd_str = self.query_one("#cmd-input", Input).value.strip()
        out_box = self.query_one("#cmd-output", Static)
        if not cmd_str:
            return
        out_box.update(f"Running: {cmd_str} ...")
        try:
            res = subprocess.run(cmd_str, shell=True, capture_output=True, text=True, timeout=15)
            out_box.update((res.stdout or res.stderr)[:5000] or "(Command finished with no output)")
        except Exception as e:
            out_box.update(f"Error: {e}")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "run-btn":
            self.action_run_cmd()
        elif bid == "clear-btn":
            self.selected_flags = []
            for cb in self.query(Checkbox):
                cb.value = False
            self.query_one("#target-input", Input).value = ""
            self.rebuild_command_string()
        elif bid == "append-script-btn":
            cmd_str = self.query_one("#cmd-input", Input).value.strip()
            if cmd_str:
                ed = self.query_one("#script-editor", TextArea)
                ed.text = ed.text.rstrip() + "\n" + cmd_str + "\n"
                self.query_one("#cmd-output", Static).update(f"Appended: {cmd_str}")
        elif bid == "save-script-btn":
            Path("linise_script.sh").write_text(self.query_one("#script-editor", TextArea).text)
            os.chmod("linise_script.sh", 0o755)
            self.query_one("#cmd-output", Static).update("Saved executable ./linise_script.sh")
        elif bid == "run-script-btn":
            Path("/tmp/linise_run.sh").write_text(self.query_one("#script-editor", TextArea).text)
            res = subprocess.run(["bash", "/tmp/linise_run.sh"], capture_output=True, text=True, timeout=20)
            self.query_one("#cmd-output", Static).update((res.stdout or res.stderr)[:5000] or "(Script finished)")
        elif bid == "reload-missions-btn":
            self.missions = load_all_missions()
            sel = self.query_one("#mission-select", Select)
            sel.set_options([(v["label"], k) for k, v in self.missions.items()])
            self.query_one("#cmd-output", Static).update(f"Loaded {len(self.missions) - 1} missions from built-in + ~/.linise/missions/")
        elif bid == "save-key-btn":
            CONFIG_FILE.write_text(json.dumps({"gemini_api_key": self.query_one("#api-key-input", Input).value.strip()}))
            self.query_one("#cmd-output", Static).update("API Key saved to ~/.linise_config.json")
        elif bid == "interactive-btn":
            cmd_str = self.query_one("#cmd-input", Input).value.strip()
            if cmd_str:
                with self.suspend():
                    os.system("clear")
                    print(f"[LinISE Interactive Shell] Running: {cmd_str}\n" + "-" * 50)
                    os.system(cmd_str)
                    input("\n[Press Enter to return to LinISE...]")
        elif bid == "ai-gen-btn":
            key = self.query_one("#api-key-input", Input).value.strip()
            goal = self.query_one("#ai-prompt-input", Input).value.strip()
            if not key or not goal:
                self.query_one("#ai-explanation", Static).update("[bold red]Enter both an API key and a goal above, or use the Step-by-Step Missions dropdown.[/bold red]")
                return
            self.query_one("#ai-explanation", Static).update("⏳ Generating command & step-by-step guide...")
            self.generate_ai_command(key, goal)

    @work(thread=True)
    def generate_ai_command(self, api_key: str, user_goal: str) -> None:
        prompt = f"You are LinISE Co-Pilot on {self.profile.get('distro_name', 'Linux')}. Return ONLY JSON with 'command' and 'explanation' (step-by-step beginner guide)."
        url = f"https://googleapis.com{api_key}"
        payload = {"contents": [{"parts": [{"text": f"{prompt}\nGoal: {user_goal}"}]}], "generationConfig": {"responseMimeType": "application/json"}}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                parsed = json.loads(json.loads(resp.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"])
                self.call_from_thread(self._apply_ai_result, parsed.get("command", "").strip(), parsed.get("explanation", ""))
        except Exception as e:
            self.call_from_thread(self.query_one("#ai-explanation", Static).update, f"[bold red]AI Error:[/bold red] {e}")

    def _apply_ai_result(self, cmd: str, explanation: str) -> None:
        if cmd:
            self.query_one("#cmd-input", Input).value = cmd
        self.query_one("#ai-explanation", Static).update(f"[bold green]Command:[/bold green] [bold yellow]{cmd}[/bold yellow]\n\n{explanation}")

def main():
    LinISE().run()

if __name__ == "__main__":
    main()
