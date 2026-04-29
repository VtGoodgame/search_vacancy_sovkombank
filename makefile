# Makefile для управления Docker Compose
.PHONY: help build up down stop restart logs clean ps

# Цвета для вывода
GREEN  := \033[0;32m
YELLOW := \033[0;33m
RED    := \033[0;31m
NC     := \033[0m # No Color

# Переменные
COMPOSE_FILE := docker-compose.yml
PROJECT_NAME := vacancy-parser

help: ## Показать это сообщение
	@echo "$(GREEN)Доступные команды:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(YELLOW)%-15s$(NC) %s\n", $$1, $$2}'

build: ## Собрать образы
	@echo "$(GREEN)📦 Сборка образов...$(NC)"
	docker-compose -f $(COMPOSE_FILE) build

up: ## Запустить контейнеры в фоне
	docker-compose -f $(COMPOSE_FILE) up -d
	@echo "$(GREEN)✅ Контейнеры запущены$(NC)"
	@make ps

down: ## Остановить и удалить контейнеры
	@echo "$(RED)🛑 Остановка контейнеров...$(NC)"
	docker-compose -f $(COMPOSE_FILE) down

stop: ## Остановить контейнеры (без удаления)
	@echo "$(YELLOW)⏸️  Пауза контейнеров...$(NC)"
	docker-compose -f $(COMPOSE_FILE) stop

start: ## Запустить остановленные контейнеры
	@echo "$(GREEN)▶️  Запуск остановленных контейнеров...$(NC)"
	docker-compose -f $(COMPOSE_FILE) start

restart: ## Перезапустить контейнеры
	@echo "$(YELLOW)🔄 Перезапуск контейнеров...$(NC)"
	docker-compose -f $(COMPOSE_FILE) restart

logs: ## Показать логи (Ctrl+C для выхода)
	docker-compose -f $(COMPOSE_FILE) logs -f

logs-vacancy: ## Логи только vacancy-parser
	docker-compose -f $(COMPOSE_FILE) logs -f vacancy-parser

logs-selenium: ## Логи только selenium
	docker-compose -f $(COMPOSE_FILE) logs -f selenium

ps: ## Показать статус контейнеров
	@echo "$(GREEN)📊 Статус контейнеров:$(NC)"
	@docker-compose -f $(COMPOSE_FILE) ps

clean: down ## Полная очистка (удалить контейнеры, образы, volumes)
	docker-compose -f $(COMPOSE_FILE) down -v --rmi all --remove-orphans
	@echo "$(GREEN)✅ Очистка завершена$(NC)"

env: ## Показать переменные окружения
	@echo "$(GREEN)📋 Переменные окружения:$(NC)"
	@cat .env 2>/dev/null || echo "$(RED)❌ Файл .env не найден$(NC)"