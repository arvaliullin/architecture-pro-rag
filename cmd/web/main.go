package main

import (
	"context"
	"errors"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/rs/zerolog"

	"github.com/arvaliullin/architecture-pro-rag/internal/config"
	"github.com/arvaliullin/architecture-pro-rag/internal/web"
)

func main() {
	log := zerolog.New(os.Stdout).With().Timestamp().Logger()

	cfg, err := config.LoadWeb()
	if err != nil {
		log.Fatal().Err(err).Msg("load config")
	}

	ctx, cancel := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer cancel()

	chat := web.NewChat(web.NewRag(cfg.RagURL, cfg.Timeout), log)
	server := &http.Server{
		Addr:              cfg.Address,
		Handler:           web.NewRouter(chat, os.DirFS(cfg.StaticDir), log),
		ReadHeaderTimeout: 5 * time.Second,
	}

	go func() {
		log.Info().Str("address", cfg.Address).Str("rag", cfg.RagURL).Msg("web started")
		if err := server.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			log.Fatal().Err(err).Msg("listen")
		}
	}()

	<-ctx.Done()
	shutdownCtx, stop := context.WithTimeout(context.Background(), 10*time.Second)
	defer stop()
	server.Shutdown(shutdownCtx)
}
