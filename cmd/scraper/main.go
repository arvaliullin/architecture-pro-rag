package main

import (
	"context"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"

	"github.com/rs/zerolog"

	"github.com/arvaliullin/architecture-pro-rag/internal/config"
	"github.com/arvaliullin/architecture-pro-rag/internal/scraper"
)

// main собирает базу знаний из статей вики.
func main() {
	log := zerolog.New(zerolog.ConsoleWriter{Out: os.Stderr}).With().Timestamp().Logger()

	cfg, err := config.LoadScraper()
	if err != nil {
		log.Fatal().Err(err).Msg("load config")
	}

	ctx, cancel := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer cancel()

	fandom := scraper.NewFandom(cfg.BaseURL, filepath.Join(cfg.DataDir, "raw"), cfg.Timeout)
	if err := scraper.Run(ctx, cfg, fandom, log); err != nil {
		cancel()
		log.Fatal().Err(err).Msg("scrape")
	}
}
