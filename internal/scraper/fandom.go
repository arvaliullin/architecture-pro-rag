package scraper

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"time"

	"github.com/go-resty/resty/v2"
)

// Fandom загружает HTML страниц через MediaWiki API и кеширует ответы на диске.
type Fandom struct {
	endpoint string
	cacheDir string
	http     *resty.Client
}

// NewFandom создает клиента для api.php по адресу endpoint.
func NewFandom(endpoint, cacheDir string, timeout time.Duration) *Fandom {
	client := resty.New().
		SetTimeout(timeout).
		SetRetryCount(3).
		SetRetryWaitTime(time.Second).
		SetRetryMaxWaitTime(10 * time.Second).
		AddRetryCondition(func(r *resty.Response, err error) bool {
			return err == nil && (r.StatusCode() == http.StatusTooManyRequests || r.StatusCode() >= http.StatusInternalServerError)
		})
	return &Fandom{endpoint: endpoint, cacheDir: cacheDir, http: client}
}

type parseResponse struct {
	Parse struct {
		Text string `json:"text"`
	} `json:"parse"`
	Error *struct {
		Info string `json:"info"`
	} `json:"error"`
}

// Fetch возвращает HTML страницы title, сначала проверяя кеш.
func (f *Fandom) Fetch(ctx context.Context, title string) (string, error) {
	path := filepath.Join(f.cacheDir, strings.ReplaceAll(title, " ", "_")+".json")
	data, err := os.ReadFile(path)
	cached := err == nil
	if !cached {
		if !errors.Is(err, os.ErrNotExist) {
			return "", fmt.Errorf("read cache: %w", err)
		}
		if data, err = f.download(ctx, title); err != nil {
			return "", err
		}
	}

	var resp parseResponse
	if err := json.Unmarshal(data, &resp); err != nil {
		return "", fmt.Errorf("decode response: %w", err)
	}
	if resp.Error != nil {
		return "", fmt.Errorf("%w: %s", ErrMissingPage, resp.Error.Info)
	}
	if !cached {
		if err := os.MkdirAll(f.cacheDir, 0o755); err != nil {
			return "", err
		}
		if err := os.WriteFile(path, data, 0o644); err != nil {
			return "", fmt.Errorf("write cache: %w", err)
		}
	}
	return resp.Parse.Text, nil
}

func (f *Fandom) download(ctx context.Context, title string) ([]byte, error) {
	resp, err := f.http.R().
		SetContext(ctx).
		SetQueryParams(map[string]string{
			"action":        "parse",
			"page":          title,
			"prop":          "text",
			"format":        "json",
			"formatversion": "2",
			"redirects":     "1",
		}).
		Get(f.endpoint)
	if err != nil {
		return nil, fmt.Errorf("request: %w", err)
	}
	if resp.StatusCode() != http.StatusOK {
		return nil, fmt.Errorf("status %s", resp.Status())
	}
	return resp.Body(), nil
}
