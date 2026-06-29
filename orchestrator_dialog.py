import os
import time
from agents.text_splitter import split_into_blocks
from agents.fact_extractor import extract_facts
from agents.fact_grouper import group_and_analyze_facts
from agents.html_generator import generate_reports

def run_dialog_analysis(file_path: str, project_name: str = None) -> dict:
    """
    Анализ диалога с DeepSeek.
    Больше не принимает параметр style!
    
    Args:
        file_path: путь к файлу с диалогом
        project_name: название проекта (отображается в шапке отчётов)
    
    Returns:
        dict: словарь с отчётами и промежуточными данными
    """
    print("🚀 Запуск анализа диалога...")
    print("=" * 60)
    start_time = time.time()
    
    # 1. Читаем файл
    print(f"📖 Чтение файла: {file_path}")
    with open(file_path, 'r', encoding='utf-8') as f:
        dialog_text = f.read()
    print(f"   ✅ Прочитано {len(dialog_text)} символов")
    
    # 2. Разрезаем на смысловые блоки (без обрезания!)
    print("\n✂️ Нарезка на смысловые блоки...")
    blocks = split_into_blocks(dialog_text, max_chunk_size=10000)
    print(f"   ✅ Создано {len(blocks)} блоков")
    
    # 3. Извлекаем факты из каждого блока
    print("\n🔍 Извлечение фактов...")
    all_facts = []
    for i, block in enumerate(blocks, 1):
        print(f"   Блок {i}/{len(blocks)}...")
        facts = extract_facts(block)
        all_facts.extend(facts)
    print(f"   ✅ Извлечено {len(all_facts)} фактов")
    
    # 4. Группируем факты и ищем противоречия
    print("\n📊 Группировка фактов...")
    grouped = group_and_analyze_facts(all_facts)
    print(f"   ✅ Сгруппировано по {len(grouped.get('groups', {}))} категориям")
    print(f"   ⚠️ Найдено {len(grouped.get('contradictions', []))} противоречий")
    print(f"   🔄 Найдено {len(grouped.get('duplicates', []))} дубликатов")
    
    # 5. Подготавливаем данные для отчётов
    print("\n📝 Подготовка данных для отчётов...")
    report_data = {
        "functionality": "",
        "audience": "",
        "promises": "",
        "strengths": [],
        "weaknesses": [],
        "gaps": "",
        "solutions": "",
        "criticism": "",
        "strategy": "",
        "pages_analyzed": len(blocks),
        "text": dialog_text
    }
    
    # Заполняем данными из grouped
    groups = grouped.get('groups', {})
    for category, facts_texts in groups.items():
        text = '\n\n'.join([f for f in facts_texts])
        if category == 'functionality':
            report_data['functionality'] = text
        elif category == 'audience':
            report_data['audience'] = text
        elif category == 'promises':
            report_data['promises'] = text
        elif category == 'strengths':
            report_data['strengths'] = facts_texts
        elif category == 'weaknesses':
            report_data['weaknesses'] = facts_texts
        elif category == 'solutions':
            report_data['solutions'] = text
        elif category == 'criticism':
            report_data['criticism'] = text
        elif category == 'strategy':
            report_data['strategy'] = text
    
    # Добавляем gaps (противоречия)
    contradictions = grouped.get('contradictions', [])
    if contradictions:
        gaps_list = []
        for c in contradictions:
            gaps_list.append(f"**Противоречие:**\n- Факт 1: {c.get('fact1', '')}\n- Факт 2: {c.get('fact2', '')}\n- Описание: {c.get('description', '')}")
        report_data['gaps'] = '\n\n'.join(gaps_list)
    else:
        report_data['gaps'] = "✅ Противоречий не обнаружено."
    
    # НОРМАЛИЗУЕМ списки для шаблонов
    from orchestrator import normalize_list_items
    report_data['strengths'] = normalize_list_items(report_data['strengths'])
    report_data['weaknesses'] = normalize_list_items(report_data['weaknesses'])
    
    # 6. Генерируем отчёты (ВСЕГДА 6 файлов)
    print("\n📝 Генерация отчётов...")
    base_url = "DeepSeek анализ"
    reports = generate_reports(
        base_url=base_url,
        data=report_data,
        project_name=project_name
        # style больше не передаем!
    )
    
    elapsed = round(time.time() - start_time, 2)
    print("\n" + "=" * 60)
    print(f"✅ Анализ диалога завершён за {elapsed} сек.")
    print(f"📊 Итоги:")
    print(f"   • Блоков: {len(blocks)}")
    print(f"   • Фактов: {len(all_facts)}")
    print(f"   • Категорий: {len(grouped.get('groups', {}))}")
    print(f"   • Противоречий: {len(grouped.get('contradictions', []))}")
    print(f"   • Отчётов: {len(reports)} (3 темы × 2 стиля)")
    print("=" * 60)
    
    return {
        "reports": reports,
        "blocks": blocks,
        "facts": all_facts,
        "grouped": grouped,
        "report_data": report_data
    }