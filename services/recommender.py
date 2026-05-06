# services/recommender.py
# Вся логика поиска и рекомендаций

import math
from sqlalchemy import select, and_, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import Place, Accessibility, Chain, User, NosologyEnum


# ─────────────────────────────────────────────
# Вспомогательная функция: расстояние Haversine
# Считает расстояние между двумя точками на Земле (в км)
# ─────────────────────────────────────────────
def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371  # радиус Земли в км
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ─────────────────────────────────────────────
# Получить или создать пользователя по telegram_id
# ─────────────────────────────────────────────
async def get_or_create_user(session: AsyncSession, telegram_id: int, username: str | None) -> User:
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        user = User(telegram_id=telegram_id, username=username)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user


# ─────────────────────────────────────────────
# Сохранить нозологию пользователя
# ─────────────────────────────────────────────
async def save_nosology(session: AsyncSession, telegram_id: int, nosology: str) -> None:
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    user = result.scalar_one_or_none()
    if user:
        user.nosology = nosology
        await session.commit()


# ─────────────────────────────────────────────
# Получить нозологию пользователя
# ─────────────────────────────────────────────
async def get_user_nosology(session: AsyncSession, telegram_id: int) -> str | None:
    result = await session.execute(
        select(User.nosology).where(User.telegram_id == telegram_id)
    )
    return result.scalar_one_or_none()


# ─────────────────────────────────────────────
# Найти место по названию и адресу
# Возвращает словарь с данными или None
# ─────────────────────────────────────────────
async def find_place(session: AsyncSession, name_query: str, address_query: str) -> dict | None:
    result = await session.execute(
        select(Place, Accessibility, Chain)
        .join(Accessibility, Place.id == Accessibility.place_id)
        .outerjoin(Chain, Place.chain_id == Chain.id)
        .where(
            and_(
                func.lower(Place.name).contains(func.lower(name_query)),
                func.lower(Place.address).contains(func.lower(address_query))
            )
        )
        .limit(1)
    )
    row = result.first()
    if not row:
        return None

    place, acc, chain = row
    return _place_to_dict(place, acc, chain)


# ─────────────────────────────────────────────
# Проверить, адаптировано ли место для нозологии
# ─────────────────────────────────────────────
def is_adapted(place_dict: dict, nosology: str) -> bool:
    return place_dict.get(nosology, False)


# ─────────────────────────────────────────────
# Найти ближайшие адаптированные филиалы ТОЙ ЖЕ СЕТИ
# ─────────────────────────────────────────────
async def find_nearest_same_chain(
    session: AsyncSession,
    chain_id: int,
    nosology: str,
    user_lat: float,
    user_lon: float,
    exclude_place_id: int,
    limit: int = 3
) -> list[dict]:
    if not chain_id:
        return []

    result = await session.execute(
        select(Place, Accessibility, Chain)
        .join(Accessibility, Place.id == Accessibility.place_id)
        .outerjoin(Chain, Place.chain_id == Chain.id)
        .where(
            and_(
                Place.chain_id == chain_id,
                Place.id != exclude_place_id,
                _nosology_filter(Accessibility, nosology)
            )
        )
    )
    rows = result.all()
    return _sort_by_distance(rows, user_lat, user_lon, limit)


# ─────────────────────────────────────────────
# Найти ближайшие адаптированные места ЛЮБОЙ СЕТИ в той же категории
# ─────────────────────────────────────────────
async def find_nearest_any(
    session: AsyncSession,
    category: str,
    nosology: str,
    user_lat: float,
    user_lon: float,
    exclude_place_id: int,
    limit: int = 3
) -> list[dict]:
    result = await session.execute(
        select(Place, Accessibility, Chain)
        .join(Accessibility, Place.id == Accessibility.place_id)
        .outerjoin(Chain, Place.chain_id == Chain.id)
        .where(
            and_(
                Place.category == category,
                Place.id != exclude_place_id,
                _nosology_filter(Accessibility, nosology)
            )
        )
    )
    rows = result.all()
    return _sort_by_distance(rows, user_lat, user_lon, limit)


# ─────────────────────────────────────────────
# Вспомогательные функции (приватные)
# ─────────────────────────────────────────────

def _nosology_filter(acc_model, nosology: str):
    """Возвращает нужный фильтр в зависимости от нозологии"""
    if nosology == "wheelchair":
        return acc_model.wheelchair == True
    elif nosology == "blind":
        return acc_model.blind == True
    elif nosology == "deaf":
        return acc_model.deaf == True
    else:
        return acc_model.wheelchair == True  # fallback


def _place_to_dict(place: Place, acc: Accessibility, chain: Chain | None) -> dict:
    """Преобразует ORM-объекты в словарь"""
    return {
        "id": place.id,
        "name": place.name,
        "address": place.address,
        "lat": place.lat,
        "lon": place.lon,
        "phone": place.phone or "не указан",
        "category": place.category.value if place.category else "",
        "chain_id": place.chain_id,
        "chain_name": chain.name if chain else "независимое заведение",
        # признаки доступности
        "wheelchair": acc.wheelchair,
        "blind": acc.blind,
        "deaf": acc.deaf,
        "accessible_entrance": acc.accessible_entrance,
        "accessible_toilet": acc.accessible_toilet,
        "elevator": acc.elevator,
        "braille_signs": acc.braille_signs,
        "audio_guide": acc.audio_guide,
        "induction_loop": acc.induction_loop,
        "visual_alerts": acc.visual_alerts,
        "notes": acc.notes or "",
    }


def _sort_by_distance(rows, user_lat: float, user_lon: float, limit: int) -> list[dict]:
    """Сортирует список мест по расстоянию от пользователя"""
    results = []
    for place, acc, chain in rows:
        dist = haversine(user_lat, user_lon, place.lat, place.lon)
        d = _place_to_dict(place, acc, chain)
        d["distance_km"] = dist
        results.append(d)
    results.sort(key=lambda x: x["distance_km"])
    return results[:limit]


# ─────────────────────────────────────────────
# Сформировать текст карточки места
# ─────────────────────────────────────────────
def format_place_card(place: dict, nosology: str, adapted: bool) -> str:
    """Формирует красивое сообщение о месте"""
    nosology_labels = {
        "wheelchair": "колясочников ♿",
        "blind": "слабовидящих 👁",
        "deaf": "слабослышащих 👂",
    }
    label = nosology_labels.get(nosology, nosology)

    status = "✅ Адаптировано" if adapted else "❌ Не адаптировано"
    status_detail = f"для {label}"

    details = []
    if nosology == "wheelchair":
        if place.get("accessible_entrance"):
            details.append("• Доступный вход (пандус/автодверь)")
        if place.get("accessible_toilet"):
            details.append("• Доступный туалет")
        if place.get("elevator"):
            details.append("• Лифт")
    elif nosology == "blind":
        if place.get("braille_signs"):
            details.append("• Таблички Брайля")
        if place.get("audio_guide"):
            details.append("• Аудиогид / голосовые подсказки")
    elif nosology == "deaf":
        if place.get("induction_loop"):
            details.append("• Индукционная петля")
        if place.get("visual_alerts"):
            details.append("• Световые оповещения")

    text = (
        f"🏢 <b>{place['name']}</b>\n"
        f"📮 {place['address']}\n"
        f"📞 {place['phone']}\n\n"
        f"{status} {status_detail}\n"
    )
    if details:
        text += "\n".join(details) + "\n"
    if place.get("notes"):
        text += f"\n💬 {place['notes']}\n"

    return text