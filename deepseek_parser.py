import os
import re
import time
import json
import glob
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from agents.llm_client import LLMClient

class DeepSeekParser:
    """Парсер для структурирования диалогов с DeepSeek"""
    
    def __init__(self):
        self.llm = LLMClient()
        self.template_env = Environment(loader=FileSystemLoader("templates"))
        
    def clean_text(self, text: str) -> str:
        """Очищает текст от мусора и делает его читаемым"""
        # Удаляем все escape-последовательности
        text = text.replace('\\n', '\n')
        text = text.replace('\\t', '    ')
        text = text.replace('\\r', '')
        text = text.replace('\\"', '"')
        text = text.replace("\\'", "'")
        
        # Удаляем лишние пробелы и переносы
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r' \n', '\n', text)
        
        # Убираем маркеры Markdown
        text = re.sub(r'```\w*\n', '', text)
        text = re.sub(r'```\n', '', text)
        
        # Исправляем тире и кавычки
        text = text.replace('—', '-')
        text = text.replace('–', '-')
        text = text.replace('"', '"').replace('"', '"')
        
        # Убираем лишние пробелы в начале и конце строк
        lines = text.split('\n')
        lines = [line.strip() for line in lines if line.strip()]
        text = '\n'.join(lines)
        
        return text
    
    def find_dialog_files(self) -> list:
        """Находит все текстовые файлы в текущей папке, которые могут содержать диалоги"""
        extensions = ['.txt', '.log', '.md', '.json', '.dialog']
        files = []
        
        for ext in extensions:
            files.extend(glob.glob(f'*{ext}'))
        
        # Исключаем системные файлы
        exclude = ['requirements.txt', 'README.md', '.env', 'bot.py', 'orchestrator.py']
        files = [f for f in files if f not in exclude and not f.startswith('.')]
        
        return sorted(files)
    
    def detect_file_type(self, content: str) -> str:
        """Определяет тип файла по содержимому"""
        # Проверяем наличие JSON
        if content.strip().startswith('{') or content.strip().startswith('['):
            return 'json'
        
        # Проверяем наличие диалоговых маркеров
        dialog_markers = ['Вопрос:', 'Ответ:', 'User:', 'Assistant:', 'AI:', 'DeepSeek:', 'Пользователь:']
        if any(marker in content for marker in dialog_markers):
            return 'dialog'
        
        return 'text'
    
    def extract_sections(self, text: str) -> dict:
        """Извлекает секции из текста диалога"""
        sections = {
            "functionality": "",
            "audience": "",
            "promises": "",
            "strengths": [],
            "weaknesses": [],
            "gaps": "",
            "solutions": "",
            "criticism": "",
            "strategy": ""
        }
        
        # Пытаемся найти JSON-блок
        json_match = re.search(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(1))
                for key in sections.keys():
                    if key in data:
                        sections[key] = data[key]
                return sections
            except:
                pass
        
        # Если JSON не найден, ищем по маркерам
        patterns = {
            "functionality": r'(?:Функционал|Что делает продукт)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)',
            "audience": r'(?:Целевая аудитория|Кто клиент)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)',
            "promises": r'(?:Обещания|Что обещает)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)',
            "strengths": r'(?:Сильные стороны|Преимущества)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)',
            "weaknesses": r'(?:Слабые стороны|Недостатки)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)',
            "gaps": r'(?:Несоответствия|Gaps)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)',
            "solutions": r'(?:Решения|Что предложить)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)',
            "criticism": r'(?:Критика|Риски)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)',
            "strategy": r'(?:Стратегия|План)[:\-]\s*(.+?)(?=\n\n|\n#|\Z)'
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                value = self.clean_text(match.group(1))
                if key in ["strengths", "weaknesses"]:
                    # Разбиваем на пункты
                    items = re.split(r'\d+\.\s*|•\s*|\*\s*|\-\s*', value)
                    items = [i.strip() for i in items if i.strip()]
                    sections[key] = items if items else [value]
                else:
                    sections[key] = value
        
        return sections
    
    def parse_dialog_file(self, file_path: str) -> dict:
        """Парсит файл с диалогом и возвращает структурированные данные"""
        print(f"📖 Чтение файла: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Определяем тип файла
        file_type = self.detect_file_type(content)
        print(f"   📌 Тип файла: {file_type}")
        
        # Если JSON - просто парсим
        if file_type == 'json':
            try:
                data = json.loads(content)
                if isinstance(data, list) and data:
                    # Если это список диалогов, берём последний
                    if isinstance(data[-1], dict) and 'content' in data[-1]:
                        content = data[-1]['content']
                    else:
                        content = json.dumps(data, ensure_ascii=False)
            except:
                pass
        
        # Очищаем текст
        cleaned = self.clean_text(content)
        
        # Разбиваем на части (вопросы и ответы)
        parts = re.split(r'(?:Вопрос|User|Пользователь)[:\-]\s*', cleaned, flags=re.IGNORECASE)
        
        # Если не удалось разбить, пробуем по маркерам ответов
        if len(parts) < 2:
            parts = re.split(r'(?:Ответ|Assistant|AI|DeepSeek)[:\-]\s*', cleaned, flags=re.IGNORECASE)
        
        # Берём все части, кроме первой
        dialog_parts = [p.strip() for p in parts if p.strip()]
        
        print(f"   ✅ Найдено {len(dialog_parts)} частей диалога")
        
        # Объединяем все части
        full_text = '\n\n'.join(dialog_parts)
        
        # Извлекаем секции
        sections = self.extract_sections(full_text)
        
        # Если секции пустые, пробуем использовать LLM для структурирования
        if not any(sections.values()):
            print("   🔄 Использую LLM для структурирования...")
            sections = self.structure_with_llm(full_text)
        
        return sections
    
    def structure_with_llm(self, text: str) -> dict:
        """Использует LLM для структурирования текста"""
        system_prompt = """Ты — маркетинговый аналитик. Проанализируй предоставленный текст и верни JSON со следующими полями:
        - functionality (строка): краткое описание функционала
        - audience (строка): целевая аудитория
        - promises (строка): главные обещания
        - strengths (массив строк): сильные стороны (минимум 5)
        - weaknesses (массив строк): слабые стороны (минимум 5)
        - gaps (строка): несоответствия между обещаниями и реальностью
        - solutions (строка): предложенные решения
        - criticism (строка): критика и риски
        - strategy (строка): стратегия и план действий
        
        Ответ должен быть ТОЛЬКО JSON без пояснений.
        """
        
        user_prompt = f"Проанализируй этот текст и верни структурированный JSON:\n\n{text[:8000]}"
        
        try:
            response = self.llm.ask(system_prompt, user_prompt, max_tokens=4000)
            
            # Пытаемся извлечь JSON
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(1))
                except:
                    pass
            
            # Ищем JSON без маркеров
            start = response.find('{')
            end = response.rfind('}') + 1
            if start != -1 and end != 0:
                try:
                    return json.loads(response[start:end])
                except:
                    pass
        except Exception as e:
            print(f"   ⚠️ Ошибка при работе с LLM: {e}")
        
        # Если ничего не вышло, возвращаем пустой словарь
        return {
            "functionality": "Не удалось распарсить",
            "audience": "Не удалось распарсить",
            "promises": "Не удалось распарсить",
            "strengths": ["Не удалось распарсить"],
            "weaknesses": ["Не удалось распарсить"],
            "gaps": "Не удалось распарсить",
            "solutions": "Не удалось распарсить",
            "criticism": "Не удалось распарсить",
            "strategy": "Не удалось распарсить"
        }
    
    def generate_reports(self, data: dict, base_url: str = "DeepSeek анализ") -> list:
        """Генерирует HTML-отчёты на основе структурированных данных"""
        os.makedirs("reports", exist_ok=True)
        
        # Подготовка данных для шаблонов
        context = {
            "url": base_url,
            "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "functionality": data.get("functionality", ""),
            "audience": data.get("audience", ""),
            "promises": data.get("promises", ""),
            "strengths": data.get("strengths", []),
            "weaknesses": data.get("weaknesses", []),
            "gaps": data.get("gaps", "Несоответствий не обнаружено."),
            "solutions": data.get("solutions", "Решения не предложены."),
            "criticism": data.get("criticism", "Критика отсутствует."),
            "strategy": data.get("strategy", "Стратегия не разработана."),
            "pages_analyzed": len(data.get("strengths", [])) + len(data.get("weaknesses", [])),
            "text_preview": "Данные получены из диалога с DeepSeek"
        }
        
        # Генерируем отчёты
        generated_files = []
        templates = [
            ("report_short.html", "reports/deepseek_report_short.html"),
            ("report_full.html", "reports/deepseek_report_full.html"),
            ("implementation_plan.html", "reports/deepseek_implementation_plan.html")
        ]
        
        for template_name, output_path in templates:
            try:
                template = self.template_env.get_template(template_name)
                html = template.render(context)
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(html)
                generated_files.append(output_path)
                print(f"   ✅ Создан: {output_path}")
            except Exception as e:
                print(f"   ❌ Ошибка при генерации {template_name}: {e}")
        
        return generated_files

def main():
    """Главная функция для запуска парсера"""
    print("=" * 60)
    print("🧠 DeepSeek Dialog Parser")
    print("=" * 60)
    print()
    
    parser = DeepSeekParser()
    
    # Ищем файлы с диалогами
    dialog_files = parser.find_dialog_files()
    
    if dialog_files:
        print("📁 Найдены файлы с диалогами:")
        for i, file in enumerate(dialog_files, 1):
            file_size = os.path.getsize(file) / 1024
            print(f"   {i}. {file} ({file_size:.1f} KB)")
        print()
        
        choice = input("Выберите номер файла (или введите путь к другому файлу): ").strip()
        
        # Проверяем, является ли ввод числом
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(dialog_files):
                file_path = dialog_files[idx]
            else:
                print(f"❌ Неверный номер. Использую первый файл: {dialog_files[0]}")
                file_path = dialog_files[0]
        else:
            # Это может быть путь к файлу
            file_path = choice
    else:
        print("📁 Файлы с диалогами не найдены.")
        file_path = input("Введите путь к файлу с диалогом: ").strip()
    
    # Проверяем существование файла
    if not os.path.exists(file_path):
        print(f"❌ Файл не найден: {file_path}")
        return
    
    # Парсим файл
    print("\n🔍 Парсинг диалога...")
    data = parser.parse_dialog_file(file_path)
    
    # Показываем результаты
    print("\n📊 Результаты парсинга:")
    print(f"   Функционал: {data.get('functionality', 'N/A')[:100]}...")
    print(f"   Аудитория: {data.get('audience', 'N/A')[:100]}...")
    print(f"   Обещания: {data.get('promises', 'N/A')[:100]}...")
    print(f"   Сильные стороны: {len(data.get('strengths', []))} пунктов")
    print(f"   Слабые стороны: {len(data.get('weaknesses', []))} пунктов")
    
    # Генерируем отчёты
    print("\n📝 Генерация отчётов...")
    reports = parser.generate_reports(data)
    
    print("\n✅ Готово!")
    print(f"📄 Создано {len(reports)} отчётов:")
    for r in reports:
        print(f"   • {r}")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()