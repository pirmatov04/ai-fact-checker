"""AI Fact Checker buyruq satri interfeysi."""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Sequence

from dotenv import load_dotenv

load_dotenv()

from app.pipeline import check_text
from app.report import print_report


def build_parser() -> argparse.ArgumentParser:
    """CLI argumentlarini belgilaydi."""
    parser = argparse.ArgumentParser(
        description="Matndagi faktik da'volarni ishonchli manbalar bilan tekshiradi."
    )
    parser.add_argument("text", nargs="?", help="Tekshiriladigan matn")
    parser.add_argument("--file", dest="file_path", help="Matnni fayldan o‘qish")
    parser.add_argument(
        "--json", dest="json_path", metavar="PATH", help="Natijani JSON faylga saqlash"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Buyruq satridan tekshiruvni bajarib, chiqish kodini qaytaradi."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if bool(args.text) == bool(args.file_path):
        parser.error("Matn argumenti yoki --file dan aynan bittasini ko‘rsating.")

    missing_keys = [
        key for key in ("GEMINI_API_KEY", "TAVILY_API_KEY") if not os.getenv(key)
    ]
    if missing_keys:
        print(
            f"Xato: {', '.join(missing_keys)} topilmadi. .env faylni tekshiring.",
            file=sys.stderr,
        )
        return 1

    try:
        text = (
            Path(args.file_path).read_text(encoding="utf-8")
            if args.file_path
            else args.text
        )
        result = check_text(text)
        print_report(result)
        if args.json_path:
            Path(args.json_path).write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(f"\nJSON natija saqlandi: {args.json_path}")
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Xato: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
