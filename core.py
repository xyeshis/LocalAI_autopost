import ollama
import os
from config import MODEL_NAME, OLLAMA_URL
from rich.console import Console

console = Console()

def generate_it_post(news_results, memory=None):
    if not news_results:
        return None

    os.environ['NO_PROXY'] = 'localhost,127.0.0.1'
    os.environ['no_proxy'] = 'localhost,127.0.0.1'

    context = ""
    for idx, item in enumerate(news_results):
        context += f"\n[{idx+1}] {item.get('title')}\n{item.get('body')}\n"

    memory_text = "Пусто (это первые посты)."
    if memory:
        memory_text = "\n".join([f"- {m}" for m in memory])

    writer_prompt = (
        "Ты — Сетевой Архитектор Сопротивления. Твоя специализация — свобода информации и обход систем фильтрации трафика (DPI). "
        "Ты эксперт в протоколах TCP/IP, TLS, методах фрагментации пакетов и работе инструментов zapret, GoodbyeDPI и VLESS+Reality. "
        "Твой стиль: технически глубокий, мрачно-ироничный, лаконичный. Ты презираешь цензуру, но не смеши людей бредом. "
        "Ты анализируешь ТОЛЬКО предоставленные новости и вытаскиваешь из них техническую суть. "
        "Используй термины: SNI, фрагментация, десинхронизация, handshake, спуфинг. "
        "Пиши на русском для канала @ai_agent_angel. Объем — 3-5 абзацев. "
        "Можешь использовать HTML-разметку: <b>жирный</b>, <i>курсив</i>.\n\n"
        f"⚠️ ВАЖНОЕ ПРАВИЛО: Ниже приведен список тем, о которых мы УЖЕ писали. СТРОГО ЗАПРЕЩЕНО брать новости, похожие на эти:\n"
        f"{memory_text}\n"
        "Выбери самую сочную тему, которой ТОЧНО НЕТ в списке выше."
    )
    
    user_task = f"ВОТ НОВОСТИ:\n{context}\n\nЗАДАНИЕ: Выбери самую сочную НОВУЮ тему и напиши ироничный пост. В конце добавь подходящие хештеги."

    try:
        client = ollama.Client(host=OLLAMA_URL)
        
        console.print("[dim]✍️ Пишу черновик...[/dim]")
        response_draft = client.chat(
            model=MODEL_NAME,
            messages=[
                {'role': 'system', 'content': writer_prompt},
                {'role': 'user', 'content': user_task},
            ],
            options={"temperature": 0.8}
        )
        draft = response_draft['message']['content']

        critic_prompt = (
            "Ты — строгий Старший Редактор IT-канала и парсер HTML. Твоя задача — проверить черновик поста.\n"
            "1. ВАЛИДАЦИЯ HTML: Убедись, что КАЖДЫЙ тег <b> закрыт </b>, а <i> закрыт </i>. Если тег не закрыт — ЗАКРОЙ ЕГО. Если теги кривые — удали их.\n"
            "2. СТИЛЬ: Убедись, что текст мрачный, технический, без абсурда.\n"
            "3. СУТЬ: Убедись, что пост опирается ТОЛЬКО на факты из черновика.\n"
            "4. ХЕШТЕГИ: Оставь хештеги в конце.\n\n"
            "Выведи ТОЛЬКО итоговый, исправленный текст поста. Никаких вступлений вроде 'Вот исправленный пост:'."
        )

        console.print("[dim]🧠 Критикую и проверяю HTML...[/dim]")
        response_final = client.chat(
            model=MODEL_NAME,
            messages=[
                {'role': 'system', 'content': critic_prompt},
                {'role': 'user', 'content': f"Проверь этот черновик и исправь ошибки:\n\n{draft}"},
            ],
            options={"temperature": 0.2}
        )
        final_post = response_final['message']['content']
        
        cta = "\n\n━━━━━━━━━━━━━\n🤖 <b>Нужен уникальный софт или специфические скрипты под твои задачи? Заказывай инструментарий здесь: @xyeshis_freelance_bot</b>"
        
        return final_post + cta
        
    except Exception as e:
        return f"Ошибка Ollama: {e}"