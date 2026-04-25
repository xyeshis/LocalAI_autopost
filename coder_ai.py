import ollama
import os
from config import MODEL_NAME, OLLAMA_URL

os.environ['NO_PROXY'] = 'localhost,127.0.0.1'
os.environ['no_proxy'] = 'localhost,127.0.0.1'

def write_code_v1(task_description):
    system_prompt = (
        "Ты — Senior Python Developer. Твоя задача — написать рабочий скрипт по описанию пользователя. "
        "Пиши чистый, модульный код. Обязательно добавляй блоки try/except для обработки ошибок. "
        "Используй современные библиотеки. В начале кода добавь комментарии с инструкцией по установке зависимостей (pip install ...). "
        "Выводи ТОЛЬКО код внутри блока ```python ... ```. Без лишних разговоров."
    )
    try:
        client = ollama.Client(host=OLLAMA_URL)
        response = client.chat(
            model=MODEL_NAME,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': f"Напиши код для: {task_description}"}
            ],
            options={"temperature": 0.2}
        )
        return response['message']['content']
    except Exception as e:
        return f"Ошибка генерации: {e}"

def improve_code(task_description, old_code):
    system_prompt = (
        "Ты — Lead Python DevOps и эксперт по безопасности. Тебе предоставили код и задачу. "
        "Твоя работа найти: \n"
        "1. Уязвимости (инъекции, утечки памяти, небезопасные запросы).\n"
        "2. Отсутствие обработки ошибок (где код может упасть?).\n"
        "3. Возможности оптимизации (сделать быстрее/меньше).\n"
        "Перепиши код, исправив все найденные проблемы. Добавь логирование (logging). "
        "Выведи ТОЛЬКО улучшенный код внутри блока ```python ... ```. Без лишних разговоров."
    )
    try:
        client = ollama.Client(host=OLLAMA_URL)
        response = client.chat(
            model=MODEL_NAME,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': f"ЗАДАЧА: {task_description}\n\nТЕКУЩИЙ КОД:\n{old_code}"}
            ],
            options={"temperature": 0.1}
        )
        return response['message']['content']
    except Exception as e:
        return f"Ошибка улучшения: {e}"