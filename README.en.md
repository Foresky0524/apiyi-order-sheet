# Order Sheet for Langflow

[中文](README.md) · [Example flows](examples) · [Verification notes](docs/checks.md) · [MIT](LICENSE)

Turn short purchase requests into a table you can check. Keep one row per order, leave undecided values blank and compare a suggested value with the text it came from. A conflicting budget gets a review flag. Exact duplicates stay visible.

| Row | Product | Qty | Budget | Due | Missing |
|---:|---|---|---|---|---|
| 1 | Notebook | 24 | USD 48 | 28 Dec | |
| 2 | Bookmark | 100 | | 30 Dec | Budget |
| 3 | Pen case | 30 | USD 60 | | Due |

[Source for the table](inputs/demo-en.txt) · The CSV also includes a `review` column. JSON adds source offsets, the execution mode and the reported token count when available. All bundled data is fictional.

## Try the local tool

Download and unpack the repository. Run these commands in the project root with Python 3.11 or later. The local CLI uses only the standard library and needs no API key.

~~~sh
python cli.py inputs/demo-en.txt --fields "Product|Qty|Budget|Due"
python cli.py inputs/demo-en.txt --fields "Product|Qty|Budget|Due" -o orders.csv
python cli.py inputs/demo-review.txt -o review.json
~~~

Files are created exclusively. Choose a fresh name for another run. The CSV file includes a UTF-8 BOM. Import identifier and date columns as text to preserve leading zeroes and original dates. The terminal prints the number of rows with missing or questionable values on standard error.

## Use a flow

1. In a trusted local Langflow workspace, review the bundled Python code, then import one of the JSON flows below. Each contains Chat Input, APIYI Order Sheet and Chat Output.
2. Keep **Online** turned off. In Playground, paste the matching example text and run it. Change **Format** to JSON to see the evidence for each accepted value.
3. To start a new flow, paste the [self-contained node](components/order_sheet/apiyi_order_sheet.py) into a custom component editor. Connect Chat Input to Orders and Checked sheet to Chat Output. The node returns a text message. Use the local CLI to write a file. See the [Langflow guide](https://docs.langflow.org/components-custom-components).

| Flow | Input | Expected finding |
|---|---|---|
| [English purchases](examples/demo-en.json) | [Text](inputs/demo-en.txt) | Two rows have a missing field |
| [Chinese quotations](examples/demo-cn.json) | [Text](inputs/demo-cn.txt) | Preserve units and Chinese dates |
| [Conflict and duplicate](examples/demo-review.json) | [Text](inputs/demo-review.txt) | Flag two different budgets. Preserve the repeated order |

The three workflows have been run using the LFX 1.14.1 command line. The appearance of the graphical editor can vary between Langflow releases.

## Adapt the columns

Set **Fields** to `Product|Qty|Budget|Due`. Put `---` on its own line between orders. In offline mode, separate labelled values with a new line, `;` or `；`. Use `:`, `：` or `=` after the label. Unlabelled prose requires manual review or the optional online mode. Images, PDFs and attachments are outside the scope of this component.

~~~text
Product: Paper; Qty: 10 boxes; Budget: TBD
---
Product: Folders
Qty: 8
Budget: USD 65
Budget: USD 85
~~~

The first row is missing a budget and a due date. The second budget is blank and flagged for review because the two prices disagree.

## Optional APIYI mode

**Each online run can cost money.** It sends the order blocks, field names and model choice to APIYI. Use permitted, de-identified text only. The offline node makes no APIYI requests. Your Langflow host can still retain messages, traces or logs.

1. Verify current prices and model access in your own account. Bind **APIYI Key** to a secret variable, choose **Model ID**, then enable **Online**. Keep credentials out of exported flows, order text, screenshots, source files and command arguments.
2. For the CLI, run the command below. It looks for a process-level `APIYI_API_KEY` or prompts privately on a supported interactive terminal. A missing key stops execution.
3. The component uses the [APIYI endpoint](https://docs.apiyi.com/getting-started) `https://api.apiyi.com/v1` with bearer authentication. A single model proposes literal values. The component checks them against the source block locally.

~~~sh
python cli.py inputs/online-fictional.txt --live -o online-review.json
~~~

The five model selections have been exercised with simulated responses. Live model accuracy, provider availability, latency and billing remain unverified. A matching phrase may still refer to the wrong field. Review material quantities, dates, currency and recipient details before acting. The tool never places an order, initiates shipping or authorises a payment.

## Reproduce the checks

~~~sh
python -m unittest discover -s tests
~~~

For the integration checks, use a fresh Python 3.12 virtual environment. Dependency installation needs a network connection. The checks use synthetic orders and no real API credentials.

~~~sh
python -m pip install -r requirements-langflow.txt
python tools/verify_models.py
python tools/verify_flows.py
~~~

See [verification notes](docs/checks.md) for limits, troubleshooting and rebuilding. This is an independent community project made with AI assistance. The code is distributed under the [MIT license](LICENSE). The upstream Chat Input and Chat Output implementations retain their [original notice](THIRD_PARTY_NOTICES.txt).
