import json
import re
from .llm_client import LLMClient

def extract_facts(block: str) -> list:
    """
    Извлекает факты из текстового блока.
    Каждый факт - это словарь с полями:
    - text: текст факта
    - category: категория
    - confidence: уверенность (0-1)
    """
    client = LLMClient()
    system_prompt = """Ты - анализатор фактов. Извлеки все факты из текста.
    Каждый факт должен быть отдельным пунктом.
    Верни JSON массив с полями:
    - text: текст факта
    - category: одна из [functionality, audience, promises, strengths, weaknesses, security, structure, solutions, criticism, strategy]
    - confidence: число от 0 до 1 (насколько ты уверен в этом факте)
    
    Ответ должен быть ТОЛЬКО JSON массивом без пояснений.
    """
    user_prompt = f"Извлеки факты из этого текста:\n\n{block}"
    
    try:
        response = client.ask(system_prompt, user_prompt, max_tokens=4000)
        
        # Пытаемся извлечь JSON
        json_match = re.search(r'```json\s*(\[.*?\])\s*```', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(1))
        
        start = response.find('[')
        end = response.rfind(']') + 1
        if start != -1 and end != 0:
            return json.loads(response[start:end])
        
        return []
    except Exception as e:
        print(f"   ⚠️ Ошибка извлечения фактов: {e}")
        return []