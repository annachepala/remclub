"""
Seed demo data for RemClub MVP testing.
Run: python3 seed_demo.py
"""
import uuid
from datetime import datetime, timedelta
from models import init_db, SessionLocal, User, Payment, Offer

init_db()
db = SessionLocal()

# ── Demo Users ────────────────────────────────────────────────────────────────
users_data = [
    ("111111111", "anna_ivanova", "Анна", "active", 25),
    ("222222222", "petr_sidorov", "Пётр", "active", 3),
    ("333333333", "maria_k", "Мария", "expired", -2),
    ("444444444", "alexey_b", "Алексей", "inactive", None),
    ("555555555", "olga_rem", "Ольга", "active", 15),
]

for tg_id, username, fname, status, days_left in users_data:
    existing = db.query(User).filter(User.telegram_user_id == tg_id).first()
    if not existing:
        now = datetime.utcnow()
        end = (now + timedelta(days=days_left)) if days_left is not None else None
        start = (now - timedelta(days=30 - days_left)) if days_left is not None else None
        u = User(
            telegram_user_id=tg_id,
            username=username,
            first_name=fname,
            subscription_status=status,
            subscription_start_at=start,
            subscription_end_at=end,
            channel_access=(status == "active"),
        )
        db.add(u)

# ── Demo Offers ───────────────────────────────────────────────────────────────
offers_data = [
    {
        "category": "santehnika",
        "title": "Смесители Grohe — спеццена для членов клуба",
        "supplier_name": "СантехМаркет",
        "description": "Подборка смесителей немецкого бренда Grohe среднего и премиум-сегмента. Отличное качество, долгий срок службы.",
        "benefit_type": "special_price",
        "benefit_value_text": "выгода до 20%",
        "how_to_get": "Перейдите по ссылке, в корзине укажите промокод REMCLUB20. Скидка применится автоматически.",
        "supplier_url": "https://example.com/grohe",
        "restrictions": "Условия действуют при наличии товара на складе. Не суммируется с другими акциями.",
        "is_active": True,
    },
    {
        "category": "stroymaterialy",
        "title": "Газобетонные блоки Ytong — оптовая цена",
        "supplier_name": "СтройБаза Северная",
        "description": "Автоклавный газобетон Ytong D400 для строительства стен. Партии от 1 поддона.",
        "benefit_type": "special_price",
        "benefit_value_text": "цена как у оптовика",
        "how_to_get": "Позвоните по номеру из ссылки, назовите кодовое слово REMCLUB. Менеджер применит партнёрскую цену.",
        "supplier_url": "https://example.com/ytong",
        "restrictions": "Самовывоз или доставка по договорённости. Цена зависит от объёма заказа.",
        "is_active": True,
    },
    {
        "category": "mebel",
        "title": "Кухни на заказ — скидка на замер и проект",
        "supplier_name": "КухниПро",
        "description": "Кухни из МДФ и массива на заказ. Бесплатный замер и дизайн-проект для подписчиков RemClub.",
        "benefit_type": "discount",
        "benefit_value_text": "бесплатный замер + скидка 10% на заказ",
        "how_to_get": "Оставьте заявку на сайте, в поле «Откуда узнали» напишите RemClub.",
        "supplier_url": "https://example.com/kitchen",
        "restrictions": "Предложение действует в Москве и МО. Скидка на кухни стоимостью от 80 000 ₽.",
        "is_active": True,
    },
    {
        "category": "osveshchenie",
        "title": "Светодиодные панели Gauss — партнёрская цена",
        "supplier_name": "ЭлектроСвет",
        "description": "Встраиваемые и накладные светодиодные панели Gauss для офисов и квартир. Срок службы 50 000 ч.",
        "benefit_type": "partner_conditions",
        "benefit_value_text": "партнёрская цена -15%",
        "how_to_get": "Перейдите по ссылке, добавьте товары в корзину. При оформлении заказа введите промокод REMCLUB15.",
        "supplier_url": "https://example.com/gauss",
        "restrictions": "Промокод действует на заказы от 5 000 ₽. Один раз на аккаунт.",
        "is_active": True,
    },
    {
        "category": "otdelochnye",
        "title": "Керамогранит Kerama Marazzi — остатки по складской цене",
        "supplier_name": "ПлиткаОпт",
        "description": "Остатки популярных коллекций Kerama Marazzi по ценам ниже рынка. Обновляется еженедельно.",
        "benefit_type": "special_price",
        "benefit_value_text": "до -30% от розницы",
        "how_to_get": "Актуальные остатки — по ссылке. Бронирование по телефону, самовывоз со склада.",
        "supplier_url": "https://example.com/kerama",
        "restrictions": "Количество ограничено. Возврат по закону о защите прав потребителей.",
        "is_active": True,
    },
    {
        "category": "dveri",
        "title": "Межкомнатные двери Profil Doors — шоурум-цена",
        "supplier_name": "ДвериМаркет",
        "description": "Межкомнатные двери из экошпона и натурального шпона. Большой выбор цветов и размеров.",
        "benefit_type": "special_price",
        "benefit_value_text": "цена шоурума -12%",
        "how_to_get": "Запишитесь на замер через форму на сайте. Укажите промокод REMCLUB при оформлении.",
        "supplier_url": "https://example.com/profil-doors",
        "restrictions": "Скидка не распространяется на акционные позиции. Доставка и установка — отдельно.",
        "is_active": True,
    },
    {
        "category": "bytovaya_tekhnika",
        "title": "Встраиваемая техника Bosch — подборка недели",
        "supplier_name": "БытТехника.ру",
        "description": "Встраиваемые духовые шкафы, варочные панели и посудомоечные машины Bosch. Популярные модели для кухни.",
        "benefit_type": "cashback",
        "benefit_value_text": "кэшбэк 5% на карту",
        "how_to_get": "Оформите заказ по ссылке. Кэшбэк начисляется в течение 14 дней после доставки.",
        "supplier_url": "https://example.com/bosch",
        "restrictions": "Кэшбэк действует при оплате картой. Не суммируется с другими акциями магазина.",
        "is_active": True,
    },
    {
        "category": "dekor",
        "title": "Декоративная штукатурка Caparol — профессиональная цена",
        "supplier_name": "КраскиПро",
        "description": "Декоративные штукатурки и краски Caparol для интерьеров. Профессиональная линейка.",
        "benefit_type": "special_price",
        "benefit_value_text": "профессиональная цена -18%",
        "how_to_get": "Обратитесь к менеджеру по ссылке, назовите кодовое слово REMCLUB. Цена применяется при заказе от 10 кг.",
        "supplier_url": "https://example.com/caparol",
        "restrictions": "Цена действует при самовывозе или при заказе от 5 000 ₽ с доставкой.",
        "is_active": True,
    },
]

for od in offers_data:
    existing = db.query(Offer).filter(Offer.title == od["title"]).first()
    if not existing:
        offer = Offer(
            offer_id=f"offer_{uuid.uuid4().hex[:8]}",
            published_at=datetime.utcnow(),
            **od
        )
        db.add(offer)

db.commit()
db.close()
print("✅ Demo data seeded successfully!")
print("   - 5 demo users")
print("   - 8 demo offers across all categories")
