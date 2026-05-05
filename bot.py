import asyncio
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

# ========== КОНФИГУРАЦИЯ ==========
BOT_TOKEN = "8729432349:AAEGvbq0btsgLseuCflSTR6mDXJok2p7UTA"  # Замени на свой
ADMIN_IDS = [1226310185, 480615667, 1031022066]  # Замени на свой ID

def is_admin(user_id):
    return user_id in ADMIN_IDS

# ========== ХРАНЕНИЕ ДАННЫХ В ПАМЯТИ ==========
users = {}
requests = {}
messages = {}
request_counter = 1

# ========== СОСТОЯНИЯ FSM ==========
class InteriorForm(StatesGroup):
    room = State()
    size = State()
    windows = State()
    style = State()
    custom_style = State()
    mood = State()
    custom_mood = State()
    budget = State()
    colors_want = State()
    colors_not_want = State()
    tones = State()
    zones = State()
    custom_zones = State()
    people_count = State()
    lighting = State()
    furniture = State()
    tech = State()
    materials = State()
    pets = State()
    dislike = State()
    keep = State()
    photos = State()

class AdminState(StatesGroup):
    waiting_for_search_id = State()
    waiting_for_broadcast = State()
    waiting_for_result_text = State()
    waiting_for_chat_reply = State()

# ========== ИНИЦИАЛИЗАЦИЯ ==========
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ========== СПИСКИ ДЛЯ ВОПРОСОВ ==========
ROOMS = ['гостиная', 'спальня', 'кухня', 'детская', 'ванная', 'кабинет', 'прихожая', 'балкон']
SIZES = ['маленькая (до 12 м²)', 'средняя (12–20 м²)', 'большая (20+ м²)', 'не знаю']
WINDOWS = ['нет окон', '1 окно', '2 окна', 'больше 2']
STYLES = ['Современный', 'Минимализм', 'Лофт', 'Скандинавский', 'Прованс', 'Классический', 'Бохо', 'Эко', 'Японский', 'свой вариант']
MOODS = ['уютное', 'строгое', 'романтичное', 'игривое', 'минималистичное', 'яркое', 'спокойное', 'другое']
BUDGETS = ['максимально экономно', 'средний бюджет', 'премиум', 'без разницы']
TONES = ['светлые', 'тёмные', 'смешанные']
ZONES = ['отдых', 'работа', 'приём гостей', 'хранение вещей', 'обеденная зона', 'детский уголок', 'спорт', 'другое']
PEOPLE_COUNTS = ['1', '2-3', '4 и более']
LIGHTINGS = ['естественное + дополнительное', 'только верхний свет', 'много точечных светильников', 'мягкий рассеянный свет', 'яркое белое', 'тёплое жёлтое']
FURNITURE_LIST = ['диван', 'кровать', 'шкаф', 'стол', 'стулья', 'стеллажи', 'пуф', 'телевизор']
TECH_LIST = ['холодильник', 'стиральная машина', 'кондиционер', 'камин', 'проектор', 'нет']
MATERIALS = ['да, предпочту натуральные', 'нет, не принципиально']
PETS = ['кошка', 'собака', 'грызуны', 'нет']

# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========
def save_user(user_id, username, first_name, last_name):
    users[user_id] = {
        "username": username,
        "first_name": first_name,
        "last_name": last_name,
        "reg_date": datetime.now().isoformat()
    }

def save_request(user_id, answers, photos):
    global request_counter
    request_id = request_counter
    request_counter += 1
    requests[request_id] = {
        "user_id": user_id,
        "status": "pending",
        "created_at": datetime.now().isoformat(),
        "completed_at": None,
        "answers": answers,
        "photos": photos
    }
    return request_id

def update_request_status(request_id, status):
    if request_id in requests:
        requests[request_id]["status"] = status
        requests[request_id]["completed_at"] = datetime.now().isoformat()

def get_all_requests(status=None):
    result = []
    for req_id, req in requests.items():
        if status is None or req["status"] == status:
            result.append((req_id, req["user_id"], req["status"], req["created_at"]))
    return sorted(result, key=lambda x: x[3], reverse=True)

def get_request_by_id(request_id):
    if request_id in requests:
        req = requests[request_id]
        return (request_id, req["user_id"], req["status"], req["created_at"], req["answers"], req["photos"])
    return None

def get_user_requests(user_id):
    result = []
    for req_id, req in requests.items():
        if req["user_id"] == user_id:
            result.append((req_id, req["status"], req["created_at"]))
    return sorted(result, key=lambda x: x[2], reverse=True)

