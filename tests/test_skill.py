import json
import re
from pathlib import Path

SKILL = Path(__file__).parents[1] / ".claude/skills/fontforge"


def blocks(name, language):
    text = (SKILL / "references" / name).read_text(encoding="utf-8")
    return re.findall(rf"^```{language}\n(.*?)^```$", text, re.M | re.S)


def test_typeface_recipe(run):
    """The skill's metrics, names and letter drawing work as printed and give a clean font."""
    metrics, names = (json.loads(b) for b in blocks("production.md", "json"))
    font = run(("new_font", {"family": "Demo"}))["font"]
    run(("set_font_properties", {"properties": metrics}), ("set_font_properties", {"properties": names}))
    code = blocks("recipes.md", "python")[0].replace("SKILL_FOLDER", SKILL.as_posix()).replace('"f1"', repr(font))
    boxes = run(("run_python", {"code": code}))
    assert boxes["H"] == [730, [85, 0, 645, 700]]
    assert boxes["A"][1][1::2] == [0, 712]  # flat feet on the baseline, sharp corner on the overshoot line
    assert run(("validate_font", {})) == {}
