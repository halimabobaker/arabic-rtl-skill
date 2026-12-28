import json
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path("arabic-rtl")
MANIFEST = ".claude-plugin/marketplace.json"
INVISIBLE = re.compile("[\u061c\u200b\u200e\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]")
LINK = re.compile(r"\]\(([^)\s]+)\)")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def version(text):
    return tuple(int(part) for part in json.loads(text)["plugins"][0]["version"].split("."))


errors = []
docs = [Path("README.md"), *sorted(SKILL.rglob("*.md"))]

for doc in docs:
    for number, line in enumerate(doc.read_text(encoding="utf-8").split("\n"), 1):
        for char in INVISIBLE.findall(line):
            errors.append((doc, number, f"Invisible character U+{ord(char):04X}. Write it as \\u{ord(char):04x} instead."))
        for target in LINK.findall(line):
            if re.match(r"[a-z]+:|#", target):
                continue
            if not (doc.parent / target.split("#")[0]).exists():
                errors.append((doc, number, f"Broken link: {target}"))

linked = LINK.findall((SKILL / "SKILL.md").read_text(encoding="utf-8"))
for reference in sorted((SKILL / "references").glob("*.md")):
    if f"references/{reference.name}" not in linked:
        errors.append((reference, 1, "Not linked from SKILL.md, so agents will not find it."))

current = version(Path(MANIFEST).read_text(encoding="utf-8"))
if len(sys.argv) > 1:
    base = git("merge-base", sys.argv[1], "HEAD").strip()
    changed = git("diff", "--name-only", base, "--", str(SKILL)).split()
    if changed and current <= version(git("show", f"{sys.argv[1]}:{MANIFEST}")):
        errors.append((MANIFEST, 1, "The skill changed. Raise the version here so existing installs get the update."))

for path, line, message in errors:
    print(f"::error file={path},line={line}::{message}")

if errors:
    sys.exit(1)
print(f"Checked {len(docs)} files. No problems found.")
