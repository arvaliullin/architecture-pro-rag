package scraper

import "errors"

var (
	// ErrMissingPage означает, что вики не вернула текст страницы.
	ErrMissingPage = errors.New("missing page")
	// ErrLeak означает, что в тексте остался исходный термин вселенной.
	ErrLeak = errors.New("source term leaked")
	// ErrUnknownTitle означает, что словарь не переводит заголовок страницы полностью.
	ErrUnknownTitle = errors.New("title not covered by terms map")
)
