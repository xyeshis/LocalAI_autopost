MODEL_NAME = "my-Agent"
OLLAMA_URL = "http://localhost:11434"

TELEGRAM_BOT_TOKEN = "ВСТАВЬ_ТОКЕН_БОТА_АВТОПОСТЕРА"
TELEGRAM_CHANNEL_ID = "@ai_agent_angel"

USE_PROXY = False
PROXY_URL = "socks5h://127.0.0.1:1080" 

TELEGRAM_API_MIRRORS = ["api.tgproxy.xyz", "tgproxy.me", "api.pwrtelegram.xyz"]

POST_INTERVAL = 2 * 3600 

SEARCH_QUERIES = [
    "новости ИИ 2026",
    "it news hardware",
    "кибербезопасность сегодня",
    "новинки геймдева",
    "скидки и раздачи стим",
    "обход блокировок DPI",
    "VLESS Reality настройки"
]

SALES_BOT_TOKEN = "ВСТАВЬ_ТОКЕН_БОТА_ПРОДАВЦА"
ADMIN_CHAT_ID = 123456789

PRODUCTS = {
    "parser": {
        "name": "🔧 Парсер сайтов",
        "desc": "Собирает данные (товары, цены, контакты) с любых сайтов в Excel/CSV.",
        "price": "2 500 ₽",
        "delivery": "Готовый .py скрипт + инструкция за 5 минут"
    },
    "tg_bot": {
        "name": "🤖 Telegram-бот под ключ",
        "desc": "Бот любой сложности: магазин, техподдержка, игра, кошелек.",
        "price": "от 5 000 ₽",
        "delivery": "Разработка за 1-3 дня. Хостинг в подарок на 1 месяц."
    },
    "automation": {
        "name": "⚙️ Автоматизация рутины",
        "desc": "Скрипт, который сам сортирует файлы, отправляет отчеты, работает с таблицами.",
        "price": "3 000 ₽",
        "delivery": "Анализ задачи + готовый скрипт за 24 часа."
    }
}