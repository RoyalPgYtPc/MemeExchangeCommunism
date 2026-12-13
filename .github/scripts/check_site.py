import json
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path("docs")


class InlineScriptParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.current_script = None

    def handle_starttag(self, tag, attrs):
        if tag != "script":
            return

        attributes = dict(attrs)
        if "src" not in attributes:
            script_type = attributes.get("type", "").lower()
            if script_type not in {"application/json", "application/ld+json", "importmap"}:
                self.current_script = (script_type, [])

    def handle_data(self, data):
        if self.current_script is not None:
            self.current_script[1].append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.current_script is not None:
            script_type, parts = self.current_script
            self.scripts.append((script_type, "".join(parts)))
            self.current_script = None


def check_javascript(source, path, module=False):
    suffix = ".mjs" if module else ".js"
    with tempfile.NamedTemporaryFile("w", suffix=suffix, encoding="utf-8") as script:
        script.write(source)
        script.flush()
        subprocess.run(["node", "--check", script.name], check=True)
    print(f"JavaScript syntax OK: {path}")


def main():
    json_files = sorted(ROOT.rglob("*.json"))
    for path in json_files:
        json.loads(path.read_text(encoding="utf-8"))
        print(f"JSON syntax OK: {path}")

    javascript_files = sorted(ROOT.rglob("*.js"))
    for path in javascript_files:
        subprocess.run(["node", "--check", str(path)], check=True)
        print(f"JavaScript syntax OK: {path}")

    inline_script_count = 0
    for path in sorted(ROOT.rglob("*.html")):
        parser = InlineScriptParser()
        parser.feed(path.read_text(encoding="utf-8"))
        for script_type, source in parser.scripts:
            check_javascript(source, path, module=script_type == "module")
            inline_script_count += 1

    print(
        f"Validated {len(json_files)} JSON files, {len(javascript_files)} "
        f"JavaScript files, and {inline_script_count} inline scripts."
    )


if __name__ == "__main__":
    main()
