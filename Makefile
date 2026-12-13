.DEFAULT_GOAL := help

.PHONY: help
help: ## Показать список команд
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_-]+:.*## / {printf "  %-16s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

.PHONY: up
up: ## Запустить стек в Docker
	- docker compose -f deployments/docker-compose.yaml up -d

.PHONY: down
down: ## Остановить стек и удалить тома
	- docker compose -f deployments/docker-compose.yaml down -v

.PHONY: ps
ps: ## Показать контейнеры стека
	- docker compose -f deployments/docker-compose.yaml ps

.PHONY: scrape
scrape: ## Подготовить базу знаний
	go run github.com/arvaliullin/architecture-pro-rag/cmd/scraper

.PHONY: index
index: ## Построить векторный индекс базы знаний
	uv run build-index

.PHONY: install-deps
install-deps: ## Установить инструменты разработки
	go install github.com/golangci/golangci-lint/v2/cmd/golangci-lint@latest

.PHONY: fmt
fmt: ## Отформатировать Go-код
	go fmt ./...

.PHONY: lint
lint: ## Проверить Go-код линтером
	golangci-lint run ./...

.PHONY: check
check: fmt lint ## Отформатировать и проверить
