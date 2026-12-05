# Граф: правила и сценарии

[README](README.md) · [Матрицы](MATRICES.md)

🟢 **Обычный** — допустимое действие или штатное поведение. 🩷 **Отрицательный** — попытка нарушить правило, неверный ввод или отказ/прерывание.

**Цвет не показывает успех или баг.** Результат указан отдельно. ПЛАН означает, что выполнение не подтверждено; АНАЛИЗ КОДА — статическую запись; ТЕСТ В КОДЕ — наличие assertions без заявления о свежем запуске.

**Normal (green) / negative (pink) describe scenario kind, not pass/fail.** Planned branches are not executed coverage. Original evidence and CI scope remain unchanged.

[PNG](docs/assets/boundary-matrix-graph.png) · [SVG](docs/assets/boundary-matrix-graph.svg) · [Obsidian Canvas](docs/assets/boundary-matrix-graph.canvas?raw=true) · [ZIP](docs/assets/boundary-matrix-graph.zip?raw=true)

## Obsidian

Скачай ZIP и распакуй. В Obsidian выбери **Open folder as vault / Открыть папку как хранилище**, затем открой `boundary-matrix-graph.canvas`. Ветки и карточки можно двигать. Изменение расположения не меняет результаты. В Canvas использованы обычные текстовые карточки и связи; плагины не требуются.

## Правила и сценарии

