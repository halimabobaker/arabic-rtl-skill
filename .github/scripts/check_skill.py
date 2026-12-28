import re
import subprocess
import sys
from pathlib import Path

SKILL = Path("arabic-rtl")
INVISIBLE = re.compile("[\u061c\u200b\u200e\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]")
LINK = re.compile(r"\]\(([^)\s]+)\)")
RELEASE_COMMIT = re.compile(r"(feat|fix)(\([^)]+\))?!?: ")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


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

if len(sys.argv) > 1:
    base = git("merge-base", sys.argv[1], "HEAD").strip()
    changed = git("diff", "--name-only", base, "--", str(SKILL)).split()
    subjects = git("log", "--format=%s", f"{base}..HEAD").splitlines()
    if changed and not any(RELEASE_COMMIT.match(subject) for subject in subjects):
        errors.append((changed[0], 1, "The skill changed. Start a commit message with 'fix: ' or 'feat: ' so it gets released."))

for path, line, message in errors:
    print(f"::error file={path},line={line}::{message}")

if errors:
    sys.exit(1)
print(f"Checked {len(docs)} files. No problems found.")
