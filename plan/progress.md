# Прогресс реализации проекта KeyNest 1.0

Документ фиксирует фактическое выполнение задач согласованного [плана реализации v3](plan.md) по итерациям, покрытие модульными тестами и трассируемость к [SRS v0.3](../srs/srs.md), [SDD v0.5](../sdd/sdd.md) и UML-моделям ([uml/](../uml/)).

## Сводка по итерациям

| Итерация | Период (план v3) | Ветка / ЛР | Статус | Выполнено задач | Тесты (CTest) |
|----------|------------------|------------|--------|-----------------|---------------|
| Итерация 1 | 23.11–27.11.2026 | `lab5` (ЛР №5) | Выполнена (ядро + CI) | 6 из 8 (ядро, формат `KNV1`, атомарная запись, задержка, модель, журнал, CLI, CI) | 30 / 30 |
| Итерация 2 | 30.11–04.12.2026 | `lab6` (ЛР №6) | В работе / ядро `UC02` завершено | Завершены контракты и сервис разблокировки (`T-01.4`, `T-01.5`, `T-12.1` базовая схема, персистентность профиля, восстановление из backup) | 48 / 48 (+18) |
| Итерация 3 | 07.12–11.12.2026 | — | Запланирована | Подключение junior-разработчика, GUI Qt 6, буфер ОС, генератор | — |
| Итерация 4 | 14.12–18.12.2026 | — | Запланирована | Аудит HIBP, TOTP RFC 6238, CSV-импорт, Emergency Kit PDF | — |
| Итерация 5 | 21.12–25.12.2026 | — | Запланирована | Финализация Keyfile UI, бенчмарк 5000 записей, упаковка NSIS/AppImage | — |

## Детализация выполненных задач (Итерации 1–2)

| Задача плана | Функция | Реализованный модуль / файл | Тестовый набор | Требования SRS / SDD | Статус |
|--------------|---------|-----------------------------|----------------|----------------------|--------|
| `T-00.1`, `T-00.2`, `T-00.3` | `F-00` | `project/CMakeLists.txt`, `.github/workflows/build.yml`, `project/examples/list-entries/main.cpp` | Сборка Windows MSVC + Ubuntu GCC | `REQ-BUILD-001`, `REQ-REUSE-001`, `ADR-0001` | Готово (ЛР5, обновлено в ЛР6) |
| `T-01.1`, `T-01.2` | `F-01` | `secure_buffer.hpp`, `vault_header.{hpp,cpp}` | `VaultHeaderTest` (6), `SecureBufferTest` (4) | `REQ-INT-003-2`, `REQ-SEC-001`, `REQ-SEC-003`, `ADR-0003` | Готово (ЛР5) |
| `T-01.3` | `F-01` | `atomic_writer.{hpp,cpp}` (`AtomicFileWriter`, `BackupManager`) | `AtomicWriterTest` (5) | `REQ-REL-001`, `REQ-FUNC-019`, `ADR-0005` | Готово (ЛР5) |
| `T-01.4` (ядро разблокировки) | `F-01` | `backoff_policy.{hpp,cpp}`, `profile_store.{hpp,cpp}`, `crypto_provider.{hpp,cpp}`, `vault_repository.{hpp,cpp}`, `unlock_service.{hpp,cpp}` | `BackoffPolicyTest` (5), `UnlockServiceTest` (6), `ProfileBackoffPersistenceTest` (4) | `REQ-FUNC-002`, `REQ-SEC-006`, `UC02`, `013-class-unlock` | Готово (ЛР6) |
| `T-01.5` (повреждение и восстановление) | `F-01`, `F-07` | `UnlockService::unlock` (ветка `Corrupted` + список копий из `BackupManager`) | `CorruptedVaultRecoveryTest` (4) | `REQ-REL-002`, `REQ-FUNC-019`, `ADR-0005` | Готово (ЛР6) |
| `T-12.1` (задел двухфакторного входа) | `F-12` | `KeyNestCryptoProvider::derive_key` (флаг `FLAG_KEYFILE`, смешивание ключевого файла) | `KeyfileUnlockTest` (4) | `REQ-FUNC-021`, `REQ-INT-003-2`, `ADR-0007` | Готово (ядро в ЛР6) |
| `T-02.1`, `T-02.3`, `T-02.4` | `F-02` | `vault_model.{hpp,cpp}` (поиск без регистра и ё/е, история 10 паролей, автоочистка корзины > 30 дн.) | `VaultModelTest` (5) | `REQ-FUNC-004-2`, `005-2`, `009`, `015` | Готово (ядро в ЛР5) |
| `T-04.2`, `T-11.1` | `F-04`, `F-11` | `strength_evaluator.{hpp,cpp}`, `logger.{hpp,cpp}` (`RotatingLogger` 3×1 МБ без секретов) | `StrengthAndLoggerTest` (5) | `REQ-FUNC-012`, `REQ-OBS-001`, `REQ-SEC-008` | Готово (ЛР5) |

## Примечания по соответствию UML-моделям ЛР № 6

* Все 9 прикладных классов и 3 ключевых интерфейса ядра (`ICryptoProvider`, `IVaultRepository`, `IProfileStore`, `UnlockService`, `KeyNestCryptoProvider`, `FileVaultRepository`, `FileProfileStore`, `VaultHeader`, `BackoffPolicy`, `SecureBuffer`, `RotatingLogger`) из [диаграммы классов](../uml/images/Приложение_А_Диаграмма_классов.png) реализованы в `project/core/` и проверены модульными тестами.
* Архитектурная инверсия зависимостей позволила покрыть ветки `Ok`, `WrongPassword`, `LockedOut`, `KeyfileRequired`, `Corrupted` (с предложением резервных копий) и `FileNotFound` в автономной сборке CMake без зависимости от Qt 6 Widgets и X11.
