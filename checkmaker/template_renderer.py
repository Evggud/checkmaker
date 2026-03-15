from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from jinja2 import Environment, FileSystemLoader, select_autoescape, TemplateNotFound


class TemplateRendererError(Exception):
    """Исключения при работе с HTML-шаблонами."""


def scan_templates(templates_dir: Path) -> List[Path]:
    """
    Сканирует директорию шаблонов и возвращает список HTML-файлов.
    """
    if not templates_dir.exists():
        raise TemplateRendererError(f"Папка с шаблонами не найдена: {templates_dir}")

    if not templates_dir.is_dir():
        raise TemplateRendererError(f"Ожидалась директория с шаблонами, а не файл: {templates_dir}")

    files = sorted(
        p for p in templates_dir.iterdir() if p.is_file() and p.suffix.lower() == ".html"
    )

    if not files:
        raise TemplateRendererError(f"В папке {templates_dir} не найдено HTML-шаблонов.")

    return files


def _create_env(templates_dir: Path) -> Environment:
    return Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )


def render_template(
    data: Dict[str, Any],
    template_name: str,
    templates_dir: Path,
) -> str:
    """
    Рендерит HTML-шаблон Jinja2, подставляя данные счета.
    """
    env = _create_env(templates_dir)
    try:
        template = env.get_template(template_name)
    except TemplateNotFound as e:
        raise TemplateRendererError(f"Шаблон {template_name} не найден в {templates_dir}") from e

    try:
        html = template.render(**data)
    except Exception as e:  # noqa: BLE001
        raise TemplateRendererError(f"Ошибка при рендеринге шаблона {template_name}: {e}") from e

    return html

