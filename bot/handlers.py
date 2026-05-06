# bot/handlers.py
# Все обработчики сообщений и кнопок

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from db.base import AsyncSessionLocal
from services.recommender import (
    get_or_create_user, save_nosology, get_user_nosology,
    find_place, is_adapted, find_nearest_same_chain,
    find_nearest_any, format_place_card
)
from bot.keyboards import (
    nosology_keyboard, alternatives_keyboard,
    route_keyboard, new_search_keyboard, places_list_keyboard
)

router = Router()


# ─────────────────────────────────────────────
# Состояния FSM (машина состояний)
# Определяет на каком шаге диалога находится пользователь
# ─────────────────────────────────────────────
class SearchStates(StatesGroup):
    waiting_name = State()     # ждём название организации
    waiting_address = State()  # ждём адрес


# ─────────────────────────────────────────────
# /start — приветствие и выбор нозологии
# ─────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()  # сбросить состояние если было
    async with AsyncSessionLocal() as session:
        await get_or_create_user(
            session,
            telegram_id=message.from_user.id,
            username=message.from_user.username
        )

    await message.answer(
        "👋 Привет! Я помогу найти доступные места в Санкт-Петербурге.\n\n"
        "Сначала выбери свою нозологию — это нужно, чтобы я знал, "
        "какие условия искать для тебя:",
        reply_markup=nosology_keyboard()
    )


# ─────────────────────────────────────────────
# /help — справка
# ─────────────────────────────────────────────
@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "ℹ️ <b>Как пользоваться ботом:</b>\n\n"
        "1️⃣ Выбери нозологию через /start\n"
        "2️⃣ Введи название нужной организации\n"
        "3️⃣ Введи адрес (улица и номер дома)\n"
        "4️⃣ Бот проверит, адаптировано ли место\n"
        "5️⃣ Если нет — предложит альтернативы\n\n"
        "📋 <b>Команды:</b>\n"
        "/start — начать заново\n"
        "/help — эта справка\n"
        "/nosology — сменить нозологию\n"
        "/search — начать поиск",
        parse_mode="HTML"
    )


# ─────────────────────────────────────────────
# /nosology — сменить нозологию
# ─────────────────────────────────────────────
@router.message(Command("nosology"))
async def cmd_nosology(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Выбери нозологию:",
        reply_markup=nosology_keyboard()
    )


# ─────────────────────────────────────────────
# /search — начать поиск (если нозология уже выбрана)
# ─────────────────────────────────────────────
@router.message(Command("search"))
async def cmd_search(message: Message, state: FSMContext):
    async with AsyncSessionLocal() as session:
        nosology = await get_user_nosology(session, message.from_user.id)

    if not nosology:
        await message.answer(
            "Сначала выбери нозологию:",
            reply_markup=nosology_keyboard()
        )
        return

    await state.set_state(SearchStates.waiting_name)
    nosology_names = {"wheelchair": "колясочник ♿", "blind": "слабовидящий 👁", "deaf": "слабослышащий 👂"}
    await message.answer(
        f"Твоя нозология: <b>{nosology_names.get(nosology, nosology)}</b>\n\n"
        f"Введи <b>название</b> организации, которую хочешь посетить.\n"
        f"Например: <i>Сбербанк</i> или <i>Аптека Невис</i>",
        parse_mode="HTML"
    )


# ─────────────────────────────────────────────
# Callback: пользователь выбрал нозологию
# ─────────────────────────────────────────────
@router.callback_query(F.data.startswith("nosology:"))
async def cb_nosology(callback: CallbackQuery, state: FSMContext):
    nosology = callback.data.split(":")[1]  # "wheelchair" / "blind" / "deaf"

    async with AsyncSessionLocal() as session:
        await get_or_create_user(
            session,
            telegram_id=callback.from_user.id,
            username=callback.from_user.username
        )
        await save_nosology(session, callback.from_user.id, nosology)

    nosology_names = {
        "wheelchair": "Колясочник ♿",
        "blind": "Слабовидящий 👁",
        "deaf": "Слабослышащий 👂"
    }
    await callback.message.edit_text(
        f"✅ Нозология сохранена: <b>{nosology_names[nosology]}</b>\n\n"
        f"Теперь введи <b>название</b> организации, которую хочешь посетить.\n"
        f"Например: <i>Сбербанк</i> или <i>Кофе Хауз</i>",
        parse_mode="HTML"
    )
    await state.set_state(SearchStates.waiting_name)
    await callback.answer()


