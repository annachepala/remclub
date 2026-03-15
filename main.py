"""
RemClub MVP — FastAPI Backend
Provides REST API for admin panel and Telegram bot integration.
"""
import os
import uuid
import secrets
from datetime import datetime, timedelta
from typing import Optional, List

from fastapi import FastAPI, Depends, HTTPException, status, Request, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from models import SessionLocal, init_db, User, Payment, Offer, Category

# ── Init ──────────────────────────────────────────────────────────────────────
init_db()

app = FastAPI(title="RemClub Admin API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(FRONTEND_DIR, "templates"))

# Simple admin token (in production use proper auth)
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "remclub-admin-secret-2026")


# ── DB Dependency ─────────────────────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Pydantic Schemas ──────────────────────────────────────────────────────────
class UserOut(BaseModel):
    id: int
    telegram_user_id: str
    username: Optional[str]
    first_name: Optional[str]
    subscription_status: str
    subscription_start_at: Optional[datetime]
    subscription_end_at: Optional[datetime]
    channel_access: bool
    created_at: datetime

    class Config:
        from_attributes = True


class OfferCreate(BaseModel):
    category: str
    title: str
    supplier_name: Optional[str] = None
    description: Optional[str] = None
    benefit_type: Optional[str] = None
    benefit_value_text: Optional[str] = None
    how_to_get: Optional[str] = None
    supplier_url: Optional[str] = None
    restrictions: Optional[str] = None
    is_active: bool = True
    post_to_channel: bool = False


class OfferOut(BaseModel):
    id: int
    offer_id: str
    category: str
    title: str
    supplier_name: Optional[str]
    description: Optional[str]
    benefit_type: Optional[str]
    benefit_value_text: Optional[str]
    how_to_get: Optional[str]
    supplier_url: Optional[str]
    restrictions: Optional[str]
    published_at: Optional[datetime]
    is_active: bool
    posted_to_channel: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PaymentCreate(BaseModel):
    telegram_user_id: str
    amount_rub: float = 500.0
    period_days: int = 30


class PaymentConfirm(BaseModel):
    payment_id: str
    telegram_user_id: str


class SubscriptionManage(BaseModel):
    telegram_user_id: str
    action: str  # extend | revoke
    days: Optional[int] = 30


# ── Admin Auth Helper ─────────────────────────────────────────────────────────
def verify_admin(request: Request):
    token = request.headers.get("X-Admin-Token") or request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True


# ── Health ─────────────────────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok", "service": "RemClub API", "time": datetime.utcnow().isoformat()}


# ── Admin Login ───────────────────────────────────────────────────────────────
@app.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/admin/login")
def admin_login(request: Request, password: str = Form(...)):
    if password == ADMIN_TOKEN:
        response = RedirectResponse(url="/admin", status_code=302)
        response.set_cookie("admin_token", ADMIN_TOKEN, httponly=True, max_age=86400 * 7)
        return response
    return templates.TemplateResponse("login.html", {"request": request, "error": "Неверный пароль"})


@app.get("/admin/logout")
def admin_logout():
    response = RedirectResponse(url="/admin/login", status_code=302)
    response.delete_cookie("admin_token")
    return response


# ── Admin Pages ───────────────────────────────────────────────────────────────
@app.get("/admin", response_class=HTMLResponse)
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    total_users = db.query(User).count()
    active_subs = db.query(User).filter(User.subscription_status == "active").count()
    total_offers = db.query(Offer).count()
    active_offers = db.query(Offer).filter(Offer.is_active == True).count()
    recent_users = db.query(User).order_by(User.created_at.desc()).limit(5).all()
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "total_users": total_users,
        "active_subs": active_subs,
        "total_offers": total_offers,
        "active_offers": active_offers,
        "recent_users": recent_users,
    })


@app.get("/admin/offers", response_class=HTMLResponse)
def admin_offers(request: Request, db: Session = Depends(get_db),
                 category: str = "", status_filter: str = ""):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    query = db.query(Offer)
    if category:
        query = query.filter(Offer.category == category)
    if status_filter == "active":
        query = query.filter(Offer.is_active == True)
    elif status_filter == "inactive":
        query = query.filter(Offer.is_active == False)
    offers = query.order_by(Offer.created_at.desc()).all()
    categories = db.query(Category).order_by(Category.sort_order).all()
    return templates.TemplateResponse("offers.html", {
        "request": request,
        "offers": offers,
        "categories": categories,
        "selected_category": category,
        "status_filter": status_filter,
    })


