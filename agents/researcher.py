import requests
from bs4 import BeautifulSoup

def search_internet(query: str) -> str:
    """
    Ищет в интернете через DuckDuckGo.
    Не требует API-ключей!
    """
    try:
        return search_duckduckgo(query)
    except Exception as e:
        print(f"   ⚠️ DuckDuckGo ошибка: {e}")
        return "⚠️ Поиск временно недоступен. Попробуйте позже."

def search_duckduckgo(query: str) -> str:
    """Поиск через DuckDuckGo (парсинг HTML)"""
    url = f"https://html.duckduckgo.com/html/?q={query}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        results = []
        for result in soup.select('.result')[:5]:
            title_elem = result.select_one('.result__title')
            snippet_elem = result.select_one('.result__snippet')
            
            if title_elem and snippet_elem:
                title = title_elem.text.strip()
                snippet = snippet_elem.text.strip()
                
                # Пытаемся извлечь ссылку
                link_elem = title_elem.select_one('a')
                link = link_elem.get('href', '') if link_elem else ''
                
                results.append(f"🔗 {title}\n📝 {snippet}\n🔗 {link}\n")
        
        return "\n".join(results) if results else "Ничего не найдено."
        
    except Exception as e:
        print(f"   ⚠️ DuckDuckGo ошибка: {e}")
        return "⚠️ Поиск временно недоступен."

def research_weaknesses(weaknesses: list) -> dict:
    """
    Для каждой слабости выполняет поиск в интернете.
    """
    results = {}
    for weakness in weaknesses:
        if not weakness or weakness == "не указано":
            continue
        
        # Формируем умный запрос
        query = f"как решить проблему {weakness} лучшие практики"
        print(f"🔍 Ищу в интернете: {query[:100]}...")
        
        search_result = search_internet(query)
        results[weakness] = search_result if search_result else "Не найдено релевантной информации."
    
    return results