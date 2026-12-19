"""Run every bundled offline example with LFX and compare actual output to the core."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from order_sheet import OrderSheet


def main():
    exe = Path(sys.executable).parent / ("lfx.exe" if os.name == "nt" else "lfx")
    if not exe.is_file():
        raise SystemExit("Install requirements-langflow.txt in the active virtual environment.")
    checks = [("demo-cn", OrderSheet.DEFAULT_FIELDS, "CSV"), ("demo-review", OrderSheet.DEFAULT_FIELDS, "JSON"),
              ("demo-en", "Product|Qty|Budget|Due", "CSV")]
    env = {k: v for k, v in os.environ.items() if not (k.startswith(("LANGFLOW_", "LFX_", "LANGSMITH_",
           "LANGCHAIN_", "APIYI_", "OPENAI_", "AZURE_", "ANTHROPIC_")) or k.endswith(("_KEY", "_TOKEN", "_SECRET")))}
    with tempfile.TemporaryDirectory() as temp:
        env.update({"LANGFLOW_CONFIG_DIR": temp, "LFX_CONFIG_DIR": temp, "DO_NOT_TRACK": "true",
                    "LANGFLOW_DO_NOT_TRACK": "true", "LANGCHAIN_TRACING_V2": "false", "PYTHONUTF8": "1",
                    "LANGSMITH_TRACING": "false", "PYTHONDONTWRITEBYTECODE": "1"})
        for name, fields, style in checks:
            text = (ROOT / "inputs" / (name + ".txt")).read_text("utf-8")
            path = ROOT / "examples" / (name + ".json")
            templates = [n["data"]["node"]["template"] for n in json.loads(path.read_text("utf-8"))["data"]["nodes"]
                         if n["data"]["type"] == "APIYIOrderSheet"]
            if len(templates) != 1 or templates[0]["send_online"]["value"] is not False or templates[0]["apiyi_secret"]["value"]:
                raise SystemExit(name + ": expected a single offline node with no embedded key")
            expected = OrderSheet.render(OrderSheet.run(text, fields), style)
            run = subprocess.run([str(exe), "run", str(path), text], env=env, cwd=temp, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, encoding="utf-8", timeout=90, check=False)
            if run.returncode:
                raise SystemExit(f"{name}: lfx run exited {run.returncode}. Check LFX version and run the example directly.")
            try:
                result = json.loads(run.stdout)
            except ValueError:
                raise SystemExit(name + ": expected a JSON response from lfx run") from None
            if result.get("success") is not True or result.get("result") != expected:
                raise SystemExit(name + ": unexpected response from lfx run")
            print(f"PASS {name} | LFX output matches the {style} reference")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
