# Учебный проект по дисциплине «Жизненный цикл разработки программного обеспечения»

## Автор

- **ФИО:** Волуевич Е.А.
- **Группа:** 434701
- **Факультет:** компьютерных систем и сетей, кафедра ЭВМ, БГУИР
- **GitHub:** [voluevichegor](https://github.com/voluevichegor)

## Дисциплина

«Жизненный цикл разработки программного обеспечения» (ЖЦРПО), 2026 год.
Преподаватель: Внук О.М.

## Описание проекта

Проект курса — **KeyNest**, настольный менеджер паролей для Windows и Linux (C++20, Qt 6 Widgets, libsodium, CMake), хранящий логины, пароли, коды 2FA (TOTP) и защищённые заметки в локальном зашифрованном файле `.knv` (`XChaCha20-Poly1305` + `Argon2id`) с поддержкой необязательного ключевого файла `.key`, печатной карточки Emergency Kit (PDF), аудита безопасности HIBP (k-анонимность) и автоматических резервных копий.

## Проектная документация и исходный код

- Требования к ПО (SRS v0.3): [srs/srs.md](srs/srs.md), модели SysML v2 — [srs/models/](srs/models), мокапы — [srs/images/](srs/images).
- Описание проектирования (SDD v0.5): [sdd/sdd.md](sdd/sdd.md), диаграммы — [sdd/images/](sdd/images).
- Протоколы архитектурных решений (ADR-0001…0009): [adr/](adr/).
- План реализации (v1–v3), переписка и прогресс итераций: [plan/plan.md](plan/plan.md), [plan/correspondence.md](plan/correspondence.md), [plan/progress.md](plan/progress.md).
- UML-модели поведения (ЛР №5) и статической структуры (ЛР №6): [uml/README.md](uml/README.md), [uml/glossary.md](uml/glossary.md), [uml/supplementary-specification.md](uml/supplementary-specification.md), [uml/use-cases.md](uml/use-cases.md), диаграммы в [uml/](uml/) и [uml/images/](uml/images/).
- Исходный код и тесты (итерации 1–2, 48 модульных тестов): [project/](project/), автоматическая сборка CI — [.github/workflows/build.yml](.github/workflows/build.yml).

## Сборка и запуск тестов (итерация 2)

```bash
cmake -S project -B project/build
cmake --build project/build
ctest --test-dir project/build --output-on-failure
```

## Ветки

| Ветка | Содержимое |
|-------|------------|
| `main` | Основная (стабильная) ветка |
| `ProjectTemplate` | Начальный шаблон репозитория курса |
| `lab1` | Материалы лабораторной работы №1 («Высота и длина», вариант 3) |
| `lab3` | Лабораторная работа №3: SRS проекта KeyNest, модели SysML v2 и мокапы |
| `lab4` | Лабораторная работа №4: системные требования, SDD v0.3, ADR-0001…0007, планы v1–v3 и переписка |
| `lab5` | Лабораторная работа №5: UML-модель динамического поведения, SDD v0.4, ADR-0008, код и тесты итерации 1 + CI |
| `lab6` | Лабораторная работа №6: статическая структура UML (классы, компоненты, развёртывание), SDD v0.5, ADR-0009, `plan/progress.md`, подсистема разблокировки и 48 тестов итерации 2 |

## Лицензия

Шаблоны документации распространяются на условиях [LICENSE.md](LICENSE.md).
