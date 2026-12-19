"""Reproducible local tests. Test orders and credentials are synthetic."""
import csv
import io
import json
from unittest import TestCase
from unittest.mock import patch

from order_sheet import OrderSheet as Engine
from tools.build_component import DEST, ROOT, source


class Offline(TestCase):
    def test_never_contacts_provider(self):
        with patch("http.client.HTTPSConnection", side_effect=AssertionError("network")):
            sheet = Engine.run("品名：纸卡", token="unused-synthetic-key")
            self.assertEqual(sheet["mode"], "offline")
            self.assertIsNone(sheet["total_tokens"])
            self.assertEqual(sheet["rows"][0]["missing"], "数量 | 预算 | 交期")

    def test_null_and_placeholders(self):
        for text in ("未定", "面议", "待确认", "None", "TBD", "", "—", "n/a", "null"):
            with self.subTest(text=text):
                row = Engine.run("Product: Note; Due: "+text, "Product|Due")["rows"][0]
                self.assertEqual((row["Due"], row["missing"]), ("", "Due"))

    def test_preserves_code_and_units(self):
        result = Engine.run("\ufeff SKU=0017; Amount (CNY): 0.00\r\n---\r\nsku：0018；Amount (CNY)：5 元",
                            "SKU | Amount (CNY)")
        self.assertEqual([r["SKU"] for r in result["rows"]], ["0017", "0018"])
        self.assertEqual(result["rows"][0]["Amount (CNY)"], "0.00")
        self.assertEqual(result["rows"][1]["Amount (CNY)"], "5 元")

    def test_conflict_and_duplicate(self):
        block = "品名: 卡片;数量: 9;数量: 8;交期:明天;交期:明天"
        sheet = Engine.run(block+"\n---\n"+block)
        r1, r2 = sheet["rows"]
        self.assertEqual((r1["数量"], r1["missing"], r1["review"]), ("", "预算", "数量"))
        self.assertEqual(r2["review"], "数量 | duplicate of 1")
        self.assertEqual(r2["交期"], "明天")
        self.assertNotIn("数量", sheet["source_offsets"][1])

    def test_source_spans_point_to_the_right_occurrence(self):
        block = "   item： 🟢 24; a:   24 ; b：24; c=24    "
        result = Engine.run(block, "item|A|B|C")
        offsets = result["source_offsets"][0]
        for label in ("item", "A", "B", "C"):
            start, end = offsets[label]
            self.assertEqual(block.strip()[start:end], result["rows"][0][label])
        self.assertLess(offsets["item"][0], offsets["A"][0])
        self.assertLess(offsets["A"][0], offsets["B"][0])
        self.assertLess(offsets["B"][0], offsets["C"][0])

    def test_formula_like_cells_are_text_and_flagged(self):
        for v in ("-20", "+3", "@name", "\u200b=3", "＝B1", "＋4", "=1+1"):
            with self.subTest(value=v):
                s = Engine.run("Name: "+v, "Name")
                cell = next(csv.DictReader(io.StringIO(Engine.render(s))))
                self.assertEqual(cell["Name"], "'"+v)
                self.assertEqual(cell["review"], "Name")
                a, b = s["source_offsets"][0]["Name"]
                self.assertEqual(("Name: "+v)[a:b], v)

    def test_csv_quoting_and_json(self):
        s = Engine.run('物品：一盒 "A,B"；费用：1,200.50 元', "物品|费用")
        self.assertEqual(next(csv.DictReader(io.StringIO(Engine.render(s))))["物品"], '一盒 "A,B"')
        self.assertEqual(json.loads(Engine.render(s, "JSON")), s)
        with self.assertRaises(ValueError):
            Engine.render(s, "XLSX")

    def test_unlabelled_not_guessed(self):
        r = Engine.run("请来一份笔记本 20 本，明天交付")["rows"][0]
        self.assertEqual(r["missing"], "品名 | 数量 | 预算 | 交期")

    def test_overlong_and_bidi_values_go_to_review(self):
        for v in ("a"*301, "hello\u202e12", "a\tb"):
            r = Engine.run("item:"+v, "item")["rows"][0]
            self.assertEqual((r["item"], r["review"]), ("", "item"))

    def test_rejects_ambiguous_options(self):
        for fields in ("", "x||y", "Hello|hello", "A|Ａ", "row", "REVIEW", "缺项", "#", "@cost", "x"*31,
                       "a\nb", "=1", "item|", "|".join("K"+str(i) for i in range(11)), None):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                Engine.run("a:1", fields)
        for live in (1, 0, None, "false"):
            with self.subTest(live=live), self.assertRaises(ValueError):
                Engine.run("a:1", live=live)

    def test_size_limits(self):
        prompt = "\n---\n".join(["a:1"]*20)
        self.assertEqual(len(Engine.run(prompt, "a|b|c|d")["rows"]), 20)
        with self.assertRaises(ValueError):
            Engine.run(prompt, "a|b|c|d|e")
        self.assertTrue(Engine.run("a"*10000))
        for txt in ("", " ", "a\x00b", "a\ud800", "---\nabc", "abc\n---", "a\n---\n---\nb",
                    "a"*10001, None, "\n---\n".join(["a:1"]*21)):
            with self.subTest(text=str(txt)[:12]), self.assertRaises(ValueError):
                Engine.run(txt, "a")


class ExportedFiles(TestCase):
    def test_node_matches_source(self):
        self.assertEqual(DEST.read_text("utf-8"), source())
        compile(source(), "node", "exec")

    def test_flow_integrity(self):
        for stem in ("demo-cn", "demo-en", "demo-review"):
            with self.subTest(name=stem):
                data = json.loads((ROOT / "examples" / (stem+".json")).read_text("utf-8"))["data"]
                templates = {n["data"]["type"]: n["data"]["node"]["template"] for n in data["nodes"]}
                self.assertEqual(set(templates), {"APIYIOrderSheet", "ChatInput", "ChatOutput"})
                t = templates["APIYIOrderSheet"]
                self.assertEqual(t["code"]["value"].strip(), source().strip())
                self.assertIs(t["send_online"]["value"], False)
                self.assertFalse(t["apiyi_secret"]["value"])
                self.assertGreaterEqual(len(set(t["chat_model"]["options"])), 5)
                self.assertEqual(t["chat_model"]["value"], Engine.DEFAULT_MODEL)
                self.assertEqual(templates["ChatInput"]["input_value"]["value"].strip(),
                                 (ROOT / "inputs" / (stem+".txt")).read_text("utf-8").strip())
                for component in ("ChatInput", "ChatOutput"):
                    self.assertIs(templates[component]["should_store_message"]["value"], False)
                self.assertEqual([(e["source"], e["target"]) for e in sorted(data["edges"], key=lambda x:x["source"])],
                                 [("APIYIOrderSheet-sheet", "ChatOutput-sheet"),
                                  ("ChatInput-sheet", "APIYIOrderSheet-sheet")])
