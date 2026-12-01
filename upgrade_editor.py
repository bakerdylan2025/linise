with open("src/linise/app.py", "r") as f:
    code = f.read()

# 1. Import TextArea for the script editor
code = code.replace(
    "Static, Button, Checkbox, Select, TabbedContent, TabPane",
    "Static, Button, Checkbox, Select, TabbedContent, TabPane, TextArea"
)

# 2. Add the Bash Script Editor tab inside TabbedContent
old_tabs = '''                    with TabPane("Quick Docs (TLDR / Help)", id="tab-docs"):
                        with VerticalScroll(id="doc-scroll"):
                            yield Static("Command documentation will appear here.", id="doc-view")'''

new_tabs = '''                    with TabPane("Quick Docs (TLDR / Help)", id="tab-docs"):
                        with VerticalScroll(id="doc-scroll"):
                            yield Static("Command documentation will appear here.", id="doc-view")
                    with TabPane("Script Editor (.sh)", id="tab-script"):
                        yield TextArea("#!/bin/bash\\n# Build commands visually and click 'Append to Script'\\n", language="bash", id="script-editor")
                        with Horizontal(id="script-actions"):
                            yield Button("▶ Run Script", id="run-script-btn", variant="success")
                            yield Button("Save as script.sh", id="save-script-btn", variant="primary")'''

assert old_tabs in code, "Tabs block not found"
code = code.replace(old_tabs, new_tabs, 1)

# 3. Add 'Append to Script' button next to 'Clear Flags'
old_buttons = '''                yield Button("Clear Flags", id="clear-btn", variant="warning")'''
new_buttons = '''                yield Button("Clear Flags", id="clear-btn", variant="warning")
                yield Button("+ Append to Script", id="append-script-btn", variant="primary")'''

assert old_buttons in code, "Buttons block not found"
code = code.replace(old_buttons, new_buttons, 1)

# 4. Handle the new button events
old_handlers = '''        elif event.button.id == "clear-btn":
            self.selected_flags = []
            for cb in self.query(Checkbox):
                cb.value = False
            self.query_one("#target-input", Input).value = ""
            self.rebuild_command_string()'''

new_handlers = '''        elif event.button.id == "clear-btn":
            self.selected_flags = []
            for cb in self.query(Checkbox):
                cb.value = False
            self.query_one("#target-input", Input).value = ""
            self.rebuild_command_string()
        elif event.button.id == "append-script-btn":
            cmd_str = self.query_one("#cmd-input", Input).value.strip()
            if cmd_str:
                editor = self.query_one("#script-editor", TextArea)
                editor.text = editor.text.rstrip() + "\\n" + cmd_str + "\\n"
                self.query_one("#cmd-output", Static).update(f"Appended to Script Editor: {cmd_str}")
        elif event.button.id == "save-script-btn":
            script_text = self.query_one("#script-editor", TextArea).text
            with open("linise_script.sh", "w") as sf:
                sf.write(script_text)
            os.chmod("linise_script.sh", 0o755)
            self.query_one("#cmd-output", Static).update("Saved executable script to ./linise_script.sh")
        elif event.button.id == "run-script-btn":
            script_text = self.query_one("#script-editor", TextArea).text
            with open("/tmp/linise_run.sh", "w") as sf:
                sf.write(script_text)
            res = subprocess.run(["bash", "/tmp/linise_run.sh"], capture_output=True, text=True, timeout=20)
            out = res.stdout if res.stdout else res.stderr
            self.query_one("#cmd-output", Static).update(out[:5000] or "(Script finished with no output)")'''

assert old_handlers in code, "Handlers block not found"
code = code.replace(old_handlers, new_handlers, 1)

with open("src/linise/app.py", "w") as f:
    f.write(code)

print("Script Editor upgraded successfully!")
