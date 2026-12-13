package scraper

import (
	"encoding/json"
	"fmt"
	"maps"
	"os"
	"regexp"
	"slices"
	"strings"
)

// markers выдают исходную вселенную в любом регистре и даже в составе других слов, например Westerosi.
var markers = []string{
	"Game of Thrones", "Westeros", "Essos", "Valyria", "Dothraki", "Khaleesi",
	"Targaryen", "Lannister", "Baratheon", "Greyjoy", "Tyrell", "Martell",
	"Winterfell", "Iron Throne", "Night's Watch", "White Walker", "Seven Kingdoms",
	"Littlefinger", "Kingslayer", "Direwolf", "Wildling",
}

// dictionary заменяет исходные термины на вымышленные.
// После создания только читается и безопасна для конкурентного использования.
type dictionary struct {
	aliases map[string]string
	pattern *regexp.Regexp
	leaks   *regexp.Regexp
}

func readTerms(path string) (*dictionary, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var aliases map[string]string
	if err := json.Unmarshal(data, &aliases); err != nil {
		return nil, fmt.Errorf("decode terms: %w", err)
	}

	keys := slices.Collect(maps.Keys(aliases))
	slices.SortFunc(keys, func(a, b string) int { return len(b) - len(a) })

	pattern, err := regexp.Compile(`\b(` + alternation(keys) + `)('s|s)?\b('?)`)
	if err != nil {
		return nil, err
	}
	leaks, err := regexp.Compile(`(?i:\b(?:` + alternation(markers) + `))|\b(?:` + alternation(keys) + `)\b`)
	if err != nil {
		return nil, err
	}
	d := &dictionary{aliases: aliases, pattern: pattern, leaks: leaks}
	for _, key := range keys {
		if err := d.leakCheck(aliases[key]); err != nil {
			return nil, fmt.Errorf("alias of %q: %w", key, err)
		}
	}
	return d, nil
}

func alternation(words []string) string {
	quoted := make([]string, len(words))
	for i, word := range words {
		quoted[i] = regexp.QuoteMeta(word)
	}
	return strings.Join(quoted, "|")
}

// replace подставляет вымышленные термины и сохраняет окончания s, 's и s'.
func (d *dictionary) replace(text string) string {
	return d.pattern.ReplaceAllStringFunc(text, func(match string) string {
		groups := d.pattern.FindStringSubmatch(match)
		key, suffix, apostrophe := groups[1], groups[2], groups[3]
		alias := d.aliases[key]
		switch {
		case suffix == "s" && strings.HasSuffix(alias, "s"):
			suffix = "es"
		case suffix == "" && apostrophe != "" && strings.HasSuffix(key, "s") && !strings.HasSuffix(alias, "s"):
			suffix = "'s"
			apostrophe = ""
		}
		return alias + suffix + apostrophe
	})
}

// leakCheck возвращает ErrLeak, если в тексте остался исходный термин.
func (d *dictionary) leakCheck(text string) error {
	if found := d.leaks.FindString(text); found != "" {
		return fmt.Errorf("%w: %q", ErrLeak, found)
	}
	return nil
}

// alias переводит заголовок страницы тем же словарем, что и текст.
func (d *dictionary) alias(title string) (string, error) {
	alias := d.replace(title)
	if alias == title || d.leakCheck(alias) != nil {
		return "", fmt.Errorf("%w: %q", ErrUnknownTitle, title)
	}
	return alias, nil
}