def save_message(request_id, from_admin, message, photo=None):
    if request_id not in messages:
        messages[request_id] = []
    messages[request_id].append({
        "from_admin": from_admin,
        "message": message,
        "photo": photo,
        "created_at": datetime.now().isoformat()
    })

def get_messages(request_id):
    if request_id in messages:
        return [(m["from_admin"], m["message"], m["photo"], m["created_at"]) for m in messages[request_id]]
    return []

def get_all_users():
    return [(uid, u["username"], u["first_name"]) for uid, u in users.items()]

# ========== КЛАВИАТУРЫ ==========
def get_main_keyboard(user_id):
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🏠 Новый заказ"))
    builder.add(KeyboardButton(text="📋 Мои заказы"))
    builder.add(KeyboardButton(text="❓ Помощь"))
    if is_admin(user_id):
        builder.add(KeyboardButton(text="👑 Админ панель"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_admin_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🆕 Новые заявки"))
    builder.add(KeyboardButton(text="📋 Все заявки"))
    builder.add(KeyboardButton(text="🔍 Поиск заявки"))
    builder.add(KeyboardButton(text="💬 Чат с пользователем"))
    builder.add(KeyboardButton(text="📢 Рассылка"))
    builder.add(KeyboardButton(text="◀️ Выйти из админки"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_cancel_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="❌ Отменить"))
    return builder.as_markup(resize_keyboard=True)

def get_room_keyboard():
    builder = ReplyKeyboardBuilder()
    for room in ROOMS:
        builder.add(KeyboardButton(text=room))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_size_keyboard():
    builder = ReplyKeyboardBuilder()
    for size in SIZES:
        builder.add(KeyboardButton(text=size))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_windows_keyboard():
    builder = ReplyKeyboardBuilder()
    for w in WINDOWS:
        builder.add(KeyboardButton(text=w))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_style_keyboard():
    builder = ReplyKeyboardBuilder()
    for style in STYLES:
        builder.add(KeyboardButton(text=style))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_mood_keyboard():
    builder = ReplyKeyboardBuilder()
    for mood in MOODS:
        builder.add(KeyboardButton(text=mood))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_budget_keyboard():
    builder = ReplyKeyboardBuilder()
    for budget in BUDGETS:
        builder.add(KeyboardButton(text=budget))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_tones_keyboard():
    builder = ReplyKeyboardBuilder()
    for tone in TONES:
        builder.add(KeyboardButton(text=tone))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_zones_keyboard():
    builder = ReplyKeyboardBuilder()
    for zone in ZONES:
        builder.add(KeyboardButton(text=zone))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_people_keyboard():
    builder = ReplyKeyboardBuilder()
    for count in PEOPLE_COUNTS:
        builder.add(KeyboardButton(text=count))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_lighting_keyboard():
    builder = ReplyKeyboardBuilder()
    for light in LIGHTINGS:
        builder.add(KeyboardButton(text=light))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_furniture_keyboard():
    builder = ReplyKeyboardBuilder()
    for furniture in FURNITURE_LIST:
        builder.add(KeyboardButton(text=furniture))
    builder.add(KeyboardButton(text="свой вариант"))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_tech_keyboard():
    builder = ReplyKeyboardBuilder()
    for tech in TECH_LIST:
        builder.add(KeyboardButton(text=tech))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_materials_keyboard():
    builder = ReplyKeyboardBuilder()
    for material in MATERIALS:
        builder.add(KeyboardButton(text=material))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)

def get_pets_keyboard():
    builder = ReplyKeyboardBuilder()
    for pet in PETS:
        builder.add(KeyboardButton(text=pet))
    builder.add(KeyboardButton(text="❌ Отменить"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_photos_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="✅ ГОТОВО"))
    builder.add(KeyboardButton(text="❌ Отменить"))
    return builder.as_markup(resize_keyboard=True)

# ========== ФОРМАТИРОВАНИЕ ==========
def format_answers(answers):
    text = "📋 ВАША АНКЕТА:\n━━━━━━━━━━━━━━━━━━━━\n"
    for key, value in answers.items():
        if value and key != 'photos':
            text += f"▪ {key}: {value}\n"
    return text

def format_request_for_admin(req_id, user_id, status, created_at, answers):
    status_text = "🟡 ОЖИДАЕТ" if status == "pending" else "🟢 ГОТОВ"
    text = f"""
┏━━━━━━━━━━━━━━━━━━━━━━┓
┃ ЗАЯВКА #{req_id}
┣━━━━━━━━━━━━━━━━━━━━━━┫
┃ Статус: {status_text}
┃ Пользователь: {user_id}
┃ Создана: {created_at[:16]}
┣━━━━━━━━━━━━━━━━━━━━━━┫
{format_answers(answers)}
┗━━━━━━━━━━━━━━━━━━━━━━┛
"""
    return text

# ========== ОСНОВНЫЕ КОМАНДЫ ==========
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    save_user(message.from_user.id, message.from_user.username, 
              message.from_user.first_name, message.from_user.last_name)
    
    welcome_text = """
🏠 ДОБРО ПОЖАЛОВАТЬ В "БУДУЩИЙ ДОМ"!

Я помогу создать дизайн-проект вашей комнаты.

КАК РАБОТАТЬ:
1. Нажмите «Новый заказ»
2. Ответьте на вопросы
3. Загрузите 1-3 фото комнаты
4. Получите готовый дизайн

Удачи! 🎨
"""
    await message.answer(welcome_text, reply_markup=get_main_keyboard(message.from_user.id))

@dp.message(F.text == "❓ Помощь")
async def show_help(message: types.Message):
    help_text = """
❓ ПОМОЩЬ

Команды:
/start - Перезапустить бота
/cancel - Отменить заказ

Как создать заказ:
1. Нажмите «Новый заказ»
2. Отвечайте на вопросы
3. В конце загрузите фото

Где посмотреть статус?
Нажмите «Мои заказы»
"""
    await message.answer(help_text)

# ========== ОПРОС ПОЛЬЗОВАТЕЛЯ ==========
@dp.message(F.text == "🏠 Новый заказ")
async def new_order(message: types.Message, state: FSMContext):
    await state.clear()
    await state.update_data(answers={})
    await message.answer("🛋️ СОЗДАДИМ ДИЗАЙН!\n\nВыберите комнату:", reply_markup=get_room_keyboard())
    await state.set_state(InteriorForm.room)

@dp.message(StateFilter(InteriorForm.room), F.text.in_(ROOMS))
async def process_room(message: types.Message, state: FSMContext):
    await state.update_data(answers={"Комната": message.text})
    await message.answer("📏 Какая площадь комнаты?", reply_markup=get_size_keyboard())
    await state.set_state(InteriorForm.size)

@dp.message(StateFilter(InteriorForm.room))
async def process_room_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите комнату из кнопок!", reply_markup=get_room_keyboard())

@dp.message(StateFilter(InteriorForm.size), F.text.in_(SIZES))
async def process_size(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Площадь"] = message.text
    await state.update_data(answers=answers)
    await message.answer("🪟 Сколько окон в комнате?", reply_markup=get_windows_keyboard())
    await state.set_state(InteriorForm.windows)

@dp.message(StateFilter(InteriorForm.size))
async def process_size_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите площадь из кнопок!", reply_markup=get_size_keyboard())

@dp.message(StateFilter(InteriorForm.windows), F.text.in_(WINDOWS))
async def process_windows(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Окна"] = message.text
    await state.update_data(answers=answers)
    await message.answer("🎨 Какой стиль интерьера вам ближе?", reply_markup=get_style_keyboard())
    await state.set_state(InteriorForm.style)

@dp.message(StateFilter(InteriorForm.windows))
async def process_windows_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите количество окон из кнопок!", reply_markup=get_windows_keyboard())

@dp.message(StateFilter(InteriorForm.style), F.text == "свой вариант")
async def process_style_custom(message: types.Message, state: FSMContext):
    await message.answer("✏️ Напишите свой вариант стиля:", reply_markup=get_cancel_keyboard())
    await state.set_state(InteriorForm.custom_style)

@dp.message(StateFilter(InteriorForm.style), F.text.in_(STYLES))
async def process_style(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Стиль"] = message.text
    await state.update_data(answers=answers)
    await message.answer("😊 Какое настроение хотите создать?", reply_markup=get_mood_keyboard())
    await state.set_state(InteriorForm.mood)

@dp.message(StateFilter(InteriorForm.style))
async def process_style_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите стиль из кнопок!", reply_markup=get_style_keyboard())

@dp.message(StateFilter(InteriorForm.custom_style))
async def process_custom_style(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Стиль"] = message.text
    await state.update_data(answers=answers)
    await message.answer("😊 Какое настроение хотите создать?", reply_markup=get_mood_keyboard())
    await state.set_state(InteriorForm.mood)

@dp.message(StateFilter(InteriorForm.mood), F.text == "другое")
async def process_mood_custom(message: types.Message, state: FSMContext):
    await message.answer("✏️ Напишите своё настроение:", reply_markup=get_cancel_keyboard())
    await state.set_state(InteriorForm.custom_mood)

@dp.message(StateFilter(InteriorForm.mood), F.text.in_(MOODS))
async def process_mood(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Настроение"] = message.text
    await state.update_data(answers=answers)
    await message.answer("💰 Есть бюджетные ограничения?", reply_markup=get_budget_keyboard())
    await state.set_state(InteriorForm.budget)

@dp.message(StateFilter(InteriorForm.mood))
async def process_mood_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите настроение из кнопок!", reply_markup=get_mood_keyboard())

@dp.message(StateFilter(InteriorForm.custom_mood))
async def process_custom_mood(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Настроение"] = message.text
    await state.update_data(answers=answers)
    await message.answer("💰 Есть бюджетные ограничения?", reply_markup=get_budget_keyboard())
    await state.set_state(InteriorForm.budget)

@dp.message(StateFilter(InteriorForm.budget), F.text.in_(BUDGETS))
async def process_budget(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Бюджет"] = message.text
    await state.update_data(answers=answers)
    await message.answer("🎨 Какие цвета вы хотите видеть?\n(напишите через запятую)", reply_markup=get_cancel_keyboard())
    await state.set_state(InteriorForm.colors_want)

@dp.message(StateFilter(InteriorForm.budget))
async def process_budget_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите бюджет из кнопок!", reply_markup=get_budget_keyboard())

@dp.message(StateFilter(InteriorForm.colors_want))
async def process_colors_want(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Желаемые цвета"] = message.text
    await state.update_data(answers=answers)
    await message.answer("🚫 Какие цвета НЕ хотите?\n(напишите 'нет' если все ок)", reply_markup=get_cancel_keyboard())
    await state.set_state(InteriorForm.colors_not_want)

@dp.message(StateFilter(InteriorForm.colors_not_want))
async def process_colors_not_want(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Нежелательные цвета"] = message.text if message.text != "нет" else "—"
    await state.update_data(answers=answers)
    await message.answer("🌓 Светлые или тёмные тона?", reply_markup=get_tones_keyboard())
    await state.set_state(InteriorForm.tones)

@dp.message(StateFilter(InteriorForm.tones), F.text.in_(TONES))
async def process_tones(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Тона"] = message.text
    await state.update_data(answers=answers)
    await message.answer("📍 Какие зоны нужны в комнате?\n(выберите через запятую или из кнопок)", reply_markup=get_zones_keyboard())
    await state.set_state(InteriorForm.zones)

@dp.message(StateFilter(InteriorForm.tones))
async def process_tones_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите тона из кнопок!", reply_markup=get_tones_keyboard())

@dp.message(StateFilter(InteriorForm.zones), F.text == "другое")
async def process_zones_custom(message: types.Message, state: FSMContext):
    await message.answer("✏️ Напишите какие зоны нужны:", reply_markup=get_cancel_keyboard())
    await state.set_state(InteriorForm.custom_zones)

@dp.message(StateFilter(InteriorForm.zones))
async def process_zones(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Зоны"] = message.text
    await state.update_data(answers=answers)
    await message.answer("👥 Сколько человек будут использовать комнату?", reply_markup=get_people_keyboard())
    await state.set_state(InteriorForm.people_count)

@dp.message(StateFilter(InteriorForm.custom_zones))
async def process_custom_zones(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Зоны"] = message.text
    await state.update_data(answers=answers)
    await message.answer("👥 Сколько человек будут использовать комнату?", reply_markup=get_people_keyboard())
    await state.set_state(InteriorForm.people_count)

@dp.message(StateFilter(InteriorForm.people_count), F.text.in_(PEOPLE_COUNTS))
async def process_people_count(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Количество человек"] = message.text
    await state.update_data(answers=answers)
    await message.answer("💡 Какой тип освещения вам нравится?", reply_markup=get_lighting_keyboard())
    await state.set_state(InteriorForm.lighting)

@dp.message(StateFilter(InteriorForm.people_count))
async def process_people_count_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите количество из кнопок!", reply_markup=get_people_keyboard())

@dp.message(StateFilter(InteriorForm.lighting), F.text.in_(LIGHTINGS))
async def process_lighting(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Освещение"] = message.text
    await state.update_data(answers=answers)
    await message.answer("🛋️ Какая мебель обязательно должна быть?\n(выберите через запятую)", reply_markup=get_furniture_keyboard())
    await state.set_state(InteriorForm.furniture)

@dp.message(StateFilter(InteriorForm.lighting))
async def process_lighting_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите освещение из кнопок!", reply_markup=get_lighting_keyboard())

@dp.message(StateFilter(InteriorForm.furniture), F.text == "свой вариант")
async def process_furniture_custom(message: types.Message, state: FSMContext):
    await message.answer("✏️ Напишите, какая мебель нужна:", reply_markup=get_cancel_keyboard())
    await state.set_state(InteriorForm.furniture)

@dp.message(StateFilter(InteriorForm.furniture))
async def process_furniture(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Мебель"] = message.text
    await state.update_data(answers=answers)
    await message.answer("📱 Какая техника есть?\n(выберите через запятую или 'нет')", reply_markup=get_tech_keyboard())
    await state.set_state(InteriorForm.tech)

@dp.message(StateFilter(InteriorForm.tech), F.text.in_(TECH_LIST + ['свой вариант']))
async def process_tech(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Техника"] = message.text
    await state.update_data(answers=answers)
    await message.answer("🌱 Экологические материалы важны?", reply_markup=get_materials_keyboard())
    await state.set_state(InteriorForm.materials)

@dp.message(StateFilter(InteriorForm.tech))
async def process_tech_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите вариант из кнопок!", reply_markup=get_tech_keyboard())

@dp.message(StateFilter(InteriorForm.materials), F.text.in_(MATERIALS))
async def process_materials(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Экоматериалы"] = message.text
    await state.update_data(answers=answers)
    await message.answer("🐕 Есть домашние питомцы?", reply_markup=get_pets_keyboard())
    await state.set_state(InteriorForm.pets)

@dp.message(StateFilter(InteriorForm.materials))
async def process_materials_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите вариант из кнопок!", reply_markup=get_materials_keyboard())

@dp.message(StateFilter(InteriorForm.pets), F.text.in_(PETS))
async def process_pets(message: types.Message, state: FSMContext):
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Питомцы"] = message.text
    await state.update_data(answers=answers)
    await message.answer("😞 Что категорически не нравится в текущем интерьере?", reply_markup=get_cancel_keyboard())
    await state.set_state(InteriorForm.dislike)

@dp.message(StateFilter(InteriorForm.pets))
async def process_pets_invalid(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("Выберите вариант из кнопок!", reply_markup=get_pets_keyboard())

@dp.message(StateFilter(InteriorForm.dislike))
async def process_dislike(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Что не нравится"] = message.text
    await state.update_data(answers=answers)
    await message.answer("❤️ Что хотите сохранить?\n(напишите 'ничего' если ничего)", reply_markup=get_cancel_keyboard())
    await state.set_state(InteriorForm.keep)

@dp.message(StateFilter(InteriorForm.keep))
async def process_keep(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
        return
    data = await state.update_data()
    answers = data.get("answers", {})
    answers["Сохранить"] = message.text
    await state.update_data(answers=answers)
    
    answers_text = format_answers(answers)
    await message.answer(
        f"{answers_text}\n\n━━━━━━━━━━━━━━━━━━━━\n📸 ЗАГРУЗИТЕ ФОТО (1-3 шт)\n\nОтправьте фото одно за другим.\nКогда закончите - нажмите «✅ ГОТОВО»",
        reply_markup=get_photos_keyboard()
    )
    await state.set_state(InteriorForm.photos)
    await state.update_data(photos=[])

@dp.message(StateFilter(InteriorForm.photos), F.photo)
async def process_photo(message: types.Message, state: FSMContext):
    data = await state.update_data()
    photos = data.get("photos", [])
    
    if len(photos) >= 3:
        await message.answer("Уже 3 фото. Нажмите «✅ ГОТОВО»")
        return
    
    photo_file_id = message.photo[-1].file_id
    photos.append(photo_file_id)
    await state.update_data(photos=photos)
    
    remaining = 3 - len(photos)
    if remaining > 0:
        await message.answer(f"✅ Фото загружено! Осталось {remaining}. Или нажмите «✅ ГОТОВО»")
    else:
        await message.answer("✅ Загружено 3 фото! Нажмите «✅ ГОТОВО»")

@dp.message(StateFilter(InteriorForm.photos), F.text == "✅ ГОТОВО")
async def finish_photos(message: types.Message, state: FSMContext):
    data = await state.update_data()
    photos = data.get("photos", [])
    answers = data.get("answers", {})
    
    if len(photos) == 0:
        await message.answer("❌ Нужно хотя бы одно фото!")
        return
    
    answers["Количество фото"] = len(photos)
    request_id = save_request(message.from_user.id, answers, photos)
    
    await message.answer(
        f"✅ ЗАЯВКА #{request_id} ПРИНЯТА!\n\nСтатус: Обрабатывается\nСпасибо! Дизайнер скоро свяжется.",
        reply_markup=get_main_keyboard(message.from_user.id)
    )
    
    # Уведомляем админов
    for admin_id in ADMIN_IDS:
        try:
            await notify_admin(admin_id, request_id, message.from_user.id, answers, photos)
        except Exception as e:
            print(f"Ошибка уведомления: {e}")
    
    await state.clear()

@dp.message(StateFilter(InteriorForm.photos))
async def invalid_photos(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await cancel_order(message, state)
    else:
        await message.answer("📸 Отправьте фото или нажмите «✅ ГОТОВО»", reply_markup=get_photos_keyboard())

async def notify_admin(admin_id, request_id, user_id, answers, photos):
    text = f"""
🔔 НОВАЯ ЗАЯВКА #{request_id}

👤 Пользователь: {user_id}
🕐 Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}

{format_answers(answers)}
📸 Фото: {len(photos)} шт.
"""
    await bot.send_message(admin_id, text)
    
    for i, photo_id in enumerate(photos[:3], 1):
        await bot.send_photo(admin_id, photo_id, caption=f"Фото {i}")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ ОТПРАВИТЬ РЕЗУЛЬТАТ", callback_data=f"result_{request_id}")],
        [InlineKeyboardButton(text="💬 НАПИСАТЬ СООБЩЕНИЕ", callback_data=f"chat_{request_id}")]
    ])
    await bot.send_message(admin_id, f"Действия с заявкой #{request_id}:", reply_markup=keyboard)

# ========== МОИ ЗАКАЗЫ ==========
@dp.message(F.text == "📋 Мои заказы")
async def my_orders(message: types.Message):
    orders = get_user_requests(message.from_user.id)
    
    if not orders:
        await message.answer("📭 У вас пока нет заявок. Нажмите «Новый заказ»!")
        return
    
    text = "📋 ВАШИ ЗАЯВКИ:\n━━━━━━━━━━━━━━━━━━━━\n"
    for order in orders:
        status_text = "🟡 В обработке" if order[1] == "pending" else "🟢 Готов"
        text += f"#{order[0]} - {status_text} ({order[2][:10]})\n"
    
    await message.answer(text)

# ========== АДМИНСКИЕ ФУНКЦИИ ==========
@dp.message(F.text == "👑 Админ панель")
async def admin_panel(message: types.Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Нет доступа!")
        return
    await message.answer("👑 АДМИН ПАНЕЛЬ\nВыберите действие:", reply_markup=get_admin_keyboard())

@dp.message(F.text == "🆕 Новые заявки")
async def view_new_requests(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    
    reqs = get_all_requests(status='pending')
    
    if not reqs:
        await message.answer("📭 Новых заявок нет.")
        return
    
    await message.answer(f"📭 НОВЫЕ ЗАЯВКИ ({len(reqs)} шт.)\n━━━━━━━━━━━━━━━━━━━━")
    
    for req_id, user_id, status, created_at in reqs:
        full_req = get_request_by_id(req_id)
        if not full_req:
            continue
        answers = full_req[4]
        photos = full_req[5]
        
        text = format_request_for_admin(req_id, user_id, status, created_at, answers)
        await message.answer(text)
        
        if photos:
            for i, photo_id in enumerate(photos[:3], 1):
                await bot.send_photo(message.chat.id, photo_id, caption=f"Фото {i}")
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ ОТПРАВИТЬ РЕЗУЛЬТАТ", callback_data=f"result_{req_id}")],
            [InlineKeyboardButton(text="💬 НАПИСАТЬ СООБЩЕНИЕ", callback_data=f"chat_{req_id}")]
        ])
        await message.answer(f"Действия с заявкой #{req_id}:", reply_markup=keyboard)

@dp.message(F.text == "📋 Все заявки")
async def view_all_requests_admin(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    
    reqs = get_all_requests()
    
    if not reqs:
        await message.answer("📭 Заявок нет.")
        return
    
    text = "📋 ВСЕ ЗАЯВКИ:\n━━━━━━━━━━━━━━━━━━━━\n"
    for req_id, user_id, status, created_at in reqs:
        status_text = "🟡" if status == "pending" else "🟢"
        text += f"{status_text} #{req_id} | {user_id} | {created_at[:10]}\n"
    
    text += "\n━━━━━━━━━━━━━━━━━━━━\nДля просмотра используйте «Поиск заявки»"
    await message.answer(text)

@dp.message(F.text == "🔍 Поиск заявки")
async def search_request_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Введите номер заявки:", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_search_id)

@dp.message(StateFilter(AdminState.waiting_for_search_id))
async def search_request_by_id(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await state.clear()
        await message.answer("Поиск отменен.", reply_markup=get_admin_keyboard())
        return
    
    try:
        request_id = int(message.text)
    except ValueError:
        await message.answer("❌ Введите число (номер заявки):")
        return
    
    req = get_request_by_id(request_id)
    if not req:
        await message.answer(f"❌ Заявка #{request_id} не найдена!")
        await state.clear()
        return
    
    req_id, user_id, status, created_at, answers, photos = req
    
    text = format_request_for_admin(req_id, user_id, status, created_at, answers)
    await message.answer(text)
    
    if photos:
        for i, photo_id in enumerate(photos[:3], 1):
            await bot.send_photo(message.chat.id, photo_id, caption=f"Фото {i}")
    else:
        await message.answer("📸 Фото не загружены")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ ОТПРАВИТЬ РЕЗУЛЬТАТ", callback_data=f"result_{req_id}")],
        [InlineKeyboardButton(text="💬 НАПИСАТЬ СООБЩЕНИЕ", callback_data=f"chat_{req_id}")]
    ])
    await message.answer(f"Действия с заявкой #{req_id}:", reply_markup=keyboard)
    await state.clear()

@dp.message(F.text == "💬 Чат с пользователем")
async def chat_with_user_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Введите номер заявки для чата:", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_search_id)

@dp.message(F.text == "📢 Рассылка")
async def broadcast_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await message.answer("📢 Введите текст для рассылки:", reply_markup=get_cancel_keyboard())
    await state.set_state(AdminState.waiting_for_broadcast)

@dp.message(StateFilter(AdminState.waiting_for_broadcast))
async def process_broadcast(message: types.Message, state: FSMContext):
    if message.text == "❌ Отменить":
        await state.clear()
        await message.answer("Рассылка отменена.", reply_markup=get_admin_keyboard())
        return
    
    all_users = get_all_users()
    
    if not all_users:
        await message.answer("❌ Нет пользователей для рассылки!")
        await state.clear()
        return
    
    await message.answer(f"🚀 Рассылка {len(all_users)} пользователям...")
    
    success = 0
    fail = 0
    
    for user_id, username, first_name in all_users:
        try:
            await bot.send_message(user_id, f"📢 ОБЪЯВЛЕНИЕ\n\n{message.text}")
            success += 1
        except:
            fail += 1
        await asyncio.sleep(0.05)
    
    await message.answer(f"✅ РАССЫЛКА ЗАВЕРШЕНА!\n✅ Успешно: {success}\n❌ Ошибок: {fail}", reply_markup=get_admin_keyboard())
    await state.clear()

@dp.message(F.text == "◀️ Выйти из админки")
async def exit_admin(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Выход из админ-панели.", reply_markup=get_main_keyboard(message.from_user.id))

# ========== ОТПРАВКА РЕЗУЛЬТАТА ==========
@dp.callback_query(lambda c: c.data and c.data.startswith('result_'))
async def send_result_start(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа!")
        return
    
    request_id = int(callback.data.split('_')[1])
    await state.update_data(result_request_id=request_id)
    
    await callback.message.answer(f"✍️ ОТПРАВКА РЕЗУЛЬТАТА ДЛЯ ЗАЯВКИ #{request_id}\n\nВведите текст. Можете приложить фото.\nПосле отправки заявка закроется.", reply_markup=get_cancel_keyboard())
    await callback.answer()
    await state.set_state(AdminState.waiting_for_result_text)

@dp.message(StateFilter(AdminState.waiting_for_result_text))
async def process_result(message: types.Message, state: FSMContext):
    if message.text and message.text == "❌ Отменить":
        await state.clear()
        await message.answer("Отмена.", reply_markup=get_admin_keyboard())
        return
    
    data = await state.update_data()
    request_id = data.get('result_request_id')
    
    if not request_id:
        await message.answer("Ошибка: не найден ID заявки")
        await state.clear()
        return
    
    req = get_request_by_id(request_id)
    if not req:
        await message.answer("Заявка не найдена!")
        await state.clear()
        return
    
    user_id = req[1]
    reply_text = message.text if message.text else "Ваш дизайн-проект готов!"
    
    # Отправляем результат
    if message.photo:
        photo_id = message.photo[-1].file_id
        caption = f"🏠 ВАШ ДИЗАЙН-ПРОЕКТ ГОТОВ!\n\nЗаявка #{request_id}\n\n{reply_text}"
        await bot.send_photo(user_id, photo_id, caption=caption)
    elif message.document:
        await bot.send_document(user_id, message.document.file_id, caption=reply_text)
    else:
        await bot.send_message(user_id, f"🏠 ВАШ ДИЗАЙН-ПРОЕКТ ГОТОВ!\n\nЗаявка #{request_id}\n\n{reply_text}")
    
    # Закрываем заявку
    update_request_status(request_id, 'completed')
    
    await message.answer(f"✅ РЕЗУЛЬТАТ ОТПРАВЛЕН!\nЗаявка #{request_id} закрыта.", reply_markup=get_admin_keyboard())
    await state.clear()

# ========== ЧАТ С ПОЛЬЗОВАТЕЛЕМ ==========
@dp.callback_query(lambda c: c.data and c.data.startswith('chat_'))
async def chat_start(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа!")
        return
    
    request_id = int(callback.data.split('_')[1])
    req = get_request_by_id(request_id)
    
    if not req:
        await callback.message.answer("Заявка не найдена!")
        await callback.answer()
        return
    
    user_id = req[1]
    
    await state.update_data(chat_request_id=request_id, chat_user_id=user_id)
    
    # История
    msgs = get_messages(request_id)
    if msgs:
        history = "📜 ИСТОРИЯ ПЕРЕПИСКИ:\n━━━━━━━━━━━━━━━━━━━━\n"
        for from_admin, text, photo, created_at in msgs:
            sender = "Админ" if from_admin else "Клиент"
            history += f"[{created_at[11:16]}] {sender}: {text if text else '[Фото]'}\n"
        await callback.message.answer(history)
    
    await callback.message.answer(f"💬 ЧАТ (заявка #{request_id})\n\nОтправьте сообщение. Для выхода нажмите «❌ Отменить»", reply_markup=get_cancel_keyboard())
    await callback.answer()
    await state.set_state(AdminState.waiting_for_chat_reply)

@dp.message(StateFilter(AdminState.waiting_for_chat_reply))
async def chat_send_to_user(message: types.Message, state: FSMContext):
    if message.text and message.text == "❌ Отменить":
        await state.clear()
        await message.answer("Чат закрыт.", reply_markup=get_admin_keyboard())
        return
    
    data = await state.update_data()
    request_id = data.get('chat_request_id')
    user_id = data.get('chat_user_id')
    
    if not request_id or not user_id:
        await message.answer("Ошибка чата")
        await state.clear()
        return
    
    try:
        if message.photo:
            photo_id = message.photo[-1].file_id
            caption = message.caption if message.caption else ""
            await bot.send_photo(user_id, photo_id, caption=f"💬 Дизайнер:\n\n{caption}")
            save_message(request_id, 1, caption or "Фото", photo_id)
        elif message.text:
            await bot.send_message(user_id, f"💬 Дизайнер:\n\n{message.text}")
            save_message(request_id, 1, message.text, None)
        else:
            await message.answer("Только текст и фото")
            return
        
        await message.answer("✅ Отправлено!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")

# ========== ПРИЕМ СООБЩЕНИЙ ОТ ПОЛЬЗОВАТЕЛЕЙ ==========
@dp.message(F.text, ~StateFilter(InteriorForm, AdminState))
async def handle_user_message(message: types.Message):
    # Игнорируем команды и кнопки
    if message.text.startswith('/'):
        return
    
    system_buttons = ['🏠 Новый заказ', '📋 Мои заказы', '❓ Помощь', '👑 Админ панель', 
                      '🆕 Новые заявки', '📋 Все заявки', '🔍 Поиск заявки', '💬 Чат с пользователем', 
                      '📢 Рассылка', '◀️ Выйти из админки', '❌ Отменить', '✅ ГОТОВО']
    if message.text in system_buttons:
        return
    
    # Ищем последнюю заявку
    last_request = None
    for req_id, req in requests.items():
        if req["user_id"] == message.from_user.id:
            if last_request is None or req["created_at"] > last_request[1]:
                last_request = (req_id, req["created_at"])
    
    if last_request:
        request_id = last_request[0]
        save_message(request_id, 0, message.text, None)
        
        for admin_id in ADMIN_IDS:
            await bot.send_message(admin_id, f"💬 СООБЩЕНИЕ ОТ ПОЛЬЗОВАТЕЛЯ\n\nЗаявка #{request_id}\n\n{message.text}")

# ========== ОТМЕНА ==========
@dp.message(F.text == "❌ Отменить")
async def cancel_order(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state and 'AdminState' in current_state:
        await state.clear()
        await message.answer("Действие отменено.", reply_markup=get_admin_keyboard())
    else:
        await state.clear()
        await message.answer("❌ Отменено.", reply_markup=get_main_keyboard(message.from_user.id))

@dp.message(Command("cancel"))
async def cmd_cancel(message: types.Message, state: FSMContext):
    await cancel_order(message, state)

# ========== ЗАПУСК ==========
async def main():
    print("=" * 50)
    print("🚀 БОТ ЗАПУЩЕН!")
    print(f"👑 Админы: {ADMIN_IDS}")
    print("=" * 50)
    
    try:
        await dp.start_polling(bot)
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        raise
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())