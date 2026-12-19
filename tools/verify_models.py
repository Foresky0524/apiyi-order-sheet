"""Confirm that the actual LFX node passes each configured model to the mock transport."""
import asyncio
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from components.order_sheet.apiyi_order_sheet import APIYIOrderSheet


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


async def main():
    fields = {entry.name: entry for entry in APIYIOrderSheet.inputs}
    ensure(fields["send_online"].value is False, "Expected offline by default")
    models = fields["chat_model"].options
    ensure(len(set(models)) >= 5, "Expected at least five choices")
    dummy = "offline-test-fixture"
    text = (ROOT / "inputs" / "online-fictional.txt").read_text("utf-8")
    orders = {"rows": [
        {"id": 1, "values": {"品名": "石墨色笔记本", "数量": "24 本", "预算": "360 元", "交期": "12 月 28 日"}},
        {"id": 2, "values": {"品名": "米白色书签", "数量": "100 枚", "预算": None, "交期": "12 月 30 日"}},
    ]}
    answer = {"choices": [{"message": {"content": json.dumps(orders)}, "finish_reason": "stop"}]}
    for model in models:
        with patch("http.client.HTTPSConnection") as conn:
            response = conn.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps(answer).encode("utf-8")
            obj = APIYIOrderSheet(order_text=text, sheet_fields="品名|数量|预算|交期", sheet_format="JSON",
                                  send_online=True, apiyi_secret=dummy, chat_model=model)
            msg = await obj.build_sheet()
            data = json.loads(msg.text)
            ensure(len(data["rows"]) == 2 and data["rows"][0]["预算"] == "360 元", "Wrong first order")
            ensure(data["rows"][1]["missing"] == "预算", "Expected a missing budget")
            ensure(dummy not in str(obj.status) + msg.text, "Sample secret in response or status")
            conn.assert_called_once_with("api.apiyi.com", timeout=45)
            req = conn.return_value.request
            req.assert_called_once()
            ensure(json.loads(req.call_args.args[2])["model"] == model, "Wrong model")
            ensure(req.call_args.kwargs["headers"]["Authorization"] == "Bearer " + dummy, "Missing auth")
            print(f"PASS {model} | simulated response, zero API calls")


if __name__ == "__main__":
    asyncio.run(main())
