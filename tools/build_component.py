"""Produce the self-contained Langflow node. No installed dependencies required."""
from pathlib import Path
import textwrap

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "components/order_sheet/apiyi_order_sheet.py"


def source():
    code = (ROOT / "order_sheet.py").read_text("utf-8")
    imports, sep, body = code.partition("class OrderSheet:")
    if not sep:
        raise ValueError("Engine class missing")
    template = (ROOT / "tools/component.py.in").read_text("utf-8")
    imports = "\n".join(line for line in imports.splitlines() if line.startswith("import "))
    return (template.replace("# ENGINE_IMPORTS", imports)
            .replace("# ENGINE_CLASS", textwrap.indent((sep + body).rstrip(), "    ")))


if __name__ == "__main__":
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(source(), encoding="utf-8", newline="\n")
