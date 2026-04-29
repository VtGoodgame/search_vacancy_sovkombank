import asyncio
import logging
import datetime

from mail import smtp_service
from log import service_logger
import handlers.parser as parser
import handlers.scrapper as scrapper
import handlers.search_hh as search_hh
from src.config import PASSWORD_SMTP, EMAIL, BOT_EMAIL

logging.basicConfig(
    level = logging.INFO,
    format = '%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

CHECK_INTERVAL_MINUTES = 45  # Как часто проверять в минутах

email_bot = smtp_service.SimpleMailClient(email=BOT_EMAIL, password=PASSWORD_SMTP)

async def start_bot():
    """отправка письма при запуске"""
    test_html = """
    <h1>Тестовое сообщение</h1>
    <p>Бот поиска вакансий запущен и работает корректно.</p>
    <p>Время запуска: {}</p>
    """.format(datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    
    result = await email_bot.send(
        to_email=EMAIL,
        subject="✅ Бот поиска вакансий запущен",
        body=test_html,
        is_html=True
    )
    
    if result:
        logger.info("✅ Тестовое письмо отправлено успешно")
    else:
        logger.error("❌ Ошибка отправки тестового письма! Проверьте настройки почты")
    
    return result

async def main():
    """
    Основная асинхронная функция с бесконечным циклом мониторинга.
    """
    await start_bot()

    while True:
        try:
            start_time = datetime.datetime.now()
            logger.info(f"Начинаем проверку {start_time.strftime('%H:%M:%S')}")
            
            # Выполняем проверку всех источников
            await check_all_sources()
            # Рассчитываем реальное время ожидания
            # учитывая время, которое уже потрачено на проверку
            elapsed = (datetime.datetime.now() - start_time).seconds
            wait_time = max(0, CHECK_INTERVAL_MINUTES * 60 - elapsed)
            
            logger.info(f"\n💤 Следующая проверка через {wait_time // 60} мин {wait_time % 60} сек...")
            
            await asyncio.sleep(wait_time)

        except Exception as e:
            # Непредвиденная ошибка — логируем и продолжаем
            logger.error(f"main: ❌ Критическая ошибка: {e}")
            logger.info("💤 Ожидание 60 секунд перед повторной попыткой...")
            await asyncio.sleep(60)


async def check_all_sources():
    """
    Асинхронная проверка всех источников вакансий.
    
    Все три источника загружаются паралельно что ускоряет работу.
    
    Как работает:
    1. Создаются три задачи (task) - они начинают выполняться одновременно
    2. asyncio.gather ждет завершения всех трех задач
    3. Только после завершения всех - идем дальше
    
    Особенности:
    - Две функции с hh.ru - асинхронные (выполняются в асинхронном цикле)
    - Одна функция с Selenium - синхронная (выполняется в отдельном потоке)
    """
    try:
        
        logger.info("check_all_sources: Начинаем загрузку...\n")
        
        # asyncio.gather запускает все задачи параллельно и ждет их завершения
        # Все три выполняются параллельно, общее время = время самой медленной
        results  = await asyncio.gather(
            asyncio.create_task(
            search_hh.get_vacancies_for_sovkom_bank_technology()),
            
            asyncio.create_task(
            search_hh.get_vacancies_for_sovkombank()),
            
            asyncio.to_thread(
            scrapper.parse_people_with_selenium),
            return_exceptions=True 
        )
        # распаковка результатов
        sovkom_technology_result, sovkom_result, people_sovkom_result = results
        
        # Обработка каждого результата
        sovkom_technology = await extract_data(sovkom_technology_result, "Совкомбанк Технологии (hh.ru)")
        sovkom = await extract_data(sovkom_result, "Совкомбанк (hh.ru)")
        people_sovkom = await extract_data(people_sovkom_result, "People.sovcombank.ru")
    
        # Объединяем все вакансии для поиска целевой
        all_vacancies = sovkom_technology + sovkom + people_sovkom
        
        logger.info(f"check_all_sources: Всего вакансий после объединения: {len(all_vacancies)}")
        
        # Ищем целевую вакансию
        found = await parser.search_target_vacancy(all_vacancies)
        
        # Если нашли - выводим уведомление
        if found:
            # Запускаем создание HTML и отправку в отдельной задаче
            asyncio.create_task(service_logger.send_vacancy_notification(client = email_bot, email=EMAIL, found_vacancies=found))
        else:
            logger.info("check_all_sources: Целевая вакансия не найдена. Ждем следующей проверки.")
            
    except Exception as e:
        logger.error(f"check_all_sources: Критическая ошибка при обработке: {e}")
        try:
            asyncio.create_task(
                service_logger.send_error(
                    client=email_bot,
                    email=EMAIL,
                    error=e,
                    module_name="extract_data",
                    info=f"check_all_sources: Ошибка обработки результата"
                )
            )
            logger.info("check_all_sources: Сообщение об ошибке отправлено успешно.")
        except:
            logger.error(f"check_all_sources: Второй блок обработки ошибки также упал! Сообщение об ошибке не отправлено.")


async def extract_data(result, source_name):
    """
    Извлекает данные из результата формата Tuple[bool, Union[List[Dict], str]]
    
    Args:
        result: Результат выполнения задачи или исключение
        source_name: Название источника для логирования
    
    Returns:
        List[Dict]: Список вакансий (пустой при ошибке)
    """
    
    # Случай 1: Задача упала с исключением (return_exceptions=True)
    if isinstance(result, Exception):
        logger.error(f"{source_name}: Исключение при выполнении — {result}")
        
        # Отправляем ошибку (передаём объект Exception, а не строку!)
        try:
            await service_logger.send_error(
                client=email_bot,
                email=EMAIL,
                error=result,  # ← Это Exception с __traceback__
                module_name=source_name,
                info="Исключение при выполнении задачи"
            )
        except Exception as e:
            logger.error(f"Не удалось отправить уведомление об ошибке: {e}")
        
        return []
    
    # Случай 2: Результат — кортеж (успех, данные/ошибка)
    if isinstance(result, tuple) and len(result) == 2:
        success, data = result
        
        if success:
            if isinstance(data, list):
                logger.info(f"{source_name}: Успешно получено {len(data)} вакансий")
                return data
            else:
                logger.warning(f"{source_name}: Успех=True, но данные не список: {type(data)}")
                
                # Создаём Exception из строки для корректной отправки
                error_exception = ValueError(f"Неверный тип данных: {type(data).__name__}")
                
                try:
                    await service_logger.send_error(
                        client=email_bot,
                        email=EMAIL,
                        error=error_exception,
                        module_name=source_name,
                        info=f"Ожидался список, получен {type(data).__name__}"
                    )
                except Exception as e:
                    logger.error(f"Не удалось отправить уведомление: {e}")
                
                return []
        else:
            # data — это строка с сообщением об ошибке или base64 скриншота
            error_msg = str(data) if data else "Неизвестная ошибка"
            logger.error(f"{source_name}: Ошибка выполнения — {error_msg[:200]}")  # Обрезаем длинный base64
            
            # Создаём Exception из строки (для корректной трассировки)
            error_exception = Exception(error_msg[:500]) 
            
            try:
                await service_logger.send_error(
                    client=email_bot,
                    email=EMAIL,
                    error=error_exception,
                    module_name=source_name,
                    info=f"Задача вернула неуспех: {error_msg[:200]}"
                )
            except Exception as e:
                logger.error(f"Не удалось отправить уведомление: {e}")
            
            return []
    
    # Случай 3: Неожиданный формат
    logger.error(f"{source_name}: Неожиданный формат результата: {type(result)}")
    
    error_exception = TypeError(f"Неожиданный формат результата: {type(result).__name__}")
    
    try:
        await service_logger.send_error(
            client=email_bot,
            email=EMAIL,
            error=error_exception,
            module_name=source_name,
            info=f"Получен {type(result).__name__}, ожидался Tuple[bool, Any]"
        )
    except Exception as e:
        logger.error(f"Не удалось отправить уведомление: {e}")
    
    return []

if __name__ == "__main__":
    asyncio.run(main())