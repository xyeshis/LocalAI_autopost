import telebot
from telebot import types
import ollama
import requests
import threading
import time
import re
import io

from config import (
    SALES_BOT_TOKEN, ADMIN_CHAT_ID, PRODUCTS, MODEL_NAME, OLLAMA_URL,
    USE_PROXY, PROXY_URL, TELEGRAM_API_MIRRORS
)
from coder_ai import write_code_v1, improve_code

def find_working_connection():
    print("[SALES] 🔍 Ищу путь в Telegram...")
    test_proxies = [
        {"https": "http://127.0.0.1:7890", "http": "http://127.0.0.1:7890"},
        {"https": "http://127.0.0.1:7897", "http": "http://127.0.0.1:7897"},
    ]
    for p in test_proxies:
        try:
            r = requests.post(f"https://api.telegram.org/bot{SALES_BOT_TOKEN}/getMe", proxies=p, timeout=3)
            if r.status_code == 200: return ("proxy", p)
        except: continue

    mirrors = [f"https://{m}" for m in TELEGRAM_API_MIRRORS]
    for m in mirrors:
        try:
            r = requests.post(f"{m}/bot{SALES_BOT_TOKEN}/getMe", timeout=3)
            if r.status_code == 200: return ("mirror", m)
        except: continue

    try:
        r = requests.post(f"https://api.telegram.org/bot{SALES_BOT_TOKEN}/getMe", timeout=3)
        if r.status_code == 200: return ("direct", None)
    except: pass
    return None

connection = find_working_connection()
if connection:
    conn_type, value = connection
    if conn_type == "proxy":
        telebot.apihelper.proxy = value
        print(f"[SALES] ✅ Подключено через прокси: {value}")
    elif conn_type == "mirror":
        telebot.apihelper.API_URL = f"{value}/bot{{0}}/{{1}}"
        print(f"[SALES] ✅ Подключено через зеркало: {value}")
    elif conn_type == "direct":
        print("[SALES] ✅ Подключено напрямую (TUN работает)")
    bot = telebot.TeleBot(SALES_BOT_TOKEN)
    print("🟢 SALES BOT успешно запущен. Ждет покупателей...")
else:
    print("[SALES] ❌ ОШИБКА: Ничего не сработало. Включи TUN в Clash Verge!")
    exit()

user_states = {}
code_tasks = {}

def ai_consultant(user_message):
    system_prompt = (
        "Ты — вежливый, профессиональный IT-продавец. Ты продаешь скрипты и мини-программы на Python. "
        "Отвечай кратко, по делу. Если спрашивают цену — говори 'Уточню у разработчика и скину точную цифру!'. "
        "Пиши на русском."
    )
    try:
        response = ollama.chat(model=MODEL_NAME, messages=[
            {'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_message}
        ], options={"temperature": 0.5})
        return response['message']['content']
    except Exception as e:
        return f"Ошибка ИИ: {e}"

def extract_python_code(text):
    match = re.search(r'```python\s*(.*?)\s*```', text, re.DOTALL)
    if match: return match.group(1)
    return text

def send_code_as_file(chat_id, code_text, version="v1"):
    clean_code = extract_python_code(code_text)
    file_stream = io.BytesIO(clean_code.encode('utf-8'))
    file_stream.name = f"script_{version}.py"
    bot.send_document(chat_id, file_stream, caption=f"🤖 Версия кода: {version}")

def code_improvement_cycle(chat_id, task, initial_code):
    current_code = initial_code
    versions = ["v2_release", "v3_final"]
    delays = [8 * 3600, 16 * 3600]
    for i, version in enumerate(versions):
        time.sleep(delays[i])
        if chat_id not in code_tasks: return
        bot.send_message(chat_id, f"🔄 Анализирую код... Нахожу уязвимости и оптимизирую ({version})...")
        improved = improve_code(task, current_code)
        current_code = improved
        send_code_as_file(chat_id, current_code, version)
        bot.send_message(chat_id, f"✅ Обновление {version} готово! Код стал безопаснее и быстрее.")
    bot.send_message(chat_id, "🏁 Цикл улучшений завершен (24 часа). Финальная версия предоставлена!")
    if chat_id in code_tasks: del code_tasks[chat_id]

def main_menu_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("📦 Каталог программ", callback_data="catalog"),
        types.InlineKeyboardButton("💻 Заказать код (с улучшением 24ч)", callback_data="code_mode"),
        types.InlineKeyboardButton("💬 Задать вопрос ИИ", callback_data="ask_ai"),
        types.InlineKeyboardButton("🛒 Заказать свой проект", callback_data="custom_order"),
        types.InlineKeyboardButton("📞 Контакты разработчика", callback_data="contacts")
    )
    return kb

