import httpx
import logging
import asyncio
from typing import Tuple, List, Dict, Union

logger = logging.getLogger(__name__)

async def get_vacancies_for_sovkombank() -> Tuple[bool, Union[List[Dict], str]]:
    """
    Получение ВСЕХ вакансий Совкомбанка с пагинацией
    
    Returns:
        Tuple[bool, Union[List[Dict], str]]: 
            - (True, список_вакансий) при успешном получении
            - (False, сообщение_об_ошибке) при ошибке
    """
    try:
        all_vacancies = []
        page = 0
        per_page = 100
        logger.info("get_vacancies_for_sovkombank: Обращение к HH по ПАО СОВКОМБАНК")
        async with httpx.AsyncClient() as client:
            while True:
                # Добавляем параметры пагинации
                params = {
                    "employer_id": 5390761, #ПАО СОВКОМБАНК id внутри HH
                    "page": page,
                    "per_page": per_page
                }
                
                request = await client.get(
                    "https://api.hh.ru/vacancies",
                    params=params
                )
                
                if request.status_code != 200:
                    error_msg = f"get_vacancies_for_sovkombank: Ошибка получения вакансий: {request.status_code}\n{request.text}"
                    logger.error(error_msg)
                    return False, error_msg
                
                response = request.json()
                
                # Получаем вакансии со страницы
                items = response.get("items", [])
                if not items:
                    break
                
                # Трансформируем каждую вакансию сразу при получении
                for vacancy in items:
                    transformed = _transform_hh_vacancy(vacancy)
                    if transformed:
                        all_vacancies.append(transformed)
                
                total_pages = response.get("pages", 0)
                if page >= total_pages - 1:
                    break
                
                page += 1
                await asyncio.sleep(0.3)
        
        logger.info(f"get_vacancies_for_sovkombank: Успешно получено и трансформировано {len(all_vacancies)} вакансий")
        return True, all_vacancies
    
    except Exception as e:
        error_msg = f"get_vacancies_for_sovkombank: Критическая ошибка при получении вакансий Совкомбанка: {str(e)}"
        logger.error(error_msg)
        return False, error_msg

async def get_vacancies_for_sovkom_bank_technology() -> Tuple[bool, Union[List[Dict], str]]:
    """
    Получение ВСЕХ вакансий Совкомбанк Технологии с пагинацией
    
    Returns:
        Tuple[bool, Union[List[Dict], str]]: 
            - (True, список_вакансий) при успешном получении
            - (False, сообщение_об_ошибке) при ошибке
    """
    try:
        logger.info("get_vacancies_for_sovkom_bank_technology: Обращение к HH по Совкомбанк Технологии")
        all_vacancies = []
        page = 0
        per_page = 100
        
        async with httpx.AsyncClient() as client:
            while True:
                params = {
                    "employer_id": 7944, #Совкомбанк Технологии id внутри HH
                    "page": page,
                    "per_page": per_page
                }
                
                request = await client.get(
                    "https://api.hh.ru/vacancies",
                    params=params
                )
                
                if request.status_code != 200:
                    error_msg = f"get_vacancies_for_sovkom_bank_technology: Ошибка получения вакансий: {request.status_code}\n{request.text}"
                    logger.error(error_msg)
                    return False, error_msg
                
                response = request.json()
                
                items = response.get("items", [])
                if not items:
                    break
                
                # Трансформируем каждую вакансию сразу при получении
                for vacancy in items:
                    transformed = _transform_hh_vacancy(vacancy)
                    if transformed:  # Добавляем только если трансформация успешна
                        all_vacancies.append(transformed)
                
                total_pages = response.get("pages", 0)
                if page >= total_pages - 1:
                    break
                
                page += 1
                await asyncio.sleep(0.3)
        
        logger.info(f"get_vacancies_for_sovkom_bank_technology: Успешно получено и трансформировано {len(all_vacancies)} вакансий")
        return True, all_vacancies
    
    except Exception as e:
        error_msg = f"get_vacancies_for_sovkom_bank_technology: Критическая ошибка при получении вакансий Совкомбанк Технологии: {str(e)}"
        logger.error(error_msg)
        return False, error_msg
    
    except Exception as e:
        error_msg = f"get_vacancies_for_sovkom_bank_technology: Критическая ошибка при получении вакансий Совкомбанк Технологии: {str(e)}"
        logger.error(error_msg)
        return False, error_msg

def _transform_hh_vacancy(vacancy: Dict) -> Dict:
    """
    Трансформация одной вакансии из формата HH API в унифицированный формат
    
    Args:
        vacancy: словарь с данными вакансии из HH API
    
    Returns:
        Dict: трансформированная вакансия или None при ошибке
    """
    try:
        if not isinstance(vacancy, dict):
            return None
        
        # Безопасное извлечение данных
        area = vacancy.get("area")
        area_name = area.get("name") if isinstance(area, dict) else None
        
        name = vacancy.get("name", "")
        apply_alternate_url = vacancy.get("apply_alternate_url", "")
        
        employer = vacancy.get("employer")
        employer_name = employer.get("name") if isinstance(employer, dict) else None
        
        address_data = vacancy.get("address")
        raw_address = ""
        
        if isinstance(address_data, dict):
            raw_address = address_data.get("raw", "")
        
        # Формируем унифицированный формат
        return {
            "title": name,
            "city": area_name,
            "url": apply_alternate_url,
            "source": employer_name,
            "raw_address": raw_address
        }
        
    except Exception as e:
        logger.warning(f"_transform_hh_vacancy: Ошибка трансформации вакансии: {e}")
        return None