import logging
import aiosmtplib
from  email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)

class SimpleMailClient:
    """
    Асинхронный почтовый клиент для отправки сообщений
    """
    
    def __init__(self, email: str, password: str):
        """
        Инициализация почтового клиента
        
        Args:
            email: email с которого будут отправляться письма
            password: Пароль приложения
        """
        self.email = email
        self.password = password
        self.smtp_server = "smtp.yandex.ru"
        self.imap_server = "imap.yandex.ru"
        
        # Параметры подключения
        self.smtp_port = 465  # SSL порт
        self.imap_port = 993  # SSL порт
        
        logger.info(f"📧 Асинхронный почтовый сервис инициализирован: {self.email}")
    
    async def send(self, to_email: str, subject: str, body: str, is_html: bool = False) -> bool:
        """
        Асинхронная отправка письма
        
        Args:
            to_email: Кому отправить
            subject: Тема письма
            body: Тело письма
            is_html: True если тело в HTML формате
        
        Returns:
            bool: True если отправлено успешно
        """
        try:
            # Создаем письмо
            msg = MIMEMultipart()
            msg['From'] = self.email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Добавляем тело
            if is_html:
                msg.attach(MIMEText(body, 'html', 'utf-8'))
            else:
                msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # Асинхронная отправка через aiosmtplib
            await aiosmtplib.send(
                msg,
                hostname=self.smtp_server,
                port=self.smtp_port,
                username=self.email,
                password=self.password,
                use_tls=True
            )
            
            logger.info(f"✅SimpleMailClient.send: Письмо отправлено на {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"❌SimpleMailClient.send: Ошибка отправки: {e}")
            return False