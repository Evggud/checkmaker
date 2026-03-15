from __future__ import annotations

import os
from pathlib import Path

from weasyprint import HTML


class PDFGeneratorError(Exception):
    """Исключения при генерации PDF."""


def html_to_pdf(html: str, output_path: Path, base_dir: Path | None = None) -> None:
    """
    Конвертирует HTML в PDF с помощью WeasyPrint.

    - output_path: полный путь к результирующему PDF.
    - base_dir: базовая директория для относительных путей (шрифты, картинки и т.п.).
    """
    output_path = Path(output_path)
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise PDFGeneratorError(f"Не удалось создать директорию для PDF: {output_path.parent}") from e

    # Базовый путь нужен WeasyPrint, чтобы корректно найти шрифт DejaVuSans.ttf
    base_url = str(base_dir or output_path.parent.resolve())

    try:
        HTML(string=html, base_url=base_url).write_pdf(str(output_path))
    except Exception as e:  # noqa: BLE001
        raise PDFGeneratorError(f"Ошибка при генерации PDF-файла: {e}") from e


def open_pdf_crossplatform(pdf_path: Path) -> None:
    """
    Открывает PDF-файл в системной программе просмотра.

    - Windows: os.startfile()
    - macOS:   open
    - Linux:   xdg-open (как запасной вариант)
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise PDFGeneratorError(f"PDF-файл не найден: {pdf_path}")

    try:
        if os.name == "nt":  # Windows
            os.startfile(str(pdf_path))  # type: ignore[attr-defined]
        elif os.name == "posix":
            import platform
            import subprocess

            system = platform.system().lower()
            if system == "darwin":  # macOS
                subprocess.run(["open", str(pdf_path)], check=False)
            else:  # Linux и прочие POSIX
                subprocess.run(["xdg-open", str(pdf_path)], check=False)
        else:
            # Неизвестная платформа, просто выводим путь
            print(f"Откройте файл вручную: {pdf_path}")
    except Exception as e:  # noqa: BLE001
        raise PDFGeneratorError(f"Не удалось автоматически открыть PDF: {e}") from e

