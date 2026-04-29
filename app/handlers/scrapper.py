import time
import logging
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from typing import Tuple, List, Dict, Union, Optional
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from src.config import SELENIUM_HOST, SELENIUM_PORT

logger = logging.getLogger(__name__)

"""
Парсинг вакансий с people.sovcombank.ru через Selenium
Адаптировано для работы в Docker с Remote WebDriver
"""

#1. Управление браузером
class WebDriverManager:
    """Управление жизненным циклом WebDriver с поддержкой Docker"""
    
    @staticmethod
    def create_driver() -> webdriver.Chrome:
        """
        Создание и настройка драйвера Chrome
        В Docker подключается к Selenium Grid, локально — к локальному Chrome
        """
        options = Options()
        
        # Общие настройки
        options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-software-rasterizer')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        # Определяем режим работы: Docker Remote или Local
        if SELENIUM_HOST:
            # Небольшая задержка для selenium  
            time.sleep(5)
            # Режим Docker: подключаемся к контейнеру Selenium
            return WebDriverManager._create_remote_driver(options, SELENIUM_HOST)
        else:
            # Режим локальной разработки
            return WebDriverManager._create_local_driver(options)
    
    @staticmethod
    def _create_remote_driver(options: Options, selenium_host: str) -> webdriver.Remote:
        """Создание Remote WebDriver для работы в Docker"""
        selenium_port =SELENIUM_PORT if SELENIUM_PORT else 4444
        selenium_url = f"http://{selenium_host}:{selenium_port}/wd/hub"
        
        logger.info(f"WebDriverManager: Подключение к Selenium Grid: {selenium_url}")
        
        max_retries = 5
        for attempt in range(max_retries):
            try:
                driver = webdriver.Remote(
                    command_executor=selenium_url,
                    options=options
                )
                
                driver.set_page_load_timeout(30)
                driver.implicitly_wait(5)
                driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                
                logger.info(f"WebDriverManager: ✅ Подключено к Selenium Grid (попытка {attempt + 1})")
                return driver
                
            except Exception as e:
                logger.warning(f"WebDriverManager: Попытка {attempt + 1}/{max_retries} не удалась: {e}")
                if attempt == max_retries - 1:
                    raise
                time.sleep(5)
        
        raise Exception("WebDriverManager: Не удалось подключиться к Selenium Grid")
    
    @staticmethod
    def _create_local_driver(options: Options) -> webdriver.Chrome:
        """Создание локального драйвера (для разработки)"""
        logger.info("WebDriverManager: Запуск локального Chrome")
        
        try:
            driver = webdriver.Chrome(options=options)
        except Exception as e:
            logger.warning(f"WebDriverManager: Не удалось создать драйвер с полными настройками: {e}")
            options = Options()
            options.add_argument('--headless=new')
            driver = webdriver.Chrome(options=options)
        
        driver.set_page_load_timeout(30)
        driver.implicitly_wait(5)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return driver
    
    @staticmethod
    def safe_quit(driver: Optional[webdriver.Chrome]) -> None:
        """Безопасное закрытие драйвера"""
        if driver is None:
            return
        try:
            driver.quit()
        except Exception:
            pass
    
    @staticmethod
    def safe_screenshot(driver: Optional[webdriver.Chrome]) -> Optional[str]:
        """Безопасное получение скриншота"""
        if driver is None:
            return None
        try:
            driver.execute_script("return 1;")
            return driver.get_screenshot_as_base64()
        except Exception:
            return None


# 2. Загрузка страницы
class PageLoader:
    """Загрузка и прокрутка страницы с вакансиями"""
    
    SELECTORS = {
        'vacancy_card': 'a.vacancy-card',
        'load_more_button': '.vacancies__more'
    }
    
    def __init__(self, driver: webdriver.Chrome, url: str):
        self.driver = driver
        self.url = url
    
    def load_page(self) -> bool:
        """Загрузка начальной страницы"""
        logger.info(f"PageLoader: Загружаем {self.url}")
        
        try:
            self.driver.get(self.url)
        except TimeoutException:
            logger.error("PageLoader.load_page: Таймаут при загрузке страницы")
            return False
        except WebDriverException as e:
            logger.error(f"PageLoader.load_page: Ошибка соединения: {str(e)[:200]}")
            return False
        
        return True
    
    def wait_for_initial_content(self) -> bool:
        """Ожидание загрузки первых карточек вакансий"""
        try:
            wait = WebDriverWait(self.driver, 20)
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, self.SELECTORS['vacancy_card'])))
            return True
        except TimeoutException:
            logger.warning("PageLoader.wait_for_initial_content: Вакансии не найдены на странице")
            return False
    
    def check_page_errors(self) -> Optional[str]:
        """Проверка HTML-кода страницы на наличие признаков ошибок доступа"""
        page_source = self.driver.page_source[:500].lower()
        
        if "access denied" in page_source or "403" in page_source:
            return "Доступ заблокирован (403)"
        if "not found" in page_source or "404" in page_source:
            return "Страница не найдена (404)"
        if "captcha" in page_source:
            return "Обнаружена капча"
        
        return None
    
    def load_all_content(self) -> int:
        """Подгрузка всего контента через скролл и кнопку "Ещё" """
        last_count = 0
        scroll_attempts = 0
        max_attempts = 10
        
        while scroll_attempts < max_attempts:
            self._safe_scroll()
            self._click_load_more()
            
            current_count = self._count_vacancies()
            logger.info(f"PageLoader.load_all_content: Загружено вакансий: {current_count}")
            
            if current_count == last_count:
                scroll_attempts += 1
            else:
                scroll_attempts = 0
                last_count = current_count
            
            if scroll_attempts >= 3:
                logger.info(f"PageLoader.load_all_content: Достигнут конец списка: {current_count} вакансий")
                break
        
        return last_count
    
    def _safe_scroll(self) -> None:
        """Безопасный скролл страницы"""
        try:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(2)
        except Exception as e:
            logger.warning(f"PageLoader._safe_scroll: Ошибка при скролле: {e}")
    
    def _click_load_more(self) -> None:
        """Нажатие кнопки "Ещё" """
        try:
            button = self.driver.find_element(By.CSS_SELECTOR, self.SELECTORS['load_more_button'])
            if button.is_displayed() and button.is_enabled():
                button.click()
                time.sleep(2)
        except Exception:
            pass
    
    def _count_vacancies(self) -> int:
        """Подсчёт количества вакансий на странице"""
        try:
            cards = self.driver.find_elements(By.CSS_SELECTOR, self.SELECTORS['vacancy_card'])
            return len(cards)
        except Exception as e:
            logger.error(f"PageLoader._count_vacancies: Ошибка подсчёта вакансий: {e}")
            return 0
    
    def get_page_html(self) -> str:
        """Получение HTML страницы"""
        return self.driver.page_source


