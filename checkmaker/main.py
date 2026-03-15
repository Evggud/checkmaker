from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from .data_loader import DataLoaderError, load_data_source, scan_data_files
from .menu import select_option
from .pdf_generator import PDFGeneratorError, html_to_pdf, open_pdf_crossplatform
from .template_renderer import TemplateRendererError, render_template, scan_templates


def _get_project_root() -> Path:
    # src/ -> корень проекта (check_maker/)
    return Path(__file__).resolve().parents[1]


def _scan_fonts(fonts_dir: Path) -> List[Path]:
    """Возвращает список путей к файлам шрифтов (.ttf, .otf) в папке fonts."""
    if not fonts_dir.is_dir():
        return []
    result: List[Path] = []
    for p in fonts_dir.iterdir():
        if p.is_file() and p.suffix.lower() in (".ttf", ".otf"):
            result.append(p)
    return sorted(result, key=lambda x: x.name)


def main() -> None:
    project_root = _get_project_root()
    data_dir = project_root / "data"
    templates_dir = project_root / "templates"
    fonts_dir = project_root / "fonts"
    output_dir = project_root / "output"

    print("=== Генератор чеков (PDF) ===")
    print(f"Корень проекта: {project_root}")

    # 1. Сканируем файлы данных
    try:
        data_files = scan_data_files(data_dir)
    except DataLoaderError as e:
        print(f"\nОшибка при поиске файлов данных: {e}")
        return

    # Формируем варианты для меню по имени файла
    data_options = [f.name for f in data_files]
    print("\nВыберите источник данных:")
    selected_data_name = select_option(data_options, prompt="Источник данных:")
    if selected_data_name is None:
        print("Отмена. Программа завершена.")
        return

    selected_data_path = next(p for p in data_files if p.name == selected_data_name)

    # 2. Загружаем данные
    try:
        records = load_data_source(selected_data_path)
    except DataLoaderError as e:
        print(f"\nОшибка при загрузке данных: {e}")
        return

    # Фильтруем записи без invoice_id
    valid_records: List[Dict[str, Any]] = []
    for rec in records:
        invoice_id = rec.get("invoice_id")
        if not invoice_id:
            print("Предупреждение: найдена запись без 'invoice_id' и будет пропущена.")
            continue
        valid_records.append(rec)

    if not valid_records:
        print("Ошибка: не найдено ни одной записи с 'invoice_id'.")
        return

    invoice_ids = [str(r["invoice_id"]) for r in valid_records]

    print("\nВыберите чек (invoice_id):")
    selected_invoice_id = select_option(invoice_ids, prompt="Чек:")
    if selected_invoice_id is None:
        print("Отмена. Программа завершена.")
        return

    # Находим выбранную запись
    record = next(r for r in valid_records if str(r["invoice_id"]) == selected_invoice_id)

    # 3. Сканируем шаблоны
    try:
        templates = scan_templates(templates_dir)
    except TemplateRendererError as e:
        print(f"\nОшибка при поиске шаблонов: {e}")
        return

    if len(templates) == 1:
        template_path = templates[0]
        print(f"\nБудет использован шаблон: {template_path.name}")
    else:
        template_names = [t.name for t in templates]
        print("\nВыберите HTML-шаблон:")
        selected_template_name = select_option(template_names, prompt="Шаблон:")
        if selected_template_name is None:
            print("Отмена. Программа завершена.")
            return
        template_path = next(t for t in templates if t.name == selected_template_name)

    # 4. Выбор шрифта
    font_files = _scan_fonts(fonts_dir)
    if not font_files:
        print("\nОшибка: в папке fonts нет файлов шрифтов (.ttf, .otf).")
        return
    if len(font_files) == 1:
        selected_font_path = font_files[0]
        print(f"\nБудет использован шрифт: {selected_font_path.name}")
    else:
        font_options = [f.name for f in font_files]
        print("\nВыберите шрифт:")
        selected_font_name = select_option(font_options, prompt="Шрифт:")
        if selected_font_name is None:
            print("Отмена. Программа завершена.")
            return
        selected_font_path = next(f for f in font_files if f.name == selected_font_name)

    # Расчёт итоговой суммы счёта (total)
    items = record.get("items")
    if not isinstance(items, list):
        items = []
    invoice_total = 0.0
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            qty = 0.0 if item.get("qty") is None else float(item["qty"])
        except (TypeError, ValueError):
            qty = 0.0
        try:
            price = 0.0 if item.get("price") is None else float(item["price"])
        except (TypeError, ValueError):
            price = 0.0
        invoice_total += qty * price
    # Поддержка и client (JSON), и customer_name (CSV) для вывода в шаблоне
    customer_name = record.get("customer_name") or record.get("client") or ""
    # Абсолютный file:// URL шрифта — WeasyPrint на Windows не находит шрифты по относительному пути
    font_url = selected_font_path.resolve().as_uri()
    font_family = selected_font_path.stem  # имя без расширения для font-family в CSS
    font_format = "opentype" if selected_font_path.suffix.lower() == ".otf" else "truetype"
    context = {
        **record,
        "total": invoice_total,
        "customer_name": customer_name,
        "font_url": font_url,
        "font_family": font_family,
        "font_format": font_format,
    }

    # 4. Рендеринг HTML
    try:
        html = render_template(context, template_path.name, templates_dir)
    except TemplateRendererError as e:
        print(f"\nОшибка при рендеринге шаблона: {e}")
        return

    # 5. Генерация PDF
    invoice_id = str(record["invoice_id"])
    output_pdf = output_dir / f"invoice_{invoice_id}.pdf"

    print(f"\nГенерируем PDF: {output_pdf}")
    try:
        html_to_pdf(html, output_pdf, base_dir=project_root)
    except PDFGeneratorError as e:
        print(f"\nОшибка при генерации PDF: {e}")
        return

    print(f"PDF успешно создан: {output_pdf}")

    # 6. Открываем PDF
    try:
        open_pdf_crossplatform(output_pdf)
    except PDFGeneratorError as e:
        print(f"Не удалось автоматически открыть PDF: {e}")
        print(f"Откройте файл вручную: {output_pdf}")


if __name__ == "__main__":
    main()

