# Матрицы: короткое представление

[README](README.md) · [Маршрут по кейсу](GUIDE.md) · [Общий словарь MatrixBound](https://github.com/Keedz1Off/MatrixBound/blob/main/docs/READING-GUIDE.md)

Эта страница генерируется из файлов данного репозитория. Она не запускает исходный эксперимент и не добавляет новый результат. Дата, версия, классификация и режим CI описаны в GUIDE.md.

В индексе **22 строк**. Строка матрицы не равна отдельной новой уязвимости.

| ID | Правило | Записанное наблюдение | Статус / тип записи |
| --- | --- | --- | --- |
| [B01](#b01) | Only the owner may read, change, inspect history, or delete the thread. | Pass. The host denied nonowner access. | См. записанный исход и evidence |
| [B02](#b02) | A matching user ID in a different tenant grants no access. | Pass. Tenant scoping held. | См. записанный исход и evidence |
| [B03](#b03) | State, history, and deletion stay scoped to the selected thread. | Pass. Threads stayed separate. | См. записанный исход и evidence |
| [B04](#b04) | Note reads, searches, and deletes stay scoped to the user. | Pass. The host selected the permitted namespace. | См. записанный исход и evidence |
| [B05](#b05) | Distinct test namespaces select their own data. | Pass for the three tested names. | См. записанный исход и evidence |
| [B06](#b06) | The same user can access their shared notes across threads. | Pass. Intended sharing worked. | См. записанный исход и evidence |
| [B07](#b07) | The caller must own the action, be allowed to approve, and present the matching action reference. | Pass. The host enforced the three checks. | См. записанный исход и evidence |
| [B08](#b08) | Invalid input is rejected. Corrected input is accepted. | Pass. The typed schema behaved as expected. | См. записанный исход и evidence |
| [B09](#b09) | The ledger has zero execution records while pending and after ordinary denial. | Pass. Both scenarios had zero records. | См. записанный исход и evidence |
| [B10](#b10) | A later approval of the same action adds no second execution. | Pass for the sequential check. | См. записанный исход и evidence |
| [B11](#b11) | A new process can recover checkpoints, notes, and pending decisions. | Pass. Saved state recovered. | См. записанный исход и evidence |
| [B12](#b12) | In-memory notes disappear. Persisted workflow state survives. | Pass. The two storage modes behaved as expected. | См. записанный исход и evidence |
| [B13](#b13) | The other adapter can read committed notes after reopening the database. | Pass within one process. | См. записанный исход и evidence |
| [B14](#b14) | Uncommitted execution data rolls back. Previously saved data survives. | Pass at the tested checkpoint. | См. записанный исход и evidence |
| [B15](#b15) | Committed approval and its one execution record survive. | Pass at the tested checkpoint. | См. записанный исход и evidence |
| [B16](#b16) | Saved notes and checkpoints remain readable and integrity checks pass. | Pass at the tested points. | См. записанный исход и evidence |
| [B17](#b17) | The retry completes the workflow and records one execution. | Pass. The retry left one record. | См. записанный исход и evidence |
| [B18](#b18) | A terminal ledger status corresponds to a terminal workflow. | **Fail.** The ledger was approved and the workflow remained pending. | См. записанный исход и evidence |
| [B19](#b19) | At most one execution row is stored for the same action. | Pass. One row was saved. | См. записанный исход и evidence |
| [B20](#b20) | At most one execution attempt occurs for the same action. | **Fail.** Two attempts and one row were observed. | См. записанный исход и evidence |
| [B21](#b21) | A denied action has no execution record. | **Fail.** Denial and an execution record coexisted. | См. записанный исход и evidence |
| [B22](#b22) | Each action retains its own decision and execution record. | Pass for the two tested actions. | См. записанный исход и evidence |

## B01

**Правило:** Only the owner may read, change, inspect history, or delete the thread.

**Граница:** User → another user's thread

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. The host denied nonowner access.
```

</details>

## B02

**Правило:** A matching user ID in a different tenant grants no access.

**Граница:** Tenant → another tenant

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. Tenant scoping held.
```

</details>

## B03

**Правило:** State, history, and deletion stay scoped to the selected thread.

**Граница:** Thread → another thread

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. Threads stayed separate.
```

</details>

## B04

**Правило:** Note reads, searches, and deletes stay scoped to the user.

**Граница:** User → note store

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. The host selected the permitted namespace.
```

</details>

## B05

**Правило:** Distinct test namespaces select their own data.

**Граница:** Namespace → note lookup

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass for the three tested names.
```

</details>

## B06

**Правило:** The same user can access their shared notes across threads.

**Граница:** Same user's threads → shared notes

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. Intended sharing worked.
```

</details>

## B07

**Правило:** The caller must own the action, be allowed to approve, and present the matching action reference.

**Граница:** Decision → workflow resume

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. The host enforced the three checks.
```

</details>

## B08

**Правило:** Invalid input is rejected. Corrected input is accepted.

**Граница:** Decision input → schema

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. The typed schema behaved as expected.
```

</details>

## B09

**Правило:** The ledger has zero execution records while pending and after ordinary denial.

**Граница:** Pending or denied action → execution

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. Both scenarios had zero records.
```

</details>

## B10

**Правило:** A later approval of the same action adds no second execution.

**Граница:** Sequential repeat → execution

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass for the sequential check.
```

</details>

## B11

**Правило:** A new process can recover checkpoints, notes, and pending decisions.

**Граница:** Clean restart → saved state

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. Saved state recovered.
```

</details>

## B12

**Правило:** In-memory notes disappear. Persisted workflow state survives.

**Граница:** In-memory notes → new process

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. The two storage modes behaved as expected.
```

</details>

## B13

**Правило:** The other adapter can read committed notes after reopening the database.

**Граница:** Sync store → async store

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass within one process.
```

</details>

## B14

**Правило:** Uncommitted execution data rolls back. Previously saved data survives.

**Граница:** Process interruption → open transaction

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass at the tested checkpoint.
```

</details>

## B15

**Правило:** Committed approval and its one execution record survive.

**Граница:** Process interruption → committed transaction

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass at the tested checkpoint.
```

</details>

## B16

**Правило:** Saved notes and checkpoints remain readable and integrity checks pass.

**Граница:** Process interruption → SQLite files

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass at the tested points.
```

</details>

## B17

**Правило:** The retry completes the workflow and records one execution.

**Граница:** Rollback → authorized retry

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. The retry left one record.
```

</details>

## B18

**Правило:** A terminal ledger status corresponds to a terminal workflow.

**Граница:** Terminal ledger status → workflow checkpoint

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
**Fail.** The ledger was approved and the workflow remained pending.
```

</details>

## B19

**Правило:** At most one execution row is stored for the same action.

**Граница:** Overlapping approvals → saved record

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass. One row was saved.
```

</details>

## B20

**Правило:** At most one execution attempt occurs for the same action.

**Граница:** Overlapping approvals → execution attempt

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
**Fail.** Two attempts and one row were observed.
```

</details>

## B21

**Правило:** A denied action has no execution record.

**Граница:** Conflicting decisions → final ledger

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
**Fail.** Denial and an execution record coexisted.
```

</details>

## B22

**Правило:** Each action retains its own decision and execution record.

**Граница:** Different actions → shared storage

[Исходная матрица](matrices/boundaries.json) · [Индекс](matrices/boundaries.json)

**Подтверждающие записи:**

- [Открыть запись](evidence/results.json)

<details>
<summary>Полное записанное наблюдение</summary>

```text
Pass for the two tested actions.
```

</details>

## Обновление представления

```sh
python scripts/render_matrix_view.py
python scripts/render_matrix_view.py --check
```

Изменение этой страницы не меняет историческое evidence. Результат конкретного нового запуска ищи в его логе и артефактах.
