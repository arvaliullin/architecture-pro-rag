package scraper

import (
	"regexp"
	"strings"
)

var metaSentence = regexp.MustCompile(`(?i)` + strings.Join([]string{
	`portrayed by`,
	`voiced by`,
	`\bHBO\b`,
	`\bTV\b`,
	`\bthe show\b`,
	`\bseasons?\b`,
	`\bepisodes?\b`,
	`\bactor\b`,
	`\bactress\b`,
	`\bnovels?\b`,
	`\bin the books\b`,
	`George R\.? ?R\.? Martin`,
	`A Song of Ice and Fire`,
}, "|"))

// stripMeta убирает предложения про съемки, актеров и книги.
func stripMeta(text string) string {
	var kept []string
	for _, sentence := range sentences(text) {
		if !metaSentence.MatchString(sentence) {
			kept = append(kept, sentence)
		}
	}
	return strings.Join(kept, " ")
}

func sentences(text string) []string {
	var out []string
	start := 0
	for i := 0; i < len(text)-1; i++ {
		if strings.ContainsRune(".!?", rune(text[i])) && text[i+1] == ' ' {
			out = append(out, text[start:i+1])
			start = i + 2
		}
	}
	if start < len(text) {
		out = append(out, text[start:])
	}
	return out
}
