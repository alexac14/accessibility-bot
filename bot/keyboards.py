# bot/keyboards.py
# Все кнопки и клавиатуры бота

from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
)


# ─────────────────────────────────────────────
# ПОСТОЯННАЯ КЛАВИАТУРА (Reply Keyboard)
# Отображается всегда над полем ввода текста.
# Две кнопки: "Новый поиск" и "Сменить нозологию"
# ─────────────────────────────────────────────
def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🔍 Новый поиск"),
                KeyboardButton(text="♿ Сменить нозологию"),
            ]
        ],
        resize_keyboard=True,       # кнопки компактного размера
        is_persistent=True,         # клавиатура не скрывается сама
        input_field_placeholder="Выбери действие или введи текст...",
    )


# ─────────────────────────────────────────────
# Выбор нозологии (Inline — внутри сообщения)
# ─────────────────────────────────────────────
def nosology_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="♿ Колясочник",      callback_data="nosology:wheelchair")],
        [InlineKeyboardButton(text="👁 Слабовидящий",   callback_data="nosology:blind")],
        [InlineKeyboardButton(text="👂 Слабослышащий",  callback_data="nosology:deaf")],
    ])


# ─────────────────────────────────────────────
# Кнопки альтернатив (когда место не адаптировано)
# ─────────────────────────────────────────────
def alternatives_keyboard(chain_id: int, category: str, lat: float, lon: float) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🏢 Другой филиал этой сети",
            callback_data=f"alt:chain:{chain_id}:{category}:{lat}:{lon}"
        )],
        [InlineKeyboardButton(
            text="📍 Любое ближайшее подходящее место",
            callback_data=f"alt:any:{chain_id}:{category}:{lat}:{lon}"
        )],
    ])


# ─────────────────────────────────────────────
# Кнопка маршрута в Яндекс.Картах
# ─────────────────────────────────────────────
def route_keyboard(dest_lat: float, dest_lon: float, place_name: str) -> InlineKeyboardMarkup:
    yandex_url = f"https://yandex.ru/maps/?rtext=~{dest_lat},{dest_lon}&rtt=pd"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🗺 Построить маршрут в Яндекс.Картах",
            url=yandex_url
        )],
    ])


# ─────────────────────────────────────────────
# Кнопка "Новый поиск" — для сообщения "не найдено"
# ─────────────────────────────────────────────
def new_search_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Попробовать снова", callback_data="new_search")],
    ])


# ─────────────────────────────────────────────
# Список мест (альтернативы) — каждая кнопка это одно место
# ─────────────────────────────────────────────
def places_list_keyboard(places: list) -> InlineKeyboardMarkup:
    buttons = []
    for p in places:
        dist = f"{p['distance_km']:.1f} км"
        buttons.append([InlineKeyboardButton(
            text=f"📍 {p['name']} — {dist}",
            callback_data=f"show_route:{p['lat']}:{p['lon']}:{p['id']}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)