# 复核指南 · Verification notes

[中文首页](../README.md) · [English overview](../README.en.md)

## 哪些情况需要回看原文

| 输出 | 含义 | 怎么处理 |
|---|---|---|
| `missing` | 没有可用值，或原文是“待定”等占位词 | 找买家补充，保留空值 |
| `review` 里的列名 | 报价冲突、候选值缺乏原文依据、含控制符或需要防止表格公式执行 | 逐项核对该段。明确标签和模型相悖时保留标签值并标记 |
| `duplicate of 2` | 去掉首尾空白、统一换行后，全文与第 2 段相同 | 先核实是否重复下单。工具不会自动删行 |
| `source_offsets` | 与各行一一对应，列名后是原文起点和终点 | 从 0 开始计 Unicode 字符，包括起点，排除终点 |
| `total_tokens` | 在线响应中报告的总用量，可能为空 | 空值表示未知。费用以服务方账单为准 |

例如 `Qty: 12; Budget: 12` 中，`Qty` 的位置是 `[5, 7]`，`Budget` 的位置是 `[17, 19]`。先把回车换行和单独的回车统一为换行，移除开头的 BOM，再按独占一行的 `---` 分段并去掉首尾空白。对第 i 段使用 Python 的 `block[start:end]` 即可取回原文。表格防护额外加上的单引号不占原文位置。

Offline mode uses exact labels with case-insensitive matching. Explicit conflicting labels leave a blank and a review flag. Exact repeated blocks stay in place. In online mode, accepted suggestions must occur in the same block. For unlabelled prose the first matching span can be ambiguous. A literal match alone cannot prove that the model chose the correct field or captured a complete unit. Always inspect totals, codes, dates and any repeated values.

## 输入边界 · Limits

- UTF-8 text, up to 10,000 characters, 1–20 nonempty order blocks, 1–10 distinct columns and at most 80 block/column pairs. Each proposed value is limited to 300 characters.
- Column names start with a letter or number and allow letters, numbers, spaces, underscores, dots, slashes, parentheses and hyphens. Maximum length is 30 characters each. Reserved names are `row`, `missing`, `review`, `序号`, `缺项`, `复核` and `警告`.
- Use one labelled value per line or semicolon-delimited segment. Preserve unstructured text separately. A semicolon inside a value starts another segment. Grammar, currency conversion and fuzzy duplicate detection are outside this parser.
- Cells resembling spreadsheet formulas get a leading apostrophe and a review flag. Different spreadsheet programs interpret imported text differently. Import as text and inspect unusual content before sharing.
- JSON source positions are zero-based half-open Python character ranges for each trimmed block after newline normalisation. The offsets can be inspected without saving a separate copy of the source in the output.

## 常见异常 · Troubleshooting

| 提示 | 建议 |
|---|---|
| `Expected ...` 或 `Use ...` | 检查文本编码、数量和分隔符。Check encoding, labels and limits. |
| HTTP 400 / 401 / 402 / 403 | 核对模型、密钥、余额或账号权限。Check settings and provider access. |
| HTTP 429 | 暂停，核对服务限额。Wait before trying again. |
| Timeout / 5xx | 先查供应商账单，再决定是否手动重试。Check billing before retrying. |
| Unexpected / Incomplete / Invalid | 保留原文，减小批次再检查。Avoid inferring any missing rows. |

Online mode uses one HTTPS POST per run, a 45-second socket timeout and a 512 KiB response limit. The component does not retry or follow redirects. A timeout can still result in a charge. Request headers and response bodies are omitted from the component's error messages. A partial or malformed batch fails together. The five menu choices share one compatible request format. The local simulations verify routing and parsing, leaving model availability and accuracy to live evaluation.

A few common patterns, including email addresses, long identifiers and key-like strings, can block online sending. Filtering has false positives and false negatives. Only use orders you have independently stripped of private data and have permission to process. Review your host's trace and chat history settings before importing real records.

## 开发与验证 · Rebuilding

Use a trusted local checkout and a Python 3.12 virtual environment with `requirements-langflow.txt` installed. Edit `order_sheet.py` or `tools/component.py.in` and regenerate both the node and example flows. The two build commands replace generated files. Keep user data outside the repository.

~~~sh
python tools/build_component.py
python tools/make_flows.py
python -m unittest discover -s tests
python tools/verify_models.py
python tools/verify_flows.py
~~~

The first test suite uses only the standard library. The model check runs the actual LFX component against a mock transport. The flow check starts the LFX runner in a temporary directory and compares every output with the reference result. Review all executable components before running a flow from another source.
