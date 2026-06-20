# Sophism Analyzer Backend

Backend API for [Sophism Analyzer Web Extension](https://github.com/a0l6g0r8a9l2/sophism-analyzer-web-extension) — a Chrome extension that detects logical fallacies and manipulative techniques in YouTube videos using Google Gemini AI.

**Available Languages:** [English](#english) | [Русский](#русский)

---

## English

### Overview

This is the backend service for the Sophism Analyzer browser extension. It provides a REST API for caching and sharing video analysis results across users, eliminating redundant AI API calls for videos that have already been analyzed.

**Key Features:**
- **Idempotent Storage**: Multiple submissions of the same video are deduplicated by `video_id`
- **Redis Caching**: Fast cache-aside pattern with 1-hour TTL
- **Device Token Authentication**: Simple token-based auth without user accounts
- **Rate Limiting**: Multi-layer protection (Nginx + SlowAPI)
- **Origin Validation**: Chrome extension origin checking in production

### Architecture

```
Browser Extension → Nginx → FastAPI → PostgreSQL
                              ↓
                            Redis
```

**Tech Stack:**
- **FastAPI** — Async Python web framework
- **SQLAlchemy 2.x** — Async ORM with asyncpg
- **PostgreSQL 16** — Primary database
- **Redis 7** — Caching and rate limiting
- **Docker Compose** — Container orchestration
- **Nginx** — Reverse proxy with rate limiting

### API Endpoints

Base path: `/api/v1`

#### Health Check
```
GET /api/v1/health
```
Returns service health status with DB and cache connectivity.

#### Device Registration
```
POST /api/v1/devices/register
```
Generates a new device token for the extension. Called once during installation.

**Response:** `201 Created`
```json
{
  "token": "v8Kx2mN9qR4wL7pT1zA5bY3cE6fH0dJ"
}
```

#### Get Analysis by URL
```
GET /api/v1/analyses?url={youtube_url}
```
Retrieves cached analysis for a YouTube video.

**Responses:**
- `200 OK` — Analysis found
- `404 Not Found` — No analysis exists
- `422 Unprocessable Entity` — Invalid YouTube URL
- `429 Too Many Requests` — Rate limit exceeded

#### Get Analysis by Video ID
```
GET /api/v1/analyses/{video_id}
```
Retrieves cached analysis by 11-character YouTube video ID.

#### Save Analysis
```
POST /api/v1/analyses
Authorization: Bearer <device_token>
```
Saves a new analysis result. Idempotent: if the video already exists, returns the existing analysis without modification.

**Request Body:**
```json
{
  "link": "https://youtu.be/3b9KS2aAEWs?si=80WXN-AE40Ixd8GI",
  "fallacies": [
    {
      "timestamp": 120,
      "type": "Ad Hominem",
      "category": "Logical Fallacy",
      "quote": "Exact phrase from video",
      "label": "Short 3-5 word name",
      "brief": "1-sentence explanation",
      "severity": "medium"
    }
  ],
  "summary": "1-2 sentence overall assessment"
}
```

**Responses:**
- `201 Created` — New analysis saved (`created: true`)
- `200 OK` — Analysis already existed (`created: false`)
- `401 Unauthorized` — Invalid or missing device token
- `422 Unprocessable Entity` — Invalid request body
- `429 Too Many Requests` — Rate limit exceeded

### Installation

#### Prerequisites
- Docker 24+
- Docker Compose v2+

#### Quick Start

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/sophism-analyzer-backend.git
cd sophism-analyzer-backend
```

2. **Create environment file:**
```bash
cp .env.example .env
```

3. **Configure environment variables:**
```env
DATABASE_URL=postgresql+asyncpg://sophism:password@postgres:5432/sophism
REDIS_URL=redis://redis:6379/0
EXT_ID_DEV=your_dev_extension_id
EXT_ID_PROD=your_prod_extension_id
APP_ENV=production
LOG_LEVEL=info
```

**Important:** Replace `EXT_ID_DEV` and `EXT_ID_PROD` with your actual Chrome extension IDs (32-character alphanumeric strings).

4. **Start the services:**
```bash
docker compose up -d
```

5. **Verify the installation:**
```bash
curl http://localhost/api/v1/health
```

Expected response:
```json
{
  "status": "ok",
  "db": "ok",
  "cache": "ok"
}
```

### Configuration

#### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://sophism:password@postgres:5432/sophism` |
| `REDIS_URL` | Redis connection string | `redis://redis:6379/0` |
| `EXT_ID_DEV` | Chrome extension ID (development) | `abcdefghijklmnopabcdefghijklmnop` |
| `EXT_ID_PROD` | Chrome extension ID (production) | `zyxwvutsrqponmlkzyxwvutsrqponmlk` |
| `APP_ENV` | Environment (`development` or `production`) | `production` |
| `LOG_LEVEL` | Logging level | `info` |

#### Extension ID Setup

To get your Chrome extension ID:
1. Load your extension in Chrome (`chrome://extensions`)
2. Enable Developer mode
3. Find your extension in the list
4. Copy the **ID** field (32 characters)

In **development mode** (`APP_ENV=development`), origin validation is disabled, allowing requests from any source (useful for testing with curl/Postman).

### Development

#### Running Tests

Tests require a PostgreSQL instance. The test suite uses a separate database (`sophism_test`).

1. **Start test PostgreSQL:**
```bash
docker run -d --name sophism-test-pg \
  -e POSTGRES_USER=sophism \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=sophism_test \
  -p 5432:5432 \
  postgres:16-alpine
```

2. **Create virtual environment and install dependencies:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. **Run tests:**
```bash
APP_ENV=development pytest tests/ -v
```

4. **Cleanup:**
```bash
docker stop sophism-test-pg && docker rm sophism-test-pg
```

#### Project Structure

```
sophism-analyzer-backend/
├── app/
│   ├── main.py                    # FastAPI app with lifespan
│   ├── api/v1/
│   │   ├── router.py              # API v1 router aggregation
│   │   ├── analyses.py            # Analysis endpoints
│   │   └── devices.py             # Device registration
│   ├── core/
│   │   ├── config.py              # Pydantic settings
│   │   ├── dependencies.py        # FastAPI dependencies
│   │   └── rate_limit.py          # SlowAPI configuration
│   ├── db/
│   │   ├── database.py            # SQLAlchemy engine & session
│   │   └── models.py              # Database models
│   ├── schemas/
│   │   └── analysis.py            # Pydantic schemas
│   ├── services/
│   │   ├── analysis_service.py    # Business logic
│   │   └── youtube.py             # URL parser
│   └── cache/
│       └── redis_cache.py         # Redis client
├── tests/
│   ├── conftest.py                # Test fixtures
│   ├── test_analyses.py           # Integration tests
│   └── test_youtube_parser.py     # Unit tests
├── nginx.conf                     # Nginx configuration
├── Dockerfile                     # Python 3.12 slim image
├── docker-compose.yml             # Service orchestration
├── requirements.txt               # Python dependencies
├── pytest.ini                     # Pytest configuration
└── .env.example                   # Environment template
```

### Security

#### Authentication Model

The backend uses **device tokens** instead of user accounts:
- Extension registers once and receives a token
- Token is stored in `chrome.storage.local`
- Token is sent in `Authorization: Bearer <token>` header
- Tokens have a sliding 1-year TTL (renewed on each use)

**Why not IP-based rate limiting?**
- Users behind NAT/VPN/proxy share IPs
- Device tokens are unique per installation
- Prevents legitimate users from being blocked by shared IPs

#### Rate Limiting Layers

**Layer 1: Nginx (external)**
- GET `/analyses*`: 60 req/min per IP, burst 20
- POST `/analyses`: 30 req/min per IP
- Connection limit: 30 concurrent connections per IP
- Empty User-Agent blocked (403)

**Layer 2: SlowAPI (application)**
- GET `/analyses*`: 60/min per IP
- POST `/analyses`: 30/hour per device token

**Layer 3: Origin Validation**
- Production: Only accepts requests from registered Chrome extension origins
- Development: Disabled for testing flexibility

#### Database Security

- PostgreSQL and Redis are internal-only (not exposed to host)
- Database credentials are environment variables
- No default passwords in production (use strong passwords)

### Deployment

#### Production Checklist

- [ ] Change `DATABASE_URL` password to a strong, unique value
- [ ] Set `EXT_ID_PROD` to your actual Chrome Web Store extension ID
- [ ] Set `APP_ENV=production`
- [ ] Configure HTTPS in Nginx (Let's Encrypt / Cloudflare)
- [ ] Set up database backups
- [ ] Monitor Redis memory usage
- [ ] Configure log aggregation
- [ ] Set up health check monitoring (UptimeRobot, Pingdom, etc.)

#### Docker Compose Production

For production, consider:
- Adding resource limits to containers
- Using Docker secrets for sensitive data
- Implementing proper logging drivers
- Adding restart policies
- Using external PostgreSQL/Redis services (RDS, ElastiCache)

### Integration with Extension

The extension integrates with this backend as follows:

1. **First-time setup:**
   - Extension calls `POST /devices/register`
   - Stores returned token in `chrome.storage.local`

2. **Before analyzing a video:**
   - Extension calls `GET /analyses?url={video_url}`
   - If `200 OK`: Uses cached analysis (saves API quota)
   - If `404 Not Found`: Proceeds with Gemini AI analysis

3. **After successful analysis:**
   - Extension calls `POST /analyses` with results
   - Backend caches for future users

**Benefits:**
- Reduces Gemini API calls (cost savings)
- Faster response times for popular videos
- Community-driven analysis database

### Troubleshooting

#### Database connection errors
```bash
# Check if PostgreSQL is healthy
docker compose ps postgres
docker compose logs postgres
```

#### Redis connection errors
```bash
# Check Redis health
docker compose ps redis
docker compose logs redis
```

#### API not responding
```bash
# Check API logs
docker compose logs api

# Restart services
docker compose restart api
```

#### Rate limit errors (429)
- Wait for the rate limit window to reset
- Check if you're hitting Nginx or SlowAPI limits
- For development, increase limits in `nginx.conf` and `rate_limit.py`

### License

This project is licensed under the MIT License.

### Support

For issues, questions, or contributions, please open an [issue on GitHub](https://github.com/yourusername/sophism-analyzer-backend/issues).

---

## Русский

### Обзор

Это серверная часть для браузерного расширения Sophism Analyzer. Она предоставляет REST API для кэширования и обмена результатами анализа видео между пользователями, устраняя избыточные вызовы AI API для уже проанализированных видео.

**Ключевые возможности:**
- **Идемпотентное хранение**: Множественные отправки одного видео дедуплицируются по `video_id`
- **Redis кэширование**: Быстрый паттерн cache-aside с TTL 1 час
- **Аутентификация по device token**: Простая token-based аутентификация без пользовательских аккаунтов
- **Rate limiting**: Многоуровневая защита (Nginx + SlowAPI)
- **Origin validation**: Проверка origin Chrome-расширения в production

### Архитектура

```
Browser Extension → Nginx → FastAPI → PostgreSQL
                              ↓
                            Redis
```

**Стек технологий:**
- **FastAPI** — Async Python веб-фреймворк
- **SQLAlchemy 2.x** — Async ORM с asyncpg
- **PostgreSQL 16** — Основная база данных
- **Redis 7** — Кэширование и rate limiting
- **Docker Compose** — Оркестрация контейнеров
- **Nginx** — Reverse proxy с rate limiting

### API Endpoints

Базовый путь: `/api/v1`

#### Проверка работоспособности
```
GET /api/v1/health
```
Возвращает статус сервиса с проверкой подключения к БД и кэшу.

#### Регистрация устройства
```
POST /api/v1/devices/register
```
Генерирует новый device token для расширения. Вызывается один раз при установке.

**Ответ:** `201 Created`
```json
{
  "token": "v8Kx2mN9qR4wL7pT1zA5bY3cE6fH0dJ"
}
```

#### Получить анализ по URL
```
GET /api/v1/analyses?url={youtube_url}
```
Получает кэшированный анализ для YouTube видео.

**Ответы:**
- `200 OK` — Анализ найден
- `404 Not Found` — Анализ не существует
- `422 Unprocessable Entity` — Невалидный YouTube URL
- `429 Too Many Requests` — Превышен rate limit

#### Получить анализ по Video ID
```
GET /api/v1/analyses/{video_id}
```
Получает кэшированный анализ по 11-символьному YouTube video ID.

#### Сохранить анализ
```
POST /api/v1/analyses
Authorization: Bearer <device_token>
```
Сохраняет новый результат анализа. Идемпотентный: если видео уже существует, возвращает существующий анализ без изменений.

**Тело запроса:**
```json
{
  "link": "https://youtu.be/3b9KS2aAEWs?si=80WXN-AE40Ixd8GI",
  "fallacies": [
    {
      "timestamp": 120,
      "type": "Ad Hominem",
      "category": "Logical Fallacy",
      "quote": "Точная фраза из видео",
      "label": "Короткое название 3-5 слов",
      "brief": "Объяснение в 1 предложение",
      "severity": "medium"
    }
  ],
  "summary": "Общая оценка в 1-2 предложениях"
}
```

**Ответы:**
- `201 Created` — Новый анализ сохранён (`created: true`)
- `200 OK` — Анализ уже существовал (`created: false`)
- `401 Unauthorized` — Невалидный или отсутствующий device token
- `422 Unprocessable Entity` — Невалидное тело запроса
- `429 Too Many Requests` — Превышен rate limit

### Установка

#### Требования
- Docker 24+
- Docker Compose v2+

#### Быстрый старт

1. **Клонируйте репозиторий:**
```bash
git clone https://github.com/yourusername/sophism-analyzer-backend.git
cd sophism-analyzer-backend
```

2. **Создайте файл окружения:**
```bash
cp .env.example .env
```

3. **Настройте переменные окружения:**
```env
DATABASE_URL=postgresql+asyncpg://sophism:password@postgres:5432/sophism
REDIS_URL=redis://redis:6379/0
EXT_ID_DEV=your_dev_extension_id
EXT_ID_PROD=your_prod_extension_id
APP_ENV=production
LOG_LEVEL=info
```

**Важно:** Замените `EXT_ID_DEV` и `EXT_ID_PROD` на реальные ID вашего Chrome-расширения (32-символьные буквенно-цифровые строки).

4. **Запустите сервисы:**
```bash
docker compose up -d
```

5. **Проверьте установку:**
```bash
curl http://localhost/api/v1/health
```

Ожидаемый ответ:
```json
{
  "status": "ok",
  "db": "ok",
  "cache": "ok"
}
```

### Конфигурация

#### Переменные окружения

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `DATABASE_URL` | Строка подключения к PostgreSQL | `postgresql+asyncpg://sophism:password@postgres:5432/sophism` |
| `REDIS_URL` | Строка подключения к Redis | `redis://redis:6379/0` |
| `EXT_ID_DEV` | ID Chrome-расширения (разработка) | `abcdefghijklmnopabcdefghijklmnop` |
| `EXT_ID_PROD` | ID Chrome-расширения (production) | `zyxwvutsrqponmlkzyxwvutsrqponmlk` |
| `APP_ENV` | Окружение (`development` или `production`) | `production` |
| `LOG_LEVEL` | Уровень логирования | `info` |

#### Настройка Extension ID

Чтобы получить ID вашего Chrome-расширения:
1. Загрузите расширение в Chrome (`chrome://extensions`)
2. Включите режим разработчика
3. Найдите ваше расширение в списке
4. Скопируйте поле **ID** (32 символа)

В **режиме разработки** (`APP_ENV=development`) проверка origin отключена, что позволяет запросы из любого источника (полезно для тестирования через curl/Postman).

### Разработка

#### Запуск тестов

Тесты требуют экземпляр PostgreSQL. Тестовый набор использует отдельную базу данных (`sophism_test`).

1. **Запустите тестовый PostgreSQL:**
```bash
docker run -d --name sophism-test-pg \
  -e POSTGRES_USER=sophism \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=sophism_test \
  -p 5432:5432 \
  postgres:16-alpine
```

2. **Создайте виртуальное окружение и установите зависимости:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. **Запустите тесты:**
```bash
APP_ENV=development pytest tests/ -v
```

4. **Очистка:**
```bash
docker stop sophism-test-pg && docker rm sophism-test-pg
```

#### Структура проекта

```
sophism-analyzer-backend/
├── app/
│   ├── main.py                    # FastAPI приложение с lifespan
│   ├── api/v1/
│   │   ├── router.py              # Агрегация роутеров API v1
│   │   ├── analyses.py            # Эндпоинты анализа
│   │   └── devices.py             # Регистрация устройств
│   ├── core/
│   │   ├── config.py              # Pydantic настройки
│   │   ├── dependencies.py        # FastAPI зависимости
│   │   └── rate_limit.py          # Конфигурация SlowAPI
│   ├── db/
│   │   ├── database.py            # SQLAlchemy движок и сессия
│   │   └── models.py              # Модели БД
│   ├── schemas/
│   │   └── analysis.py            # Pydantic схемы
│   ├── services/
│   │   ├── analysis_service.py    # Бизнес-логика
│   │   └── youtube.py             # Парсер URL
│   └── cache/
│       └── redis_cache.py         # Redis клиент
├── tests/
│   ├── conftest.py                # Тестовые фикстуры
│   ├── test_analyses.py           # Интеграционные тесты
│   └── test_youtube_parser.py     # Юнит-тесты
├── nginx.conf                     # Конфигурация Nginx
├── Dockerfile                     # Python 3.12 slim образ
├── docker-compose.yml             # Оркестрация сервисов
├── requirements.txt               # Python зависимости
├── pytest.ini                     # Конфигурация Pytest
└── .env.example                   # Шаблон окружения
```

### Безопасность

#### Модель аутентификации

Бэкенд использует **device tokens** вместо пользовательских аккаунтов:
- Расширение регистрируется один раз и получает токен
- Токен хранится в `chrome.storage.local`
- Токен отправляется в заголовке `Authorization: Bearer <token>`
- Токены имеют скользящий TTL 1 год (продлевается при каждом использовании)

**Почему не IP-based rate limiting?**
- Пользователи за NAT/VPN/прокси разделяют IP
- Device tokens уникальны для каждой установки
- Предотвращает блокировку легитимных пользователей с общими IP

#### Уровни Rate Limiting

**Уровень 1: Nginx (внешний)**
- GET `/analyses*`: 60 зап/мин на IP, burst 20
- POST `/analyses`: 30 зап/мин на IP
- Лимит подключений: 30 одновременных подключений на IP
- Пустой User-Agent блокируется (403)

**Уровень 2: SlowAPI (приложение)**
- GET `/analyses*`: 60/мин на IP
- POST `/analyses`: 30/час на device token

**Уровень 3: Origin Validation**
- Production: Принимает только запрос от зарегистрированных Chrome extension origins
- Development: Отключено для гибкости тестирования

#### Безопасность базы данных

- PostgreSQL и Redis только внутренние (не доступны из хоста)
- Учётные данные БД — переменные окружения
- Нет паролей по умолчанию в production (используйте сильные пароли)

### Развёртывание

#### Production чеклист

- [ ] Измените пароль в `DATABASE_URL` на сильное, уникальное значение
- [ ] Установите `EXT_ID_PROD` на реальный ID расширения из Chrome Web Store
- [ ] Установите `APP_ENV=production`
- [ ] Настройте HTTPS в Nginx (Let's Encrypt / Cloudflare)
- [ ] Настройте резервное копирование БД
- [ ] Мониторьте использование памяти Redis
- [ ] Настройте агрегацию логов
- [ ] Настройте мониторинг health check (UptimeRobot, Pingdom и т.д.)

#### Docker Compose Production

Для production рассмотрите:
- Добавление лимитов ресурсов для контейнеров
- Использование Docker secrets для чувствительных данных
- Реализацию правильных logging drivers
- Добавление restart policies
- Использование внешних сервисов PostgreSQL/Redis (RDS, ElastiCache)

### Интеграция с расширением

Расширение интегрируется с этим бэкендом следующим образом:

1. **Первичная настройка:**
   - Расширение вызывает `POST /devices/register`
   - Сохраняет возвращённый токен в `chrome.storage.local`

2. **Перед анализом видео:**
   - Расширение вызывает `GET /analyses?url={video_url}`
   - Если `200 OK`: Использует кэшированный анализ (экономит квоту API)
   - Если `404 Not Found`: Продолжает анализ через Gemini AI

3. **После успешного анализа:**
   - Расширение вызывает `POST /analyses` с результатами
   - Бэкенд кэширует для будущих пользователей

**Преимущества:**
- Уменьшает вызовы Gemini API (экономия средств)
- Более быстрое время отклика для популярных видео
- База данных анализа, создаваемая сообществом

### Устранение неполадок

#### Ошибки подключения к БД
```bash
# Проверьте работоспособность PostgreSQL
docker compose ps postgres
docker compose logs postgres
```

#### Ошибки подключения к Redis
```bash
# Проверьте работоспособность Redis
docker compose ps redis
docker compose logs redis
```

#### API не отвечает
```bash
# Проверьте логи API
docker compose logs api

# Перезапустите сервисы
docker compose restart api
```

#### Ошибки rate limit (429)
- Дождитесь сброса окна rate limit
- Проверьте, достигаете ли вы лимитов Nginx или SlowAPI
- Для разработки увеличьте лимиты в `nginx.conf` и `rate_limit.py`

### Лицензия

Этот проект лицензирован под MIT License.

### Поддержка

По вопросам, проблемам или предложениям, пожалуйста, откройте [issue на GitHub](https://github.com/yourusername/sophism-analyzer-backend/issues).
