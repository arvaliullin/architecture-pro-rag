package scraper

import (
	"os"
	"path/filepath"
	"strings"
	"unicode"
)

// publish пишет документы во временный каталог и подменяет им dir.
func publish(dir string, docs []document) error {
	tmp, err := os.MkdirTemp(filepath.Dir(dir), ".knowledge_base-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(tmp)

	for _, doc := range docs {
		if err := os.WriteFile(filepath.Join(tmp, doc.name), []byte(doc.text), 0o644); err != nil {
			return err
		}
	}
	if err := os.Chmod(tmp, 0o755); err != nil {
		return err
	}
	if err := os.RemoveAll(dir); err != nil {
		return err
	}
	return os.Rename(tmp, dir)
}

func slug(name string) string {
	return strings.Trim(strings.Map(func(r rune) rune {
		if unicode.IsLetter(r) || unicode.IsDigit(r) {
			return unicode.ToLower(r)
		}
		return '-'
	}, name), "-")
}
