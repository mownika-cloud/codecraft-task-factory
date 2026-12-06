import pathlib
R = {"→": "->", "²": "^2", "³": "^3", "⁴": "^4", "✓": "ok"}
root = pathlib.Path(__file__).resolve().parent.parent
for p in list(root.glob("specs/*/instruction.md")) + list(root.glob("tasks/*/instruction.md")):
    s = p.read_text(encoding="utf-8")
    for k, v in R.items():
        s = s.replace(k, v)
    p.write_text(s, encoding="utf-8", newline="\n")
    bad = [c for c in s if ord(c) > 127]
    print(p.parent.name, "non-ascii left:", bad)
