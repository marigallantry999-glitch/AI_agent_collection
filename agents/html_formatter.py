import markdown

def format_for_html(text: str) -> str:
    """
    Преобразует Markdown в HTML с помощью библиотеки markdown.
    """
    if not text:
        return ""
    
    # Добавляем расширения для списков, таблиц и т.д.
    extensions = [
        'extra',       # таблицы, списки, и т.д.
        'codehilite',  # подсветка кода
        'toc',         # оглавление
    ]
    
    # Конвертируем Markdown в HTML
    html = markdown.markdown(text, extensions=extensions)
    return html