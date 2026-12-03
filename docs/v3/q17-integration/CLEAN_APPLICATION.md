# Правило чистого приложения — Q17 / последующие этапы

Решение владельца: не добавлять диагностические экраны, дубли интерфейса, демонстрационные заглушки и искусственные данные в устанавливаемое приложение.

## Что уже удалено
- Q17-qa-readonly-template.html — отдельный диагностический экран, удалён коммитом cde4202f0c8876e8c98d26a0748b2f73fb27bfd6. В Android assets он не включался.
- Согласованный Q17 v0.3.8 остаётся оригинальным reference вне app/src/main, без изменения дизайна.
- Q17QaReadOnlyConsumer находится только в QA overlay androidTest, не в основном коде приложения.

## Инвентаризация принятого исходного архива
Базовый ZIP QA-12/13: 270 файлов, 190 в app/src/main, 75 в app/src/androidTest, 5 прочих. Восстановленный принятый снимок с наложениями — 273 файла; эти цифры не следует смешивать.
Статический поиск имён в основном коде обнаружил 14 кандидатов, каждый имеет хотя бы одну ссылку из main. Это не доказывает, что все маршруты достижимы, но запрещает их удаление только по названию.

| Кандидат | Обнаруженные зависимости в main |
|---|---|
| GFSafetyV3DiagnosticAdapter | GFCgmEvidencePolicyV3, GFHighLowInputGateV3, GfV3Q10OfflineDiagnostics |
| GfV3Q07DisplaySamples | GfV3Q07DisplayProjection, GfV3Storage |
| GfV3Q07ResearchLink | NativeModuleGateway, NativeWriter, InjectionFacts, OwnerQueue, SourceEvidence, Storage, YearHistory |
| GfV3Q07ResearchProtocolSetting | DomainWriter, NativeWriter, Q07ResearchSettingEvidence, Q16 history/lineage/COB |
| GfV3Q07ResearchSettingEvidence | NativeWriter, Q14SourceEvidence, Q16Q07ProtocolEvidence |
| GfV3Q10OfflineDiagnostics | Q10ReadAdapter, MainActivity |
| GfV3Q14DiagnosticContract | NativeModuleGateway, DiagnosticPort, MealEvidence, Storage |
| GfV3Q14DiagnosticPort | NativeModuleGateway, SourceEvidence, UiBridge, Storage |
| GfV3Q14FreshResearch | Storage |
| GfV3Q14QaBackupGuard | EncryptedSnapshot |
| GfV3Q14RecordedResearch | NativeModuleGateway, ResearchProtocolSetting, ResearchPublication, Q16RecordedCob, Storage |
| GfV3Q14ResearchProtocolSetting | DomainWriter, NativeWriter, Q16RecordedCob, Storage |
| GfV3Q14ResearchPublication | Storage |
| Q14QaArchiveValidation | Q14QaBackupGuard |

## Правило удаления
Тестовые архивы, оригинальные отчёты и инструментальные сценарии хранятся отдельно от app/src/main. Нельзя считать механизм защиты, проверку валидности, журнал ошибок, отказоустойчивость или предусмотренный пользователем исследовательский модуль мусором только из-за имени. Устаревшие реализации исключать после проверки вызывающих маршрутов и при сохранении функционального контракта. Не удалять исторические доказательства и не переписывать принятый Git-снимок.

## Приёмка чистой сборки
- Один согласованный пользовательский маршрут вместо диагностических копий.
- Отсутствие синтетических показаний, имитации подтверждения, тестовых таймеров и fixture storage в рабочих маршрутах.
- Нет доступных из рабочего интерфейса тестовых команд, fault barriers или обходов разрешений.
- Отдельный APK инструментальных тестов; проверка содержимого устанавливаемого APK и достижимых маршрутов.
- Не скрывать сообщения об отсутствии данных или ошибках. Не заменять неизвестные значения нулями.
- Не убирать маркировку QA до фактической готовности. Текущий build.gradle.kts ещё имеет versionName 0.14-Q06-CONTEXT-ONLY-QA и debug applicationIdSuffix .q06qa.
- Выполнять только регрессию затронутых зависимостей и проверку упаковки при очередной необходимой сборке, без самостоятельного нового прогона ради этого отчёта.

Статический аудит исходного ZIP не является проверкой готового APK. Принятая готовность Q17 не меняется.
