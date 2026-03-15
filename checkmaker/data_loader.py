from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List


SUPPORTED_EXTENSIONS = {".csv", ".json"}


class DataLoaderError(Exception):
    """Базовое исключение для ошибок при работе с данными."""


def scan_data_files(data_dir: Path) -> List[Path]:
    """
    Сканирует директорию с данными и возвращает список CSV/JSON файлов.
    """
    if not data_dir.exists():
        raise DataLoaderError(f"Папка с данными не найдена: {data_dir}")

    if not data_dir.is_dir():
        raise DataLoaderError(f"Ожидалась директория с данными, а не файл: {data_dir}")

    files = sorted(
        p for p in data_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    if not files:
        raise DataLoaderError(f"В папке {data_dir} не найдено файлов CSV или JSON.")

    return files


def _parse_items(value: Any) -> List[Dict[str, Any]]:
    """
    Преобразует поле items в список словарей.

    Поддерживаемые форматы:
    - уже список (для JSON);
    - строка с JSON-списком в CSV, например:
      '[{\"name\": \"Товар 1\", \"qty\": 2, \"price\": 100.0}]'
    """
    if isinstance(value, list):
        return value

    if value is None:
        return []

    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        # Пытаемся распарсить как JSON
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            # Можно расширить поддержку других форматов,
            # но для начала ограничимся JSON и выведем предупреждение.
            raise DataLoaderError(
                "Поле 'items' должно быть JSON-списком (например: "
                "[{\"name\": \"Товар 1\", \"qty\": 1, \"price\": 100.0}])."
            )

    raise DataLoaderError("Некорректный формат поля 'items'. Ожидается список или JSON-строка.")


def load_csv(path: Path) -> List[Dict[str, Any]]:
    """
    Загружает данные из CSV-файла.
    Ожидаемые поля: invoice_id, customer_name, date, items, total.
    """
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                raise DataLoaderError(f"CSV-файл пустой или поврежден: {path}")

            required_fields = {"invoice_id", "customer_name", "date", "items", "total"}
            missing = required_fields - set(reader.fieldnames)
            if missing:
                raise DataLoaderError(
                    f"CSV-файл {path.name} не содержит обязательные поля: {', '.join(sorted(missing))}"
                )

            records: List[Dict[str, Any]] = []
            for row in reader:
                # Удаляем лишние пробелы
                cleaned = {k: (v.strip() if isinstance(v, str) else v) for k, v in row.items()}
                try:
                    cleaned["items"] = _parse_items(cleaned.get("items"))
                except DataLoaderError as e:
                    raise DataLoaderError(f"Ошибка в поле 'items' CSV-файла {path.name}: {e}")

                records.append(cleaned)

            if not records:
                raise DataLoaderError(f"CSV-файл {path.name} не содержит строк с данными.")

            return records
    except OSError as e:
        raise DataLoaderError(f"Не удалось прочитать CSV-файл {path}: {e}") from e


def load_json(path: Path) -> List[Dict[str, Any]]:
    """
    Загружает данные из JSON-файла.
    Ожидаемый формат:
    - список объектов счетов, либо
    - объект с ключом 'invoices': [...]
    """
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise DataLoaderError(f"Некорректный JSON в файле {path.name}: {e}") from e
    except OSError as e:
        raise DataLoaderError(f"Не удалось прочитать JSON-файл {path}: {e}") from e

    if isinstance(data, dict) and "invoices" in data:
        data = data["invoices"]

    if not isinstance(data, list):
        raise DataLoaderError(
            f"Ожидался список счетов или объект с ключом 'invoices' в JSON-файле {path.name}."
        )

    records: List[Dict[str, Any]] = []
    for idx, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise DataLoaderError(
                f"Элемент №{idx} в JSON-файле {path.name} не является объектом."
            )

        # Гарантируем наличие ключа items и корректный формат
        try:
            item["items"] = _parse_items(item.get("items"))
        except DataLoaderError as e:
            raise DataLoaderError(f"Ошибка в поле 'items' JSON-файла {path.name}: {e}")

        records.append(item)

    if not records:
        raise DataLoaderError(f"JSON-файл {path.name} не содержит счетов.")

    return records


def load_data_source(path: Path) -> List[Dict[str, Any]]:
    """
    Определяет тип файла (CSV/JSON) и загружает данные.
    """
    ext = path.suffix.lower()
    if ext == ".csv":
        return load_csv(path)
    if ext == ".json":
        return load_json(path)

    raise DataLoaderError(f"Неподдерживаемый тип файла данных: {path.name}")

