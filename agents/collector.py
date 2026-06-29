import re
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from bs4 import BeautifulSoup
from urllib.parse import urljoin

def get_all_links_selenium(url: str, max_links: int = 50) -> list:
    """Собирает все ссылки с сайта, используя Selenium."""
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    links = set()
    try:
        print(f"   🌐 Загружаю страницу через Selenium: {url}")
        driver.get(url)
        time.sleep(3)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)

        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "a[href], [onclick], [data-href]"))
            )
        except:
            pass

        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')

        # Сбор ссылок из разных источников
        for a in soup.find_all('a', href=True):
            href = a['href']
            if href.startswith('#') or href.startswith('javascript:') or 'mailto:' in href:
                continue
            full_url = urljoin(url, href)
            if full_url != url:
                links.add(full_url)

        for tag in soup.find_all(attrs={"onclick": True}):
            onclick = tag['onclick']
            match = re.search(r"(?:window\.location|location\.href)\s*=\s*['\"]([^'\"]+)['\"]", onclick)
            if match:
                href = match.group(1)
                full_url = urljoin(url, href)
                if full_url != url:
                    links.add(full_url)

        for tag in soup.find_all(attrs={"data-href": True}):
            href = tag['data-href']
            full_url = urljoin(url, href)
            if full_url != url:
                links.add(full_url)

        for tag in soup.find_all(attrs={"data-url": True}):
            href = tag['data-url']
            full_url = urljoin(url, href)
            if full_url != url:
                links.add(full_url)

        for tag in soup.find_all(class_=re.compile(r"(menu|nav|header|navigation|navbar)")):
            for a in tag.find_all('a', href=True):
                href = a['href']
                if href.startswith('#') or href.startswith('javascript:') or 'mailto:' in href:
                    continue
                full_url = urljoin(url, href)
                if full_url != url:
                    links.add(full_url)

        print(f"   ✅ Найдено ссылок через Selenium: {len(links)}")
    except Exception as e:
        print(f"   ❌ Ошибка Selenium: {e}")
    finally:
        driver.quit()

    return list(links)[:max_links]

def collect_data(url: str, max_pages: int = 50) -> dict:
    """
    Собирает данные с главной страницы и ВСЕХ найденных подстраниц.
    max_pages - максимальное число страниц для обхода (по умолчанию 50)
    """
    print(f"   Загрузка главной страницы через Selenium: {url}")

    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    all_texts = []
    try:
        driver.get(url)
        time.sleep(3)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)

        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        for element in soup(["script", "style"]):
            element.decompose()
        main_text = soup.get_text(separator=' ', strip=True)
        all_texts.append(main_text)

        links = get_all_links_selenium(url, max_links=50)
        print(f"   Найдено ссылок для обхода: {len(links)}")

        # Обходим ВСЕ найденные ссылки (не ограничиваем!)
        for i, link in enumerate(links[:max_pages]):  # теперь max_pages=50
            print(f"   Загрузка страницы {i+1}: {link}")
            try:
                driver.get(link)
                time.sleep(2)
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)

                sub_html = driver.page_source
                sub_soup = BeautifulSoup(sub_html, 'html.parser')
                for element in sub_soup(["script", "style"]):
                    element.decompose()
                page_text = sub_soup.get_text(separator=' ', strip=True)
                all_texts.append(f"=== СТРАНИЦА: {link} ===\n{page_text}")
            except Exception as e:
                print(f"      Ошибка: {e}")
                continue

    except Exception as e:
        return {"error": f"Ошибка Selenium: {str(e)}"}
    finally:
        driver.quit()

    combined_text = "\n\n".join(all_texts)
    return {
        "url": url,
        "text": combined_text,  # теперь без обрезания!
        "pages_analyzed": len(all_texts)
    }