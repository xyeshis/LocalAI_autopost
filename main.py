import time
import random
import requests
import os
import json
import re
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from tools import search_internet
from core import generate_it_post
from config import (
    SEARCH_QUERIES, TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID, 
    POST_INTERVAL, TELEGRAM_API_MIRRORS, MODEL_NAME, PROXY_URL, USE_PROXY
)

console = Console()

MEMORY_FILE = "post_memory.json"
MEMORY_LIMIT = 20 

def print_banner():
    banner_text = """
    ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
    ┃  █████╗ ███╗   ██╗ ██████╗ ███████╗██╗          ┃
    ┃ ██╔══██╗████╗  ██║██╔════╝ ██╔════╝██║          ┃
    ┃ ███████║██╔██╗ ██║██║  ███╗█████╗  ██║          ┃
    ┃ ██╔══██║██║╚██╗██║██║   ██║██╔══╝  ██║          ┃
    ┃ ██║  ██║██║ ╚████║╚██████╔╝███████╗███████╗     ┃
    ┃ ╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝ ╚══════╝╚══════╝     ┃
    ┃           AI AGENT @ai_agent_angel               ┃
    ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
    """
    console.print(Panel(Text(banner_text, style="bold cyan"), border_style="bright_blue"))

def ensure_sandbox():
    if not os.path.exists('sandbox'):
        os.makedirs('sandbox')

def save_post_to_file(content):
    ensure_sandbox()
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = f"sandbox/post_{timestamp}.txt"
    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        with open("sandbox/all_posts_history.md", "a", encoding="utf-8") as f:
            f.write(f"\n---\n### Пост от {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n{content}\n\n")
        return filename
    except Exception as e:
        console.print(f"[bold red]❌ Ошибка записи: {e}[/bold red]")
        return None

def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except: return []
    return []

def save_memory(topic):
    memory = load_memory()
    memory.append(topic)
    if len(memory) > MEMORY_LIMIT:
        memory = memory[-MEMORY_LIMIT:]
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory, f, ensure_ascii=False, indent=2)
    except Exception as e:
        console.print(f"[bold red]Ошибка памяти: {e}[/bold red]")

def send_to_telegram(text, media_url=None):
    endpoints = ["https://api.telegram.org"] + [f"https://{m}" for m in TELEGRAM_API_MIRRORS]

    for url_base in endpoints:
        try:
            if media_url:
                is_video = any(media_url.lower().endswith(ext) for ext in ['.mp4', '.mov', '.avi', '.webm'])
                payload_media = {"chat_id": TELEGRAM_CHANNEL_ID, "parse_mode": "HTML"}
                if is_video:
                    url = f"{url_base}/bot{TELEGRAM_BOT_TOKEN}/sendVideo"
                    payload_media['video'] = media_url
                else:
                    url = f"{url_base}/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
                    payload_media['photo'] = media_url
                payload_media['caption'] = "🔥 Новая тема!"
                
                r = requests.post(url, json=payload_media, timeout=15)
                if r.status_code == 200:
                    text_url = f"{url_base}/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                    requests.post(text_url, json={"chat_id": TELEGRAM_CHANNEL_ID, "text": text, "parse_mode": "HTML"}, timeout=10)
                    return True
            else:
                url = f"{url_base}/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                payload = {"chat_id": TELEGRAM_CHANNEL_ID, "text": text, "parse_mode": "HTML"}
                r = requests.post(url, json=payload, timeout=15)
                
                if r.status_code == 200: return True
                
                if r.status_code == 400 and "parse entities" in r.text:
                    console.print("[bold yellow]⚠️ Кривой HTML, очищаю теги...[/bold yellow]")
                    clean_text = re.sub(r'<[^>]+>', '', text)
                    payload_fallback = {"chat_id": TELEGRAM_CHANNEL_ID, "text": clean_text}
                    r2 = requests.post(url, json=payload_fallback, timeout=15)
                    if r2.status_code == 200: return True
        except:
            continue
    return False

def job():
    ensure_sandbox()
    query = random.choice(SEARCH_QUERIES)
    
    with console.status("[bold yellow]Анализ инфополя...", spinner="dots"):
        results = search_internet(query)
    
    if not results:
        console.print("[bold red]❌ RSS-ленты пусты.[/bold red]")
        return

    table = Table(title="ВХОДЯЩИЙ ТРАФИК", title_style="bold magenta")
    table.add_column("ID", width=3)
    table.add_column("ЗАГОЛОВОК")
    table.add_column("МЕДИА", width=6)
    
    post_media = None
    for idx, res in enumerate(results, 1):
        has_media = "📸" if res.get('media') else "—"
        table.add_row(str(idx), res['title'][:70], has_media)
        if not post_media and res.get('media'):
            post_media = res['media']
    console.print(table)

    memory = load_memory()
    if memory:
        console.print(f"[dim]🧠 Агент помнит {len(memory)} прошлых тем. Избегает повторов.[/dim]")

    with console.status(f"[bold green]{MODEL_NAME} думает и пишет...", spinner="dots"):
        post_content = generate_it_post(results, memory)
    
    if post_content:
        if "Ошибка Ollama" in post_content:
            console.print(f"[bold red]❌ ОШИБКА НЕЙРОСЕТИ: {post_content}[/bold red]")
            return
            
        console.print(Panel(post_content, title="[bold cyan]ГОТОВЫЙ КОНТЕНТ[/bold cyan]", border_style="bright_green"))
        
        if post_media:
            console.print(f"[bold yellow]🖼 МЕДИА НАЙДЕНО:[/bold yellow] [white]{post_media[:80]}...[/white]")
        
        saved_path = save_post_to_file(post_content)
        if saved_path:
            console.print(f"[bold yellow]💾 ФАЙЛ СОЗДАН:[/bold yellow] [white]{saved_path}[/white]")
        
        with console.status("[bold blue]Прорыв через прокси...", spinner="dots"):
            if send_to_telegram(post_content, media_url=post_media):
                console.print("[bold green]✅ ОПУБЛИКОВАНО: Пост (с медиа) в канале![/bold green]")
                topic_snippet = post_content[:100].replace('\n', ' ')
                save_memory(topic_snippet)
                console.print("[dim]🧠 Тема сохранена в память.[/dim]")
            else:
                console.print("[bold red]⚠️ ОШИБКА СВЯЗИ: ТГ недоступен, но файл в sandbox.[/bold red]")
    else:
        console.print("[bold red]❌ Нейронка промолчала.[/bold red]")

if __name__ == "__main__":
    os.system('cls' if os.name == 'nt' else 'clear')
    print_banner()
    console.print(f"[cyan]ПРОКСИ:[/cyan]    [bold white]Отключен (Используется TUN/Clash)[/bold white]")
    console.print(f"[cyan]КАНАЛ:[/cyan]     [bold white]{TELEGRAM_CHANNEL_ID}[/bold white]\n")
    
    while True:
        try:
            job()
        except Exception as e:
            console.print(f"[bold red]💥 СБОЙ:[/bold red] {e}")
        
        console.print(f"\n[dim]💤 Сон {POST_INTERVAL//60} мин...[/dim]")
        time.sleep(POST_INTERVAL)