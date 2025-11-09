import asyncio
from playwright.async_api import async_playwright
import csv
from tqdm import tqdm

async def scrap_cyberleninka(query, max_pages=1, output_file="articles.csv"):
    base_url = "https://cyberleninka.ru"
    search_url = f"{base_url}/search"
    articles = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        page.set_default_timeout(60000)

        for page_num in range(1, max_pages + 1):
            url = f"{search_url}?q={query}&page={page_num}"
            print(f"\nЗагружается страница поиска: {url}")
            try:
                await page.goto(url)
                await page.wait_for_selector("ul#search-results li")
            except Exception as e:
                print(f"Ошибка при загрузке страницы {page_num}: {e}")
                continue

            results = await page.query_selector_all("ul#search-results > li")

            for r in tqdm(results, desc=f"Страница {page_num}"):
                try:
                    title_el = await r.query_selector("h2.title > a")
                    if not title_el:
                        continue
                    title = (await title_el.inner_text()).strip()
                    link = await title_el.get_attribute("href")
                    link = f"{base_url}{link}" if link.startswith("/") else link

                    authors_el = await r.query_selector("span:not(.span-block)")
                    authors = (await authors_el.inner_text()).strip() if authors_el else "N/A"

                    date_el = await r.query_selector("span.span-block")
                    date = (await date_el.inner_text()).strip() if date_el else "N/A"

                    articles.append({
                        "title": title,
                        "link": link,
                        "authors": authors,
                        "date": date
                    })

                except Exception as e:
                    print(f"Ошибка при обработке одного результата: {e}")
                    continue

        await browser.close()

    keys = ["title", "link", "authors", "date"]
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(articles)

    print(f"\nСобрано {len(articles)} статей. Файл: {output_file}")

if __name__ == "__main__":
    query = input("Введите поисковый запрос: ")
    pages = int(input("Сколько страниц обработать: "))
    asyncio.run(scrap_cyberleninka(query, pages))
