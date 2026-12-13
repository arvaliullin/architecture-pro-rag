package web

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"strings"

	"github.com/rs/zerolog"
)

// Asker отвечает на вопрос по базе знаний.
type Asker interface {
	Ask(ctx context.Context, question string) (Answer, error)
}

type chatTurn struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type chatRequest struct {
	Messages []chatTurn `json:"messages"`
}

type chatResponse struct {
	Content string `json:"content"`
}

// Chat принимает историю чата и отвечает на последний вопрос пользователя.
type Chat struct {
	rag    Asker
	logger zerolog.Logger
}

// NewChat собирает обработчик чата.
func NewChat(rag Asker, logger zerolog.Logger) *Chat {
	return &Chat{rag: rag, logger: logger}
}

// ServeHTTP задает вопрос RAG-сервису и возвращает ответ в markdown.
func (c *Chat) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	var req chatRequest
	if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<20)).Decode(&req); err != nil {
		http.Error(w, "bad request", http.StatusBadRequest)
		return
	}
	question := lastQuestion(req.Messages)
	if question == "" {
		http.Error(w, "bad request", http.StatusBadRequest)
		return
	}

	answer, err := c.rag.Ask(r.Context(), question)
	if err != nil {
		c.logger.Error().Err(err).Msg("chat reply")
		http.Error(w, "chat failed", http.StatusBadGateway)
		return
	}

	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(chatResponse{Content: format(answer)})
}

func lastQuestion(messages []chatTurn) string {
	for i := len(messages) - 1; i >= 0; i-- {
		if messages[i].Role == "user" {
			return strings.TrimSpace(messages[i].Content)
		}
	}
	return ""
}

func format(answer Answer) string {
	var b strings.Builder
	if len(answer.Steps) > 0 {
		b.WriteString("**Шаги**\n\n")
		for _, step := range answer.Steps {
			b.WriteString(step)
			b.WriteString("\n")
		}
		b.WriteString("\n")
	}
	fmt.Fprintf(&b, "**Ответ:** %s", answer.Answer)
	if answer.Known && len(answer.Sources) > 0 {
		sources := make([]string, 0, len(answer.Sources))
		for _, source := range answer.Sources {
			sources = append(sources, fmt.Sprintf("`%s` %.2f", source.ChunkID, source.Score))
		}
		fmt.Fprintf(&b, "\n\nИсточники: %s", strings.Join(sources, ", "))
	}
	return b.String()
}
