import os
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from .html_formatter import format_for_html

def generate_reports(base_url: str, data: dict, project_name: str = None) -> list:
    """
    Генерирует ВСЕГДА 6 HTML-отчётов: 3 тёмных + 3 светлых.
    Больше не принимает параметр style!
    
    Args:
        base_url: URL или название источника
        data: словарь с данными для отчётов
        project_name: название проекта (если None, ставится "Анализ конкурента")
    
    Returns:
        list: список путей к сгенерированным HTML-файлам
    """
    os.makedirs("reports", exist_ok=True)
    
    if project_name is None:
        project_name = "Анализ конкурента"
    
    # Подготовка данных для шаблонов
    context = {
        "project_name": project_name,
        "url": base_url,
        "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "pages_analyzed": data.get("pages_analyzed", 0),
        "functionality": data.get("functionality", "Не указано"),
        "audience": data.get("audience", "Не указано"),
        "promises": data.get("promises", "Не указано"),
        "strengths": data.get("strengths", []),
        "weaknesses": data.get("weaknesses", []),
        "gaps": data.get("gaps", "Несоответствий не обнаружено."),
        "solutions": format_for_html(data.get("solutions", "Решения не предложены.")),
        "criticism": format_for_html(data.get("criticism", "Критика отсутствует.")),
        "strategy": format_for_html(data.get("strategy", "Стратегия не разработана.")),
    }
    
    # ВСЕГДА генерируем оба стиля
    styles = ["dark", "light"]
    generated_files = []
    
    for style in styles:
        template_env = Environment(loader=FileSystemLoader(f"templates/{style}"))
        
        # Три шаблона для каждого стиля
        templates = [
            ("report_short.html", f"reports/report_short_{style}.html"),
            ("report_full.html", f"reports/report_full_{style}.html"),
            ("implementation_plan.html", f"reports/implementation_plan_{style}.html")
        ]
        
        for template_name, output_path in templates:
            try:
                template = template_env.get_template(template_name)
                html = template.render(context)
                
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(html)
                
                generated_files.append(output_path)
                print(f"   ✅ Создан: {output_path}")
                
            except Exception as e:
                print(f"   ❌ Ошибка при генерации {template_name} ({style}): {e}")
    
    return generated_files