# ─────────────────────────────────────────────
# Callback: сменить нозологию
# ─────────────────────────────────────────────
@router.callback_query(F.data == "change_nosology")
async def cb_change_nosology(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "Выбери новую нозологию:",
        reply_markup=nosology_keyboard()
    )
    await callback.answer()


# ─────────────────────────────────────────────
# Callback: новый поиск
# ─────────────────────────────────────────────
@router.callback_query(F.data == "new_search")
async def cb_new_search(callback: CallbackQuery, state: FSMContext):
    async with AsyncSessionLocal() as session:
        nosology = await get_user_nosology(session, callback.from_user.id)

    if not nosology:
        await callback.message.edit_text(
            "Выбери нозологию:",
            reply_markup=nosology_keyboard()
        )
        await callback.answer()
        return

    await state.set_state(SearchStates.waiting_name)
    await callback.message.edit_text(
        "Введи <b>название</b> организации:",
        parse_mode="HTML"
    )
    await callback.answer()


# ─────────────────────────────────────────────
# FSM Шаг 1: получили название организации
# ─────────────────────────────────────────────
@router.message(SearchStates.waiting_name)
async def got_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Название слишком короткое. Введи ещё раз:")
        return

    # Сохраняем название в состоянии FSM
    await state.update_data(org_name=name)
    await state.set_state(SearchStates.waiting_address)

    await message.answer(
        f"🏢 Ищем: <b>{name}</b>\n\n"
        f"Теперь введи <b>адрес</b> — улицу и номер дома.\n"
        f"Например: <i>Невский проспект, 45</i> или <i>Литейный пр., 26</i>",
        parse_mode="HTML"
    )


# ─────────────────────────────────────────────
# FSM Шаг 2: получили адрес → ищем в базе
# ─────────────────────────────────────────────
@router.message(SearchStates.waiting_address)
async def got_address(message: Message, state: FSMContext):
    address = message.text.strip()
    if len(address) < 3:
        await message.answer("Адрес слишком короткий. Введи ещё раз:")
        return

    data = await state.get_data()
    org_name = data.get("org_name", "")
    await state.clear()

    # Сообщаем что ищем
    searching_msg = await message.answer("🔍 Ищу в базе данных...")

    async with AsyncSessionLocal() as session:
        # Получаем нозологию пользователя
        nosology = await get_user_nosology(session, message.from_user.id)
        if not nosology:
            await searching_msg.edit_text(
                "❗ Сначала выбери нозологию:",
                reply_markup=nosology_keyboard()
            )
            return

        # Ищем место в базе
        place = await find_place(session, org_name, address)

        if not place:
            # Место не найдено в базе
            await searching_msg.edit_text(
                f"😔 Не нашёл <b>{org_name}</b> по адресу <b>{address}</b> в базе данных.\n\n"
                f"Возможные причины:\n"
                f"• Место ещё не добавлено в базу\n"
                f"• Попробуй сократить название (например, просто <i>Сбербанк</i>)\n"
                f"• Проверь адрес — только улица и номер дома",
                parse_mode="HTML",
                reply_markup=new_search_keyboard()
            )
            return

        # Место найдено — проверяем адаптацию
        adapted = is_adapted(place, nosology)
        card_text = format_place_card(place, nosology, adapted)

        if adapted:
            # ✅ Место адаптировано — показываем маршрут
            await searching_msg.edit_text(
                card_text,
                parse_mode="HTML",
                reply_markup=route_keyboard(place["lat"], place["lon"], place["name"])
            )
        else:
            # ❌ Место не адаптировано — предлагаем альтернативы
            await searching_msg.edit_text(
                card_text + "\n\n⬇️ Выбери, что хочешь найти вместо этого:",
                parse_mode="HTML",
                reply_markup=alternatives_keyboard(
                    chain_id=place["chain_id"] or 0,
                    category=place["category"],
                    lat=place["lat"],
                    lon=place["lon"]
                )
            )


