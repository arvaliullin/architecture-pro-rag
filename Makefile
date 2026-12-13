.DEFAULT_GOAL := help

.PHONY: help
help: ## Показать список команд
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_-]+:.*## / {printf "  %-16s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

.PHONY: up
up: ## Собрать и запустить стек в Docker
	- docker compose -f deployments/docker-compose.yaml up -d --build

.PHONY: down
down: ## Остановить стек и удалить тома
	- docker compose -f deployments/docker-compose.yaml down -v

.PHONY: ps
ps: ## Показать контейнеры стека
	- docker compose -f deployments/docker-compose.yaml ps

.PHONY: logs
logs: ## Показать журналы RAG-сервиса и веб-чата
	- docker compose -f deployments/docker-compose.yaml logs -f rag web

.PHONY: scrape
scrape: ## Подготовить базу знаний
	go run github.com/arvaliullin/architecture-pro-rag/cmd/scraper

.PHONY: index
index: ## Построить векторный индекс базы знаний
	uv run build-index

.PHONY: rag
rag: ## Запустить RAG-сервис локально
	uv run rag-server

.PHONY: web-install
web-install: ## Установить зависимости фронтенда
	npm --prefix web/rag ci

.PHONY: web-build
web-build: web-install ## Собрать фронтенд в web/rag/dist
	npm --prefix web/rag run build

.PHONY: web-dev
web-dev: ## Запустить фронтенд с прокси на веб-сервис
	npm --prefix web/rag run dev

.PHONY: web
web: web-build ## Запустить веб-чат локально
	go run github.com/arvaliullin/architecture-pro-rag/cmd/web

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
