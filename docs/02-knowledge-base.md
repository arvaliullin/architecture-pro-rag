# Задание 2. Подготовка базы знаний

`make scrape` скачивает 39 статей [Game of Thrones fandom](https://gameofthrones.fandom.com/wiki/Game_of_Thrones), очищает их от разметки и служебных разделов и сохраняет в [data/knowledge_base/](../data/knowledge_base/), по одному документу на сущность.

Термины заменяются по словарю [data/terms_map.json](../data/terms_map.json): `Jon Snow` -> `Ardan Vell`, `Iron Throne` -> `Ashen Seat`, `Westeros` -> `Valdrenn`. Ключевые названия подобраны вручную, остальные имена сгенерированы из слогов. Если в тексте остался исходный термин, сборка падает.
