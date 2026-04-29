import traceback
from datetime import datetime
from typing import List, Dict

def create_vacancies_html(vacancies: List[Dict]) -> str:
    """
    Создание HTML-письма с вакансиями (название - кликабельная ссылка)
    
    Args:
        vacancies: Список словарей с вакансиями
    
    Returns:
        str: HTML код для письма
    """
    
    if not vacancies:
        return "<p>Новых вакансий не найдено.</p>"
    
    # Генерируем HTML для каждой вакансии
    vacancies_html = ""
    
    for vac in vacancies:
        # Получаем данные с разными ключами для разных платформ
        title = vac.get('title', vac.get('name', 'Без названия'))
        url = vac.get('url', vac.get('apply_alternate_url', '#'))
        city = vac.get('city', vac.get('area_name', vac.get('city', 'Город не указан')))
        platform = vac.get('platform', vac.get('employer_name', vac.get('source', 'Неизвестно')))
        
        vacancies_html += f"""
        <div class="vacancy-card">
            <h3 class="vacancy-title">
                <a href="{url}" target="_blank" class="vacancy-link">{title}</a>
            </h3>
            <div class="vacancy-details">
                <div class="vacancy-row">
                    <span class="label">📍 Город:</span>
                    <span class="value">{city}</span>
                </div>
                <div class="vacancy-row">
                    <span class="label">🏢 Платформа:</span>
                    <span class="value">{platform}</span>
                </div>
            </div>
        </div>
        """
    
    # Полный HTML документ
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Новые вакансии</title>
        <style>
            body {{
                margin: 0;
                padding: 20px;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                background-color: #f5f5f0;
                color: #1a3a5c;
                line-height: 1.6;
            }}
            .container {{
                max-width: 600px;
                margin: 0 auto;
                background-color: #fef9e8;
                border-radius: 12px;
                overflow: hidden;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            }}
            .header {{
                background: linear-gradient(135deg, #4a90e2 0%, #357abd 100%);
                color: white;
                padding: 25px 20px;
                text-align: center;
            }}
            .header h1 {{
                margin: 0;
                font-size: 24px;
                font-weight: 600;
            }}
            .header p {{
                margin: 8px 0 0;
                opacity: 0.9;
                font-size: 14px;
            }}
            .count-badge {{
                display: inline-block;
                background: #ff6b6b;
                color: white;
                border-radius: 20px;
                padding: 4px 12px;
                font-size: 14px;
                font-weight: bold;
                margin-left: 10px;
            }}
            .content {{
                padding: 20px;
            }}
            .vacancy-card {{
                background: white;
                border-left: 4px solid #4a90e2;
                border-radius: 8px;
                padding: 15px;
                margin-bottom: 15px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                transition: transform 0.2s, box-shadow 0.2s;
            }}
            .vacancy-card:hover {{
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            }}
            .vacancy-title {{
                margin: 0 0 12px 0;
                font-size: 18px;
                font-weight: 600;
            }}
            .vacancy-link {{
                color: #2c6b9e;
                text-decoration: none;
                transition: color 0.2s;
                display: inline-block;
            }}
            .vacancy-link:hover {{
                color: #4a90e2;
                text-decoration: underline;
                cursor: pointer;
            }}
            .vacancy-details {{
                font-size: 14px;
            }}
            .vacancy-row {{
                margin-bottom: 8px;
                display: flex;
                flex-wrap: wrap;
                align-items: baseline;
            }}
            .label {{
                font-weight: 600;
                min-width: 80px;
                color: #4a5568;
            }}
            .value {{
                color: #2d3748;
                word-break: break-word;
            }}
            .footer {{
                background: #e8e0d0;
                padding: 15px 20px;
                text-align: center;
                font-size: 12px;
                color: #666;
                border-top: 1px solid #ddd5c5;
            }}
            @media only screen and (max-width: 480px) {{
                body {{
                    padding: 10px;
                }}
                .container {{
                    border-radius: 8px;
                }}
                .header h1 {{
                    font-size: 20px;
                }}
                .vacancy-card {{
                    padding: 12px;
                }}
                .vacancy-title {{
                    font-size: 16px;
                }}
                .label {{
                    min-width: 70px;
                    font-size: 12px;
                }}
                .value {{
                    font-size: 12px;
                }}
                .vacancy-row {{
                    flex-direction: column;
                    margin-bottom: 10px;
                }}
                .label {{
                    margin-bottom: 2px;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>
                    🔍 Новые вакансии
                    <span class="count-badge">{len(vacancies)}</span>
                </h1>
                <p>{datetime.now().strftime('%d.%m.%Y %H:%M:%S')}</p>
            </div>
            
            <div class="content">
                {vacancies_html}
            </div>
            
            <div class="footer">
                <p>Это автоматическое сообщение от бота поиска вакансий</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html

def format_error_email_html(exception: Exception, module_name: str, additional_info: str = None, error_image: str = None) -> str:
    """
    Формирует HTML-строку для отправки письма с информацией об ошибке.
    
    Args:
        exception: объект исключения
        module_name: название модуля, где произошла ошибка (например, 'parse_people_with_selenium')
        additional_info: строка с дополнительной информацией (URL, количество вакансий и т.д.)
        error_image: base64 строка скриншота (без префикса data:image/png;base64)
    
    Returns:
        str: готовая HTML-строка для вставки в тело письма
    """
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    error_type = type(exception).__name__
    error_message = str(exception)
    
    # Получаем полный трейсбек
    tb_string = ''.join(traceback.format_exception(type(exception), exception, exception.__traceback__))
    
    # Начинаем формировать HTML
    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
        <h2 style="color: #d32f2f; margin-top: 0;">🚨 Ошибка в мониторинге вакансий</h2>
        
        <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
            <tr>
                <td style="padding: 8px; background: #f5f5f5; font-weight: bold; width: 150px;">Время ошибки:</td>
                <td style="padding: 8px;">{timestamp}</td>
            </tr>
            <tr>
                <td style="padding: 8px; background: #f5f5f5; font-weight: bold;">Модуль:</td>
                <td style="padding: 8px;"><code style="background: #f0f0f0; padding: 2px 6px; border-radius: 4px;">{module_name}</code></td>
            </tr>
            <tr>
                <td style="padding: 8px; background: #f5f5f5; font-weight: bold;">Тип ошибки:</td>
                <td style="padding: 8px; color: #d32f2f;"><strong>{error_type}</strong></td>
            </tr>
            <tr>
                <td style="padding: 8px; background: #f5f5f5; font-weight: bold;">Сообщение:</td>
                <td style="padding: 8px;">{error_message}</td>
            </tr>
        </table>
    """
    
    # Добавляем дополнительную информацию, если есть
    if additional_info:
        html += f"""
        <h3 style="color: #333; margin-bottom: 10px;">Дополнительная информация:</h3>
        <p style="margin: 0 0 20px 0; padding: 10px; background: #f9f9f9; border-left: 4px solid #2196F3; border-radius: 4px;">{additional_info}</p>
        """
    
    # Добавляем скриншот, если передан
    if error_image:
        html += f"""
        <h3 style="color: #333; margin-bottom: 10px;">Скриншот ошибки:</h3>
        <div style="margin-bottom: 20px; text-align: center;">
            <img src="data:image/png;base64,{error_image}" 
                 alt="Скриншот ошибки" 
                 style="max-width: 100%; height: auto; border: 1px solid #ddd; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);" />
        </div>
        """
    
    # Добавляем трейсбек
    html += f"""
        <h3 style="color: #333; margin-bottom: 10px;">Трассировка:</h3>
        <pre style="background: #1e1e1e; color: #d4d4d4; padding: 15px; border-radius: 6px; overflow-x: auto; font-size: 12px; line-height: 1.4;">{tb_string}</pre>
        
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        
        <p style="color: #666; font-size: 12px; margin: 0;">
            Это автоматическое уведомление от системы мониторинга вакансий.<br>
            Отправлено: {timestamp}
        </p>
    </div>
    """
    
    return html