// Package config читает настройки процессов из переменных окружения.
package config

import (
	"fmt"
	"time"

	"github.com/kelseyhightower/envconfig"
)

// Scraper задает источник страниц и параметры сборки базы знаний.
type Scraper struct {
	BaseURL  string        `envconfig:"SCRAPER_BASE_URL" default:"https://gameofthrones.fandom.com/api.php"`
	DataDir  string        `envconfig:"SCRAPER_DATA_DIR" default:"data"`
	Timeout  time.Duration `envconfig:"SCRAPER_TIMEOUT" default:"30s"`
	MaxWords int           `envconfig:"SCRAPER_MAX_WORDS" default:"2500"`
	Workers  int           `envconfig:"SCRAPER_WORKERS" default:"4"`
}

// LoadScraper читает настройки скрапера.
func LoadScraper() (*Scraper, error) {
	var cfg Scraper
	if err := envconfig.Process("", &cfg); err != nil {
		return nil, fmt.Errorf("read environment: %w", err)
	}
	if cfg.MaxWords <= 0 || cfg.Workers <= 0 {
		return nil, fmt.Errorf("SCRAPER_MAX_WORDS and SCRAPER_WORKERS must be positive")
	}
	return &cfg, nil
}

// Web задает адрес веб-чата, каталог собранного фронтенда и RAG-сервис.
type Web struct {
	Address   string        `envconfig:"WEB_ADDRESS" default:":8080"`
	StaticDir string        `envconfig:"WEB_STATIC_DIR" default:"web/rag/dist"`
	RagURL    string        `envconfig:"WEB_RAG_URL" default:"http://127.0.0.1:8000"`
	Timeout   time.Duration `envconfig:"WEB_TIMEOUT" default:"180s"`
}

// LoadWeb читает настройки веб-чата.
func LoadWeb() (*Web, error) {
	var cfg Web
	if err := envconfig.Process("", &cfg); err != nil {
		return nil, fmt.Errorf("read environment: %w", err)
	}
	return &cfg, nil
}
