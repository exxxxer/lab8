# Лабораторная работа № 8
## «Обработка ошибок, валидация и логирование в FastAPI»

**Министерство науки и высшего образования Российской Федерации**  
**Кемеровский государственный университет, Институт цифры**

**Выполнил:** Филипишин Е.Е.  
**Группа:** КБ-241  
**Проверил:** Жданов Н.В.  
**Город, год:** Кемерово, 2026  
**GitHub:** [exxxxer](https://github.com/exxxxer)

## Цель работы

Освоить обработку пользовательских и стандартных исключений в FastAPI, проверку входных данных средствами Pydantic, централизованное логирование ошибок с помощью Loguru и оформление ошибок валидации в формате Problem Details (RFC 9457). Научиться передавать идентификатор запроса, маскировать чувствительные данные, настраивать ротацию журналов и проверять приложение автоматическими тестами.

## Используемые средства

Python 3.11 или совместимая более новая версия, FastAPI, Uvicorn, Pydantic, pydantic-settings, Loguru, uv, Git, pytest, httpx. Приложение проверяется через Swagger UI и командную строку Windows.

## Установка и запуск

В Windows CMD перейти в папку проекта и установить зависимости:

```cmd
cd /d D:\INSTAL\filipishin_ee_error_handling
uv sync --locked
```

Запуск сервера:

```cmd
uv run python -m uvicorn app.main:app --reload
```

После запуска доступны:

- [Главная страница](http://127.0.0.1:8000/).
- [Swagger UI](http://127.0.0.1:8000/docs) — проверка маршрутов и ответов.
- [OpenAPI](http://127.0.0.1:8000/openapi.json) — спецификация API.

В Swagger UI необходимо раскрыть нужный маршрут, нажать **Try it out**, ввести параметры и нажать **Execute**. В секции **Server response** отображаются фактический HTTP-код, JSON-ответ и заголовки. Секция **Example Value** в документации показывает только пример, а не результат выполненного запроса.

Для завершения работы сервера используется `Ctrl+C`.

## Структура проекта

```text
filipishin_ee_error_handling/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── exceptions.py
│   ├── handlers.py
│   ├── logging_config.py
│   ├── schemas.py
│   └── routers/
│       ├── __init__.py
│       ├── test_routes.py
│       └── users.py
├── tests/
│   ├── test_errors.py
│   └── test_rotation.py
├── screenshots/
├── wheels/
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```

Настройки приложения расположены в `app/config.py`. Файлы журнала `app.log` и виртуального окружения `.venv` создаются локально и не должны публиковаться в репозитории. Версии библиотек зафиксированы в `uv.lock`.

---

## Задание №0. Подготовка проекта FastAPI

Создан Python-проект с помощью `uv`, настроено виртуальное окружение и установлен набор зависимостей. Приложение в `app/main.py` подключает маршруты, обработчики ошибок и middleware.

При обращении к `GET /` возвращается приветствие:

```json
{"message":"Hello, Error Handling Lab!"}
```

Swagger UI открывается по адресу `/docs`, где перечислены маршруты тестирования исключений и регистрации пользователей.

**Результаты проверки:**

![Рисунок 1 — Главная страница приложения FastAPI](screenshots/00_root.png)

![Рисунок 2 — Документация Swagger UI с маршрутами приложения](screenshots/00_docs.png)

**Коммит:** `init: базовое FastAPI приложение`.

## Задание №1. Пользовательские исключения

В `app/exceptions.py` определены классы `CustomExceptionA` и `CustomExceptionB`. Для них подключён обработчик, возвращающий единый JSON-формат `ErrorResponse` с полями `status_code`, `error_type`, `message` и `details`.

При выполнении `GET /test/a/-5` возвращается **HTTP 409 Conflict**:

```json
{
  "status_code": 409,
  "error_type": "CustomAError",
  "message": "Value cannot be negative (CustomA)",
  "details": null
}
```

![Рисунок 3 — Ошибка 409 для CustomExceptionA](screenshots/01_conflict.png)

При выполнении `GET /test/b/200` возвращается **HTTP 404 Not Found**:

```json
{
  "status_code": 404,
  "error_type": "CustomBError",
  "message": "Item 200 not found",
  "details": null
}
```

![Рисунок 4 — Ошибка 404 для CustomExceptionB](screenshots/01_missing_item.png)

Корректные запросы `GET /test/a/0` и `GET /test/b/100` возвращают HTTP 200.

**Коммит:** `feat: добавлены пользовательские исключения и их обработчики`.

## Задание №2. Централизованное логирование Loguru

В `app/logging_config.py` настроено логирование в консоль и в файл `app.log`. Для ошибок сохраняются идентификатор запроса, HTTP-метод и путь, данные клиента, параметры, заголовки с маскированием, код ответа, тип исключения и трассировка вызовов.

Для проверки неожиданной ошибки выполнен `GET /test/boom`. Маршрут вызывает `RuntimeError`, а клиент получает **HTTP 500**:

```json
{
  "status_code": 500,
  "error_type": "InternalServerError",
  "message": "Internal Server Error",
  "details": null
}
```

![Рисунок 5 — Обработка неожиданной ошибки HTTP 500](screenshots/02_internal.png)

Сведения об ошибках записываются в `app.log` в JSON-формате. Для просмотра контекста последней записи используется команда:

```cmd
powershell -NoProfile -Command "$r = Get-Content 'app.log' -Tail 1 | ConvertFrom-Json; $r.record.extra | Format-List request_id,method,path,status_code,error_type,error_message"
```

![Рисунок 6 — Записи реального журнала Loguru](screenshots/02_log.png)

В `POST /test/echo` проверяется маскирование чувствительных полей. Пример тела:

```json
{"password":"secret","data":"test"}
```

Маршрут возвращает полученные данные в HTTP-ответе, а **в записи Loguru, выведенной в консоль**, значение `password` заменяется на `***`. Успешные сообщения уровня INFO в текущей конфигурации не записываются в `app.log`, поскольку файловый обработчик настроен на уровень ERROR.

![Рисунок 7 — Маскирование пароля в консоли Loguru](screenshots/02_masking.png)

**Коммит:** `feat: добавлено логирование ошибок с контекстом и маскированием`.

## Задание №3. Регистрация и валидация Pydantic

Реализован маршрут `POST /users/register` с моделью `UserCreate`. Проверяются следующие ограничения: длина имени пользователя от 3 до 50 символов, возраст строго больше 18 лет, корректный email, длина пароля от 8 до 16 символов. Дополнительно пароль должен содержать цифру и специальный символ.

Пример корректного запроса:

```json
{
  "username": "alice",
  "age": 25,
  "email": "alice@example.com",
  "password": "Secure123!",
  "phone": "+79991234567"
}
```

Фактический успешный ответ должен содержать имя пользователя и электронную почту:

```json
{"username":"alice","email":"alice@example.com"}
```

![Рисунок 8 — Успешная регистрация пользователя (HTTP 200)](screenshots/03_register_ok.png)

Для проверки валидации отправлены некорректные данные:

```json
{
  "username": "a",
  "age": 17,
  "email": "not-email",
  "password": "short",
  "phone": "123"
}
```

Ожидается **HTTP 422** с ошибками для `body.username`, `body.age`, `body.email` и `body.password`. Итоговая версия приложения возвращает их в формате Problem Details, поскольку обработчик доработан в следующем задании.

![Рисунок 9 — Результаты проверки некорректных данных (HTTP 422)](screenshots/03_validation.png)

**Коммит:** `feat: валидация данных и кастомный обработчик RequestValidationError`.

## Задание №4. Ответы Problem Details для HTTP 422

Для ошибок валидации реализован формат `ProblemDetails` (RFC 9457). Обработчик `RequestValidationError` формирует `application/problem+json` с полями `type`, `title`, `status`, `detail`, `instance` и массивом `errors`.

При отправке невалидных данных в `POST /users/register` формируется ответ с такими основными полями:

```json
{
  "type": "https://example.com/problems/validation-error",
  "title": "Validation Error",
  "status": 422,
  "detail": "The request failed validation.",
  "instance": "/users/register",
  "errors": [
    {
      "field": "body.username",
      "message": "String should have at least 3 characters",
      "code": "string_too_short"
    }
  ]
}
```

Это сокращённый пример структуры: для запроса с несколькими неверными полями массив `errors` содержит несколько элементов.

![Рисунок 10 — Фактический ответ Problem Details (HTTP 422)](screenshots/04_problem_details.png)

В Swagger UI, в разделе `POST /users/register → Responses → 422`, опубликована схема и пример ответа типа `application/problem+json`.

![Рисунок 11 — Описание ошибки 422 в Swagger UI](screenshots/04_swagger_422.png)

**Коммит:** `feat: реализован Problem Details для 422 и документация в OpenAPI`.

## Задание №5. Самостоятельная работа

### 5.1. Генерация X-Request-ID

Добавлено middleware, которое создаёт UUID для каждого HTTP-запроса, сохраняет его в `request.state.request_id` и возвращает заголовок `X-Request-ID`. Идентификатор также включается в контекст сообщений Loguru.

Для проверки достаточно выполнить `GET /` и посмотреть `Server response → Response headers`. Два последовательных запроса должны получить разные значения.

![Рисунок 12 — Идентификатор X-Request-ID в HTTP-заголовках](screenshots/05_request_id.png)

**Коммит:** `feat: идентификатор запроса в ответах и журнале`.

### 5.2. Обработчик HTTPException

Зарегистрирован обработчик стандартного `HTTPException`. Запрос к несуществующему адресу возвращает код 404 в общем формате `ErrorResponse`:

```cmd
curl.exe -i http://127.0.0.1:8000/no-such-route
```

```json
{
  "status_code": 404,
  "error_type": "HTTPException",
  "message": "Not Found",
  "details": null
}
```

![Рисунок 13 — Обработка HTTPException для отсутствующего маршрута](screenshots/05_http_exception.png)

**Коммит:** `feat: единый обработчик HTTPException`.

### 5.3. Проверка сложности пароля

В Pydantic-модели `UserCreate` применяется `@field_validator("password")`. Дополнительно к длине 8–16 символов требуется наличие хотя бы одной цифры и одного специального символа.

Пример запроса со слабым паролем:

```json
{
  "username": "alice",
  "age": 25,
  "email": "alice@example.com",
  "password": "abcdefgh",
  "phone": "+79991234567"
}
```

В этом случае возвращается HTTP 422 с указанием поля `body.password`. Для сравнения пароль `Secure123!` проходит проверку.

![Рисунок 14 — Проверка сложности пароля](screenshots/05_password.png)

**Коммит:** `feat: проверка сложности пароля`.

### 5.4. Автоматические тесты

Для проверки используются `pytest` и `httpx`. Тесты охватывают ошибки 409, 404 и 500, корректную регистрацию, валидацию и Problem Details, маскирование чувствительных данных, заголовок `X-Request-ID`, а также ротацию журналов.

Запуск в корне проекта:

```cmd
uv run python -m pytest -q
```

**Результат проверки предоставленной копии проекта:** все **14 тестов прошли успешно** (`14 passed`). Проверка выполнена в отдельном окружении; результат на Windows можно подтвердить собственным скриншотом команды.

![Рисунок 15 — Результат автоматического тестирования pytest](screenshots/05_pytest.png)

**Коммит:** `test: проверка ошибок, идентификаторов и журнала`.

### 5.5. Ротация файлов журнала

В `app/logging_config.py` задан размер журнала `MAX_LOG_BYTES = 10_000_000`. Функция `rotate_log()` проверяет изменение даты и достижение предельного размера; в `setup_logging()` она подключена через `rotation=rotate_log`. Архивы сохраняются с расширением `.gz`, срок хранения — 7 дней.

![Рисунок 16 — Функция rotate_log()](screenshots/05_rotation.png)

![Рисунок 17 — Подключение rotation=rotate_log в Loguru](screenshots/05_rotation_setup.png)

Для отдельной проверки тестов ротации используется:

```cmd
uv run python -m pytest -q -k rotation
```

В предоставленной копии проекта тестами проверяются оба условия ротации: по достижении 10 МБ и при смене дня.

![Рисунок 18 — Проверка ротации логов](screenshots/05_rotation_test.png)

**Коммит:** `feat: ежедневная ротация журнала и ограничение 10 МБ`.

## Задание №6. Подготовка отчёта и история Git

История Git отражает выполнение всех основных заданий и подпунктов самостоятельной работы. Для её просмотра используется:

```cmd
git log --oneline
```

В предоставленном архиве зафиксированы **11 последовательных коммитов**:

```text
be0c350 docs: добавлен отчёт по лабораторной работе
41b80ee feat: ежедневная ротация журнала и ограничение 10 МБ
edf867d test: проверка ошибок, идентификаторов и журнала
62bcfe1 feat: проверка сложности пароля
221fc59 feat: единый обработчик HTTPException
011a753 feat: идентификатор запроса в ответах и журнале
bfc7117 feat: реализован Problem Details для 422 и документация в OpenAPI
97fe61a feat: валидация данных и кастомный обработчик RequestValidationError
58b64d1 feat: добавлено логирование ошибок с контекстом и маскированием
5d44e8a feat: добавлены пользовательские исключения и их обработчики
d518940 init: базовое FastAPI приложение
```

![Рисунок 19 — История коммитов лабораторной работы №8](screenshots/06_git_history.png)

Проверка локальных файлов перед публикацией:

```cmd
git status
git ls-files .env .venv app.log
```

Файлы с локальными настройками, виртуальным окружением и журналом не должны попадать в публичный репозиторий. После добавления новых скриншотов и обновления README необходимо создать новый коммит, чтобы изображения появились на GitHub.

## Итоги проверки

| Проверка | Результат |
|---|---|
| `GET /` | HTTP 200, приветствие приложения |
| `GET /test/a/-5` | HTTP 409, `CustomAError` |
| `GET /test/b/200` | HTTP 404, `CustomBError` |
| `GET /test/boom` | HTTP 500, `InternalServerError`, запись Loguru |
| `POST /users/register` с правильными данными | HTTP 200 |
| `POST /users/register` с неправильными данными | HTTP 422, Problem Details |
| `GET /no-such-route` | HTTP 404, `HTTPException` |
| Заголовок `X-Request-ID` | Уникальный идентификатор запроса |
| Автоматические тесты | 14 прошли в проверенной копии проекта |
| Ротация | Условия по размеру и дате покрыты тестами |

## Вывод

В лабораторной работе реализована централизованная обработка ошибок FastAPI, проверка данных Pydantic и единый формат ответов на исключения. Для ошибок валидации настроен Problem Details, для диагностики используется Loguru с идентификатором HTTP-запроса и маскированием чувствительных данных. Добавлены проверка сложности пароля, автоматические тесты и ротация журнала по размеру и дате.

## Использованные источники

1. Методические указания к лабораторной работе №8 «Обработка ошибок, валидация и логирование в FastAPI».
2. [FastAPI — обработка ошибок](https://fastapi.tiangolo.com/tutorial/handling-errors/).
3. [Pydantic — валидаторы](https://docs.pydantic.dev/latest/concepts/validators/).
4. [Loguru — документация](https://loguru.readthedocs.io/en/stable/).
5. [RFC 9457 — Problem Details](https://www.rfc-editor.org/rfc/rfc9457).
6. [uv — документация](https://docs.astral.sh/uv/).
