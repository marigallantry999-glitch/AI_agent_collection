import os
import time
from agents.collector import collect_data
from agents.pdf_parser import extract_text_from_pdf
from agents.analyst import analyze_text
from agents.researcher import research_weaknesses
from agents.solution_finder import find_solutions
from agents.critic import criticize_plan
from agents.gap_finder import find_gaps
from agents.strategist import generate_strategy
from agents.html_generator import generate_reports

def normalize_list_items(items: list) -> list:
    """
    Нормализует список пунктов для шаблонов.
    Если в пункте нет '–', разбивает строку на заголовок и описание.
    """
    normalized = []
    for item in items:
        if not item or not isinstance(item, str):
            continue
        
        # Если есть тире — оставляем как есть
        if '–' in item or '-' in item:
            normalized.append(item)
        else:
            # Если нет тире — искусственно разбиваем
            if len(item) > 50:
                # Берем первые 50 символов как заголовок
                keyword = item[:50].strip()
                desc = item[50:].strip()
                if desc:
                    normalized.append(f"{keyword} – {desc}")
                else:
                    normalized.append(item)
            else:
                # Если короткая строка — просто добавляем
                normalized.append(item)
    
    return normalized

def run_analysis(urls: list, file_paths: list = None, extra_texts: list = None, project_name: str = None) -> dict:
    """
    Главная функция оркестрации анализа конкурентов.
    Больше не принимает параметр style!
    
    Args:
        urls: список URL для анализа
        file_paths: список путей к файлам (PDF, TXT)
        extra_texts: список дополнительных текстов
        project_name: название проекта (отображается в шапке отчётов)
    
    Returns:
        dict: словарь с отчётами и промежуточными данными
    """
    start_time = time.time()
    print("🚀 Запуск анализа...")
    print("=" * 60)
    
    all_texts = []
    pages_count = 0
    errors = []

    # ---------- 1. Сбор данных с сайтов ----------
    if urls:
        print(f"📌 Обработка {len(urls)} URL...")
        for url in urls:
            print(f"🌐 Анализ сайта: {url}")
            try:
                collected = collect_data(url, max_pages=50)
                if "error" not in collected:
                    all_texts.append(f"=== САЙТ: {url} ===\n{collected['text']}")
                    pages_count += collected.get("pages_analyzed", 0)
                    print(f"   ✅ Собрано {collected.get('pages_analyzed', 0)} страниц")
                else:
                    error_msg = f"Ошибка сбора {url}: {collected['error']}"
                    errors.append(error_msg)
                    print(f"   ❌ {error_msg}")
            except Exception as e:
                error_msg = f"Исключение при сборе {url}: {str(e)}"
                errors.append(error_msg)
                print(f"   ❌ {error_msg}")

    # ---------- 2. Обработка файлов ----------
    if file_paths:
        print(f"\n📌 Обработка {len(file_paths)} файлов...")
        for file_path in file_paths:
            print(f"📄 Обработка файла: {os.path.basename(file_path)}")
            try:
                if not os.path.exists(file_path):
                    raise FileNotFoundError(f"Файл не найден: {file_path}")
                
                if file_path.lower().endswith('.pdf'):
                    text = extract_text_from_pdf(file_path)
                else:
                    for encoding in ['utf-8', 'cp1251', 'latin-1']:
                        try:
                            with open(file_path, 'r', encoding=encoding) as f:
                                text = f.read()
                            break
                        except UnicodeDecodeError:
                            continue
                    else:
                        raise UnicodeDecodeError(f"Не удалось прочитать файл в кодировках utf-8, cp1251, latin-1")
                
                if text.strip():
                    all_texts.append(f"=== ФАЙЛ: {os.path.basename(file_path)} ===\n{text}")
                    pages_count += 1
                    print(f"   ✅ Извлечено {len(text)} символов")
                else:
                    error_msg = f"Файл {os.path.basename(file_path)} пуст или не содержит текста"
                    errors.append(error_msg)
                    print(f"   ⚠️ {error_msg}")
                    
            except Exception as e:
                error_msg = f"Ошибка обработки {os.path.basename(file_path)}: {str(e)}"
                errors.append(error_msg)
                print(f"   ❌ {error_msg}")

    # ---------- 3. Дополнительные тексты ----------
    if extra_texts:
        print(f"\n📌 Обработка {len(extra_texts)} дополнительных текстов...")
        for i, txt in enumerate(extra_texts, 1):
            if txt.strip():
                all_texts.append(f"=== ТЕКСТ {i} ===\n{txt}")
                pages_count += 1
                print(f"   ✅ Текст {i} добавлен ({len(txt)} символов)")
            else:
                print(f"   ⚠️ Текст {i} пуст, пропущен")

    # ---------- 4. Проверка наличия данных ----------
    if not all_texts:
        error_msg = "Нет данных для анализа. Проверьте введённые URL, файлы или тексты."
        print(f"❌ {error_msg}")
        raise ValueError(error_msg)

    combined_text = "\n\n".join(all_texts)
    print(f"\n📊 Всего собрано данных: {len(combined_text)} символов, {pages_count} источников")
    
    if errors:
        print(f"\n⚠️ Было {len(errors)} ошибок, но анализ продолжается...")
        for err in errors[:3]:
            print(f"   - {err}")

    # ---------- 5. Анализ (Analyst) ----------
    print("\n🧠 Анализ текста...")
    try:
        analysis = analyze_text(combined_text)
        if "error" in analysis:
            raise Exception(f"Аналитик вернул ошибку: {analysis['error']}")
        print("   ✅ Анализ завершён")
    except Exception as e:
        print(f"   ❌ Ошибка аналитика: {e}")
        raise

    # Приводим strengths/weaknesses к спискам, если они строки
    strengths = analysis.get('strengths', [])
    weaknesses = analysis.get('weaknesses', [])
    if isinstance(strengths, str):
        strengths = [s.strip() for s in strengths.split('.') if s.strip()]
    if isinstance(weaknesses, str):
        weaknesses = [w.strip() for w in weaknesses.split('.') if w.strip()]
    
    # НОРМАЛИЗУЕМ списки для шаблонов (добавляем тире, если их нет)
    strengths = normalize_list_items(strengths)
    weaknesses = normalize_list_items(weaknesses)
    
    print(f"   ✅ Выявлено {len(strengths)} сильных и {len(weaknesses)} слабых сторон")

    # ---------- 6. Поиск gaps ----------
    print("\n🔎 Поиск несоответствий (gaps)...")
    try:
        gaps_text = find_gaps(analysis)
        # ЗАЩИТА ОТ ПУСТЫХ GAPS
        if not gaps_text or gaps_text.strip() == "":
            gaps_text = "✅ Несоответствий между обещаниями и реальностью не выявлено."
        print("   ✅ Gaps найдены")
    except Exception as e:
        gaps_text = f"⚠️ Ошибка при поиске gaps: {e}"
        print(f"   ⚠️ {gaps_text}")

    # ---------- 7. Исследование (Researcher) ----------
    print("\n🔍 Исследование слабостей в интернете...")
    try:
        research_results = research_weaknesses(weaknesses)
        print(f"   ✅ Исследовано {len(research_results)} слабостей")
    except Exception as e:
        research_results = {}
        print(f"   ⚠️ Ошибка исследования: {e}")

    # ---------- 8. Поиск решений (SolutionFinder) ----------
    print("\n💡 Генерация решений...")
    try:
        solutions_text = find_solutions(weaknesses, research_results)
        print("   ✅ Решения сгенерированы")
    except Exception as e:
        solutions_text = f"⚠️ Ошибка генерации решений: {e}"
        print(f"   ⚠️ {solutions_text}")

    # ---------- 9. Критика (Critic) ----------
    print("\n👿 Критика решений...")
    try:
        criticism_text = criticize_plan(solutions_text)
        print("   ✅ Критика завершена")
    except Exception as e:
        criticism_text = f"⚠️ Ошибка критики: {e}"
        print(f"   ⚠️ {criticism_text}")

    # ---------- 10. Стратегия (Strategist) ----------
    print("\n📈 Разработка стратегии...")
    try:
        strategy_text = generate_strategy(analysis, solutions_text, criticism_text)
        print("   ✅ Стратегия разработана")
    except Exception as e:
        strategy_text = f"⚠️ Ошибка генерации стратегии: {e}"
        print(f"   ⚠️ {strategy_text}")

    # ---------- 11. Подготовка данных для отчётов ----------
    combined_data = {
        "functionality": analysis.get("functionality", ""),
        "audience": analysis.get("audience", ""),
        "promises": analysis.get("promises", ""),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "gaps": gaps_text,
        "solutions": solutions_text,
        "criticism": criticism_text,
        "strategy": strategy_text,
        "pages_analyzed": pages_count,
        "text": combined_text
    }

    # ---------- 12. Генерация HTML-отчётов (ВСЕГДА 6 файлов) ----------
    print("\n📝 Генерация отчётов...")
    base_url = urls[0] if urls else "комбинированный анализ"
    try:
        report_files = generate_reports(
            base_url=base_url,
            data=combined_data,
            project_name=project_name
            # style больше не передаем!
        )
        print(f"   ✅ Сгенерировано {len(report_files)} отчётов")
        for f in report_files:
            print(f"      📄 {os.path.basename(f)}")
    except Exception as e:
        print(f"   ❌ Ошибка генерации отчётов: {e}")
        raise

    # ---------- 13. Итоги ----------
    elapsed = round(time.time() - start_time, 2)
    print("\n" + "=" * 60)
    print(f"✅ Анализ завершён за {elapsed} сек.")
    print(f"📊 Итоги:")
    print(f"   • Проанализировано страниц: {pages_count}")
    print(f"   • Выявлено сильных сторон: {len(strengths)}")
    print(f"   • Выявлено слабых сторон: {len(weaknesses)}")
    print(f"   • Сгенерировано отчётов: {len(report_files)} (3 темы × 2 стиля)")
    print("=" * 60)

    return {
        "reports": report_files,
        "analysis": analysis,
        "solutions": solutions_text,
        "criticism": criticism_text,
        "strategy": strategy_text,
        "gaps": gaps_text,
        "pages_analyzed": pages_count,
        "errors": errors
    }

# Для тестирования оркестратора отдельно
if __name__ == "__main__":
    print("🧪 Тестовый запуск оркестратора...")
    try:
        result = run_analysis(
            urls=["https://example.com"],
            file_paths=[],
            extra_texts=["Тестовый текст для анализа"],
            project_name="Тестовый проект"
            # style больше не передаем!
        )
        print("\n✅ Тест успешен!")
        print(f"📄 Отчёты: {result['reports']}")
    except Exception as e:
        print(f"\n❌ Тест провален: {e}")