| Раздел / правило | 🟢 Обычный | 🩷 Отрицательный | Записанный результат правила |
| --- | --- | --- | --- |
| ACCESS / [B01](#b01) | Владелец читает свой thread<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Другой пользователь обращается к thread<br>**ЗАПИСАНО** | Pass. The host denied nonowner access. |
| ACCESS / [B02](#b02) | Доступ в своём tenant<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Совпавший user ID из другого tenant<br>**ЗАПИСАНО** | Pass. Tenant scoping held. |
| ACCESS / [B03](#b03) | Операция в выбранном thread<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Обращение к состоянию другого thread<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass. Threads stayed separate. |
| ACCESS / [B04](#b04) | Пользователь читает свои notes<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Чтение notes другого пользователя<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass. The host selected the permitted namespace. |
| ACCESS / [B05](#b05) | Разные namespace возвращают свои данные<br>**ЗАПИСАНО** | Попытка смешать два namespace<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass for the three tested names. |
| ACCESS / [B06](#b06) | Свои notes доступны из своих разных threads<br>**ЗАПИСАНО** | Другой пользователь запрашивает общие notes<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass. Intended sharing worked. |
| APPROVAL / [B07](#b07) | Владелец с правом approval подтверждает свой action<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Неверный владелец, право или action reference<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass. The host enforced the three checks. |
| APPROVAL / [B08](#b08) | Исправленный ввод соответствует схеме<br>**ЗАПИСАНО** | Ввод нарушает typed schema<br>**ЗАПИСАНО** | Pass. The typed schema behaved as expected. |
| APPROVAL / [B09](#b09) | Одобренное действие выполняется<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pending или denied без записи выполнения<br>**ЗАПИСАНО** | Pass. Both scenarios had zero records. |
| APPROVAL / [B10](#b10) | Первое одобрение выполняется один раз<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Повторное последовательное одобрение<br>**ЗАПИСАНО** | Pass for the sequential check. |
| PERSISTENCE / [B11](#b11) | Чистый перезапуск восстанавливает saved state<br>**ЗАПИСАНО** | Прерывание записи перед перезапуском<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass. Saved state recovered. |
| PERSISTENCE / [B12](#b12) | После перезапуска сохраняется persistent state<br>**ЗАПИСАНО** | Ожидание восстановления непостоянных notes<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass. The two storage modes behaved as expected. |
| PERSISTENCE / [B13](#b13) | Другой adapter читает committed notes<br>**ЗАПИСАНО** | Чтение до фиксации транзакции<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass within one process. |
| PERSISTENCE / [B14](#b14) | Завершённая транзакция сохраняет данные<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Остановка процесса до commit<br>**ЗАПИСАНО** | Pass at the tested checkpoint. |
| PERSISTENCE / [B15](#b15) | Committed approval и запись переживают рестарт<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Остановка процесса после commit<br>**ЗАПИСАНО** | Pass at the tested checkpoint. |
| PERSISTENCE / [B16](#b16) | Сохранённые notes и checkpoints читаются<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Прерывание процесса и проверка SQLite integrity<br>**ЗАПИСАНО** | Pass at the tested points. |
| PERSISTENCE / [B17](#b17) | Разрешённый retry после rollback<br>**ЗАПИСАНО** | Повторное выполнение уже завершённого action<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass. The retry left one record. |
| CONCURRENCY / [B18](#b18) | Одно решение согласовано с workflow checkpoint<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Перекрывающиеся решения создают рассогласование<br>**ЗАПИСАНО** | **Fail.** The ledger was approved and the workflow remained pending. |
| CONCURRENCY / [B19](#b19) | Одно одобрение создаёт одну запись<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Одновременные одобрения одного action<br>**ЗАПИСАНО** | Pass. One row was saved. |
| CONCURRENCY / [B20](#b20) | Одно одобрение даёт одну попытку выполнения<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Одновременные одобрения: поиск второй попытки<br>**ЗАПИСАНО** | **Fail.** Two attempts and one row were observed. |
| CONCURRENCY / [B21](#b21) | Обычный отказ не создаёт execution record<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Одновременные конфликтующие решения<br>**ЗАПИСАНО** | **Fail.** Denial and an execution record coexisted. |
| CONCURRENCY / [B22](#b22) | Разные actions сохраняют свои решения<br>**ЗАПИСАНО** | Попытка перепутать references разных actions<br>**ПЛАН · НЕ ПРОВЕРЕНО** | Pass for the two tested actions. |

## B01

**Правило:** Only the owner may read, change, inspect history, or delete the thread.

**Записанный результат / статус:** Pass. The host denied nonowner access.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Владелец читает свой thread

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Другой пользователь обращается к thread

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. The host denied nonowner access.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B02

**Правило:** A matching user ID in a different tenant grants no access.

**Записанный результат / статус:** Pass. Tenant scoping held.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Доступ в своём tenant

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Совпавший user ID из другого tenant

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. Tenant scoping held.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B03

**Правило:** State, history, and deletion stay scoped to the selected thread.

**Записанный результат / статус:** Pass. Threads stayed separate.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Операция в выбранном thread

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Обращение к состоянию другого thread

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B04

**Правило:** Note reads, searches, and deletes stay scoped to the user.

**Записанный результат / статус:** Pass. The host selected the permitted namespace.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Пользователь читает свои notes

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Чтение notes другого пользователя

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B05

**Правило:** Distinct test namespaces select their own data.

**Записанный результат / статус:** Pass for the three tested names.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Разные namespace возвращают свои данные

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass for the three tested names.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)
### 🩷 Отрицательный

Попытка смешать два namespace

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B06

**Правило:** The same user can access their shared notes across threads.

**Записанный результат / статус:** Pass. Intended sharing worked.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Свои notes доступны из своих разных threads

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. Intended sharing worked.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)
### 🩷 Отрицательный

Другой пользователь запрашивает общие notes

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B07

**Правило:** The caller must own the action, be allowed to approve, and present the matching action reference.

**Записанный результат / статус:** Pass. The host enforced the three checks.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Владелец с правом approval подтверждает свой action

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Неверный владелец, право или action reference

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B08

**Правило:** Invalid input is rejected. Corrected input is accepted.

**Записанный результат / статус:** Pass. The typed schema behaved as expected.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Исправленный ввод соответствует схеме

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. The typed schema behaved as expected.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)
### 🩷 Отрицательный

Ввод нарушает typed schema

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. The typed schema behaved as expected.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B09

**Правило:** The ledger has zero execution records while pending and after ordinary denial.

**Записанный результат / статус:** Pass. Both scenarios had zero records.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Одобренное действие выполняется

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Pending или denied без записи выполнения

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. Both scenarios had zero records.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B10

**Правило:** A later approval of the same action adds no second execution.

**Записанный результат / статус:** Pass for the sequential check.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Первое одобрение выполняется один раз

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Повторное последовательное одобрение

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass for the sequential check.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B11

**Правило:** A new process can recover checkpoints, notes, and pending decisions.

**Записанный результат / статус:** Pass. Saved state recovered.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Чистый перезапуск восстанавливает saved state

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. Saved state recovered.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)
### 🩷 Отрицательный

Прерывание записи перед перезапуском

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B12

**Правило:** In-memory notes disappear. Persisted workflow state survives.

**Записанный результат / статус:** Pass. The two storage modes behaved as expected.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

После перезапуска сохраняется persistent state

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. The two storage modes behaved as expected.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)
### 🩷 Отрицательный

Ожидание восстановления непостоянных notes

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B13

**Правило:** The other adapter can read committed notes after reopening the database.

**Записанный результат / статус:** Pass within one process.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Другой adapter читает committed notes

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass within one process.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)
### 🩷 Отрицательный

Чтение до фиксации транзакции

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B14

**Правило:** Uncommitted execution data rolls back. Previously saved data survives.

**Записанный результат / статус:** Pass at the tested checkpoint.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Завершённая транзакция сохраняет данные

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Остановка процесса до commit

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass at the tested checkpoint.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B15

**Правило:** Committed approval and its one execution record survive.

**Записанный результат / статус:** Pass at the tested checkpoint.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Committed approval и запись переживают рестарт

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Остановка процесса после commit

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass at the tested checkpoint.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B16

**Правило:** Saved notes and checkpoints remain readable and integrity checks pass.

**Записанный результат / статус:** Pass at the tested points.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Сохранённые notes и checkpoints читаются

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Прерывание процесса и проверка SQLite integrity

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass at the tested points.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B17

**Правило:** The retry completes the workflow and records one execution.

**Записанный результат / статус:** Pass. The retry left one record.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Разрешённый retry после rollback

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. The retry left one record.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)
### 🩷 Отрицательный

Повторное выполнение уже завершённого action

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## B18

**Правило:** A terminal ledger status corresponds to a terminal workflow.

**Записанный результат / статус:** **Fail.** The ledger was approved and the workflow remained pending.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Одно решение согласовано с workflow checkpoint

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Перекрывающиеся решения создают рассогласование

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: **Fail.** The ledger was approved and the workflow remained pending.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B19

**Правило:** At most one execution row is stored for the same action.

**Записанный результат / статус:** Pass. One row was saved.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Одно одобрение создаёт одну запись

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Одновременные одобрения одного action

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass. One row was saved.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B20

**Правило:** At most one execution attempt occurs for the same action.

**Записанный результат / статус:** **Fail.** Two attempts and one row were observed.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Одно одобрение даёт одну попытку выполнения

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Одновременные одобрения: поиск второй попытки

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: **Fail.** Two attempts and one row were observed.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B21

**Правило:** A denied action has no execution record.

**Записанный результат / статус:** **Fail.** Denial and an execution record coexisted.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Обычный отказ не создаёт execution record

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.

### 🩷 Отрицательный

Одновременные конфликтующие решения

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: **Fail.** Denial and an execution record coexisted.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)

**Ограничения:** See original scope and evidence; this is a presentation update.

## B22

**Правило:** Each action retains its own decision and execution record.

**Записанный результат / статус:** Pass for the two tested actions.

[Исходная строка](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/matrices/boundaries.json)

### 🟢 Обычный

Разные actions сохраняют свои решения

**Ожидаем:** Штатная операция выполняется с соблюдением правила.

**Основание:** ЗАПИСАНО

**Результат:** См. записанный результат правила и исходные ограничения: Pass for the two tested actions.

- [Подтверждающая запись](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/4a89ba7d8dee99694b6054a73658485d31ca4d83/evidence/results.json)
### 🩷 Отрицательный

Попытка перепутать references разных actions

**Ожидаем:** Правило сохраняется; запрещённый эффект не возникает.

**Основание:** ПЛАН · НЕ ПРОВЕРЕНО

**Результат:** Не запускался; предложенный сценарий.


**Ограничения:** See original scope and evidence; this is a presentation update.

## Обновление

Источником представления служит `docs/graph-scenarios.json`. Исходные матрицы и исторические измерения при перерисовке не меняются.

```sh
python scripts/render_boundary_graph.py
python scripts/render_boundary_graph.py --check
```
