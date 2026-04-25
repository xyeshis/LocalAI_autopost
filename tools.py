import feedparser
import random
import warnings
from ddgs import DDGS 

warnings.filterwarnings("ignore")

RSS_FEEDS = [
    "https://habr.com/ru/rss/articles/top/daily/?fl=ru",
    "https://3dnews.ru/news/rss/",
    "https://www.ferra.ru/exports/rss.xml",
    "https://www.ixbt.com/export/news.rss",
    "https://overclockers.ru/rss/all",
    "https://techcrunch.com/feed/",
    "https://www.bleepingcomputer.com/feed/",
    "https://feeds.feedburner.com/TheHackersNews",
    "https://krebsonsecurity.com/feed/",
    "https://www.reddit.com/r/cybersecurity/.rss",
    "https://www.reddit.com/r/privacytoolsIO/.rss",
    "https://www.reddit.com/r/hacking/.rss"
]

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"

def search_internet(query, max_results=5):
    results = []
    
    try:
        feed_url = random.choice(RSS_FEEDS)
        feed = feedparser.parse(feed_url, agent=USER_AGENT)
        
        if feed.entries:
            for entry in feed.entries[:max_results]:
                media_url = None
                if hasattr(entry, 'media_content'):
                    for m in entry.media_content:
                        m_type = m.get('type', '')
                        if 'image' in m_type or 'video' in m_type:
                            media_url = m.get('url')
                            break
                if not media_url and hasattr(entry, 'enclosures'):
                    for e in entry.enclosures:
                        e_type = e.get('type', '')
                        if 'image' in e_type or 'video' in e_type:
                            media_url = e.get('href')
                            break

                results.append({
                    'title': entry.title,
                    'body': entry.summary if 'summary' in entry else entry.title,
                    'href': entry.link,
                    'media': media_url
                })
            if results: 
                return results
        else:
            print("RSS: Лента пришла, но она пуста или заблокирована.")
    except Exception as e:
        print(f"RSS ОШИБКА: {e}")

    try:
        with DDGS() as ddgs:
            search_gen = ddgs.text(query, max_results=max_results)
            for r in search_gen:
                results.append({'title': r['title'], 'body': r['body'], 'href': r['href'], 'media': None})
    except Exception as e:
        print(f"DDGS ОШИБКА: {e}")
        
    return results