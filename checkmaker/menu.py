from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, TypeVar


T = TypeVar("T")


class MenuCancelled(Exception):
    """Исключение для выхода из меню (если потребуется в будущем)."""


def select_option(
    options: Sequence[T],
    prompt: str = "Выберите вариант:",
    return_index: bool = False,
) -> Optional[T]:
    """
    Показывает нумерованное меню и возвращает выбранный элемент.

    - options: список значений.
    - prompt: текст приглашения.
    - return_index: если True — вместо значения вернуть его индекс.
    - Возвращает None, если пользователь ввёл пустую строку (отмена).
    """
    if not options:
        print("Список вариантов пуст. Нечего выбирать.")
        return None

    # Преобразуем к списку, чтобы можно было обращаться по индексу
    opts: List[T] = list(options)

    while True:
        print()
        for idx, opt in enumerate(opts, start=1):
            print(f"{idx} - {opt}")
        print("Enter - отмена")

        user_input = input(f"{prompt} ").strip()
        if user_input == "":
            # Пользователь решил отменить выбор
            return None

        if not user_input.isdigit():
            print("Ошибка: введите номер варианта или пустую строку для отмены.")
            continue

        index = int(user_input)
        if not (1 <= index <= len(opts)):
            print(f"Ошибка: выберите число от 1 до {len(opts)}.")
            continue

        if return_index:
            return index - 1  # type: ignore[return-value]
        return opts[index - 1]

