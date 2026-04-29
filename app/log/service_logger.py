import logging
import asyncio
from mail.smtp_service import SimpleMailClient
from mail.create_message import format_error_email_html, create_vacancies_html

logger = logging.getLogger(__name__)

async def send_error(
    client: SimpleMailClient,
    email: str,
    error: str,
    module_name: str,
    info: str = None,
    image: str = None
) -> bool:
    """
    Метод выполняет сервисую  логику (комплекс действий)
    создает строку html с информацией об ошибке и отправляет сообщение на указаный в env email
    Args:
        email (str): _description_
        error (Exception): _description_
        module_name (str): _description_
        info (str, optional): _description_. Defaults to None.
        image (str, optional): _description_. Defaults to None.

    Returns:
        bool: True если сообщение успешно отправлено иначе False
    """
    
    # Выполняем синхронную функцию в отдельном потоке
    message = await asyncio.to_thread(
        format_error_email_html,
        exception=error,
        module_name=module_name,
        additional_info=info if info else None,
        error_image=image if image else None
    )
    
    send = await client.send(
        to_email=email,
        subject="Внимание! Ошибка сервиса!",
        body=message,
        is_html=True
    )
    
    return send is not False
    
    
async def send_vacancy_notification(
    client: SimpleMailClient,
    email: str,
    found_vacancies: list):
    """
    Отправка уведомления о найденных вакансиях.
    
    Создание HTML выполняется в отдельном потоке (через to_thread),
    чтобы не блокировать асинхронный цикл.
    Отправка письма асинхронная.
    
    Args:
        found_vacancies: Список найденных целевых вакансий
    """
    try:
        logger.info(f"📧send_vacancy_notification: Подготовка уведомления о {len(found_vacancies)} вакансиях")
        
        # Создаем HTML в отдельном потоке синхронная операция
        loop = asyncio.get_event_loop()
        html_message = await loop.run_in_executor(
            None,  # Используем стандартный ThreadPoolExecutor
            create_vacancies_html,
            found_vacancies
        )
        
        logger.info("send_vacancy_notification: ✅ HTML сообщение создано, отправляем письмо...")
        
        # Отправляем письмо
        send_success = await client.send(
            to_email=email,
            subject=f"🔔 Найдено {len(found_vacancies)} подходящих вакансий!",
            body=html_message,
            is_html=True
        )
        
        if send_success:
            logger.info(f"send_vacancy_notification: ✅ Уведомление о {len(found_vacancies)} вакансиях отправлено")
            
        else:
            logger.error("send_vacancy_notification: ❌ Не удалось отправить уведомление")
            
    except Exception as e:
        logger.error(f"send_vacancy_notification: ❌ Ошибка при отправке уведомления: {e}")
    
    