# 3. Парсинг вакансий
class VacancyParser:
    """Парсинг HTML и извлечение данных вакансий"""
    
    @staticmethod
    def parse_html(html: str) -> List[Dict]:
        """Парсинг HTML и извлечение всех вакансий"""
        soup = BeautifulSoup(html, 'html.parser')
        cards = soup.select('a.vacancy-card')
        
        logger.info(f"VacancyParser.parse_html: Найдено карточек: {len(cards)}")
        
        vacancies = []
        for card in cards:
            vacancy = VacancyParser._parse_card(card)
            if vacancy:
                vacancies.append(vacancy)
        
        return vacancies
    
    @staticmethod
    def _parse_card(card) -> Optional[Dict]:
        """Парсинг одной карточки вакансии"""
        try:
            title_elem = card.select_one('div.vacancy-card__title')
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            link = card.get('href', '')
            
            if link and not link.startswith('http'):
                link = 'https://people.sovcombank.ru' + link
            
            city = VacancyParser._extract_city_from_desc(card)
            
            if not city:
                city = 'Не указан'
                logger.debug(f"VacancyParser._parse_card: Город не найден для вакансии '{title[:30]}...'")
                
            return {
                'title': title,
                'url': link,
                'city': city,
                'source': 'people.sovcombank.ru'
            }
            
        except Exception as e:
            logger.error(f"VacancyParser._parse_card: Ошибка парсинга карточки: {e}")
            return None

    @staticmethod
    def _extract_city_from_desc(card) -> str:
        """Извлекает город из описания вакансии"""
        try:
            desc_elem = card.select_one('div.vacancy-card__desc')
            if not desc_elem:
                logger.debug("VacancyParser._extract_city_from_desc: Блок vacancy-card__desc не найден")
                return "Не указан"
            
            desc_text = desc_elem.get_text(strip=True)
            parts = desc_text.split('•')
            if not parts:
                return "Не указан"
            
            city = parts[0].strip()
            
            if city and city[0].isupper():
                return city
            
            logger.debug(f"VacancyParser._extract_city_from_desc: Неожиданный формат города: '{city}' из '{desc_text[:50]}...'")
            return city if city else "Не указан"
            
        except Exception as e:
            logger.error(f"VacancyParser._extract_city_from_desc: Ошибка извлечения города: {e}")
            return "Не указан"


# 4. Оркестратор
class PeopleScrapper:
    """Оркестрация процесса парсинга"""
    
    URL = "https://people.sovcombank.ru/vacancies"
    
    def scrape(self) -> Tuple[bool, Union[List[Dict], str]]:
        """
        Основной метод парсинга
        
        Returns:
            Tuple[bool, Union[List[Dict], str]]: (успех, данные/ошибка)
        """
        logger.info("PeopleScrapper: Начинаем парсинг")
        driver = None
        
        try:
            # 1. Создаём драйвер
            driver = WebDriverManager.create_driver()
            
            # 2. Загружаем страницу
            loader = PageLoader(driver, self.URL)
            
            if not loader.load_page():
                screenshot = WebDriverManager.safe_screenshot(driver)
                return False, screenshot or "PeopleScrapper.scrape: Ошибка загрузки страницы"
            
            # 3. Ждём контент
            if not loader.wait_for_initial_content():
                error = loader.check_page_errors()
                if error:
                    return False, error
                return True, []
            
            # 4. Подгружаем весь контент
            loader.load_all_content()
            
            # 5. Получаем HTML
            html = loader.get_page_html()
            
            # 6. Парсим вакансии
            vacancies = VacancyParser.parse_html(html)
            
            logger.info(f"PeopleScrapper.scrape: Успешно. Найдено {len(vacancies)} вакансий")
            return True, vacancies
            
        except Exception as e:
            error_msg = f"PeopleScrapper.scrape: ошибка {str(e)}"
            logger.error(error_msg)
            screenshot = WebDriverManager.safe_screenshot(driver)
            return False, screenshot if screenshot else error_msg
            
        finally:
            WebDriverManager.safe_quit(driver)


# 5. Публичный API
def parse_people_with_selenium() -> Tuple[bool, Union[List[Dict], str]]:
    """
    Парсинг вакансий с people.sovcombank.ru (публичный интерфейс)
    
    Returns:
        Tuple[bool, Union[List[Dict], str]]: (успех, данные/ошибка)
    """
    scrapper = PeopleScrapper()
    return scrapper.scrape()