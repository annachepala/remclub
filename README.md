# 🏠 RemClub MVP

**Закрытый клуб выгодных закупок для ремонта и дома**

MVP-сервис платного доступа к закрытому Telegram-каналу с подборкой выгодных предложений на стройматериалы, мебель, сантехнику, отделку и сопутствующие товары.

---

## Архитектура

```
remclub/
├── backend/
│   ├── main.py          # FastAPI приложение + REST API + Jinja2 шаблоны
│   ├── models.py        # SQLAlchemy модели (SQLite)
│   └── seed_demo.py     # Скрипт наполнения тестовыми данными
├── frontend/
│   ├── templates/       # Jinja2 HTML-шаблоны
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── dashboard.html
│   │   ├── offers.html
│   │   ├── offer_form.html
│   │   └── users.html
│   └── static/
│       └── css/admin.css
├── bot/
│   └── bot.py           # Telegram-бот (python-telegram-bot v20)
├── .env.example         # Пример переменных окружения
├── requirements.txt
├── start.sh             # Скрипт запуска backend
└── README.md
```

---

## Быстрый старт

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка окружения

```bash
cp .env.example .env
# Откройте .env и заполните значения
```

Обязательные переменные:

| Переменная | Описание |
|---|---|
| `ADMIN_TOKEN` | Пароль для входа в админ-панель |
| `BOT_TOKEN` | Токен бота от @BotFather |
| `CHANNEL_INVITE_LINK` | Ссылка-приглашение в закрытый канал |
| `CHANNEL_ID` | ID канала (для управления доступом) |

### 3. Запуск backend (AdminPanel + API)

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# Или через скрипт:
bash start.sh
```

Панель доступна по адресу: **http://localhost:8000/admin**

### 4. Запуск Telegram-бота

```bash
cd bot
BOT_TOKEN=your_token CHANNEL_INVITE_LINK=https://t.me/+XXX python3 bot.py
```

### 5. Наполнение тестовыми данными (опционально)

```bash
cd backend
python3 seed_demo.py
```

---

## Функциональность

### Telegram-бот

| Состояние | Описание |
|---|---|
| `/start` | Приветствие, описание сервиса, кнопки действий |
| `Что внутри?` | Подробное описание контента и категорий |
| `Получить доступ` | Создание платежа и демо-оплата |
| `Мой статус` | Статус подписки, дата окончания |
| `Войти в канал` | Ссылка-приглашение (только для активных) |
| Напоминания | Автоматически за 3 и 1 день до окончания |
| Уведомление об истечении | При истечении подписки |

### Админ-панель

| Раздел | Функции |
|---|---|
| Дашборд | Статистика: пользователи, подписки, предложения, выручка |
| Предложения | Список с фильтрами по категории и статусу |
| Создание предложения | Форма со всеми полями + шаблон поста для канала |
| Редактирование | Изменение любого поля предложения |
| Пользователи | Список с фильтрами, статусы, даты |
| Управление подпиской | Продление на 30 дней, отзыв доступа |

### REST API (для бота и интеграций)

| Endpoint | Метод | Описание |
|---|---|---|
| `/api/health` | GET | Проверка работоспособности |
| `/api/user` | POST | Регистрация/обновление пользователя |
| `/api/user/{id}` | GET | Данные пользователя |
| `/api/subscription/status/{id}` | GET | Статус подписки |
| `/api/payment/create` | POST | Создание платежа |
| `/api/payment/confirm` | POST | Подтверждение оплаты |
| `/api/offers` | GET | Список предложений |
| `/api/categories` | GET | Список категорий |
| `/api/reminders/due` | GET | Пользователи для напоминаний |
| `/api/reminders/mark_sent` | POST | Отметить напоминание отправленным |
| `/api/expired/check` | GET | Проверить истёкшие подписки |
| `/api/stats` | GET | Статистика сервиса |

---

## Модели данных

### User (пользователь)
```json
{
  "telegram_user_id": "123456789",
  "username": "user_name",
  "first_name": "Анна",
  "subscription_status": "active",
  "subscription_start_at": "2026-03-15T10:00:00Z",
  "subscription_end_at": "2026-04-15T10:00:00Z",
  "channel_access": true
}
```

### Offer (предложение)
```json
{
  "offer_id": "offer_001",
  "category": "santehnika",
  "title": "Смесители для ванной",
  "supplier_name": "Поставщик N",
  "description": "Подборка смесителей",
  "benefit_type": "special_price",
  "benefit_value_text": "выгода до 20%",
  "how_to_get": "Перейти по ссылке...",
  "supplier_url": "https://example.com",
  "restrictions": "Условия зависят от наличия",
  "published_at": "2026-03-15T12:00:00Z",
  "is_active": true
}
```

### Payment (платёж)
```json
{
  "payment_id": "pay_001",
  "telegram_user_id": "123456789",
  "amount_rub": 500,
  "currency": "RUB",
  "status": "paid",
  "paid_at": "2026-03-15T10:00:00Z",
  "period_days": 30
}
```

---

## Категории каталога

| Slug | Название | Хэштег |
|---|---|---|
| `stroymaterialy` | Стройматериалы | #стройматериалы |
| `otdelochnye` | Отделочные материалы | #отделка |
| `santehnika` | Сантехника | #сантехника |
| `osveshchenie` | Освещение | #освещение |
| `mebel` | Мебель | #мебель |
| `dveri` | Двери | #двери |
| `bytovaya_tekhnika` | Бытовая техника | #техника |
| `dekor` | Декор | #декор |

---

## Шаблон поста для Telegram-канала

```
🏷️ [НАЗВАНИЕ ПРЕДЛОЖЕНИЯ]

