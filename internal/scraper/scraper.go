// Package scraper собирает базу знаний из статей вики и прячет исходную вселенную за словарем замен.
package scraper

import (
	"context"
	"fmt"
	"path/filepath"
	"strings"

	"github.com/rs/zerolog"
	"golang.org/x/sync/errgroup"

	"github.com/arvaliullin/architecture-pro-rag/internal/config"
)

type document struct {
	name  string
	text  string
	words int
}

// Run загружает статьи и сохраняет по одному документу на сущность в knowledge_base.
// Каталог заменяется целиком только после проверки всех документов.
func Run(ctx context.Context, cfg *config.Scraper, fandom *Fandom, log zerolog.Logger) error {
	terms, err := readTerms(filepath.Join(cfg.DataDir, "terms_map.json"))
	if err != nil {
		return err
	}

	docs := make([]document, len(titles))
	g, ctx := errgroup.WithContext(ctx)
	g.SetLimit(cfg.Workers)
	for i, title := range titles {
		g.Go(func() error {
			doc, err := build(ctx, fandom, terms, title, cfg.MaxWords)
			if err != nil {
				return fmt.Errorf("page %q: %w", title, err)
			}
			log.Info().Str("page", title).Str("file", doc.name).Int("words", doc.words).Msg("page ready")
			docs[i] = doc
			return nil
		})
	}
	if err := g.Wait(); err != nil {
		return err
	}

	total := 0
	for _, doc := range docs {
		total += doc.words
	}
	if err := publish(filepath.Join(cfg.DataDir, "knowledge_base"), docs); err != nil {
		return err
	}
	log.Info().Int("documents", len(docs)).Int("words", total).Msg("knowledge base ready")
	return nil
}

func build(ctx context.Context, fandom *Fandom, terms *dictionary, title string, maxWords int) (document, error) {
	alias, err := terms.alias(title)
	if err != nil {
		return document{}, err
	}
	page, err := fandom.Fetch(ctx, title)
	if err != nil {
		return document{}, err
	}
	body, err := clean(page, maxWords)
	if err != nil {
		return document{}, err
	}
	text := "# " + alias + "\n\n" + terms.replace(body) + "\n"
	if err := terms.leakCheck(text); err != nil {
		return document{}, err
	}
	return document{name: slug(alias) + ".md", text: text, words: len(strings.Fields(text))}, nil
}
