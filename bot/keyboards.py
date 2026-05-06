# bot/keyboards.py
# Все кнопки и клавиатуры бота

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


# ─────────────────────────────────────────────
# Клавиатура выбора нозологии
# Показывается при /start
# ─────────────────────────────────────────────
def nosology_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="♿ Колясочник", callback_data="nosology:wheelchair")],
        [InlineKeyboardButton(text="👁 Слабовидящий", callback_data="nosology:blind")],
        [InlineKeyboardButton(text="👂 Слабослышащий", callback_data="nosology:deaf")],
    ])


# ─────────────────────────────────────────────
# Клавиатура после того, как место НЕ адаптировано
# Предлагает два варианта альтернатив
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
        [InlineKeyboardButton(
            text="🔍 Новый поиск",
            callback_data="new_search"
        )],
    ])


# ─────────────────────────────────────────────
# Кнопка маршрута в Яндекс.Картах
# Принимает координаты назначения
# ─────────────────────────────────────────────
def route_keyboard(dest_lat: float, dest_lon: float, place_name: str) -> InlineKeyboardMarkup:
    yandex_url = f"https://yandex.ru/maps/?rtext=~{dest_lat},{dest_lon}&rtt=pd"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🗺 Построить маршрут в Яндекс.Картах",
            url=yandex_url
        )],
        [InlineKeyboardButton(
            text="🔍 Новый поиск",
            callback_data="new_search"
        )],
    ])


# ─────────────────────────────────────────────
# Кнопка "Новый поиск" — используется в разных местах
# ─────────────────────────────────────────────
def new_search_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Новый поиск", callback_data="new_search")],
        [InlineKeyboardButton(text="⚙️ Сменить нозологию", callback_data="change_nosology")],
    ])


# ─────────────────────────────────────────────
# Кнопки для показа списка альтернатив
# Каждая кнопка — одно конкретное место
# ─────────────────────────────────────────────
def places_list_keyboard(places: list, show_new_search: bool = True) -> InlineKeyboardMarkup:
    """
    places — список словарей с ключами: id, name, address, distance_km, lat, lon
    """
    buttons = []
    for p in places:
        dist = f"{p['distance_km']:.1f} км"
        buttons.append([InlineKeyboardButton(
            text=f"📍 {p['name']} — {dist}",
            callback_data=f"show_route:{p['lat']}:{p['lon']}:{p['id']}"
        )])
    if show_new_search:
        buttons.append([InlineKeyboardButton(text="🔍 Новый поиск", callback_data="new_search")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)