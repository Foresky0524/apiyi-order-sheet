"""Local command-line companion. Only --live authorises one external request."""
import argparse
import getpass
import os
import pathlib
import sys
import warnings

from order_sheet import OrderSheet


def main(args=None):
    parser = argparse.ArgumentParser(description="Order Sheet · CSV and JSON from short, separated records.")
    parser.add_argument("input", type=pathlib.Path, help="UTF-8 text file")
    parser.add_argument("-o", "--output", type=pathlib.Path, help="A new .csv or .json file. Never overwrites.")
    parser.add_argument("--fields", default=OrderSheet.DEFAULT_FIELDS, help='Pipe-separated, e.g. "Product|Qty|Price"')
    parser.add_argument("--model", default=OrderSheet.DEFAULT_MODEL, help="APIYI chat model ID")
    parser.add_argument("--live", action="store_true", help="Send to APIYI once. May incur charges.")
    opts = parser.parse_args(args)
    dest = opts.output
    if dest and (dest.suffix.lower() not in (".csv", ".json") or dest.exists() or not dest.parent.is_dir()):
        parser.error("Choose a new .csv or .json filename in an existing directory.")
    try:
        with opts.input.open(encoding="utf-8-sig") as fp:
            source = fp.read(10001)
        token = ""
        if opts.live:
            token = os.environ.get("APIYI_API_KEY", "")
            if not token and sys.stdin.isatty():
                # Never let getpass fall back to a visible prompt on a restricted terminal.
                with warnings.catch_warnings():
                    warnings.simplefilter("error", getpass.GetPassWarning)
                    token = getpass.getpass("APIYI key (hidden): ")
        sheet = OrderSheet.run(source, opts.fields, live=opts.live, token=token, model=opts.model)
        style = "JSON" if dest and dest.suffix.lower() == ".json" else "CSV"
        data = OrderSheet.render(sheet, style)
        if dest:
            with dest.open("x", encoding="utf-8-sig" if style == "CSV" else "utf-8", newline="") as fp:
                fp.write(data)
        else:
            sys.stdout.buffer.write(data.encode("utf-8"))
        pending = sum(bool(r["missing"] or r["review"]) for r in sheet["rows"])
        count = len(sheet["rows"])
        print(f"{sheet['mode']} | {count} {'row' if count == 1 else 'rows'} | {pending} to check", file=sys.stderr)
        return 0
    except (getpass.GetPassWarning, EOFError):
        print("Hidden input unavailable. Use a secure local secret or offline mode.", file=sys.stderr)
    except OSError:
        print("Cannot open input or create the output file.", file=sys.stderr)
    except UnicodeError:
        print("Expected a UTF-8 input file.", file=sys.stderr)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
