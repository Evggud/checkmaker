import argparse
from .main import main


def cli() -> None:
    parser = argparse.ArgumentParser(
        prog="checkmaker",
        description="Генератор PDF-счетов"
    )

    sub = parser.add_subparsers(dest="command")

    generate = sub.add_parser(
        "generate",
        help="Запустить генерацию PDF"
    )

    args = parser.parse_args()

    if args.command == "generate":
        main()
    else:
        parser.print_help()