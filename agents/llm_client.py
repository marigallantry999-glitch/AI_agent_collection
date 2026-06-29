
import os
import requests
from dotenv import load_dotenv
import time
import logging

load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class LLMClient:
    def __init__(self):
        # Загружаем 3 ключа из .env
        self.api_keys = [
            os.getenv("OPENROUTER_API_KEY_1"),
            os.getenv("OPENROUTER_API_KEY_2"),
            os.getenv("OPENROUTER_API_KEY_3")
        ]
        
        # Проверяем, что все ключи загружены
        valid_keys = [k for k in self.api_keys if k]
        if not valid_keys:
            raise ValueError("Ни один OPENROUTER_API_KEY не найден в .env. Добавьте OPENROUTER_API_KEY_1, _2, _3")
        
        self.api_keys = valid_keys
        logger.info(f"✅ Загружено {len(self.api_keys)} API ключей")
        
        # Жесткий список РАБОТАЮЩИХ бесплатных моделей (из твоего теста)
        self.models = [
            "cohere/north-mini-code:free",
            "google/gemma-4-26b-a4b-it:free",
            "google/gemma-4-31b-it:free",
            "liquid/lfm-2.5-1.2b-instruct:free",
            "nvidia/nemotron-3-nano-30b-a3b:free",
            "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
            "nvidia/nemotron-3-super-120b-a12b:free",
            "nvidia/nemotron-3-ultra-550b-a55b:free",
            "nvidia/nemotron-nano-12b-v2-vl:free",
            "nvidia/nemotron-nano-9b-v2:free",
            "openai/gpt-oss-20b:free",
            "openrouter/free",
            "openrouter/owl-alpha",
            "poolside/laguna-m.1:free"
        ]
        
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        
        # Кэш для успешной пары (ключ, модель)
        self._last_success = None
        self._key_index = 0  # Для round-robin между ключами
        
        logger.info(f"✅ Загружено {len(self.models)} моделей")

    def ask(self, system_prompt: str, user_prompt: str, max_tokens: int = 8000) -> str:
        """
        Отправляет запрос к LLM с:
        - 3 ключами (перебор)
        - 14 моделями (перебор)
        - Таймаут 5 секунд на каждый запрос
        - Кэшированием успешной пары
        """
        last_error = None
        
        # 1. Сначала пробуем последнюю успешную пару (если есть)
        if self._last_success:
            key, model = self._last_success
            try:
                logger.info(f"🚀 Пробую кэшированную пару: ключ {self.api_keys.index(key) + 1}, модель {model}")
                response = self._make_request(key, model, system_prompt, user_prompt, max_tokens)
                logger.info(f"✅ Успешно (кэш)! Модель: {model}")
                return response
            except Exception as e:
                logger.warning(f"⚠️ Кэш упал: {e}. Переключаюсь на полный перебор...")
                self._last_success = None  # Сбрасываем кэш
        
        # 2. Полный перебор (ключи → модели)
        for key_idx, api_key in enumerate(self.api_keys, 1):
            for model in self.models:
                try:
                    logger.info(f"🔄 Попытка: ключ {key_idx}, модель {model}")
                    response = self._make_request(api_key, model, system_prompt, user_prompt, max_tokens)
                    
                    # Сохраняем успешную пару
                    self._last_success = (api_key, model)
                    logger.info(f"✅ Успешно! Ключ {key_idx}, модель {model}")
                    return response
                    
                except requests.exceptions.Timeout:
                    logger.warning(f"⏰ Таймаут 5 сек: ключ {key_idx}, модель {model}")
                    continue
                except Exception as e:
                    logger.warning(f"❌ Ошибка: ключ {key_idx}, модель {model} - {str(e)[:100]}")
                    continue
            
            # Небольшая пауза между ключами, чтобы не банить
            time.sleep(0.5)
        
        # Если все модели на всех ключах упали
        raise Exception(f"❌ Все модели и ключи недоступны. Последняя ошибка: {last_error}")

    def _make_request(self, api_key: str, model: str, system_prompt: str, user_prompt: str, max_tokens: int) -> str:
        """
        Выполняет один запрос к OpenRouter с таймаутом 5 секунд
        """
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "Competitor Agent"
        }
        
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.7,
            "max_tokens": max_tokens,
        }
        
        # Таймаут 5 секунд!
        response = requests.post(
            self.base_url,
            headers=headers,
            json=data,
            timeout=5  # <-- ЖЕСТКИЙ ТАЙМАУТ
        )
        
        response.raise_for_status()
        result = response.json()
        
        # Проверяем, что ответ не пустой
        content = result['choices'][0]['message']['content']
        if not content or content.strip() == "":
            raise ValueError("LLM вернул пустой ответ")
        
        return content