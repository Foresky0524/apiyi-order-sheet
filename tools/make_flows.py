"""Export offline flows for Langflow / LFX 1.14.1. Run from the project root."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lfx.components.input_output.chat import ChatInput
from lfx.components.input_output.chat_output import ChatOutput
from lfx.graph import Graph
from components.order_sheet.apiyi_order_sheet import APIYIOrderSheet
from order_sheet import OrderSheet

CASES = [
    ("demo-cn", "01 订单核对", OrderSheet.DEFAULT_FIELDS, "CSV"),
    ("demo-review", "02 冲突与重复订单", OrderSheet.DEFAULT_FIELDS, "JSON"),
    ("demo-en", "03 Purchase orders", "Product|Qty|Budget|Due", "CSV"),
]


def build(stem, title, fields, style):
    sample = (ROOT / "inputs" / (stem + ".txt")).read_text("utf-8")
    start = ChatInput(should_store_message=False, input_value=sample)
    node = APIYIOrderSheet(sheet_fields=fields, sheet_format=style, send_online=False)
    node.set(order_text=start.message_response)
    end = ChatOutput(should_store_message=False).set(input_value=node.build_sheet)
    graph = Graph(start=start, end=end)
    obj = graph.dump(name=title, description="APIYI Order Sheet · Offline demo / 离线演示")
    nodes = obj["data"]["nodes"]
    slots = {"ChatInput": 0, "APIYIOrderSheet": 1, "ChatOutput": 2}
    for v in nodes:
        kind = v["data"]["type"]
        v["position"] = {"x": 44 + slots[kind] * 412, "y": 68}
        v["type"] = "genericNode"
        v["data"]["showNode"] = True
        template = v["data"]["node"]["template"]
        if kind == "APIYIOrderSheet":
            assert not template["apiyi_secret"]["value"]
            assert template["send_online"]["value"] is False
        else:
            assert template["should_store_message"]["value"] is False
        old, new = v["id"], kind + "-sheet"
        v["id"] = v["data"]["id"] = new
        for edge in obj["data"]["edges"]:
            for side in ("source", "target"):
                if edge[side] == old:
                    edge[side] = new
                    edge["data"][side + "Handle"]["id"] = new
    for edge in obj["data"]["edges"]:
        edge["id"] = "edge-" + edge["source"] + "-" + edge["target"]
        for side in ("sourceHandle", "targetHandle"):
            edge[side] = json.dumps(edge["data"][side], separators=(",", ":")).replace('"', "œ")
    obj["data"]["viewport"] = {"x": 18, "y": 50, "zoom": 0.82}
    path = ROOT / "examples" / (stem + ".json")
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(path.name, len(nodes), "nodes")


if __name__ == "__main__":
    for case in CASES:
        build(*case)