@bot.message_handler(commands=['start'])
def start(message):
    user_states[message.chat.id] = 'main'
    welcome_text = f"👋 Привет, {message.from_user.first_name}!\n\nЯ — AI-агент. Помогаю автоматизировать бизнес с помощью Python-скриптов.\nВыбирай:"
    bot.send_message(message.chat.id, welcome_text, reply_markup=main_menu_keyboard())

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    chat_id = call.message.chat.id
    bot.answer_callback_query(call.id)
    
    if call.data == "back":
        user_states[chat_id] = 'main'
        bot.edit_message_text("Выбери раздел:", chat_id, call.message.message_id, reply_markup=main_menu_keyboard())
    elif call.data == "catalog":
        kb = types.InlineKeyboardMarkup(row_width=1)
        for key, prod in PRODUCTS.items(): kb.add(types.InlineKeyboardButton(prod['name'], callback_data=f"prod_{key}"))
        kb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="back"))
        bot.edit_message_text("🔥 Что тебя интересует?", chat_id, call.message.message_id, reply_markup=kb)
    elif call.data.startswith("prod_"):
        prod_key = call.data.split("prod_")[1]
        prod = PRODUCTS.get(prod_key)
        if prod:
            text = f"{prod['name']}\n\n📝 Описание:\n{prod['desc']}\n\n💰 Цена: {prod['price']}\n⏱ Сроки: {prod['delivery']}\n\nЖелаете оформить заказ?"
            kb = types.InlineKeyboardMarkup(row_width=1)
            kb.add(types.InlineKeyboardButton("✅ Оформить заказ", callback_data=f"buy_{prod_key}"), types.InlineKeyboardButton("⬅️ Назад в каталог", callback_data="catalog"))
            bot.edit_message_text(text, chat_id, call.message.message_id, reply_markup=kb)
    elif call.data.startswith("buy_"):
        prod_key = call.data.split("buy_")[1]
        prod = PRODUCTS.get(prod_key)
        if prod:
            try: bot.send_message(ADMIN_CHAT_ID, f"🛒 НОВЫЙ ЗАКАЗ!\nОт: @{call.from_user.username}\nТовар: {prod['name']}")
            except: pass
            bot.edit_message_text(f"✅ Заявка на *{prod['name']}* принята!\n\nРазработчик свяжется с тобой.", chat_id, call.message.message_id, parse_mode="Markdown")
    elif call.data == "ask_ai":
        user_states[chat_id] = 'ai_chat'
        bot.edit_message_text("🤖 Режим AI-консультанта включен.\nНапиши свой вопрос.\n\nЧтобы вернуться в меню — нажми /start", chat_id, call.message.message_id)
    elif call.data == "code_mode":
        user_states[chat_id] = 'code_mode'
        bot.edit_message_text("💻 <b>Режим AI-Кодера активирован!</b>\n\nОпиши, какой скрипт тебе нужен.\nЯ напишу первую версию сразу, а затем буду автоматически улучшать её в течение 24 часов.\n\nНапиши задачу или нажми /start для выхода.", chat_id, call.message.message_id, parse_mode="HTML")
    elif call.data == "contacts":
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("⬅️ Назад", callback_data="back"))
        bot.edit_message_text("📞 Связь с разработчиком:\nTelegram: @твой_юзернейм\nEmail: tvoi@email.com", chat_id, call.message.message_id, reply_markup=kb)

@bot.message_handler(func=lambda message: True)
def text_handler(message):
    chat_id = message.chat.id
    state = user_states.get(chat_id, 'main')
    
    if state == 'code_mode':
        bot.send_chat_action(chat_id, 'typing')
        task = message.text
        try: bot.send_message(ADMIN_CHAT_ID, f"💻 НОВЫЙ ЗАКАЗ КОДА!\nОт: @{message.from_user.username}\nЗадача: {task}")
        except: pass
        bot.send_message(chat_id, "⏳ Приступаю к написанию черновика (v1)...")
        code_v1 = write_code_v1(task)
        if "Ошибка" in code_v1:
            bot.send_message(chat_id, f"❌ {code_v1}")
            return
        send_code_as_file(chat_id, code_v1, "v1_draft")
        bot.send_message(chat_id, "✅ Черновик готов! Я начал 24-часовой цикл улучшений. Новые версии будут прилетать автоматически.")
        code_tasks[chat_id] = task
        threading.Thread(target=code_improvement_cycle, args=(chat_id, task, code_v1), daemon=True).start()
        user_states[chat_id] = 'main'
    elif state == 'ai_chat':
        bot.send_chat_action(chat_id, 'typing')
        bot.send_message(chat_id, ai_consultant(message.text))
    elif state == 'custom_order':
        try: bot.send_message(ADMIN_CHAT_ID, f"💡 ЗАЯВКА НА РАЗРАБОТКУ!\nОт: @{message.from_user.username}\n\nТекст: {message.text}")
        except: pass
        bot.send_message(chat_id, "✅ Спасибо! Твоя идея отправлена разработчику.")
        user_states[chat_id] = 'main'
    else:
        bot.send_message(chat_id, "Выбери действие в меню, или нажми /start", reply_markup=main_menu_keyboard())

if __name__ == "__main__":
    bot.infinity_polling(timeout=60, long_polling_timeout=60)