"""Entry point for the REDMI WATCH FACE STUDIO desktop application."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app import APP_NAME, APP_VERSION
from app.settings import AppSettings
from app.theme import apply_dark_theme
from app.window import MainWindow
from designer.document import EditorDocument


def _configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rwfs-studio",
        description="REDMI WATCH FACE STUDIO — Desktop Watch Face Editor (410x502)",
    )
    parser.add_argument(
        "project",
        nargs="?",
        type=Path,
        help="Optional path to an existing .rwfs project file to open",
    )
    parser.add_argument(
        "--blank",
        action="store_true",
        help="Start with an empty 410x502 project instead of the starter template",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    settings = AppSettings.from_env()
    _configure_logging(settings.log_level)

    app = QApplication.instance() or QApplication(sys.argv if argv is None else ["rwfs-studio"])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    apply_dark_theme(app)

    if args.project is not None:
        doc = EditorDocument.open(args.project)
    elif args.blank:
        doc = EditorDocument.new_blank()
    else:
        doc = EditorDocument.from_template()

    window = MainWindow(document=doc, settings=settings)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
