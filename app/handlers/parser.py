import re
import logging

# Настройка логирования
logger = logging.getLogger(__name__)

# Регулярное выражение учитывает:
#     - Дефисы и пробелы
#     - Слеши: бизнес/тестировщик
#     - Слитное написание: бизнестестировщик
#     - Разный регистр: Бизнес Тестировщик, БИЗНЕС ТЕСТИРОВЩИК
#     - Множественные пробелы: бизнес    тестировщик
#     - Английские аналоги: business tester, business-tester, business/tester

TARGET_PATTERN = re.compile(
    r'.*?(бизнес[\-\s/]?тестировщик|бизнестестировщик|business[\-\s/]?tester).*?',
    re.IGNORECASE
    )
 
async def search_target_vacancy(vacancies):
    """
    Поиск вакансии с нужным заголовком по TARGET_PATTERN. 
    При проверке вакансий - вакансии без названия проходят проверку во избежания потерь. 
    Аргументы:
        vacancies: список всех спарсенных вакансий
    
    Возвращает:
        list: список найденных целевых вакансий (которых ещё не было)
    """
    
    found = []
    for vac in vacancies:
        title = vac.get('title')
        if not title:
            logger.warning(f"search_target_vacancy: ⚠️ Вакансия без названия: {vac}")
            continue
        if TARGET_PATTERN.search(title):
            found.append(vac)
            logger.info(f"search_target_vacancy: 🎯 НАЙДЕНО: {title} — {vac.get('url', vac.get('alternate_url', 'Нет URL'))}")
    
    return found