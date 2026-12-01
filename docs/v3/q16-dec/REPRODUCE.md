# Проверка доказательств Q16

Скачайте оригинальные ZIP успешных заданий в два каталога. В каждом используйте имена api31.zip, api34.zip, api35.zip и api36.zip. Для исходного API 34 используется attempt 2. [Исходный CI](https://github.com/bmv2002qq-star/Glucopapa/actions/runs/46715677309) · [CI кандидата](https://github.com/bmv2002qq-star/Glucopapa/actions/runs/46749677358)

```sh
python3 docs/v3/q16-dec/verify_android.py baseline
python3 docs/v3/q16-dec/verify_android.py baseline --candidate candidate --metadata candidate-metadata.json
```

В метаданных кандидата укажите номер запуска, точный SHA из GitHub и артефакты вида `{"run": 46749677358, "sha": "…", "artifacts": {"31": {"id": 1, "digest": "sha256:…"}}}`. Ключи artifacts — 31, 34, 35, 36. Проверка сопоставляет наборы тестов, XML, CRC и хеши APK обоих режимов, assets и итоговые статусы.

Исходники тестов JVM и SQLite mirror находятся в проверенном входном архиве. Для JVM используются тесты из Q16_BIND_INPUT_CUT_QA.zip и initial_context_host из Q16_v039_CONSOLIDATED_QA.zip. Q16_COVERAGE_SQLITE_QA.zip содержит verify_coverage.py и исходный JSON для побайтного сравнения. Проверенные выводы сохранены в [evidence](evidence/).
