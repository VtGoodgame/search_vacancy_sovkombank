import os

# email пользователя которому отправлять результаты поиска
EMAIL = os.environ.get("EMAIL", "")
# пароль приложения для smtp сервиса
PASSWORD_SMTP = os.environ.get("PASSWORD_SMTP", "")
#  email приложения для smtp сервиса
BOT_EMAIL = os.environ.get("BOT_EMAIL", "")

# Selenium настройки (для Docker)
SELENIUM_HOST = os.environ.get("SELENIUM_HOST", "")
SELENIUM_PORT = int(os.environ.get("SELENIUM_PORT", "4444")) if os.environ.get("SELENIUM_PORT") else 4444