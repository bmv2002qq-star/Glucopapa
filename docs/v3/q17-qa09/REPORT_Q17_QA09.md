# Q17 · QA-09 · нативные квитанции и восстановление

Тестовая ветка `qa/v3-q17-native-receipts-qa09`. Базовый ref Q14 `a13ed0e6b1cf8a685199351d0cedf1cc1fbd5e21`, восстановление `0cbcbfaa7d47ae176a5d5bc1bfd35764eb6b66fe`, дерево Q14 v043/schema17. Архив SHA-256 `8fb979bce664ffcdcce0c9b3f2cee226014f157748d878f336192adb61eb720a`, внутренний ZIP `501b7f6b901a15fe6a632dc64e81aed56c8be75fd74528041f307756bcbcc1b5`. Манифест 231/231. SHA-256 исходного теста `96a658446f3bdb8c5e4b6983ce00385bf334600a3fd6a4b5ece69b9236a0bca6`. [Исходное восстановление](https://github.com/bmv2002qq-star/Glucopapa/actions/runs/46499202114)

## Матрица на SHA cf67e2e1c15b5a7da4c343fea31a0f85b64f1d83

| Сценарий инструментария | API 31 | API 34 | API 35 | API 36 |
| --- | --- | --- | --- | --- |
| stableNativeKeyReturnsExistingReceiptWithoutNewFact | PASS | PASS | PASS | PASS |
| changedPayloadUnderSameKeyFails | PASS | PASS | PASS | PASS |
| revokedOwnerCannotReplayKnownKey | PASS | PASS | PASS | PASS |
| receiptMatchesStoredFactInSameSnapshot | PASS | PASS | PASS | PASS |
| backupBeforeFactRemovesEvidenceButDoesNotAuthorizeReplay | PASS | PASS | PASS | PASS |
| backupAfterFactRetainsMatchingReceipt | PASS | PASS | PASS | PASS |

API 31 запускается первым. Остальные три API запускаются после его успеха. Новый workflow готовит изолированное дерево из локального архива, вносит только инструментальный класс и проверяет точные ID исходных XML. Историческая ошибка Maven HTTP 429 в QA-08 относится к другому запуску. [CI QA-09](https://github.com/bmv2002qq-star/Glucopapa/actions/runs/46914635438)

```sh
python3 qa-transfer/q17/qa09/prepare.py qa-android
bash qa-transfer/q17/qa09/run.sh
python3 qa-transfer/q17/qa09/verify.py qa-android/app/build/outputs/androidTest-results
```

Команда запуска использует одноразовый Android-эмулятор, Java 17, Gradle 8.10.2, AGP 8.7.3, Kotlin 2.0.21 и compileSdk 35. Исходный тест не редактировался. Production Kotlin, схема, формулы, права и HTML сохранены.

## Что остаётся вне QA-09

- N02/N03/N06/N07/N09/N10: этот класс характеризует низкоуровневые операции, повтор стабильного ключа, конфликт, отзыв роли и SQLite restore. Полные пользовательские сценарии требуют настоящей очереди владельца, безопасного readback, проверки профиля и поведения при потерянном ответе. После backup до записи отсутствие квитанции означает неизвестный исход. Сценарий не посылает повторного запроса. Process-local epoch меняется в процессе и не является долговечной отметкой.
- N01/N04/N05/N08/N11–N16: в объёме QA-09 остаются открытыми. Отдельно требуются реальный отказ в диалоге, смерть процесса, гонка, другой нативный владелец, независимость фактов еды и укола, проверенная привязка, история исправлений и защита мостов.
- Следующий рубеж обсуждения. `GfV3Q07OwnerQueue.kt` и `GfV3Q07InjectionFacts.kt` задают долговечный идентификатор подтверждённого намерения и момент его фиксации. `GfV3NativeModuleGateway.kt`, `GfV3NativeWriter.kt` и `GfV3Storage.kt` определяют роль и чтение факта, квитанции и происхождения в одном доверенном снимке. `GfV3RestoreFence.kt` и `GfV3EncryptedSnapshot.kt` задают правила переживания restore. Без доказательства исход остаётся UNKNOWN, повтор автоматически не отправляется. `GfV3Q04MealFacts.kt` сохраняет факт еды независимо. Q13 читает только отдельную явно подтверждённую связь с ID/версией обеих записей и ревизией через свой существующий scoped-порт.
- Q17 остаётся на 5/10. Полная приёмка, медицинские расчёты, запись из Q17, реальный телефон и автоматическое повторение за пределами QA-09.

Первый QA-09 прервался до эмулятора с `sdkmanager: command not found` (код 127). Android не запускался. Удалён дополнительный вызов sdkmanager, возвращена конфигурация проверенного runner QA-08. Изменён только workflow, тест и исходники сохранили SHA. [Первый запуск](https://github.com/bmv2002qq-star/Glucopapa/actions/runs/46914338821)

Независимый разбор N08. В ветке раннего ответа по квитанции `GfV3NativeWriter.kt` запрашивает профиль, домен, ID, отпечаток и ревизию. В этой ветке отсутствует явная сверка `source_module` до возврата, проверка владельца типа события расположена ниже. Это открытая гипотеза контроля доступа для отдельной нативной проверки, итог QA-09 её не закрывает.

Итог 24/24 на четырёх API. Четыре оригинальных ZIP сверены с SHA-256 из GitHub, CRC прошёл. На каждом API в исходном XML ровно шесть разных тестов ожидаемого класса, без ошибок и пропусков. Подтверждены SHA источника и теста, а также один и тот же SHA коммита. [Машиночитаемые доказательства](android-results.json)

Точного нативного потребителя связи еды и введения для Q13 в переданном восстановленном дереве нет. `GfV3Q13CgmEvidence.kt` и `GfV3Q13CgmHost.kt` обслуживают доказательства CGM. Место будущего подключения связи следует сверить в принятом дереве Q13 после согласования контракта.
