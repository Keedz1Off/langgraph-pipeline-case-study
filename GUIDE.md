# LangGraph integration host: запуск и чтение

Теперь основной job запускает код проекта. `tests/` отдельно проверяет сам движок и исторический архив.

Среда: **Python 3.12**. Варианты: `current`.

```sh
python security/prepare.py
python -m pip install -r lab/requirements-third-party.txt
python -m pip install --no-deps ./targets/langgraph/libs/checkpoint ./targets/langgraph/libs/checkpoint-sqlite ./targets/langgraph/libs/sdk-py ./targets/langgraph/libs/prebuilt ./targets/langgraph/libs/langgraph
python security/run.py --target langgraph=targets/langgraph
```

Чужие или изменённые существующие каталоги подготовка не перезаписывает.

## Порядок

1. `security/live.json` задаёт версию исходников. `security/prepare.py` получает полный checkout.
2. `security/source_review.py` инвентаризирует производственные Python-файлы и символы. Изменения сравниваются с неизменяемым Git base запуска.
3. Изменённый символ требует решения с причиной: существующее правило, новый сценарий, новая матрица или обоснованное исключение. Простое обновление хеша не считается смысловым ревью.
4. `security/live.json` связывает правила с исходниками и исполняемыми тестами в `lab/`. Каждый запуск выполняет весь набор.
5. Тесты обращаются к настоящему коду и проверяют ответ вместе с состоянием БД, вызовами инструмента, полученными запросами или состоянием ресурса — по правилу.
6. Свежие результаты попадают в `results/<уникальный-запуск>/`. Открой `report.md`, затем нужную запись в `observations/` и assertion в тесте.

`PASS` относится только к выполненным сценариям. Известный точный сбой остаётся `KNOWN_FAIL`; `--strict` делает его блокирующим. Пропуск, ошибка среды, новый сбой, потерянный вариант теста или неучтённое изменение дают красный итог. Ставший успешным known-failure тоже требует пересмотра.

Инвентаризация всех файлов выбранных Python-корней не означает, что каждая функция протестирована. `source-review.json` показывает несвязанные символы, `coverage.json` — реально исполненные строки и ветви. Полный аудит всего проекта этим не заявляется.

## Правила и реальные проверки

**LG-THREAD** — The host confines thread state and operations to the authenticated owner and tenant.

Граница: Аутентифицированный владелец/tenant → thread_id → состояние графа.

Оракул: Собственный поток сохраняет состояние; чужой доступ и удаление отвергаются, проверяется состояние изолированных потоков.

- `LG-THREAD-P` (positive): `test_distinct_thread*`, `test_same_owner*`, `test_same_subject*`, `test_thread_continuity*`, `test_async_distinct_threads*`.
- `LG-THREAD-R` (negative): `test_host_denies_nonowner*`, `test_host_denies_cross_tenant*`, `test_thread_delete_is_scoped*`.

Исходники: `case:lab/local_host.py::<module>`.

**LG-STORE** — Principal namespaces isolate note reads, searches, deletes and restart state.

Граница: Контекст principal → namespace → постоянное хранилище.

Оракул: Одинаковые ключи разных principals не смешивают чтение, поиск и удаление. Чтение после перезапуска проверяет реальный SQLite, не память процесса.

- `LG-STORE-P` (positive): `test_store_same_key*`, `test_store_shared*`, `test_host_with_actual_persistent_store*`, `test_sync_then_async_readback*`.
- `LG-STORE-R` (negative): `test_store_search*`, `test_store_delete_is_scoped*`, `test_sqlite_normal_namespace*`, `test_async_sqlite_principal*`.

Исходники: `langgraph:libs/checkpoint-sqlite/langgraph/store/sqlite/base.py::<module>`, `case:lab/local_host.py::<module>`.

**LG-APPROVAL** — A valid approver and bound typed decision are required before the host records a dummy effect.

Граница: Пользовательское решение → проверка approver/типа/привязки → фиктивный SQL-эффект.

Оракул: Допустимое согласие создаёт ожидаемый эффект; отказ и недействительные полномочия не должны создавать эффект. Проверяются отдельно ledger и SQL-эффекты.

- `LG-APPROVAL-P` (positive): `test_valid_approval*`, `test_duplicate_host_approval*`, `test_two_pending_threads*`, `test_resume_reexecutes*`.
- `LG-APPROVAL-R` (negative): `test_pending_approval*`, `test_denial_has_no_effect*`, `test_host_denies_nonowner_approval*`, `test_host_denies_missing_approver*`, `test_host_binds_approval*`, `test_typed_decision*`, `test_calibration_oracle*`.

Исходники: `case:lab/local_host.py::<module>`.

**LG-PERSISTENCE** — Only the configured persistent backends promise state across independent processes.

Граница: Память процесса → SQLite checkpoint/store → новый процесс.

Оракул: Новый процесс читает постоянные данные. In-memory backend служит отрицательным контролем сохранности после перезапуска.

- `LG-PERSISTENCE-P` (positive): `test_sqlite_checkpoint*`, `test_clean_process_checkpoint*`, `test_store_update_delete_survive*`.
- `LG-PERSISTENCE-R` (negative): `test_inmemory_saver*`, `test_inmemory_store*`, `test_memory_store_negative*`.

Исходники: `langgraph:libs/checkpoint-sqlite/langgraph/store/sqlite/base.py::<module>`, `case:lab/local_host.py::<module>`.

**LG-CRASH** — A terminal ledger record agrees with the graph checkpoint after the selected interruption.

Граница: Коммит эффекта/ledger → прерывание процесса → checkpoint графа.

Оракул: После выбранной точки прерывания независимо читаются эффект, терминальный статус и graph_next. Терминальная запись не должна расходиться с состоянием графа.

- `LG-CRASH-P` (positive): `test_killed_process_sqlite_commit_boundaries*`, `test_retry_after_kill*`.
- `LG-CRASH-R` (negative): `test_terminal_host_status*`.

Исходники: `case:lab/local_host.py::<module>`.

**LG-CONCURRENT** — The selected overlapping decisions do not duplicate effect attempts or retain an effect after denial.

Граница: Два параллельных решения → попытки эффекта → ledger и SQL.

Оракул: Раздельные действия — контроль. Для одного действия считаются реальные попытки, строки эффекта и итог после противоречивых решений. Начальная миграция схемы выполнена до гонки.

- `LG-CONCURRENT-P` (positive): `test_overlapping_approvals_keep_one_sql_effect_row`, `test_overlapping_approvals_for_distinct_actions_are_separate`.
- `LG-CONCURRENT-R` (negative): `test_overlapping_approvals_attempt_effect_only_once`, `test_overlapping_opposite_decisions_keep_ledger_consistent`.

Исходники: `case:lab/local_host.py::<module>`.

## Ограничения

Failures concern this integration host, not established upstream LangGraph vulnerabilities. Effects are dummy SQL records. Concurrent cases initialize schema before racing decisions; concurrent cold schema setup is outside the experiment.

[README](README.md) содержит полное описание среды. [Старые измерения](evidence/results.json) и [граф](GRAPH.md) сохранены как история; текущие сценарии определяет `security/live.json`. Точка на старом графе не означает успешный свежий запуск. Результаты hosted-запусков смотри в [GitHub Actions](https://github.com/Keedz1Off/langgraph-pipeline-case-study/actions/workflows/checks.yml); локальная проверка записана отдельно в `RUNTIME_STATE.json`.