@app.get("/admin/offers/new", response_class=HTMLResponse)
def admin_offer_new(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    categories = db.query(Category).order_by(Category.sort_order).all()
    return templates.TemplateResponse("offer_form.html", {
        "request": request,
        "categories": categories,
        "offer": None,
    })


@app.post("/admin/offers/new")
def admin_offer_create(
    request: Request,
    db: Session = Depends(get_db),
    category: str = Form(...),
    title: str = Form(...),
    supplier_name: str = Form(""),
    description: str = Form(""),
    benefit_type: str = Form(""),
    benefit_value_text: str = Form(""),
    how_to_get: str = Form(""),
    supplier_url: str = Form(""),
    restrictions: str = Form(""),
    is_active: bool = Form(False),
):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    offer = Offer(
        offer_id=f"offer_{uuid.uuid4().hex[:8]}",
        category=category,
        title=title,
        supplier_name=supplier_name or None,
        description=description or None,
        benefit_type=benefit_type or None,
        benefit_value_text=benefit_value_text or None,
        how_to_get=how_to_get or None,
        supplier_url=supplier_url or None,
        restrictions=restrictions or None,
        is_active=is_active,
        published_at=datetime.utcnow() if is_active else None,
    )
    db.add(offer)
    db.commit()
    return RedirectResponse(url="/admin/offers", status_code=302)


@app.get("/admin/offers/{offer_id}/edit", response_class=HTMLResponse)
def admin_offer_edit(offer_id: int, request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    offer = db.query(Offer).filter(Offer.id == offer_id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    categories = db.query(Category).order_by(Category.sort_order).all()
    return templates.TemplateResponse("offer_form.html", {
        "request": request,
        "categories": categories,
        "offer": offer,
    })


@app.post("/admin/offers/{offer_id}/edit")
def admin_offer_update(
    offer_id: int,
    request: Request,
    db: Session = Depends(get_db),
    category: str = Form(...),
    title: str = Form(...),
    supplier_name: str = Form(""),
    description: str = Form(""),
    benefit_type: str = Form(""),
    benefit_value_text: str = Form(""),
    how_to_get: str = Form(""),
    supplier_url: str = Form(""),
    restrictions: str = Form(""),
    is_active: bool = Form(False),
):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    offer = db.query(Offer).filter(Offer.id == offer_id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    offer.category = category
    offer.title = title
    offer.supplier_name = supplier_name or None
    offer.description = description or None
    offer.benefit_type = benefit_type or None
    offer.benefit_value_text = benefit_value_text or None
    offer.how_to_get = how_to_get or None
    offer.supplier_url = supplier_url or None
    offer.restrictions = restrictions or None
    offer.is_active = is_active
    if is_active and not offer.published_at:
        offer.published_at = datetime.utcnow()
    db.commit()
    return RedirectResponse(url="/admin/offers", status_code=302)


@app.post("/admin/offers/{offer_id}/delete")
def admin_offer_delete(offer_id: int, request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    offer = db.query(Offer).filter(Offer.id == offer_id).first()
    if offer:
        db.delete(offer)
        db.commit()
    return RedirectResponse(url="/admin/offers", status_code=302)


@app.get("/admin/users", response_class=HTMLResponse)
def admin_users(request: Request, db: Session = Depends(get_db),
                status_filter: str = ""):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    query = db.query(User)
    if status_filter == "active":
        query = query.filter(User.subscription_status == "active")
    elif status_filter == "expired":
        query = query.filter(User.subscription_status.in_(["expired", "inactive"]))
    users = query.order_by(User.created_at.desc()).all()
    return templates.TemplateResponse("users.html", {
        "request": request,
        "users": users,
        "status_filter": status_filter,
        "now": datetime.utcnow(),
    })


@app.post("/admin/users/{user_id}/extend")
def admin_user_extend(user_id: int, request: Request, db: Session = Depends(get_db),
                      days: int = Form(30)):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404)
    now = datetime.utcnow()
    base = user.subscription_end_at if (user.subscription_end_at and user.subscription_end_at > now) else now
    user.subscription_end_at = base + timedelta(days=days)
    user.subscription_start_at = user.subscription_start_at or now
    user.subscription_status = "active"
    user.channel_access = True
    user.reminder_3_sent = False
    user.reminder_1_sent = False
    db.commit()
    return RedirectResponse(url="/admin/users", status_code=302)


@app.post("/admin/users/{user_id}/revoke")
def admin_user_revoke(user_id: int, request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("admin_token")
    if token != ADMIN_TOKEN:
        return RedirectResponse(url="/admin/login", status_code=302)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404)
    user.subscription_status = "inactive"
    user.channel_access = False
    db.commit()
    return RedirectResponse(url="/admin/users", status_code=302)


# ── Bot API Endpoints ─────────────────────────────────────────────────────────
@app.get("/api/user/{telegram_user_id}")
def api_get_user(telegram_user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.telegram_user_id == telegram_user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/api/user")
def api_create_or_update_user(
    telegram_user_id: str = Form(...),
    username: str = Form(""),
    first_name: str = Form(""),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.telegram_user_id == telegram_user_id).first()
    if not user:
        user = User(
            telegram_user_id=telegram_user_id,
            username=username or None,
            first_name=first_name or None,
        )
        db.add(user)
    else:
        if username:
            user.username = username
        if first_name:
            user.first_name = first_name
    db.commit()
    db.refresh(user)
    return user


@app.post("/api/payment/create")
def api_payment_create(data: PaymentCreate, db: Session = Depends(get_db)):
    payment = Payment(
        payment_id=f"pay_{uuid.uuid4().hex[:12]}",
        telegram_user_id=data.telegram_user_id,
        amount_rub=data.amount_rub,
        period_days=data.period_days,
        status="pending",
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return {"payment_id": payment.payment_id, "status": "pending"}


@app.post("/api/payment/confirm")
def api_payment_confirm(data: PaymentConfirm, db: Session = Depends(get_db)):
    payment = db.query(Payment).filter(Payment.payment_id == data.payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    if payment.telegram_user_id != data.telegram_user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    payment.status = "paid"
    payment.paid_at = datetime.utcnow()
    db.commit()

    # Activate subscription
    user = db.query(User).filter(User.telegram_user_id == data.telegram_user_id).first()
    if not user:
        user = User(telegram_user_id=data.telegram_user_id)
        db.add(user)
    now = datetime.utcnow()
    base = user.subscription_end_at if (user.subscription_end_at and user.subscription_end_at > now) else now
    user.subscription_end_at = base + timedelta(days=payment.period_days)
    user.subscription_start_at = user.subscription_start_at or now
    user.subscription_status = "active"
    user.channel_access = True
    user.reminder_3_sent = False
    user.reminder_1_sent = False
    db.commit()
    db.refresh(user)
    return {
        "status": "paid",
        "subscription_end_at": user.subscription_end_at.isoformat(),
        "channel_access": True,
    }


@app.get("/api/subscription/status/{telegram_user_id}")
def api_subscription_status(telegram_user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.telegram_user_id == telegram_user_id).first()
    if not user:
        return {"status": "not_found", "channel_access": False}
    now = datetime.utcnow()
    # Auto-expire
    if user.subscription_end_at and user.subscription_end_at < now and user.subscription_status == "active":
        user.subscription_status = "expired"
        user.channel_access = False
        db.commit()
    days_left = None
    if user.subscription_end_at:
        delta = user.subscription_end_at - now
        days_left = max(0, delta.days)
    return {
        "status": user.subscription_status,
        "channel_access": user.channel_access,
        "subscription_end_at": user.subscription_end_at.isoformat() if user.subscription_end_at else None,
        "days_left": days_left,
    }


@app.get("/api/offers")
def api_get_offers(
    category: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    query = db.query(Offer)
    if active_only:
        query = query.filter(Offer.is_active == True)
    if category:
        query = query.filter(Offer.category == category)
    return query.order_by(Offer.published_at.desc()).all()


@app.get("/api/categories")
def api_get_categories(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.sort_order).all()


@app.get("/api/reminders/due")
def api_reminders_due(db: Session = Depends(get_db)):
    """Returns users who need renewal reminders (3 days and 1 day before expiry)."""
    now = datetime.utcnow()
    in_3 = now + timedelta(days=3)
    in_1 = now + timedelta(days=1)

    remind_3 = db.query(User).filter(
        User.subscription_status == "active",
        User.subscription_end_at <= in_3,
        User.subscription_end_at > now,
        User.reminder_3_sent == False,
    ).all()

    remind_1 = db.query(User).filter(
        User.subscription_status == "active",
        User.subscription_end_at <= in_1,
        User.subscription_end_at > now,
        User.reminder_1_sent == False,
    ).all()

    return {
        "remind_3_days": [{"telegram_user_id": u.telegram_user_id, "days_left": 3,
                           "end_at": u.subscription_end_at.isoformat()} for u in remind_3],
        "remind_1_day": [{"telegram_user_id": u.telegram_user_id, "days_left": 1,
                          "end_at": u.subscription_end_at.isoformat()} for u in remind_1],
    }


@app.post("/api/reminders/mark_sent")
def api_mark_reminder_sent(
    telegram_user_id: str = Form(...),
    days: int = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.telegram_user_id == telegram_user_id).first()
    if not user:
        raise HTTPException(status_code=404)
    if days == 3:
        user.reminder_3_sent = True
    elif days == 1:
        user.reminder_1_sent = True
    db.commit()
    return {"ok": True}


@app.get("/api/expired/check")
def api_expired_check(db: Session = Depends(get_db)):
    """Returns users whose subscription just expired."""
    now = datetime.utcnow()
    expired = db.query(User).filter(
        User.subscription_status == "active",
        User.subscription_end_at < now,
    ).all()
    result = []
    for u in expired:
        u.subscription_status = "expired"
        u.channel_access = False
        result.append(u.telegram_user_id)
    db.commit()
    return {"expired": result}


@app.get("/api/stats")
def api_stats(db: Session = Depends(get_db)):
    now = datetime.utcnow()
    total = db.query(User).count()
    active = db.query(User).filter(User.subscription_status == "active").count()
    expired = db.query(User).filter(User.subscription_status == "expired").count()
    offers = db.query(Offer).filter(Offer.is_active == True).count()
    revenue = db.query(Payment).filter(Payment.status == "paid").count() * 500
    return {
        "total_users": total,
        "active_subscriptions": active,
        "expired_subscriptions": expired,
        "active_offers": offers,
        "estimated_revenue_rub": revenue,
    }


# ── Root redirect ─────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return RedirectResponse(url="/admin")