# ─────────────────────────────────────────────
# Callback: пользователь выбрал тип альтернативы
# ─────────────────────────────────────────────
@router.callback_query(F.data.startswith("alt:"))
async def cb_alternatives(callback: CallbackQuery):
    parts = callback.data.split(":")
    # Формат: alt:chain:chain_id:category:lat:lon
    #      или alt:any:chain_id:category:lat:lon
    alt_type = parts[1]       # "chain" или "any"
    chain_id = int(parts[2])
    category = parts[3]
    lat = float(parts[4])
    lon = float(parts[5])

    await callback.message.edit_text("🔍 Ищу альтернативы...")

    async with AsyncSessionLocal() as session:
        nosology = await get_user_nosology(session, callback.from_user.id)

        if alt_type == "chain" and chain_id > 0:
            # Ищем другой филиал той же сети
            places = await find_nearest_same_chain(
                session=session,
                chain_id=chain_id,
                nosology=nosology,
                user_lat=lat,
                user_lon=lon,
                exclude_place_id=0,
                limit=3
            )
            header = "🏢 Ближайшие адаптированные филиалы этой сети:"
        else:
            # Ищем любое ближайшее место в той же категории
            places = await find_nearest_any(
                session=session,
                category=category,
                nosology=nosology,
                user_lat=lat,
                user_lon=lon,
                exclude_place_id=0,
                limit=3
            )
            category_names = {
                "cafe": "кафе", "pharmacy": "аптеки", "bank": "банки",
                "clinic": "клиники", "supermarket": "супермаркеты",
                "mall": "торговые центры", "government": "госучреждения",
                "sport": "спортивные объекты", "hotel": "гостиницы",
            }
            header = f"📍 Ближайшие адаптированные {category_names.get(category, 'места')}:"

    if not places:
        await callback.message.edit_text(
            "😔 К сожалению, не нашёл подходящих альтернатив в базе.\n\n"
            "Попробуй расширить поиск или добавь место через /start",
            reply_markup=new_search_keyboard()
        )
        await callback.answer()
        return

    nosology_labels = {"wheelchair": "колясочников ♿", "blind": "слабовидящих 👁", "deaf": "слабослышащих 👂"}

    text = f"{header}\n_(адаптированы для {nosology_labels.get(nosology, nosology)})_\n\n"
    for i, p in enumerate(places, 1):
        text += f"{i}. <b>{p['name']}</b>\n   {p['address']}\n   📏 {p['distance_km']:.1f} км\n\n"
    text += "Нажми на место, чтобы построить маршрут:"

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=places_list_keyboard(places)
    )
    await callback.answer()


# ─────────────────────────────────────────────
# Callback: пользователь выбрал конкретное место из списка
# ─────────────────────────────────────────────
@router.callback_query(F.data.startswith("show_route:"))
async def cb_show_route(callback: CallbackQuery):
    parts = callback.data.split(":")
    # Формат: show_route:lat:lon:place_id
    dest_lat = float(parts[1])
    dest_lon = float(parts[2])
    place_id = int(parts[3])

    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        from db.models import Place, Accessibility, Chain
        result = await session.execute(
            select(Place, Accessibility, Chain)
            .join(Accessibility, Place.id == Accessibility.place_id)
            .outerjoin(Chain, Place.chain_id == Chain.id)
            .where(Place.id == place_id)
        )
        row = result.first()

    if not row:
        await callback.answer("Место не найдено", show_alert=True)
        return

    place_obj, acc_obj, chain_obj = row

    text = (
        f"🏢 <b>{place_obj.name}</b>\n"
        f"📮 {place_obj.address}\n"
        f"📞 {place_obj.phone or 'не указан'}\n"
    )
    if acc_obj.notes:
        text += f"\n💬 {acc_obj.notes}\n"

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=route_keyboard(dest_lat, dest_lon, place_obj.name)
    )
    await callback.answer()