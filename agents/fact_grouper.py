import json
import re
from .llm_client import LLMClient

def group_and_analyze_facts(facts: list) -> dict:
    """
    Группирует факты по категориям, находит противоречия.
    Возвращает:
    - groups: {category: [fact1, fact2, ...]}
    - contradictions: [{fact1, fact2, description}]
    - duplicates: [fact1, fact2] (одинаковые факты)
    """
    if not facts:
        return {"groups": {}, "contradictions": [], "duplicates": []}
    
    client = LLMClient()
    system_prompt = """Ты - анализатор структуры данных.
    Сгруппируй факты по категориям, найди противоречия и дубликаты.
    Верни JSON с полями:
    - groups: объект {category: [тексты фактов]}
    - contradictions: массив {fact1, fact2, description}
    - duplicates: массив [тексты фактов]
    
    Ответ должен быть ТОЛЬКО JSON без пояснений.
    """
    user_prompt = f"Проанализируй эти факты:\n\n{json.dumps(facts, ensure_ascii=False, indent=2)}"
    
    try:
        response = client.ask(system_prompt, user_prompt, max_tokens=4000)
        
        # Пытаемся извлечь JSON
        json_match = re.search(r'```json\s*(\{.*?\})\s*```', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(1))
        
        start = response.find('{')
        end = response.rfind('}') + 1
        if start != -1 and end != 0:
            return json.loads(response[start:end])
        
        return {"groups": {}, "contradictions": [], "duplicates": []}
    except Exception as e:
        print(f"   ⚠️ Ошибка группировки фактов: {e}")
        return {"groups": {}, "contradictions": [], "duplicates": []}