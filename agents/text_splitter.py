import re

def split_into_blocks(text: str, max_chunk_size: int = 8000) -> list:
    """
    Режет текст на смысловые блоки по:
    - Заголовкам (##, ###, **, и т.д.)
    - Абзацам
    - Маркированным спискам
    - Нумерованным спискам
    """
    blocks = []
    current_block = ""
    
    # Разбиваем по строкам
    lines = text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Проверяем, является ли строка заголовком или началом списка
        is_header = re.match(r'^#{1,3}\s+|^\*\*|^###|^##|^#', line)
        is_list_item = re.match(r'^[\*\-\•]\s+|^\d+\.\s+', line)
        is_new_section = is_header or is_list_item
        
        # Если текущий блок слишком большой или начинается новый раздел
        if (len(current_block) + len(line) > max_chunk_size and current_block) or is_new_section:
            if current_block:
                blocks.append(current_block.strip())
                current_block = ""
        
        current_block += line + "\n"
    
    if current_block:
        blocks.append(current_block.strip())
    
    return blocks