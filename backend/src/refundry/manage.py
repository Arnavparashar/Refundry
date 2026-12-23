"""Developer commands: `python -m refundry.manage <command>`."""

import argparse
from pathlib import Path

from refundry.core.openapi import render_schema
from refundry.main import create_app

OPENAPI_FILE = Path(__file__).resolve().parents[2] / "openapi.json"


def write_openapi() -> None:
    OPENAPI_FILE.write_text(render_schema(create_app()), encoding="utf-8", newline="\n")
    print(f"Wrote {OPENAPI_FILE}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="refundry.manage")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("openapi", help="rewrite backend/openapi.json").set_defaults(
        run=write_openapi
    )
    parser.parse_args().run()


if __name__ == "__main__":
    main()
