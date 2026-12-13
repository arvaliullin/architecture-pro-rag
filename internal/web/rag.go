// Package web отдает веб-чат и передает вопросы в RAG-сервис.
package web

import (
	"context"
	"fmt"
	"time"

	"github.com/go-resty/resty/v2"
)

// Source описывает чанк, на который опирался ответ.
type Source struct {
	ChunkID string  `json:"chunk_id"`
	Source  string  `json:"source"`
	Section string  `json:"section"`
	Score   float64 `json:"score"`
}

// Answer повторяет ответ POST /api/chat RAG-сервиса.
type Answer struct {
	Answer  string   `json:"answer"`
	Steps   []string `json:"steps"`
	Known   bool     `json:"known"`
	Sources []Source `json:"sources"`
}

// Rag обращается к REST API RAG-сервиса.
type Rag struct {
	client *resty.Client
}

// NewRag создает клиент RAG-сервиса.
func NewRag(baseURL string, timeout time.Duration) *Rag {
	return &Rag{client: resty.New().SetBaseURL(baseURL).SetTimeout(timeout)}
}

// Ask задает вопрос и возвращает ответ с шагами и источниками.
func (r *Rag) Ask(ctx context.Context, question string) (Answer, error) {
	var answer Answer
	resp, err := r.client.R().
		SetContext(ctx).
		SetBody(map[string]string{"question": question}).
		SetResult(&answer).
		Post("/api/chat")
	if err != nil {
		return Answer{}, fmt.Errorf("ask rag: %w", err)
	}
	if resp.IsError() {
		return Answer{}, fmt.Errorf("ask rag: status %d", resp.StatusCode())
	}
	return answer, nil
}
