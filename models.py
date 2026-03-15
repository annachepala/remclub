"""
Database models for RemClub MVP
SQLite via SQLAlchemy (sync, for FastAPI with run_in_executor)
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Float, Text, create_engine
)
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./remclub.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_user_id = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    subscription_status = Column(String, default="inactive")  # active | inactive | expired
    subscription_start_at = Column(DateTime, nullable=True)
    subscription_end_at = Column(DateTime, nullable=True)
    channel_access = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    reminder_3_sent = Column(Boolean, default=False)
    reminder_1_sent = Column(Boolean, default=False)


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(String, unique=True, index=True)
    telegram_user_id = Column(String, nullable=False, index=True)
    amount_rub = Column(Float, default=500.0)
    currency = Column(String, default="RUB")
    status = Column(String, default="pending")  # pending | paid | failed
    paid_at = Column(DateTime, nullable=True)
    period_days = Column(Integer, default=30)
    created_at = Column(DateTime, default=datetime.utcnow)


class Offer(Base):
    __tablename__ = "offers"

    id = Column(Integer, primary_key=True, index=True)
    offer_id = Column(String, unique=True, index=True)
    category = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    supplier_name = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    benefit_type = Column(String, nullable=True)   # special_price | discount | promo_code | etc.
    benefit_value_text = Column(String, nullable=True)
    how_to_get = Column(Text, nullable=True)
    supplier_url = Column(String, nullable=True)
    restrictions = Column(Text, nullable=True)
    published_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    posted_to_channel = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True)
    name = Column(String, nullable=False)
    hashtag = Column(String, nullable=True)
    sort_order = Column(Integer, default=0)


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    # Seed default categories if empty
    if db.query(Category).count() == 0:
        defaults = [
            ("stroymaterialy", "Стройматериалы", "#стройматериалы", 1),
            ("otdelochnye", "Отделочные материалы", "#отделка", 2),
            ("santehnika", "Сантехника", "#сантехника", 3),
            ("osveshchenie", "Освещение", "#освещение", 4),
            ("mebel", "Мебель", "#мебель", 5),
            ("dveri", "Двери", "#двери", 6),
            ("bytovaya_tekhnika", "Бытовая техника", "#техника", 7),
            ("dekor", "Декор", "#декор", 8),
        ]
        for slug, name, hashtag, order in defaults:
            db.add(Category(slug=slug, name=name, hashtag=hashtag, sort_order=order))
        db.commit()
    db.close()
