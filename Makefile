.PHONY: up
up:
	- docker compose -f deployments/docker-compose.yaml up -d

.PHONY: down
down:
	- docker compose -f deployments/docker-compose.yaml down -v

.PHONY: ps
ps:
	- docker compose -f deployments/docker-compose.yaml ps
