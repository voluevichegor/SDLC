# Описание дизайна программного обеспечения

Для KeyNest — настольного менеджера паролей

Версия 0.5

Подготовил Волуевич Е.А., гр. 434701

БГУИР, факультет компьютерных систем и сетей, кафедра ЭВМ

2026-12-03

## Оглавление

<!-- TOC -->
* [1. Введение](#1-introduction)
  * [1.1 Назначение документа](#11-document-purpose)
  * [1.2 Область применения](#12-subject-scope)
  * [1.3 Определения, акронимы и сокращения](#13-definitions-acronyms-and-abbreviations)
  * [1.4 Ссылки](#14-references)
  * [1.5 Обзор документа](#15-document-overview)
* [2. Обзор дизайна](#2-design-overview)
  * [2.1 Задачи стейкхолдеров](#21-stakeholder-concerns)
  * [2.2 Выбранные точки зрения](#22-selected-viewpoints)
  * [2.3 Системные требования и приоритеты](#23-system-requirements)
    * [2.3.1 Функциональные системные требования](#231-functional-system-requirements)
    * [2.3.2 Нефункциональные системные требования](#232-non-functional-system-requirements)
* [3. Проектные представления](#3-design-views)
* [4. Решения](#4-decisions)
* [5. Приложения](#5-appendixes)
<!-- TOC -->

## История изменений

| Name          | Date       | Reason For Changes | Version |
|---------------|------------|--------------------|---------|
| Волуевич Е.А. | 2026-11-12 | Первоначальная версия по SRS v0.2: системные требования `SYS-F-00`…`SYS-F-11` и `SYS-NF-01`…`SYS-NF-07` с приоритетами, 12 проектных представлений (`001`–`012`), решения `ADR-0001`…`0006` | 0.1 |
| Волуевич Е.А. | 2026-11-14 | Первый раунд обсуждения с Заказчиком: приоритеты `SYS-F-05` (10), `SYS-F-08` (20), `SYS-F-10` (50); упрощения оценки стойкости, справочника 2FA, просмотра резервных копий, CSV-парсера и системных тем Qt 6 | 0.2 |
| Волуевич Е.А. | 2026-11-16 | Второй раунд: `SYS-F-10` «English UI localization» перенесено после 1.0; добавлены `SYS-F-12` «Keyfile two-factor vault unlock» и `SYS-F-13` «Printable Emergency Kit (PDF)»; обновлён формат `KNV1` (`FLAG_KEYFILE`), `ADR-0007`, согласованный план v3 | 0.3 |
| Волуевич Е.А. | 2026-11-28 | ЛР №5: добавлена модель динамического поведения UML (`uml/`): диаграммы прецедентов (`UC01…UC18`), активности, состояний и последовательности (`UC02`) в представления `001-context`, `006-interaction`, `007-algorithm`, `008-state`; добавлен `ADR-0008`; устранены 2 пробела модели данных (`AppProfileState` для сохранения счётчика задержки и `last_hibp_check_at` / `AuditState`) | 0.4 |
| Волуевич Е.А. | 2026-12-03 | ЛР №6: добавлена модель статической структуры UML подсистемы разблокировки (`UC02`): представления `013-class-unlock` (диаграмма классов), `014-component-unlock` (диаграмма компонентов) и `015-deployment-unlock` (диаграмма развёртывания); добавлен `ADR-0009`, обновлены `ADR-0001…0005, 0008` и добавлен отчёт прогресса `plan/progress.md` | 0.5 |

---

## 1. Введение {#1-introduction}

Документ описывает, **как** будет спроектировано и построено настольное приложение **KeyNest** версии 1.0, требования к которому зафиксированы в [SRS](../srs/srs.md).

### 1.1 Назначение документа {#11-document-purpose}

SDD преобразует требования спецификации SRS v0.3 в системные требования с приоритетами по шкале 10–50 и в архитектуру программного обеспечения: подсистемы, формат файла хранилища, интерфейсы, сценарии взаимодействия, криптографические алгоритмы, состояния и поставку. Документ предназначен для разработчиков (middle и junior) как основа реализации и декомпозиции задач, для Заказчика — как прозрачная база оценки сроков и стоимости (раздел 2.3 и [план](../plan/plan.md)), а для преподавателя и напарника — для рецензирования и проверки прослеживаемости. Полные протоколы значимых архитектурных решений вынесены в каталог [adr/](../adr/).

### 1.2 Область применения {#12-subject-scope}

**Система:** KeyNest, релиз 1.0 — кроссплатформенный (Windows 10/11 x64, Ubuntu 22.04/24.04 x64) настольный менеджер паролей без собственного сервера, хранящий логины, пароли, коды 2FA (TOTP) и защищённые заметки в локальном зашифрованном файле `.knv` с поддержкой необязательного ключевого файла `.key`, аудита безопасности (включая проверку утечек через Have I Been Pwned), печатной карточки Emergency Kit (PDF), импорта из браузеров и автоматических резервных копий.

SDD охватывает библиотеку ядра `keynest-core`, платформенный слой `keynest-platform`, графическое приложение `keynest-gui`, формат файла `.knv`, взаимодействие с ОС и внешним сервисом Pwned Passwords API, а также сборку и поставку установщиков. За рамками релиза 1.0 остаются: английская локализация интерфейса, облачный сервер, браузерные расширения и автозаполнение, автонабор, мобильные клиенты, macOS, аппаратные ключи и импорт из KeePass/Bitwarden (раздел 2.6 SRS).

### 1.3 Определения, акронимы и сокращения {#13-definitions-acronyms-and-abbreviations}

| Term | Definition |
|------|------------|
| AAD | Additional Authenticated Data — открытые данные заголовка, целостность которых проверяется AEAD |
| ADR | Architecture Decision Record — протокол архитектурного решения (формат MADR) |
| AEAD | Authenticated Encryption with Associated Data — аутентифицированное шифрование (XChaCha20-Poly1305) |
| Emergency Kit | Одностраничная печатная PDF-карточка с метаданными хранилища и пустой графой для записи мастер-пароля вручную |
| Junior / middle | Разработчик начального и среднего уровня; базовые оценки трудоёмкости даны в часах middle |
| KDF | Key Derivation Function — функция выработки ключа из пароля (Argon2id) |
| Keyfile | Необязательный локальный ключевой файл (`.key` или произвольный файл), объединяемый с мастер-паролем как второй фактор разблокировки |
| MADR | Markdown Architectural Decision Records — шаблон фиксации архитектурных решений |
| RAII | Resource Acquisition Is Initialization — идиома C++ для гарантированного освобождения и затирания ресурсов |
| SDD | Software Design Description — описание проектирования ПО (IEEE 1016-2009) |
| SRS | Software Requirements Specification — спецификация требований к ПО |
| Приоритет | Число по шкале от 10 (наивысший) до 50 (минимальный), определяющее порядок реализации системного требования |
| Системное требование | Группа связанных требований SRS (`SYS-F-NN`, `SYS-NF-NN`), реализуемая, оцениваемая и принимаемая как единое целое |

Остальные термины предметной области (TOTP, HIBP, CSPRNG, Argon2id, хранилище и др.) приведены в разделе 1.3 SRS.

### 1.4 Ссылки {#14-references}

| Источник | Владелец, версия | Статус | Расположение |
|----------|------------------|--------|--------------|
| IEEE 1016-2009 Software Design Descriptions | IEEE, 2009 | Справочная | [docs/standards.md](../docs/standards.md) |
| ISO/IEC/IEEE 42010:2011 Architecture description | ISO/IEC/IEEE, 2011 | Справочная | [docs/standards.md](../docs/standards.md) |
| Шаблоны SDD и ADR | Кафедра ЭВМ БГУИР, 2026 | Нормативная | [sdd-template.md](sdd-template.md), [adr-template.md](../adr/adr-template.md) |
| Спецификация требований KeyNest | Волуевич Е.А., 0.3 | Нормативная | [srs/srs.md](../srs/srs.md) |
| Протоколы архитектурных решений ADR-0001…0009 | Волуевич Е.А. | Нормативная | [adr/](../adr/) |
| План реализации, прогресс и переписка с Заказчиком | Волуевич Е.А., v3 | Нормативная | [plan/plan.md](../plan/plan.md), [plan/progress.md](../plan/progress.md), [plan/correspondence.md](../plan/correspondence.md) |
| UML-модели поведения и статической структуры | Волуевич Е.А., 1.1 | Нормативная | [uml/README.md](../uml/README.md), [uml/glossary.md](../uml/glossary.md), [uml/supplementary-specification.md](../uml/supplementary-specification.md), [uml/use-cases.md](../uml/use-cases.md) |
| Документация libsodium | libsodium, 1.0.20 | Нормативная | <https://doc.libsodium.org/> |
| Документация Qt 6 Widgets / PrintSupport | The Qt Company, 6.5 LTS | Справочная | <https://doc.qt.io/qt-6/> |
| Pwned Passwords API v3 | Have I Been Pwned | Нормативная | <https://haveibeenpwned.com/API/v3#PwnedPasswords> |

### 1.5 Обзор документа {#15-document-overview}

Раздел 2 фиксирует интересы стейкхолдеров, выбранные архитектурные точки зрения и полный перечень функциональных и нефункциональных системных требований с приоритетами и оценками. Раздел 3 содержит пятнадцать проектных представлений `001`–`015` (включая детализацию статической структуры подсистемы разблокировки `013`–`015` версии 0.5) со ссылками на требования SRS и решения раздела 4. Раздел 4 сводит архитектурные решения со ссылками на полные файлы `adr/0001`–`0009`. Раздел 5 содержит каталог диаграмм и матрицу трассируемости. Все системные требования, представления и решения разделены горизонтальными линиями `---`. Диаграммы строятся скриптами [tools/diagrams.py](tools/diagrams.py), [uml/tools/uml.py](../uml/tools/uml.py) и [uml/tools/uml_static.py](../uml/tools/uml_static.py).

---

## 2. Обзор дизайна {#2-design-overview}

### 2.1 Задачи стейкхолдеров {#21-stakeholder-concerns}

| Стейкхолдер | Задачи (concerns) | Где адресуются |
|-------------|-------------------|----------------|
| Заказчик | Выпуск 25.12.2026, бюджет в рамках согласованного, нулевая стоимость эксплуатации (BG-6), отсутствие сервера (CON-4), защита от потери доступа (Emergency Kit) и утечки из облака (Keyfile) | 2.3, ADR-0007, `011-deployment`, план v3 |
| Владелец хранилища (обычный и опытный пользователь) | Стойкое локальное шифрование, быстрый поиск ≤ 100 мс, безопасный буфер обмена, точный аудит HIBP без раскрытия паролей, сохранность `.knv` при сбоях | `004-information`, `006-interaction`, `007-algorithm`, `008-state`, ADR-0003…0006 |
| Разработчики (middle, junior) | Чистое разделение ядра и GUI, изоляция платформенного кода Windows/Linux, понятные образцы задач для junior, быстрые модульные тесты без X11 | `002-composition`, `003-logical`, `010-patterns`, ADR-0001, ADR-0006 |
| Тестировщик и преподаватель | Полная прослеживаемость от требований SRS к системным требованиям, представлениям, ADR и тестам | 2.3, раздел 5 |
| Сопровождение (автор) | Воспроизводимая сборка CMake + vcpkg + CI, открытый формат `.knv`, соблюдение лицензий MIT/ISC/LGPL v3, локальный журнал без секретов | `011-deployment`, `012-resources`, ADR-0001, ADR-0002 |

### 2.2 Выбранные точки зрения {#22-selected-viewpoints}

Используются двенадцать базовых представлений системы в целом (`001`–`012`) и три детализированных статических UML-представления сквозной подсистемы разблокировки хранилища `UC02` (`013`–`015`), добавленные в версии 0.5 для прямой трассируемости к реализации C++20 (`project/core/`).

| Точка зрения | Представление | Задачи | Язык |
|--------------|---------------|--------|------|
| Context | `001-context` | Границы настольного приложения, актёры и варианты использования | Контекстная диаграмма, диаграмма прецедентов UML (`UC01…UC18`) |
| Composition | `002-composition` | Подсистемы `keynest-core`, `keynest-platform`, `keynest-gui` и зависимости | Диаграмма компонентов |
| Logical | `003-logical` | Ключевые классы, структуры и интерфейсы C++20 | Таблица классов |
| Information | `004-information` | Бинарный заголовок `KNV1` и схема JSON-документа хранилища | Диаграмма модели данных |
| Interface | `005-interface` | Публичный C++ API ядра, контракты ОС и HIBP HTTPS | Таблицы контрактов |
| Interaction | `006-interaction` | Сценарии разблокировки, сохранения и аудита HIBP | Диаграммы последовательности (включая UML ГОСТ `UC02`) |
| Algorithm | `007-algorithm` | Выработка ключа (Argon2id + Keyfile), стойкость, аудит, TOTP, поток `UC02` | Формулы, псевдокод, диаграмма активности UML ГОСТ (`UC02`) |
| State Dynamics | `008-state` | Жизненный цикл сессии хранилища (блокировка, задержка, повреждение) | Диаграмма состояний UML ГОСТ |
| Concurrency | `009-concurrency` | Потоки Qt: выработка ключа, HIBP-проверка, таймеры автоблокировки и буфера | Таблица потоков и таймеров |
| Patterns | `010-patterns` | Применённые шаблоны проектирования (RAII, Repository, Strategy, Bridge) | Таблица шаблонов |
| Deployment | `011-deployment` | Поставка под Windows (NSIS/Portable) и Linux (AppImage), каталог профиля | Диаграмма развёртывания |
| Resources | `012-resources` | Память Argon2id, защищённая ОЗУ `sodium_mlock`, диск и таймауты сети | Таблица распределения ресурсов |
| Structure (Class) | `013-class-unlock` | Классы, интерфейсы, атрибуты, операции и связи подсистемы разблокировки `UC02` | Диаграмма классов UML 2.5 (draw.io XML) |
| Composition (Detail) | `014-component-unlock` | Компоненты, порты, контракты *ball-and-socket* и внешние зависимости `UC02` | Диаграмма компонентов UML 2.5 (draw.io XML) |
| Physical / Deployment | `015-deployment-unlock` | Узел рабочей станции, физические артефакты `.knv`/`.key`/библиотеки и `«manifest»` | Диаграмма развёртывания UML 2.5 (draw.io XML) |

### 2.3 Системные требования и приоритеты {#23-system-requirements}

Требования спецификации SRS v0.3 сгруппированы в системные требования — законченные функции системы, каждая из которых реализуется, оценивается и демонстрируется Заказчику на итерации. Названия функций даны на английском языке для единообразия с планом и задачами репозитория.

Шкала приоритетов: **10** — наивысший (без функции релиз 1.0 не имеет смысла); **20** — необходимая функция релиза 1.0; **30** — желательная в 1.0; **40** — допускает упрощение или перенос в конец плана; **50** — минимальный (выполняется при наличии резерва, иначе после 1.0).

#### 2.3.1 Функциональные системные требования {#231-functional-system-requirements}

| ID | Function | Приоритет | Требования SRS | Зависит от | Оценка, ч | Итерации |
|----|----------|-----------|----------------|------------|-----------|----------|
| SYS-F-00 | Project skeleton and CI | 10 | REQ-BUILD-001, REQ-MAINT-001, REQ-REUSE-001, REQ-CM-001 | — | 14 | 1 |
| SYS-F-01 | Encrypted vault and crypto core | 10 | REQ-INT-003-2, REQ-FUNC-001-2, 002, 003-2, 016; REQ-SEC-001…004, 006; REQ-REL-001; REQ-POC-001 | SYS-F-00 | 29 | 1–2 |
| SYS-F-02 | Entries, folders, search and trash | 10 | REQ-FUNC-004-2, 005-2, 006, 007, 009, 010 | SYS-F-01 | 27 | 2–3 |
| SYS-F-03 | Clipboard and OS security | 10 | REQ-INT-002, REQ-FUNC-008; REQ-SEC-005, 007 | SYS-F-00 | 12 | 1, 3 |
| SYS-F-04 | Password generator and strength meter | 10 | REQ-FUNC-011, 012 | SYS-F-02 | 14 | 3 |
| SYS-F-05 | Security audit and HIBP check | 10 | REQ-INT-001, REQ-FUNC-013-2; REQ-COMP-002 | SYS-F-02, SYS-F-04 | 18 | 4 |
| SYS-F-06 | TOTP 2FA codes | 20 | REQ-FUNC-014; REQ-COMP-003 | SYS-F-02 | 12 | 4–5 |
| SYS-F-07 | Password history and backups | 20 | REQ-FUNC-015, 019; REQ-REL-002 | SYS-F-01, SYS-F-02 | 14 | 3 |
| SYS-F-08 | Browser CSV import and export | 20 | REQ-FUNC-017, 018 | SYS-F-02 | 12 | 4–5 |
| SYS-F-09 | Settings and themes | 30 | REQ-FUNC-020-2 | SYS-F-01 | 8 | 3–4 |
| SYS-F-10 | English UI localization | — | REQ-FUNC-020 (локализация) | SYS-F-09 | — | после 1.0 |
| SYS-F-11 | Quality, packaging and release | 10 | REQ-PERF-001, 002; REQ-SEC-008; REQ-AVAIL-001; REQ-OBS-001; REQ-COMP-001; REQ-INST-001; REQ-PORT-001; REQ-COST-001 | все | 24 | 1, 5 |
| SYS-F-12 | Keyfile two-factor vault unlock | 20 | REQ-FUNC-021, REQ-INT-003-2 | SYS-F-01 | 18 | 4–5 |
| SYS-F-13 | Printable Emergency Kit (PDF) | 20 | REQ-FUNC-022 | SYS-F-01, SYS-F-12 | 12 | 4–5 |
| | **Итого** | | | | **214** | |

Таблица 2.1 — Функциональные системные требования (оценка — в часах middle; декомпозиция по задачам — в [plan/plan.md](../plan/plan.md), таблица 5.2)

---

- **ID:** SYS-F-00
- **Title:** Project skeleton and CI
- **Priority:** 10
- **Description:** Система должна собираться одной командой CMake с зависимостями из манифеста vcpkg (Qt 6, libsodium, nlohmann/json, GoogleTest), иметь разделение на `keynest-core`, `keynest-platform` и `keynest-gui`, пример консольной утилиты `list-entries`, профили `clang-format`/`clang-tidy` и автоматический CI в GitHub Actions для Windows и Linux.
- **Source:** REQ-BUILD-001, REQ-MAINT-001, REQ-REUSE-001, REQ-CM-001
- **Design:** `002-composition`, `011-deployment`; ADR-0001, ADR-0002

---

- **ID:** SYS-F-01
- **Title:** Encrypted vault and crypto core
- **Priority:** 10
- **Description:** Система должна создавать, разблокировать, блокировать (вручную, по таймеру и событиям ОС) и перешифровывать (при смене мастер-пароля) файл `.knv` формата `KNV1` с шифрованием XChaCha20-Poly1305, KDF Argon2id, защищённой памятью `sodium_malloc`/`sodium_memzero`, экспоненциальной задержкой после 3 неверных попыток, атомарной записью и окном разблокировки с флажком подтверждения.
- **Source:** REQ-INT-003-2, REQ-FUNC-001-2, REQ-FUNC-002, REQ-FUNC-003-2, REQ-FUNC-016; REQ-SEC-001…004, REQ-SEC-006; REQ-REL-001; REQ-POC-001
- **Design:** `003-logical`, `004-information`, `006-interaction`, `007-algorithm`, `008-state`; ADR-0003, ADR-0004, ADR-0005

---

- **ID:** SYS-F-02
- **Title:** Entries, folders, search and trash
- **Priority:** 10
- **Description:** Система должна обеспечивать CRUD записей типа «логин» и «защищённая заметка», папки одного уровня, теги с автодополнением, избранное, корзину с 30-дневной автоочисткой и уведомлением, мгновенный поиск по названию/логину/URL/тегам (без учёта регистра и ё/е), сортировку, скрытие паролей по умолчанию (с автоскрытием через 30 с) и безопасное открытие `http`/`https` URL.
- **Source:** REQ-FUNC-004-2, REQ-FUNC-005-2, REQ-FUNC-006, REQ-FUNC-007, REQ-FUNC-009, REQ-FUNC-010
- **Design:** `002-composition`, `003-logical`, `004-information`

---

- **ID:** SYS-F-03
- **Title:** Clipboard and OS security
- **Priority:** 10
- **Description:** Система должна копировать логин, пароль и код 2FA в буфер обмена ОС с пометками исключения из истории/облака Windows (`CanIncludeInClipboardHistory = 0`) и KDE/Wayland (`x-kde-passwordManagerHint=secret`), автоматически очищать буфер через 10–120 с (только если значение не изменено пользователем) и при блокировке, а также гарантировать отсутствие лишних сетевых соединений.
- **Source:** REQ-INT-002, REQ-FUNC-008; REQ-SEC-005, REQ-SEC-007
- **Design:** `002-composition`, `005-interface`, `009-concurrency`; ADR-0006

---

- **ID:** SYS-F-04
- **Title:** Password generator and strength meter
- **Priority:** 10
- **Description:** Система должна генерировать случайные пароли (8–64 символа, наборы символов, исключение похожих) и парольные фразы (4–10 слов по EFF Large Wordlist) на базе `randombytes_uniform` libsodium без смещения по модулю, а также в реальном времени оценивать стойкость в битах с учётом энтропии, словарных шаблонов и списка 10 000 частых паролей.
- **Source:** REQ-FUNC-011, REQ-FUNC-012
- **Design:** `003-logical`, `007-algorithm`; ADR-0004

---

- **ID:** SYS-F-05
- **Title:** Security audit and HIBP check
- **Priority:** 10
- **Description:** Система должна выявлять слабые, повторяющиеся, старые (> 365 дней) и скомпрометированные пароли (через HIBP Pwned Passwords API с k-анонимностью 5 символов SHA-1, `Add-Padding: true` и кешированием префиксов), проверять наличие 2FA по встроенному справочнику 200 доменов, вычислять оценку хранилища 0–100 (без снижения балла за рекомендацию «Нет 2FA») и позволять скрывать предупреждения «старый» и «нет 2FA».
- **Source:** REQ-INT-001, REQ-FUNC-013-2; REQ-COMP-002
- **Design:** `005-interface`, `006-interaction`, `007-algorithm`, `009-concurrency`

---

- **ID:** SYS-F-06
- **Title:** TOTP 2FA codes
- **Priority:** 20
- **Description:** Система должна разбирать секреты Base32 и ссылки `otpauth://totp/...`, вычислять 6- и 8-значные коды TOTP (SHA-1/SHA-256/SHA-512, период 30/60 с) в строгом соответствии с тестовыми векторами RFC 6238 и отображать живой индикатор обратного отсчёта в карточке записи.
- **Source:** REQ-FUNC-014; REQ-COMP-003
- **Design:** `003-logical`, `007-algorithm`, `009-concurrency`

---

- **ID:** SYS-F-07
- **Title:** Password history and backups
- **Priority:** 20
- **Description:** Система должна сохранять 10 предыдущих паролей каждой записи с датами и возможностью восстановления, а также автоматически создавать зашифрованные резервные копии `.knv` при каждом сохранении (хранение 1–50 копий) с просмотром и восстановлением, в том числе при повреждении основного файла.
- **Source:** REQ-FUNC-015, REQ-FUNC-019; REQ-REL-002
- **Design:** `004-information`, `006-interaction`, `008-state`; ADR-0005

---

- **ID:** SYS-F-08
- **Title:** Browser CSV import and export
- **Priority:** 20
- **Description:** Система должна импортировать логины из CSV-файлов Google Chrome, Microsoft Edge и Mozilla Firefox через единый маппер заголовков с предпросмотром и обработкой дубликатов, а также экспортировать хранилище в зашифрованную копию `.knv` и в открытый CSV (с повторным вводом мастер-пароля и явным предупреждением).
- **Source:** REQ-FUNC-017, REQ-FUNC-018
- **Design:** `003-logical`, `005-interface`

---

- **ID:** SYS-F-09
- **Title:** Settings and themes
- **Priority:** 30
- **Description:** Система должна предоставлять диалог настроек с валидацией диапазонов (автоблокировка 1–30 мин, очистка буфера 10–120 с, проверка HIBP, параметры резервных копий), хранить настройки безопасности внутри зашифрованного `.knv`, настройки окна — в профиле ОС и поддерживать системные светлую/тёмную темы и HiDPI 100–200 % через `QStyleHints` Qt 6.
- **Source:** REQ-FUNC-020-2
- **Design:** `004-information`; ADR-0002

---

- **ID:** SYS-F-10
- **Title:** English UI localization (перенесено после 1.0)
- **Priority:** — (в v1: 40; в v2: 50; в v3 исключено из 1.0)
- **Description:** Перевод интерфейса на английский язык с переключением без перезапуска (Qt Linguist). По решению Заказчика (письмо 5) перенесено за рамки релиза 1.0 в пользу функций `SYS-F-12` и `SYS-F-13`.
- **Source:** REQ-FUNC-020 (отложенная часть, раздел 2.6 SRS)
- **Design:** —

---

- **ID:** SYS-F-11
- **Title:** Quality, packaging and release
- **Priority:** 10
- **Description:** Система должна обеспечивать локальное журналирование событий с ротацией 3×1 МБ без секретов, окно «О программе» и файл `THIRD_PARTY_LICENSES.md`, нагрузочное тестирование на 5000 записях (поиск ≤ 100 мс, разблокировка ≤ 2 с, ОЗУ ≤ 200 МБ), автономные тесты без сети, сборку установщика/portable для Windows и AppImage для Linux, а также приёмку релиза 1.0 Заказчиком.
- **Source:** REQ-PERF-001, REQ-PERF-002, REQ-SEC-008, REQ-AVAIL-001, REQ-OBS-001, REQ-COMP-001, REQ-INST-001, REQ-PORT-001, REQ-COST-001
- **Design:** `011-deployment`, `012-resources`; ADR-0001, ADR-0002

---

- **ID:** SYS-F-12
- **Title:** Keyfile two-factor vault unlock
- **Priority:** 20 (добавлено во втором раунде)
- **Description:** Система должна позволять создать или подключить необязательный локальный ключевой файл (`.key` или произвольный файл), объединять его BLAKE2b-256 хеш с мастер-паролем перед Argon2id, фиксировать флаг `FLAG_KEYFILE` в аутентифицированном заголовке `KNV1` и требовать оба фактора при разблокировке.
- **Source:** REQ-FUNC-021, REQ-INT-003-2
- **Design:** `001-context`, `004-information`, `006-interaction`, `007-algorithm`; ADR-0003, ADR-0007

---

- **ID:** SYS-F-13
- **Title:** Printable Emergency Kit (PDF)
- **Priority:** 20 (добавлено во втором раунде)
- **Description:** Система должна формировать одностраничную печатную PDF-карточку Emergency Kit средствами встроенного `QPrinter` Qt 6, содержащую имя и путь хранилища, дату создания, отпечаток SHA-256 ключевого файла (если задан), инструкцию по восстановлению и пустое поле для рукописной записи мастер-пароля (сам мастер-пароль в PDF никогда не записывается).
- **Source:** REQ-FUNC-022
- **Design:** `002-composition`, `005-interface`; ADR-0002, ADR-0007

---

#### 2.3.2 Нефункциональные системные требования {#232-non-functional-system-requirements}

| ID | Quality Attribute | Приоритет | Требования SRS | Архитектурные меры |
|----|-------------------|-----------|----------------|--------------------|
| SYS-NF-01 | Performance | 10 | REQ-PERF-001, REQ-PERF-002 | Argon2id и HIBP в фоновом `QThread`, индекс поиска в памяти (≤ 100 мс на 5000 записей), ОЗУ ≤ 200 МБ (`009-concurrency`, `012-resources`) |
| SYS-NF-02 | Security | 10 | REQ-SEC-001…008, REQ-INT-002 | XChaCha20-Poly1305 + Argon2id (`MODERATE`), `sodium_malloc`/`sodium_memzero`, флаги Win+V/KDE, автоблокировка, экспоненциальная задержка, нулевые лишние запросы (`007-algorithm`, ADR-0004, ADR-0006, ADR-0007) |
| SYS-NF-03 | Reliability | 10 | REQ-REL-001, REQ-REL-002 | Атомарное сохранение через `.tmp` + `fsync` + `ReplaceFileW`/`rename`, ротируемые копии `.knv` (`006-interaction`, ADR-0005) |
| SYS-NF-04 | Availability | 20 | REQ-AVAIL-001 | Полная автономная работа без сети; таймаут HIBP 10 с с мягкой деградацией (`001-context`, `006-interaction`) |
| SYS-NF-05 | Observability | 20 | REQ-OBS-001, REQ-SEC-008 | Локальный журнал в профиле ОС (ротация 3×1 МБ, уровни `errors`/`verbose`), запрет логирования секретов (`012-resources`) |
| SYS-NF-06 | Maintainability and portability | 20 | REQ-MAINT-001, REQ-REUSE-001, REQ-BUILD-001, REQ-PORT-001 | Разделение `keynest-core`/`platform`/`gui`, GoogleTest ≥ 70 %, `clang-format`/`clang-tidy`, CMake + vcpkg на Windows 10/11 и Ubuntu 22.04/24.04 (`002-composition`, ADR-0001, ADR-0006) |
| SYS-NF-07 | Cost and compliance | 10 | REQ-COST-001, REQ-COMP-001…003 | Только бесплатные открытые компоненты (MIT/ISC/LGPL v3), атрибуция HIBP и EFF, векторы RFC 6238 (`011-deployment`, ADR-0002) |

Таблица 2.2 — Нефункциональные системные требования

---

## 3. Проектные представления {#3-design-views}

### 001-context — Контекст системы {#view-001-context}

- **Точка зрения:** Context
- **Требования:** BG-2, CON-1, CON-4, CON-7, REQ-INT-001…003, REQ-FUNC-021, REQ-FUNC-022
- **Решения:** ADR-0001, ADR-0006, ADR-0007

Система KeyNest работает локально на компьютере пользователя и взаимодействует с файлами `.knv` (основное хранилище и резервные копии), необязательным локальным ключевым файлом `.key`, подсистемами ОС (буфер обмена, блокировка экрана/сон, печать PDF), браузером по умолчанию и единственным внешним сетевым сервисом — Have I Been Pwned (только 5-символьные префиксы SHA-1 по HTTPS).

![Контекстная диаграмма KeyNest](images/context.png)

Рисунок 3.1 — Контекстная диаграмма системы (`001-context`, модель: [models/context.dot](models/context.dot))

Модель вариантов использования (`UC01…UC18`, 4 актёра) детализирует внешние взаимодействия системы в релизе 1.0 (см. [uml/use-cases.md](../uml/use-cases.md), `ADR-0008`):

![Диаграмма вариантов использования KeyNest](../uml/images/use-cases.png)

Рисунок 3.1а — Диаграмма вариантов использования UML (`UC01…UC18`, модель: [uml/Диаграмма прецедентов.drawio](../uml/Диаграмма%20прецедентов.drawio))

---

### 002-composition — Композиция модулей {#view-002-composition}

- **Точка зрения:** Composition
- **Требования:** CON-2, REQ-MAINT-001, REQ-REUSE-001, REQ-PORT-001
- **Решения:** ADR-0001, ADR-0002, ADR-0006

Приложение строится как три цели CMake с однонаправленными зависимостями без циклов:
1. `keynest-core` (статическая библиотека C++20, без Qt): модули `crypto`, `vault`, `model`, `generator`, `audit`, `totp`, `transfer`, `logging`;
2. `keynest-platform` (статическая библиотека): абстрактные интерфейсы `ISecureClipboard`, `ISessionWatcher` и реализации под Windows (Win32) и Linux (X11/Wayland/D-Bus);
3. `keynest-gui` (исполняемое приложение Qt 6 Widgets): окна `UnlockDialog`, `MainWindow`, `EntryDialog`, `GeneratorDialog`, `AuditDialog`, `SettingsDialog`, `EmergencyKitDialog` и фоновый `HibpClient` (`QNetworkAccessManager`).

![Диаграмма компонентов KeyNest](images/components.png)

Рисунок 3.2 — Модули приложения и их зависимости (`002-composition`, модель: [models/components.dot](models/components.dot))

---

### 003-logical — Логическое представление {#view-003-logical}

- **Точка зрения:** Logical
- **Требования:** REQ-FUNC-001…022, REQ-MAINT-001
- **Решения:** ADR-0001, ADR-0004, ADR-0007

| Модуль | Ключевые классы / структуры | Ответственность |
|--------|-----------------------------|-----------------|
| `core::crypto` | `SecureBuffer`, `KeyDeriver`, `AeadCipher`, `KeyFileHasher` | Выделение `sodium_malloc`, Argon2id + BLAKE2b-256 (ключевой файл), XChaCha20-Poly1305 |
| `core::vault` | `VaultHeader`, `VaultSerializer`, `VaultStorage`, `BackupManager` | Чтение/запись заголовка `KNV1`, атомарное сохранение `.tmp → .knv`, ротация резервных копий |
| `core::model` | `Vault`, `Entry`, `Folder`, `PasswordHistoryItem`, `VaultSettings`, `SearchIndex` | Модель данных в памяти, фильтрация, корзина с 30-дневным TTL, инкрементальный поиск |
| `core::generator` | `PasswordGenerator`, `PassphraseGenerator`, `StrengthEvaluator` | Генерация на `randombytes_uniform`, словарь EFF (7776 слов), оценка энтропии + top-10k |
| `core::audit` | `SecurityAuditor`, `AuditReport`, `Domain2FaCatalog`, `HibpMatcher` | Поиск слабых/повторяющихся/старых/утекших паролей, оценка 0–100, рекомендации 2FA |
| `core::totp` | `TotpSecret`, `OtpAuthParser`, `TotpCalculator` | Декодирование Base32 и `otpauth://`, HMAC-SHA1/256/512 по RFC 6238 |
| `core::transfer` | `BrowserCsvImporter`, `VaultExporter` | Импорт Chrome/Edge/Firefox с обнаружением дубликатов, экспорт `.knv` и CSV |
| `platform` | `ISecureClipboard`, `ISessionWatcher`, `WinPlatform`, `LinuxPlatform` | Безопасный буфер обмена с хеш-проверкой и подписка на блокировку/сон ОС |
| `gui` | `AppController`, `UnlockDialog`, `MainWindow`, `EntryDialog`, `AuditDialog`, `EmergencyKitExporter` | Координация потоков Qt, отображение виджетов, печать PDF через `QPrinter` |

Таблица 3.1 — Ключевые логические классы KeyNest

---

### 004-information — Модель данных и формат файла .knv {#view-004-information}

- **Точка зрения:** Information
- **Требования:** REQ-INT-003-2, REQ-FUNC-004-2, REQ-FUNC-005-2, REQ-FUNC-015, REQ-FUNC-021, REQ-SEC-001
- **Решения:** ADR-0003, ADR-0004, ADR-0007

Файл `.knv` состоит из открытого бинарного заголовка фиксированной структуры (little-endian), который передаётся в XChaCha20-Poly1305 как AAD, и зашифрованного тела (UTF-8 JSON + 16-байтный тег Poly1305):
- `magic[4] = "KNV1"`, `format_version (uint16 = 1)`, `flags (uint16: bit 0 = FLAG_KEYFILE)`, `argon2_mem_kib (uint32)`, `argon2_ops (uint32)`, `salt[16]`, `nonce[24]`, `ciphertext[N] + tag[16]`.

![Модель данных и формат KNV1](images/data-model.png)

Рисунок 3.3 — Структура файла `.knv`, профиль ОС `AppProfileState` и логическая модель данных (`004-information`, модель: [models/data-model.dot](models/data-model.dot)). В версии 0.4 по итогам UML-моделирования добавлены `AppProfileState` (сохранение `failed_attempts` и `locked_until` между перезапусками по `REQ-SEC-006`) и поля `last_hibp_check_at` / `audit_state` (`IDLE | LOCAL_DONE | HIBP_RUNNING | HIBP_OFFLINE`) для 24-часового автоаудита (`REQ-INT-001`).

---

### 005-interface — Внутренние и внешние интерфейсы {#view-005-interface}

- **Точка зрения:** Interface
- **Требования:** REQ-INT-001, REQ-INT-002, REQ-INT-003-2, REQ-REUSE-001, REQ-FUNC-022
- **Решения:** ADR-0001, ADR-0006, ADR-0007

| Интерфейс | Стороны | Контракт / протокол |
|-----------|---------|---------------------|
| `keynest::VaultStorage` | `keynest-gui` / CLI → `keynest-core` | `create(path, master, keyfile?)`, `open(path, master, keyfile?) → VaultSession`, `save(session)`, `changeMaster(...)` |
| `keynest::ISecureClipboard` | `keynest-gui` → `keynest-platform` | `copySecret(utf8, ttlSec)`, `clearIfUnchanged()`, `clearNow()`; в Windows выставляет `CanIncludeInClipboardHistory=0`, `CanUploadToCloudClipboard=0`, `ExcludeClipboardContentFromMonitorProcessing` |
| `keynest::ISessionWatcher` | `keynest-platform` → `keynest-gui` | Сигнал `onOsLockedOrSuspended()` (Win32 `WTS_SESSION_LOCK`/`PBT_APMSUSPEND`, Linux D-Bus `PrepareForSleep`/`ActiveChanged`) |
| Pwned Passwords API | `HibpClient` → `api.pwnedpasswords.com` | `GET /range/{sha1_prefix_5}` over HTTPS TLS 1.2+, заголовок `Add-Padding: true`, таймаут 10 с, тело `SUFFIX:COUNT\r\n` |
| `EmergencyKitExporter` | `SettingsDialog` → `QPrinter` | Генерация одностраничного PDF (A4) из HTML-шаблона `QTextDocument` без включения мастер-пароля |

Таблица 3.2 — Контракты интерфейсов KeyNest

---

### 006-interaction — Сценарии взаимодействия {#view-006-interaction}

- **Точка зрения:** Interaction
- **Требования:** REQ-FUNC-002, REQ-FUNC-003-2, REQ-FUNC-013-2, REQ-FUNC-019, REQ-FUNC-021, REQ-INT-001, REQ-REL-001
- **Решения:** ADR-0004, ADR-0005, ADR-0007

Описаны четыре ключевых сценария с обработкой отказов:
1. Разблокировка хранилища в фоновом потоке с экспоненциальной задержкой ([seq-unlock.seq](models/seq-unlock.seq));
2. Двухфакторная разблокировка с ключевым файлом ([seq-keyfile-unlock.seq](models/seq-keyfile-unlock.seq));
3. Атомарное сохранение и ротация резервных копий ([seq-save-backup.seq](models/seq-save-backup.seq));
4. Аудит безопасности и k-анонимная проверка утечек HIBP ([seq-hibp-audit.seq](models/seq-hibp-audit.seq)).

![Диаграмма последовательности: разблокировка с ключевым файлом](images/seq-keyfile-unlock.png)

Рисунок 3.4 — Диаграмма последовательности разблокировки с ключевым файлом (`006-interaction`)

![Диаграмма последовательности: атомарное сохранение и резервная копия](images/seq-save-backup.png)

Рисунок 3.5 — Диаграмма последовательности атомарного сохранения и резервного копирования (`006-interaction`)

![Диаграмма последовательности: аудит безопасности HIBP](images/seq-hibp-audit.png)

Рисунок 3.6 — Диаграмма последовательности проверки утечек HIBP методом k-анонимности (`006-interaction`)

Сводная диаграмма последовательности UML в стиле ГОСТ для сквозного прецедента `UC02` «Разблокировка хранилища» (7 участников, 3 этапа, `ADR-0008`):

![Диаграмма последовательности UML: разблокировка хранилища](../uml/images/sequence-unlock.png)

Рисунок 3.6а — Диаграмма последовательности UML разблокировки хранилища (`UC02`, модель: [uml/Диаграмма последовательности.drawio](../uml/Диаграмма%20последовательности.drawio))

---

### 007-algorithm — Ключевые алгоритмы {#view-007-algorithm}

- **Точка зрения:** Algorithm
- **Требования:** REQ-SEC-001, REQ-FUNC-011, REQ-FUNC-012, REQ-FUNC-013-2, REQ-FUNC-014, REQ-FUNC-021
- **Решения:** ADR-0004, ADR-0007

1. **Выработка 256-битного ключа хранилища (с поддержкой ключевого файла):**
   - если `flags & FLAG_KEYFILE == 0`: `input = master_password_utf8`;
   - если `flags & FLAG_KEYFILE != 0`: `kf_hash = BLAKE2b_256(keyfile_bytes)` (потоково по 64 КБ), затем `input = BLAKE2b_256(master_password_utf8 || kf_hash)`;
   - `key = Argon2id(input, salt[16], mem >= 64 MiB, ops >= 3, outlen = 32)` в `SecureBuffer`; `input` и `kf_hash` немедленно затираются `sodium_memzero`.
2. **Генерация пароля без смещения:** каждый символ выбирается через `randombytes_uniform(alphabet.size())`; по одному символу гарантируется из каждого выбранного класса, затем строка перемешивается алгоритмом Фишера — Йетса на `randombytes_uniform`.
3. **Оценка стойкости:** для сгенерированных — `L × log2(|A|)` или `W × log2(7776)`; для ручных — минимум из алфавитной энтропии и штрафной оценки (словарные слова, клавиатурные цепочки `qwerty`/`123456`, даты, повторы); пароли из списка top-10k всегда получают `< 40 бит` («слабая»).
4. **Оценка хранилища в аудите:** `score = floor(100 × N_clean / N_logins)`, где `N_clean` — число логинов без проблем пароля (утечка, повтор, слабый < 40 бит, нескрытый старый > 365 дней). Рекомендация «Нет 2FA» выводится отдельно и не снижает `score`.
5. **TOTP (RFC 6238):** `T = floor(unix_time / period)`, `H = HMAC(alg, secret, be64(T))`, динамическое усечение по `offset = H[last] & 0x0F`, `code = (be32(H[offset..offset+3]) & 0x7FFFFFFF) mod 10^digits`.

Диаграмма активности (версия 0.4) детализирует сквозной алгоритм разблокировки хранилища (`UC02`) в нотации ГОСТ 19.701-90 без программных идентификаторов с соединителями «А», «Б» и «В» (`ADR-0008`):

![Диаграмма активности UML: разблокировка хранилища](../uml/images/activity-unlock.png)

Рисунок 3.6б — Диаграмма активности UML разблокировки хранилища (`UC02`, модель: [uml/Диаграмма активности.drawio](../uml/Диаграмма%20активности.drawio))

---

### 008-state — Динамика состояний хранилища {#view-008-state}

- **Точка зрения:** State Dynamics
- **Требования:** REQ-FUNC-002, REQ-FUNC-003-2, REQ-REL-002, REQ-SEC-003, REQ-SEC-004, REQ-SEC-006
- **Решения:** ADR-0004, ADR-0005

Хранилище в приложении проходит строго контролируемые состояния: `Locked` → `Unlocking` (фоновый Argon2id) → `UnlockedClean` ↔ `UnlockedDirty` → `Saving` → `UnlockedClean`. При неверном пароле с 3-й попытки активна блокировка ввода (`BackoffDelay`: 2, 4, 8, 16, 30 с). При нарушении тега Poly1305 система переходит в `CorruptedPrompt` с предложением открыть последнюю резервную копию без перезаписи повреждённого файла. Любой переход в `Locked` гарантированно затирает `SecureBuffer`, закрывает незавершённые модальные формы без сохранения и очищает буфер обмена.

![Диаграмма состояний хранилища KeyNest](images/vault-states.png)

Рисунок 3.7 — Диаграмма состояний сессии хранилища (`008-state`, модель: [models/vault-states.dot](models/vault-states.dot))

Детализированная диаграмма состояний сеанса разблокировки в нотации UML ГОСТ (`UC02`, `UC03`, `ADR-0008`):

![Диаграмма состояний UML: сеанс разблокировки](../uml/images/state-unlock-session.png)

Рисунок 3.7а — Диаграмма состояний UML сеанса разблокировки хранилища (модель: [uml/Диаграмма состояний.drawio](../uml/Диаграмма%20состояний.drawio))

---

### 009-concurrency — Потоки и таймеры {#view-009-concurrency}

- **Точка зрения:** Concurrency
- **Требования:** REQ-PERF-001, REQ-PERF-002, REQ-SEC-004, REQ-SEC-005, REQ-FUNC-009, REQ-FUNC-014
- **Решения:** ADR-0002, ADR-0006

| Поток / таймер | Назначение | Синхронизация и ограничения |
|----------------|------------|-----------------------------|
| GUI Thread (Qt Main) | Отрисовка виджетов, мгновенный поиск в памяти, события клавиатуры | Никогда не вызывает Argon2id, сетевой I/O и большой CSV-импорт (фриз ≤ 200 мс) |
| Worker Thread (`QThreadPool`) | Выработка ключа Argon2id, шифрование/сохранение `.knv`, импорт CSV | Атомарная передача результата через `Qt::QueuedConnection`; сериализация записей мьютексом хранилища |
| Network Async (`QNetworkAccessManager`) | Асинхронные запросы к HIBP `/range/{prefix}` | Не более 4 параллельных запросов, кеш префиксов в памяти на время проверки, таймаут 10 с, отмена при блокировке |
| `IdleLockTimer` (`QTimer`, 1 с) | Контроль бездействия (1–30 мин, точность ±5 с) | Сброс по `QApplication` eventFilter на ввод мыши/клавиатуры |
| `ClipboardClearTimer` | Автоочистка буфера обмена (10–120 с) | Однократный `QTimer::singleShot`; сверяет SHA-256 содержимого буфера |
| `RevealTimer` (30 с) и `TotpTickTimer` (1 с) | Автоскрытие показанного пароля и обновление индикатора TOTP | Останавливаются при смене записи или блокировке |

Таблица 3.3 — Потоки и таймеры KeyNest

---

### 010-patterns — Применённые шаблоны проектирования {#view-010-patterns}

- **Точка зрения:** Patterns
- **Требования:** REQ-MAINT-001, REQ-PORT-001, REQ-SEC-003
- **Решения:** ADR-0001, ADR-0004, ADR-0006

| Шаблон | Где применяется | Решаемая задача |
|--------|-----------------|-----------------|
| **RAII (`SecureBuffer`)** | `core::crypto` | Гарантированное `sodium_memzero` + `sodium_free` ключа и пароля при любом выходе из области видимости |
| **Bridge / Adapter** | `keynest-platform` (`ISecureClipboard`, `ISessionWatcher`) | Изоляция Win32 и Linux X11/Wayland/D-Bus от `keynest-gui` и подмена заглушками в тестах |
| **Strategy** | `BrowserCsvImporter` (мапперы Chrome/Edge/Firefox) и `PasswordGenerator`/`PassphraseGenerator` | Единый интерфейс импорта и генерации без дублирования кода |
| **Model–View (Qt)** | `EntryTableModel` + `QSortFilterProxyModel` → `QTableView` | Мгновенная фильтрация и сортировка 5000 записей за < 50 мс без пересоздания виджетов |
| **Atomic File Replacement** | `VaultStorage::save` | Исключение порчи файла `.knv` при сбое питания или завершении процесса |

Таблица 3.4 — Шаблоны проектирования

---

### 011-deployment — Поставка и развёртывание {#view-011-deployment}

- **Точка зрения:** Deployment
- **Требования:** CON-1, CON-4, REQ-INST-001, REQ-BUILD-001, REQ-COMP-001, REQ-COST-001
- **Решения:** ADR-0001, ADR-0002

Сборка и тестирование выполняются в GitHub Actions на раннерах `windows-latest` (MSVC 2022) и `ubuntu-22.04` (GCC 12) с зависимостями из `vcpkg.json`. Релизные артефакты (установщик NSIS, переносимый ZIP для Windows и AppImage для Linux) публикуются в GitHub Releases с файлом `SHA256SUMS.txt`. Удаление приложения не затрагивает пользовательские файлы `.knv`, `.key` и папку `backup`.

![Диаграмма развёртывания KeyNest](images/deployment.png)

Рисунок 3.8 — Схема сборки, поставки и локального размещения KeyNest (`011-deployment`, модель: [models/deployment.dot](models/deployment.dot))

---

### 012-resources — Распределение ресурсов {#view-012-resources}

- **Точка зрения:** Resources
- **Требования:** REQ-PERF-001, REQ-PERF-002, REQ-OBS-001, REQ-INT-001, ASM-5
- **Решения:** ADR-0002, ADR-0004

| Ресурс | Бюджет / лимит | Механизм контроля |
|--------|----------------|-------------------|
| ОЗУ приложения (обычная работа) | ≤ 100 МБ (лимит SRS ≤ 200 МБ) | Qt 6 Widgets, хранение до 5000 записей (~5 МБ в памяти) |
| Пиковая ОЗУ при Argon2id | +64…256 МиБ на ≤ 1 с при разблокировке | Память освобождается сразу после выработки 32-байтного ключа |
| Защищённая память (`sodium_mlock`) | ≤ 64 КБ (ключ + активный буфер) | Укладывается в стандартный лимит `RLIMIT_MEMLOCK` Linux без прав root |
| Диск (хранилище + 10 копий) | ~5–30 МБ для 5000 записей | Ротация резервных копий (1–50 шт.) |
| Журнал событий | ≤ 3 МБ (3 файла по 1 МБ) | Ротация в `AppData/Local/KeyNest/logs` или `~/.local/share/keynest/logs` |
| Сеть (HIBP) | 0 байт по умолчанию при отключении; 1 запрос на уникальный 5-символьный префикс | Дедупликация префиксов, кеш в сеансе, таймаут 10 с, не чаще 1 раза в 24 ч автоматически |

Таблица 3.5 — Распределение ресурсов

---

### 013-class-unlock — Диаграмма классов подсистемы разблокировки {#view-013-class-unlock}

- **Точка зрения:** Structure (Logical Class Structure)
- **Требования:** REQ-FUNC-002, REQ-FUNC-021, REQ-INT-003-2, REQ-SEC-001, REQ-SEC-003, REQ-SEC-006, REQ-REL-001, REQ-REL-002, REQ-OBS-001, REQ-MAINT-001
- **Решения:** ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0007, ADR-0009

Представление детализирует статическую объектно-ориентированную структуру сквозной подсистемы разблокировки хранилища (`UC02`) в соответствии с реальным C++20-кодом `project/core/`. Внешние классы библиотек (`Qt6::QDialog`, `libsodium::CryptoBindings`) и абстрактные интерфейсы инверсии зависимостей (`ICryptoProvider`, `IVaultRepository`, `IProfileStore`) выделены голубым цветом, а прикладные классы KeyNest — белым. Центральный оркестратор `keynest::UnlockService` агрегирует интерфейсы криптографии, файлового хранилища, персистентного профиля задержек и ротируемого журнала, используя `VaultHeader`, `BackoffPolicy` и RAII-обёртку `SecureBuffer`.

![Диаграмма классов подсистемы разблокировки KeyNest](../uml/images/Приложение_А_Диаграмма_классов.png)

Рисунок 3.9 — Диаграмма классов подсистемы разблокировки хранилища (`013-class-unlock`, модель: [uml/Приложение_А_Диаграмма_классов.drawio](../uml/Приложение_А_Диаграмма_классов.drawio))

---

### 014-component-unlock — Диаграмма компонентов подсистемы разблокировки {#view-014-component-unlock}

- **Точка зрения:** Composition (Component Structure)
- **Требования:** CON-2, REQ-MAINT-001, REQ-REUSE-001, REQ-SEC-001, REQ-SEC-006, REQ-OBS-001
- **Решения:** ADR-0001, ADR-0002, ADR-0004, ADR-0005, ADR-0009

Диаграмма компонентов уточняет модульное представление `002-composition` до уровня портов и интерфейсных контрактов сборки (*ball-and-socket*) внутри UML-рамки `Разблокировка хранилища KeyNest`. Графический интерфейс `UnlockDialog` (`keynest-gui`) и консольная утилита `list_entries` переиспользуют компонент `UnlockService` через общий интерфейс `IUnlockService`, подтверждая независимость ядра от Qt 6 (`ADR-0001`). Ядро делегирует криптографию, работу с файлами `.knv`/`.key`/`backup/`, состояние задержек и журналирование компонентам `CryptoEngine`, `VaultStorage`, `ProfileBackoffStore` и `AuditLogger` по контрактам `ICryptoProvider`, `IVaultRepository`, `IProfileStore` и `IAuditLogger`.

![Диаграмма компонентов подсистемы разблокировки KeyNest](../uml/images/Приложение_Б_Диаграмма_компонентов.png)

Рисунок 3.10 — Диаграмма компонентов подсистемы разблокировки хранилища (`014-component-unlock`, модель: [uml/Приложение_Б_Диаграмма_компонентов.drawio](../uml/Приложение_Б_Диаграмма_компонентов.drawio))

---

### 015-deployment-unlock — Диаграмма развёртывания подсистемы разблокировки {#view-015-deployment-unlock}

- **Точка зрения:** Deployment (Physical Packaging & Manifestation)
- **Требования:** CON-1, CON-4, REQ-INST-001, REQ-BUILD-001, REQ-COMP-001, REQ-REL-002
- **Решения:** ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0009

Диаграмма развёртывания раскрывает физическое размещение файлов и библиотек на узле `«device» Рабочая станция пользователя` (Windows 10/11 x64 / Ubuntu 22.04–24.04 x64) и их отображение (`«manifest»`) на исполняемые компоненты `VaultStorageAndAudit`, `KeyNestCoreEngine` и `UnlockUiApp`. Пользовательский контейнер `keynest-user-data` (`vault/personal.knv`, `personal.key`, `backup/`, `profile/profile_state.ini`, `keynest.log`) полностью отделён от поставочного пакета `KeyNest-1.0-bundle` (`bin/` и `lib/` с динамическими `Qt6Widgets` и `libsodium`), что обеспечивает сохранность хранилища при переустановке или удалении приложения (`REQ-INST-001`).

![Диаграмма развёртывания подсистемы разблокировки KeyNest](../uml/images/Приложение_В_Диаграмма_развертывания.png)

Рисунок 3.11 — Диаграмма развёртывания подсистемы разблокировки хранилища (`015-deployment-unlock`, модель: [uml/Приложение_В_Диаграмма_развертывания.drawio](../uml/Приложение_В_Диаграмма_развертывания.drawio))

---

## 4. Решения {#4-decisions}

Полные протоколы архитектурных решений в формате MADR размещены в каталоге [adr/](../adr/).

---

- **ADR-0001:** [Разделение на keynest-core, keynest-platform и keynest-gui](../adr/0001-core-gui-library-split.md) — **accepted** (12.11.2026). Независимое тестирование ядра GoogleTest ≥ 70 % без Qt и готовность ядра для CLI/будущих клиентов.

---

- **ADR-0002:** [Выбор Qt 6 Widgets вместо QML и Electron](../adr/0002-qt6-widgets-over-qml-electron.md) — **accepted** (12.11.2026). Соблюдение CON-2, ОЗУ ≤ 200 МБ, контроль памяти без GC, встроенный `QPrinter` для Emergency Kit.

---

- **ADR-0003:** [Формат файла .knv: аутентифицированный бинарный заголовок KNV1 + JSON](../adr/0003-knv-binary-header-json-payload.md) — **accepted** (14.11.2026, уточнён 16.11.2026). Простой открытый формат, целостность заголовка через AAD, флаг `FLAG_KEYFILE`.

---

- **ADR-0004:** [Криптографический контур на базе libsodium (Argon2id + XChaCha20-Poly1305)](../adr/0004-libsodium-argon2id-xchacha20.md) — **accepted** (14.11.2026). Выполнение CON-3, защищённая память `sodium_malloc`/`sodium_memzero`, равномерный CSPRNG.

---

- **ADR-0005:** [Атомарное сохранение и ротируемые резервные копии](../adr/0005-atomic-save-and-rolling-backups.md) — **accepted** (12.11.2026). Запись через `.tmp` + `fsync` + `ReplaceFileW`/`rename` и копирование в `backup` без конфликтов с облаком.

---

- **ADR-0006:** [Изоляция платформенно-зависимого слоя keynest-platform](../adr/0006-os-clipboard-and-lock-isolation.md) — **accepted** (12.11.2026). Чистое разделение Win32 и Linux API буфера обмена и событий блокировки ОС.

---

- **ADR-0007:** [Двухфакторная разблокировка ключевым файлом и печатный Emergency Kit (PDF)](../adr/0007-keyfile-and-emergency-kit.md) — **accepted** (16.11.2026). Смешивание через BLAKE2b-256 (`libsodium`) перед Argon2id + печать PDF встроенным `QPrinter` без новых зависимостей.

---

- **ADR-0008:** [Модели динамического поведения UML в draw.io (XML) в едином стиле ГОСТ](../adr/0008-uml-models-as-text.md) — **accepted** (28.11.2026). Хранение UML-диаграмм в текстовых форматах XML/DOT/Mermaid с экспортом PNG/PDF и сквозными идентификаторами `UC01…UC18` и `SUP-*`.

---

- **ADR-0009:** [Модели статической структуры UML (классы, компоненты, развёртывание) в draw.io XML со сквозной привязкой к C++20-коду](../adr/0009-uml-static-models-drawio.md) — **accepted** (03.12.2026). Единый генератор `uml/tools/uml_static.py`, цветовая кодировка внешних библиотек/интерфейсов и соответствие 1-к-1 заголовочным файлам `project/core/include/keynest/`.

---

## 5. Приложения {#5-appendixes}

### Приложение А. Перечень диаграмм SDD

Все диаграммы строятся из текстовых моделей `sdd/models/` скриптом `python sdd/tools/diagrams.py`.

| Рисунок | Файл | Модель | Представление |
|---------|------|--------|---------------|
| 3.1 Контекстная диаграмма | [images/context.png](images/context.png) | `models/context.dot` | `001-context` |
| 3.2 Модули и зависимости | [images/components.png](images/components.png) | `models/components.dot` | `002-composition` |
| 3.3 Модель данных и формат KNV1 | [images/data-model.png](images/data-model.png) | `models/data-model.dot` | `004-information` |
| 3.4 Разблокировка с ключевым файлом | [images/seq-keyfile-unlock.png](images/seq-keyfile-unlock.png) | `models/seq-keyfile-unlock.seq` | `006-interaction` |
| 3.5 Атомарное сохранение и резервная копия | [images/seq-save-backup.png](images/seq-save-backup.png) | `models/seq-save-backup.seq` | `006-interaction` |
| 3.6 Аудит безопасности HIBP | [images/seq-hibp-audit.png](images/seq-hibp-audit.png) | `models/seq-hibp-audit.seq` | `006-interaction` |
| 3.7 Состояния сессии хранилища | [images/vault-states.png](images/vault-states.png) | `models/vault-states.dot` | `008-state` |
| 3.8 Развёртывание и поставка | [images/deployment.png](images/deployment.png) | `models/deployment.dot` | `011-deployment` |
| 3.9 Диаграмма классов разблокировки | [../uml/images/Приложение_А_Диаграмма_классов.png](../uml/images/Приложение_А_Диаграмма_классов.png) | `uml/Приложение_А_Диаграмма_классов.drawio` | `013-class-unlock` |
| 3.10 Диаграмма компонентов разблокировки | [../uml/images/Приложение_Б_Диаграмма_компонентов.png](../uml/images/Приложение_Б_Диаграмма_компонентов.png) | `uml/Приложение_Б_Диаграмма_компонентов.drawio` | `014-component-unlock` |
| 3.11 Диаграмма развёртывания разблокировки | [../uml/images/Приложение_В_Диаграмма_развертывания.png](../uml/images/Приложение_В_Диаграмма_развертывания.png) | `uml/Приложение_В_Диаграмма_развертывания.drawio` | `015-deployment-unlock` |
| Доп. Разблокировка (базовая) | [images/seq-unlock.png](images/seq-unlock.png) | `models/seq-unlock.seq` | `006-interaction` |

### Приложение Б. Матрица трассируемости (SRS → SYS → SDD → ADR)

| Требования SRS | Системное требование | Представления SDD | ADR |
|----------------|----------------------|-------------------|-----|
| REQ-BUILD-001, REQ-MAINT-001, REQ-REUSE-001, REQ-CM-001 | SYS-F-00, SYS-NF-06 | `002-composition`, `011-deployment`, `014-component-unlock`, `015-deployment-unlock` | ADR-0001, ADR-0002, ADR-0009 |
| REQ-INT-003-2, REQ-FUNC-001-2, 002, 003-2, 016; REQ-SEC-001…004, 006; REQ-REL-001; REQ-POC-001 | SYS-F-01, SYS-NF-02, SYS-NF-03 | `003-logical`, `004-information`, `006-interaction`, `007-algorithm`, `008-state`, `013-class-unlock`, `014-component-unlock`, `015-deployment-unlock` | ADR-0003, ADR-0004, ADR-0005, ADR-0008, ADR-0009 |
| REQ-FUNC-004-2, 005-2, 006, 007, 009, 010 | SYS-F-02 | `002-composition`, `003-logical`, `004-information`, `010-patterns` | ADR-0001, ADR-0002 |
| REQ-INT-002, REQ-FUNC-008; REQ-SEC-005, 007 | SYS-F-03, SYS-NF-02 | `002-composition`, `005-interface`, `009-concurrency`, `010-patterns` | ADR-0006 |
| REQ-FUNC-011, 012 | SYS-F-04 | `003-logical`, `007-algorithm` | ADR-0004 |
| REQ-INT-001, REQ-FUNC-013-2; REQ-COMP-002 | SYS-F-05, SYS-NF-04, SYS-NF-07 | `001-context`, `005-interface`, `006-interaction`, `007-algorithm`, `009-concurrency` | ADR-0001 |
| REQ-FUNC-014; REQ-COMP-003 | SYS-F-06, SYS-NF-07 | `003-logical`, `007-algorithm`, `009-concurrency` | ADR-0004 |
| REQ-FUNC-015, 019; REQ-REL-002 | SYS-F-07, SYS-NF-03 | `004-information`, `006-interaction`, `008-state`, `013-class-unlock`, `015-deployment-unlock` | ADR-0005, ADR-0009 |
| REQ-FUNC-017, 018 | SYS-F-08 | `003-logical`, `005-interface`, `010-patterns` | ADR-0001 |
| REQ-FUNC-020-2 | SYS-F-09 | `004-information` | ADR-0002 |
| REQ-PERF-001, 002; REQ-SEC-008; REQ-AVAIL-001; REQ-OBS-001; REQ-COMP-001; REQ-INST-001; REQ-PORT-001; REQ-COST-001 | SYS-F-11, SYS-NF-01, 04, 05, 06, 07 | `009-concurrency`, `011-deployment`, `012-resources`, `015-deployment-unlock` | ADR-0001, ADR-0002, ADR-0006, ADR-0009 |
| REQ-FUNC-021, REQ-INT-003-2 | SYS-F-12, SYS-NF-02 | `001-context`, `004-information`, `006-interaction`, `007-algorithm`, `013-class-unlock`, `015-deployment-unlock` | ADR-0003, ADR-0007, ADR-0009 |
| REQ-FUNC-022 | SYS-F-13, SYS-NF-02 | `002-composition`, `005-interface` | ADR-0002, ADR-0007 |