📦 Категория: [КАТЕГОРИЯ]
🏭 Поставщик: [ПОСТАВЩИК]

📝 [ОПИСАНИЕ]

💰 Выгода: [РАЗМЕР ВЫГОДЫ]

🔗 Как получить:
[ИНСТРУКЦИЯ]

⚠️ [ОГРАНИЧЕНИЯ]

❗️ Покупка совершается напрямую у поставщика.
Сервис не является продавцом товара.

#[ХЭШТЕГ_КАТЕГОРИИ] #remclub
```

---

## Деплой на VPS / Railway / Render

### Переменные окружения для продакшена

```env
ADMIN_TOKEN=<сложный_пароль>
BOT_TOKEN=<токен_от_BotFather>
CHANNEL_INVITE_LINK=https://t.me/+XXXXXXXXXXXXXXXXXX
CHANNEL_ID=-1001234567890
API_BASE=https://your-domain.com
```

### Systemd сервис (backend)

```ini
[Unit]
Description=RemClub Backend
After=network.target

[Service]
WorkingDirectory=/path/to/remclub/backend
ExecStart=uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always
EnvironmentFile=/path/to/remclub/.env

[Install]
WantedBy=multi-user.target
```

### Systemd сервис (bot)

```ini
[Unit]
Description=RemClub Telegram Bot
After=network.target

[Service]
WorkingDirectory=/path/to/remclub/bot
ExecStart=python3 bot.py
Restart=always
EnvironmentFile=/path/to/remclub/.env

[Install]
WantedBy=multi-user.target
```

---

## Интеграция с реальными платежами

В текущем MVP используется демо-оплата. Для подключения реальных платежей:

1. **Telegram Payments** — через @BotFather подключите провайдера (Юкасса, Сбербанк и др.)
2. В `bot.py` замените кнопку демо-оплаты на `InlineKeyboardButton` с `pay=True`
3. Добавьте хэндлер `PreCheckoutQueryHandler` и `MessageHandler(filters.SUCCESSFUL_PAYMENT)`
4. В хэндлере успешной оплаты вызовите `api_confirm_payment()`

---

## Юридическая оговорка

Сервис предоставляет доступ к **закрытой информационной подписке** с подборкой актуальных предложений и специальных условий от поставщиков. Сервис **не является продавцом товара** и не несёт ответственности за логистику, возвраты и наличие товара. Покупка совершается **напрямую у поставщиков**.

---

## Критерии готовности MVP ✅

- [x] Пользователь может зайти в Telegram-бот
- [x] Может увидеть описание сервиса и цену
- [x] Может оплатить подписку (демо-режим)
- [x] После оплаты получает доступ в закрытый канал
- [x] Бот показывает статус подписки
- [x] Бот отправляет напоминание о продлении (за 3 и 1 день)
- [x] Администратор может добавлять новые предложения без разработчика
- [x] Истекшая подписка корректно обрабатывается
- [x] В сервисе есть явная оговорка о покупке напрямую у поставщика
