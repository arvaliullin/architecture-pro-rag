package scraper

import (
	"fmt"
	"regexp"
	"strings"

	"github.com/PuerkitoBio/goquery"
)

// noise перечисляет элементы, которые не несут текста статьи.
const noise = "aside, table, figure, dl, .toc, .mw-editsection, sup.reference, .navbox, .wikia-gallery, style, script"

// skipped перечисляет разделы, которые описывают сериал, а не мир.
var skipped = map[string]bool{
	"quotes":            true,
	"behind the scenes": true,
	"in the books":      true,
	"appearances":       true,
	"image gallery":     true,
	"gallery":           true,
	"family tree":       true,
	"references":        true,
	"notes":             true,
	"see also":          true,
	"external links":    true,
}

var (
	seasonHeading = regexp.MustCompile(`(?i)\bseason \d`)
	citation      = regexp.MustCompile(`\[\d+\]`)
)

// clean превращает HTML статьи в markdown без служебных разделов.
// Текст обрезается по границе блока, как только набрано maxWords слов.
func clean(page string, maxWords int) (string, error) {
	doc, err := goquery.NewDocumentFromReader(strings.NewReader(page))
	if err != nil {
		return "", fmt.Errorf("parse html: %w", err)
	}
	root := doc.Find(".mw-parser-output").First()
	root.Find(noise).Remove()

	var (
		blocks            []string
		headings          []string
		skipPart, skipSub bool
		words             int
	)
	add := func(block string) {
		blocks = append(blocks, headings...)
		headings = nil
		blocks = append(blocks, block)
		words += len(strings.Fields(block))
	}

	root.Children().EachWithBreak(func(_ int, s *goquery.Selection) bool {
		skip := skipPart || skipSub
		switch tag := goquery.NodeName(s); tag {
		case "h2", "h3":
			title := normalize(s.Text())
			if tag == "h2" {
				skipPart = skipped[strings.ToLower(title)]
				headings = nil
			} else if len(headings) > 0 && strings.HasPrefix(headings[len(headings)-1], "### ") {
				headings = headings[:len(headings)-1]
			}
			skipSub = skipped[strings.ToLower(title)]
			skip = skipPart || skipSub
			if !skip && title != "" && !seasonHeading.MatchString(title) {
				headings = append(headings, strings.Repeat("#", int(tag[1]-'0'))+" "+title)
			}
		case "p":
			if text := stripMeta(normalize(s.Text())); !skip && text != "" {
				add(text)
			}
		case "ul", "ol":
			if skip {
				break
			}
			var items []string
			s.ChildrenFiltered("li").Each(func(_ int, li *goquery.Selection) {
				if text := stripMeta(normalize(li.Text())); text != "" {
					items = append(items, "- "+text)
				}
			})
			if len(items) > 0 {
				add(strings.Join(items, "\n"))
			}
		}
		return words < maxWords
	})

	if len(blocks) == 0 {
		return "", fmt.Errorf("%w: empty article", ErrMissingPage)
	}
	return strings.Join(blocks, "\n\n"), nil
}

func normalize(text string) string {
	text = citation.ReplaceAllString(text, "")
	text = strings.NewReplacer("{", "", "}", "", "\u2019", "'", "\u2018", "'").Replace(text)
	return strings.Join(strings.Fields(text), " ")
}
