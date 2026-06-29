import PyPDF2
import pdfplumber

def extract_text_from_pdf(file_path: str) -> str:
    """
    Извлекает текст из PDF-файла. Сначала пробует pdfplumber (лучше для таблиц),
    если не получается – использует PyPDF2.
    """
    text = ""
    try:
        # Пробуем pdfplumber (более точный)
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        if text.strip():
            return text
    except Exception as e:
        print(f"   pdfplumber error: {e}")

    # Если не вышло, пробуем PyPDF2
    try:
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + "\n"
    except Exception as e:
        print(f"   PyPDF2 error: {e}")

    return text