<<<<<<< HEAD
import os
from datetime import datetime, timezone, timedelta
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import jwt
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
    text,
)
from sqlalchemy.orm import declarative_base, relationship, scoped_session, sessionmaker
from werkzeug.security import check_password_hash, generate_password_hash
from asgiref.wsgi import WsgiToAsgi

# Load environment variables from .env if present
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PORT = int(os.getenv("PORT", 3000))
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'vanguard.db')}")
JWT_SECRET = os.getenv("JWT_SECRET", "vanguard_super_secret_key_change_me_2026")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "AdminPassword123")

app = Flask(__name__)
CORS(app)

# Configure SQLAlchemy engine and thread-safe scoped session
=======
from datetime import datetime, timedelta
from typing import Optional
import os
import secrets
import time
import httpx
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, HTTPException, Depends, status, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# ==========================================
# CONFIGURATION & SECURITY
# ==========================================
SECRET_KEY = os.getenv("SECRET_KEY", "CHANGE_THIS_SUPER_SECRET_KEY_IN_PRODUCTION_2026")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@houseofcryptopuredge.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "AdminVault@2026")
ADMIN_ACCESS_KEY = os.getenv("ADMIN_ACCESS_KEY", "HOC-ADMIN-KEY-2026")
ADMIN_GATE_TOKEN = os.getenv("ADMIN_GATE_TOKEN", "hoc-vault")
SUPPORT_EMAIL = os.getenv("SUPPORT_EMAIL", "support@houseofcryptopuredge.com")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./house_of_crypto_puredgetrade.db")

>>>>>>> 8a73d7c1e3d111ee1ecd2a822039560eada2307a
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
<<<<<<< HEAD
SessionLocal = scoped_session(sessionmaker(bind=engine, autoflush=False, autocommit=False))
Base = declarative_base()


def utc_now():
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class Shipment(Base):
    """Consignment and maritime terminal clearance record."""

    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    waybill_id = Column(String(64), unique=True, nullable=False, index=True)
    pin_hash = Column(String(255), nullable=False)
    owner = Column(String(120), nullable=False)
    route = Column(String(200), nullable=False)
    total_days = Column(Integer, default=30, nullable=False)
    clearance_level = Column(String(80), default="VERIFIED CARGO", nullable=False)
    vessel_name = Column(String(120), default="MV VINEYARD SOVEREIGN", nullable=False)
    imo_number = Column(String(40), default="IMO-9842105", nullable=False)
    callsign = Column(String(32), default="5NVD8", nullable=False)
    passenger_count = Column(Integer, default=0, nullable=False)
    passenger_manifest = Column(String(1000), default="", nullable=False)
    customs_status = Column(String(80), default="PENDING INSPECTION", nullable=False)
    license_code = Column(String(80), default="", nullable=False)
    correspondent = Column(String(120), default="Vineyard Port Desk", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    events = relationship(
        "ShipmentEvent",
        back_populates="shipment",
        cascade="all, delete-orphan",
        order_by="ShipmentEvent.day.asc()",
    )


class ShipmentEvent(Base):
    """Telemetry checkpoint and captain's log entry for a voyage day."""

    __tablename__ = "shipment_events"
    __table_args__ = (UniqueConstraint("waybill_id", "day", name="uq_shipment_event_day"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    waybill_id = Column(
        String(64),
        ForeignKey("shipments.waybill_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    day = Column(Integer, nullable=False)
    date = Column(String(32), nullable=False)
    sector = Column(String(140), nullable=False)
    title = Column(String(160), nullable=False)
    text = Column(String(1000), nullable=False)
    lat = Column(String(40), default="", nullable=False)
    lon = Column(String(40), default="", nullable=False)
    knots = Column(Float, default=0.0, nullable=False)
    heading = Column(Integer, default=0, nullable=False)
    sea_state = Column(String(80), default="Douglas 3 • Moderate Swell", nullable=False)
    status = Column(String(40), default="EN ROUTE", nullable=False)

    shipment = relationship("Shipment", back_populates="events")


class Message(Base):
    """Client dispatch inquiry logged from the concierge widget."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    consignment_id = Column(String(64), default="GENERAL", nullable=False)
    sender_email = Column(String(140), default="Not provided", nullable=False)
    message = Column(String(1200), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


# Create tables and safely add new columns if upgrading an older database
Base.metadata.create_all(engine)

with engine.begin() as conn:
    for ddl in [
        "ALTER TABLE shipments ADD COLUMN vessel_name VARCHAR(120) NOT NULL DEFAULT 'MV VINEYARD SOVEREIGN'",
        "ALTER TABLE shipments ADD COLUMN imo_number VARCHAR(40) NOT NULL DEFAULT 'IMO-9842105'",
        "ALTER TABLE shipments ADD COLUMN callsign VARCHAR(32) NOT NULL DEFAULT '5NVD8'",
        "ALTER TABLE shipments ADD COLUMN passenger_count INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE shipments ADD COLUMN passenger_manifest VARCHAR(1000) NOT NULL DEFAULT ''",
        "ALTER TABLE shipments ADD COLUMN customs_status VARCHAR(80) NOT NULL DEFAULT 'PENDING INSPECTION'",
        "ALTER TABLE shipments ADD COLUMN license_code VARCHAR(80) NOT NULL DEFAULT ''",
        "ALTER TABLE shipments ADD COLUMN correspondent VARCHAR(120) NOT NULL DEFAULT 'Vineyard Port Desk'",
        "ALTER TABLE shipment_events ADD COLUMN heading INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE shipment_events ADD COLUMN sea_state VARCHAR(80) NOT NULL DEFAULT 'Douglas 3 • Moderate Swell'",
    ]:
        try:
            conn.execute(text(ddl))
        except Exception:
            pass

# ASGI wrapper for running with Uvicorn (e.g., uvicorn app:asgi_app --host 0.0.0.0 --port 3000)
asgi_app = WsgiToAsgi(app)


def verify_admin(fn):
    """Verify Bearer JWT token for protected command desk endpoints."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Unauthorized: Missing token"}), 401
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            if payload.get("role") != "admin":
                return jsonify({"error": "Unauthorized: Invalid role"}), 401
            request.admin = payload
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Unauthorized: Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Unauthorized: Invalid token"}), 401
        return fn(*args, **kwargs)

    return wrapper


# --- Frontend Page Routes ---
@app.get("/")
def serve_index():
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/admin.html")
def serve_admin():
    return send_from_directory(BASE_DIR, "admin.html")


# --- Public Viewer Endpoints ---
@app.post("/api/viewer/login")
def viewer_login():
    db = SessionLocal()
    try:
        data = request.get_json(silent=True) or {}
        waybill = (data.get("waybill") or "").strip().upper()
        pin = (data.get("pin") or "").strip()

        if not waybill or not pin:
            return jsonify({"error": "Tracking ID and Access PIN are required."}), 400

        shipment = db.query(Shipment).filter_by(waybill_id=waybill).first()
        if not shipment:
            return jsonify({"error": "Consignment not found. Check your Tracking ID."}), 404

        if not check_password_hash(shipment.pin_hash, pin):
            return jsonify({"error": "Invalid Access PIN."}), 401

        events_payload = [
            {
                "day": ev.day,
                "date": ev.date,
                "sector": ev.sector,
                "title": ev.title,
                "text": ev.text,
                "lat": ev.lat,
                "lon": ev.lon,
                "knots": ev.knots,
                "heading": ev.heading if ev.heading is not None else 0,
                "seaState": ev.sea_state or "Douglas 3 • Moderate Swell",
                "status": ev.status,
            }
            for ev in shipment.events
        ]

        return jsonify({
            "waybillId": shipment.waybill_id,
            "owner": shipment.owner,
            "route": shipment.route,
            "totalDays": shipment.total_days,
            "clearanceLevel": shipment.clearance_level,
            "vesselName": shipment.vessel_name or "MV VINEYARD SOVEREIGN",
            "imoNumber": shipment.imo_number or "IMO-9842105",
            "callsign": shipment.callsign or "5NVD8",
            "passengerCount": shipment.passenger_count or 0,
            "passengerManifest": shipment.passenger_manifest or "",
            "customsStatus": shipment.customs_status or "PENDING INSPECTION",
            "licenseCode": shipment.license_code or "VYD-LIC-PENDING",
            "correspondent": shipment.correspondent or "Vineyard Port Desk",
            "events": events_payload,
        })
    except Exception as exc:
        return jsonify({"error": f"Internal server error: {exc}"}), 500
=======
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

app = FastAPI(title="The House of Crypto_PuredgeTrade API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve local assets/ folder (e.g., assets/ceo-banner.jpg, assets/cryptocom-spotlight.jpg)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)
app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")


def get_db():
    """Yields a SQLAlchemy database session per request and closes it cleanly."""
    db = SessionLocal()
    try:
        yield db
>>>>>>> 8a73d7c1e3d111ee1ecd2a822039560eada2307a
    finally:
        db.close()


<<<<<<< HEAD
@app.post("/api/customer/message")
def create_customer_message():
    db = SessionLocal()
    try:
        data = request.get_json(silent=True) or {}
        message_text = (data.get("message") or "").strip()
        if not message_text:
            return jsonify({"error": "Message content is required."}), 400

        record = Message(
            consignment_id=(data.get("consignmentId") or "GENERAL").strip().upper(),
            sender_email=(data.get("senderEmail") or "Not provided").strip(),
            message=message_text,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        return jsonify({"success": True, "id": record.id})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": f"Failed to log dispatch message: {exc}"}), 500
=======
# ==========================================
# DATABASE MODELS
# ==========================================
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    referral_code = Column(String, unique=True, index=True, nullable=True)
    referred_by = Column(String, nullable=True)
    referral_earnings = Column(Float, default=0.0)
    selected_plan = Column(String, default="GOLD")
    wallet_balance = Column(Float, default=0.0)
    total_profit_earned = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class Investment(Base):
    __tablename__ = "investments"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    plan_name = Column(String, nullable=False)
    principal_amount = Column(Float, nullable=False)
    daily_roi_percent = Column(Float, nullable=False)
    total_days = Column(Integer, nullable=False)
    days_paid = Column(Integer, default=0)
    status = Column(String, default="ACTIVE")  # ACTIVE | COMPLETED
    created_at = Column(DateTime, default=datetime.utcnow)


class LeadInquiry(Base):
    __tablename__ = "lead_inquiries"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    contact = Column(String, nullable=False)
    referral_code_used = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SupportEmailMessage(Base):
    __tablename__ = "support_email_messages"
    id = Column(Integer, primary_key=True, index=True)
    sender_name = Column(String, nullable=False)
    sender_email = Column(String, nullable=False)
    target_email = Column(String, default="support@houseofcryptopuredge.com", nullable=False)
    subject = Column(String, nullable=False)
    message = Column(String, nullable=False)
    status = Column(String, default="NEW", nullable=False)  # NEW | RESOLVED
    created_at = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)


def ensure_schema_upgrades():
    """Safely adds referral columns if upgrading an existing SQLite database."""
    try:
        with engine.begin() as conn:
            cols = [row[1] for row in conn.execute(text("PRAGMA table_info(users)"))]
            if "referral_code" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN referral_code VARCHAR"))
            if "referred_by" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN referred_by VARCHAR"))
            if "referral_earnings" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN referral_earnings FLOAT DEFAULT 0.0"))
    except Exception:
        pass


def generate_unique_referral_code(db: Session, full_name: str) -> str:
    """Generates a unique referral code formatted as HOC-<3_LETTERS>-<4_DIGITS>."""
    clean_prefix = "".join(ch for ch in (full_name or "").upper() if ch.isalpha())[:3] or "HOC"
    for _ in range(20):
        code = f"HOC-{clean_prefix}-{secrets.randbelow(9000) + 1000}"
        if not db.query(User).filter(User.referral_code == code).first():
            return code
    return f"HOC-{secrets.token_hex(3).upper()}"


def backfill_referral_codes():
    """Backfills referral codes for existing users that do not yet have one."""
    db = SessionLocal()
    try:
        users_without_code = db.query(User).filter((User.referral_code == None) | (User.referral_code == "")).all()
        for u in users_without_code:
            u.referral_code = generate_unique_referral_code(db, u.full_name)
        if users_without_code:
            db.commit()
    finally:
        db.close()


ensure_schema_upgrades()
backfill_referral_codes()

PLANS_CONFIG = {
    "STARTER": {"daily_percent": 20.0, "days": 5, "min": 200.0, "max": 4999.0},
    "SILVER": {"daily_percent": 25.0, "days": 7, "min": 5000.0, "max": 19999.0},
    "GOLD": {"daily_percent": 35.0, "days": 7, "min": 20000.0, "max": 49999.0},
    "PLATINUM": {"daily_percent": 50.0, "days": 10, "min": 50000.0, "max": 250000.0},
}


# ==========================================
# 24-HOUR ROI PAYOUT ENGINE
# ==========================================
def process_daily_roi_payouts():
    """Credits daily ROI to active investments and unlocks principal upon completion."""
    db = SessionLocal()
    try:
        active_investments = db.query(Investment).filter(Investment.status == "ACTIVE").all()
        for inv in active_investments:
            if inv.days_paid < inv.total_days:
                user = db.query(User).filter(User.id == inv.user_id).first()
                if user:
                    daily_profit = round(inv.principal_amount * (inv.daily_roi_percent / 100.0), 2)
                    user.wallet_balance = round((user.wallet_balance or 0.0) + daily_profit, 2)
                    user.total_profit_earned = round((user.total_profit_earned or 0.0) + daily_profit, 2)
                    inv.days_paid += 1
                    if inv.days_paid >= inv.total_days:
                        inv.status = "COMPLETED"
                        user.wallet_balance = round((user.wallet_balance or 0.0) + inv.principal_amount, 2)
        db.commit()
>>>>>>> 8a73d7c1e3d111ee1ecd2a822039560eada2307a
    finally:
        db.close()


<<<<<<< HEAD
# --- Operator Admin Endpoints ---
@app.post("/api/admin/login")
def admin_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()

    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        token = jwt.encode(
            {
                "role": "admin",
                "username": username,
                "exp": utc_now() + timedelta(hours=12),
            },
            JWT_SECRET,
            algorithm="HS256",
        )
        if isinstance(token, bytes):
            token = token.decode("utf-8")
        return jsonify({"token": token})

    return jsonify({"error": "Invalid operator credentials."}), 401


@app.get("/api/admin/shipments")
@verify_admin
def list_shipments():
    db = SessionLocal()
    try:
        shipments = db.query(Shipment).order_by(Shipment.created_at.desc()).all()
        formatted = [
            {
                "waybillId": s.waybill_id,
                "owner": s.owner,
                "route": s.route,
                "totalDays": s.total_days,
                "clearanceLevel": s.clearance_level,
                "vesselName": s.vessel_name or "MV VINEYARD SOVEREIGN",
                "imoNumber": s.imo_number or "IMO-9842105",
                "callsign": s.callsign or "5NVD8",
                "passengerCount": s.passenger_count or 0,
                "passengerManifest": s.passenger_manifest or "",
                "customsStatus": s.customs_status or "PENDING INSPECTION",
                "licenseCode": s.license_code or "",
                "correspondent": s.correspondent or "Vineyard Port Desk",
                "events": [
                    {
                        "day": ev.day,
                        "date": ev.date,
                        "sector": ev.sector,
                        "title": ev.title,
                        "text": ev.text,
                        "lat": ev.lat,
                        "lon": ev.lon,
                        "knots": ev.knots,
                        "heading": ev.heading if ev.heading is not None else 0,
                        "seaState": ev.sea_state or "Douglas 3 • Moderate Swell",
                        "status": ev.status,
                    }
                    for ev in s.events
                ],
            }
            for s in shipments
        ]
        return jsonify(formatted)
    except Exception as exc:
        return jsonify({"error": f"Failed to fetch shipments: {exc}"}), 500
    finally:
        db.close()


@app.post("/api/admin/shipments")
@verify_admin
def create_shipment():
    db = SessionLocal()
    try:
        data = request.get_json(silent=True) or {}
        waybill_id = (data.get("waybillId") or "").strip().upper()
        pin = (data.get("pin") or "").strip()
        owner = (data.get("owner") or "").strip()
        route = (data.get("route") or "").strip()

        if not waybill_id or not pin or not owner or not route:
            return jsonify({"error": "Tracking ID, PIN, Client, and Route are required."}), 400

        existing = db.query(Shipment).filter_by(waybill_id=waybill_id).first()
        if existing:
            return jsonify({"error": "A consignment with that Tracking ID already exists."}), 409

        try:
            total_days = int(data.get("totalDays") or 30)
        except (ValueError, TypeError):
            total_days = 30

        clearance_level = (data.get("clearanceLevel") or "VERIFIED CARGO").strip() or "VERIFIED CARGO"
        try:
            passenger_count = max(0, int(data.get("passengerCount") or 0))
        except (ValueError, TypeError):
            passenger_count = 0

        shipment = Shipment(
            waybill_id=waybill_id,
            pin_hash=generate_password_hash(pin),
            owner=owner,
            route=route,
            total_days=total_days,
            clearance_level=clearance_level,
            vessel_name=(data.get("vesselName") or "MV VINEYARD SOVEREIGN").strip().upper() or "MV VINEYARD SOVEREIGN",
            imo_number=(data.get("imoNumber") or "IMO-9842105").strip().upper() or "IMO-9842105",
            callsign=(data.get("callsign") or "5NVD8").strip().upper() or "5NVD8",
            passenger_count=passenger_count,
            passenger_manifest=(data.get("passengerManifest") or "").strip(),
            customs_status=(data.get("customsStatus") or "PENDING INSPECTION").strip() or "PENDING INSPECTION",
            license_code=(data.get("licenseCode") or "").strip(),
            correspondent=(data.get("correspondent") or "Vineyard Port Desk").strip() or "Vineyard Port Desk",
        )
        db.add(shipment)
        db.commit()

        return jsonify({"success": True, "waybillId": waybill_id})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@app.put("/api/admin/shipments/<waybill_id>/terminal")
@verify_admin
def update_shipment_terminal(waybill_id):
    db = SessionLocal()
    try:
        clean_id = waybill_id.strip().upper()
        shipment = db.query(Shipment).filter_by(waybill_id=clean_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404

        data = request.get_json(silent=True) or {}
        try:
            shipment.passenger_count = max(0, int(data.get("passengerCount") or 0))
        except (ValueError, TypeError):
            shipment.passenger_count = 0

        shipment.vessel_name = (data.get("vesselName") or shipment.vessel_name or "MV VINEYARD SOVEREIGN").strip().upper()
        shipment.imo_number = (data.get("imoNumber") or shipment.imo_number or "IMO-9842105").strip().upper()
        shipment.callsign = (data.get("callsign") or shipment.callsign or "5NVD8").strip().upper()
        shipment.passenger_manifest = (data.get("passengerManifest") or "").strip()
        shipment.customs_status = (data.get("customsStatus") or "PENDING INSPECTION").strip() or "PENDING INSPECTION"
        shipment.license_code = (data.get("licenseCode") or "").strip()
        shipment.correspondent = (data.get("correspondent") or "Vineyard Port Desk").strip() or "Vineyard Port Desk"
        shipment.clearance_level = (data.get("clearanceLevel") or "VERIFIED CARGO").strip() or "VERIFIED CARGO"

        db.commit()
        return jsonify({"success": True, "waybillId": clean_id})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@app.post("/api/admin/shipments/<waybill_id>/events")
@verify_admin
def upsert_shipment_event(waybill_id):
    db = SessionLocal()
    try:
        clean_id = waybill_id.strip().upper()
        shipment = db.query(Shipment).filter_by(waybill_id=clean_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404

        data = request.get_json(silent=True) or {}
        try:
            day_num = int(data.get("day"))
        except (ValueError, TypeError):
            day_num = 0

        date_str = (data.get("date") or "").strip()
        sector = (data.get("sector") or "").strip()
        title = (data.get("title") or "").strip()
        text_val = (data.get("text") or "").strip()

        if day_num <= 0 or not date_str or not sector or not title or not text_val:
            return jsonify({"error": "Day, Date, Sector, Headline, and Notes are required."}), 400

        try:
            knots_val = float(data.get("knots") or 0)
        except (ValueError, TypeError):
            knots_val = 0.0

        try:
            heading_val = int(float(data.get("heading") or 0)) % 360
        except (ValueError, TypeError):
            heading_val = 0

        sea_state_str = (data.get("seaState") or "Douglas 3 • Moderate Swell").strip() or "Douglas 3 • Moderate Swell"
        lat_str = (data.get("lat") or "").strip()
        lon_str = (data.get("lon") or "").strip()
        status_str = (data.get("status") or "EN ROUTE").strip() or "EN ROUTE"

        event = db.query(ShipmentEvent).filter_by(waybill_id=clean_id, day=day_num).first()
        if event:
            event.date = date_str
            event.sector = sector
            event.title = title
            event.text = text_val
            event.lat = lat_str
            event.lon = lon_str
            event.knots = knots_val
            event.heading = heading_val
            event.sea_state = sea_state_str
            event.status = status_str
        else:
            event = ShipmentEvent(
                waybill_id=clean_id,
                day=day_num,
                date=date_str,
                sector=sector,
                title=title,
                text=text_val,
                lat=lat_str,
                lon=lon_str,
                knots=knots_val,
                heading=heading_val,
                sea_state=sea_state_str,
                status=status_str,
            )
            db.add(event)

        db.commit()
        return jsonify({"success": True})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@app.delete("/api/admin/shipments/<waybill_id>")
@verify_admin
def delete_shipment(waybill_id):
    db = SessionLocal()
    try:
        clean_id = waybill_id.strip().upper()
        shipment = db.query(Shipment).filter_by(waybill_id=clean_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404

        db.delete(shipment)
        db.commit()
        return jsonify({"success": True})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": f"Failed to delete shipment: {exc}"}), 500
    finally:
        db.close()


@app.get("/api/admin/messages")
@verify_admin
def list_messages():
    db = SessionLocal()
    try:
        messages = db.query(Message).order_by(Message.created_at.desc()).limit(50).all()
        formatted = [
            {
                "consignmentId": m.consignment_id,
                "senderEmail": m.sender_email,
                "message": m.message,
                "createdAt": m.created_at.isoformat(),
            }
            for m in messages
        ]
        return jsonify(formatted)
    except Exception as exc:
        return jsonify({"error": f"Failed to load messages: {exc}"}), 500
    finally:
        db.close()


if __name__ == "__main__":
    print(f"Vanguard Maritime API (Python + SQLite) running on http://localhost:{PORT}")
    app.run(host="0.0.0.0", port=PORT, debug=True)
=======
scheduler = BackgroundScheduler()
scheduler.add_job(process_daily_roi_payouts, "interval", hours=24, id="daily_roi_payout_job", replace_existing=True)
scheduler.start()


# ==========================================
# PYDANTIC REQUEST SCHEMAS
# ==========================================
class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    plan: Optional[str] = "GOLD"
    referral_code: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LeadRequest(BaseModel):
    full_name: str
    contact: str
    referral_code: Optional[str] = None


class SupportEmailRequest(BaseModel):
    sender_name: str
    sender_email: EmailStr
    subject: str
    message: str
    target_email: Optional[EmailStr] = SUPPORT_EMAIL


class SecurityCheckupRequest(BaseModel):
    email: Optional[EmailStr] = None
    uses_strong_password: bool = True
    has_2fa: bool = False
    withdrawal_pin_enabled: bool = False
    wallet_whitelist_enabled: bool = False


class InvestRequest(BaseModel):
    email: EmailStr
    plan_name: str
    amount: float


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str
    access_key: str


class AdminBalanceUpdateRequest(BaseModel):
    user_id: int
    wallet_balance: Optional[float] = None
    wallet_delta: Optional[float] = None
    total_profit_earned: Optional[float] = None
    referral_earnings: Optional[float] = None
    selected_plan: Optional[str] = None


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str
    reset_code: Optional[str] = None
    robot_challenge_id: Optional[str] = None
    robot_answer: Optional[str] = None
    referral_code: Optional[str] = None


class RequestResetCodeRequest(BaseModel):
    email: EmailStr
    robot_challenge_id: str
    robot_answer: str


# ==========================================
# JWT & ROBOT CHALLENGE HELPERS
# ==========================================
ROBOT_CHALLENGES: dict[str, dict] = {}
PASSWORD_RESET_CODES: dict[str, dict] = {}


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT token using HS256."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_admin_token(authorization: Optional[str] = Header(default=None)):
    """Validates Bearer JWT token and verifies role == 'admin'."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing admin Bearer token.")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("role") != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required.")
        return payload
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired admin token.")


def generate_robot_challenge() -> dict:
    """Creates a single-use arithmetic robot challenge that expires in 5 minutes."""
    a = secrets.randbelow(8) + 2
    b = secrets.randbelow(7) + 1
    challenge_id = secrets.token_urlsafe(12)
    ROBOT_CHALLENGES[challenge_id] = {
        "answer": str(a + b),
        "expires_at": time.time() + 300,
    }
    return {
        "challenge_id": challenge_id,
        "question": f"Robot Check: What is {a} + {b}?",
        "expires_in_seconds": 300,
    }


def verify_robot_challenge(challenge_id: Optional[str], answer: Optional[str]) -> None:
    """Verifies and consumes a robot challenge entry."""
    if not challenge_id or answer is None or not str(answer).strip():
        raise HTTPException(status_code=400, detail="Please complete the robot check first.")
    entry = ROBOT_CHALLENGES.get(challenge_id)
    if not entry or time.time() > entry["expires_at"]:
        ROBOT_CHALLENGES.pop(challenge_id, None)
        raise HTTPException(status_code=400, detail="Robot check expired. Please solve the new check.")
    if str(answer).strip() != entry["answer"]:
        raise HTTPException(status_code=400, detail="Robot check answer is incorrect. Try again.")
    ROBOT_CHALLENGES.pop(challenge_id, None)


# ==========================================
# PUBLIC & CLIENT API ROUTES
# ==========================================
@app.get("/", response_class=HTMLResponse)
def serve_home():
    """Serves index.html from the project directory."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    index_path = os.path.join(base_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h1>The House of Crypto_PuredgeTrade</h1><p>index.html not found.</p>")


@app.get("/api/live-market")
async def get_live_market():
    """Fetches live spot prices from CoinGecko with deterministic fallback pricing."""
    fallback = {
        "source": "fallback",
        "btc": {"price": 98450.00, "change_24h": 2.84},
        "eth": {"price": 3620.40, "change_24h": 3.12},
        "cro": {"price": 0.1850, "change_24h": 5.40},
        "sol": {"price": 218.75, "change_24h": 4.65},
    }
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                "https://api.coingecko.com/api/v3/simple/price",
                params={
                    "ids": "bitcoin,ethereum,crypto-com-chain,solana",
                    "vs_currencies": "usd",
                    "include_24hr_change": "true",
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "source": "coingecko",
                    "btc": {
                        "price": data.get("bitcoin", {}).get("usd", fallback["btc"]["price"]),
                        "change_24h": data.get("bitcoin", {}).get("usd_24h_change", fallback["btc"]["change_24h"]),
                    },
                    "eth": {
                        "price": data.get("ethereum", {}).get("usd", fallback["eth"]["price"]),
                        "change_24h": data.get("ethereum", {}).get("usd_24h_change", fallback["eth"]["change_24h"]),
                    },
                    "cro": {
                        "price": data.get("crypto-com-chain", {}).get("usd", fallback["cro"]["price"]),
                        "change_24h": data.get("crypto-com-chain", {}).get("usd_24h_change", fallback["cro"]["change_24h"]),
                    },
                    "sol": {
                        "price": data.get("solana", {}).get("usd", fallback["sol"]["price"]),
                        "change_24h": data.get("solana", {}).get("usd_24h_change", fallback["sol"]["change_24h"]),
                    },
                }
    except Exception:
        pass
    return fallback


@app.post("/api/security/checkup")
def run_security_checkup(payload: Optional[SecurityCheckupRequest] = None, db: Session = Depends(get_db)):
    """Scores account security posture out of 100 and returns prioritized hardening advice."""
    data = payload or SecurityCheckupRequest()
    checks = [
        {
            "id": "tls_encryption",
            "label": "TLS 1.3 & Encrypted API Transport",
            "passed": True,
            "points": 25,
            "detail": "Active encrypted session & CORS policy enabled.",
        },
        {
            "id": "strong_password",
            "label": "Strong Credential Hygiene",
            "passed": bool(data.uses_strong_password),
            "points": 20,
            "detail": "Use 12+ characters with mixed symbols and unique vault credentials.",
        },
        {
            "id": "two_factor_auth",
            "label": "Two-Factor Authentication (2FA)",
            "passed": bool(data.has_2fa),
            "points": 20,
            "detail": "Enable authenticator/email 2FA before high-value trades.",
        },
        {
            "id": "withdrawal_pin",
            "label": "Withdrawal PIN & Anti-Phishing Guard",
            "passed": bool(data.withdrawal_pin_enabled),
            "points": 20,
            "detail": "Protects payout requests against unauthorized session actions.",
        },
        {
            "id": "wallet_whitelist",
            "label": "Crypto.com / BTC Wallet Whitelisting",
            "passed": bool(data.wallet_whitelist_enabled),
            "points": 15,
            "detail": "Restricts withdrawals to pre-approved BTC, ETH, CRO, and USDT addresses.",
        },
    ]

    score = sum(item["points"] for item in checks if item["passed"])
    if score >= 85:
        grade, status_label = "A+", "Fortress Protected"
    elif score >= 65:
        grade, status_label = "B", "Good — Action Recommended"
    else:
        grade, status_label = "C", "Needs Security Hardening"

    account_found = False
    if data.email:
        account_found = db.query(User).filter(User.email == str(data.email).strip().lower()).first() is not None

    recommendations = [item["detail"] for item in checks if not item["passed"]]
    if not recommendations:
        recommendations.append("All security checkup controls passed. Keep 2FA and domain bookmarks verified.")

    return {
        "status": "success",
        "score": score,
        "max_score": 100,
        "grade": grade,
        "posture": status_label,
        "account_verified": account_found,
        "checks": checks,
        "recommendations": recommendations,
        "support_desk": {
            "whatsapp": "+1 7623540698",
            "email": SUPPORT_EMAIL,
        },
    }


@app.post("/api/register")
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Registers a new investor account, assigns a referral code, and validates optional referrer."""
    email_key = str(payload.email).strip().lower()
    if db.query(User).filter(User.email == email_key).first():
        raise HTTPException(status_code=400, detail="Email already registered.")

    plan_key = (payload.plan or "GOLD").upper()
    if plan_key not in PLANS_CONFIG:
        plan_key = "GOLD"

    referred_by_code = None
    if payload.referral_code and payload.referral_code.strip():
        candidate_ref = payload.referral_code.strip().upper()
        referrer = db.query(User).filter(User.referral_code == candidate_ref).first()
        if referrer:
            referred_by_code = candidate_ref

    new_user = User(
        full_name=payload.full_name.strip(),
        email=email_key,
        hashed_password=pwd_context.hash(payload.password),
        referral_code=generate_unique_referral_code(db, payload.full_name),
        referred_by=referred_by_code,
        selected_plan=plan_key,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token({"sub": new_user.email, "role": "user", "user_id": new_user.id})
    return {
        "status": "success",
        "access_token": token,
        "user": {
            "id": new_user.id,
            "full_name": new_user.full_name,
            "email": new_user.email,
            "selected_plan": new_user.selected_plan,
            "wallet_balance": round(new_user.wallet_balance or 0.0, 2),
            "total_profit_earned": round(new_user.total_profit_earned or 0.0, 2),
            "referral_code": new_user.referral_code,
            "referred_by": new_user.referred_by,
            "referral_earnings": round(new_user.referral_earnings or 0.0, 2),
        },
    }


@app.post("/api/login")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticates a client using email and password."""
    email_key = str(payload.email).strip().lower()
    user = db.query(User).filter(User.email == email_key).first()
    if not user or not pwd_context.verify(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    if not user.referral_code:
        user.referral_code = generate_unique_referral_code(db, user.full_name)
        db.commit()
        db.refresh(user)

    token = create_access_token({"sub": user.email, "role": "user", "user_id": user.id})
    return {
        "status": "success",
        "access_token": token,
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "selected_plan": user.selected_plan,
            "wallet_balance": round(user.wallet_balance or 0.0, 2),
            "total_profit_earned": round(user.total_profit_earned or 0.0, 2),
            "referral_code": user.referral_code,
            "referred_by": user.referred_by,
            "referral_earnings": round(user.referral_earnings or 0.0, 2),
        },
    }


@app.post("/api/leads")
def create_lead(payload: LeadRequest, db: Session = Depends(get_db)):
    """Saves a quick client lead inquiry."""
    lead = LeadInquiry(
        full_name=payload.full_name.strip(),
        contact=payload.contact.strip(),
        referral_code_used=payload.referral_code.strip().upper() if payload.referral_code else None,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return {"status": "success", "lead_id": lead.id, "message": "Inquiry recorded."}


@app.post("/api/support/email")
def submit_support_email(payload: SupportEmailRequest, db: Session = Depends(get_db)):
    """Routes a client support email message to SUPPORT_EMAIL and stores it for the Admin Panel inbox."""
    routed_to = str(payload.target_email or SUPPORT_EMAIL).strip().lower()
    record = SupportEmailMessage(
        sender_name=payload.sender_name.strip(),
        sender_email=str(payload.sender_email).strip().lower(),
        target_email=routed_to,
        subject=payload.subject.strip(),
        message=payload.message.strip(),
        status="NEW",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "status": "success",
        "ticket_id": record.id,
        "target_email": routed_to,
        "message": f"Your email (#{record.id}) has been sent to {routed_to} and delivered to our Admin Panel.",
    }


@app.post("/api/invest")
def create_investment(payload: InvestRequest, db: Session = Depends(get_db)):
    """Creates an active investment contract and credits a 5% referral bonus to the referrer if present."""
    plan_key = payload.plan_name.upper()
    if plan_key not in PLANS_CONFIG:
        raise HTTPException(status_code=400, detail="Invalid investment plan selected.")

    plan = PLANS_CONFIG[plan_key]
    if not (plan["min"] <= payload.amount <= plan["max"]):
        raise HTTPException(
            status_code=400,
            detail=f"{plan_key} requires an investment between ${plan['min']} and ${plan['max']}.",
        )

    email_key = str(payload.email).strip().lower()
    user = db.query(User).filter(User.email == email_key).first()
    if not user:
        raise HTTPException(status_code=404, detail="Investor account not found.")

    inv = Investment(
        user_id=user.id,
        plan_name=plan_key,
        principal_amount=payload.amount,
        daily_roi_percent=plan["daily_percent"],
        total_days=plan["days"],
    )
    db.add(inv)

    bonus_credited = 0.0
    if user.referred_by:
        referrer = db.query(User).filter(User.referral_code == user.referred_by).first()
        if referrer:
            bonus_credited = round(payload.amount * 0.05, 2)
            referrer.referral_earnings = round((referrer.referral_earnings or 0.0) + bonus_credited, 2)
            referrer.wallet_balance = round((referrer.wallet_balance or 0.0) + bonus_credited, 2)

    db.commit()
    db.refresh(inv)

    daily_return = payload.amount * (plan["daily_percent"] / 100.0)
    total_return = payload.amount + (daily_return * plan["days"])

    return {
        "status": "active",
        "investment_id": inv.id,
        "plan": plan_key,
        "principal": payload.amount,
        "daily_roi_usd": round(daily_return, 2),
        "projected_total_payout_usd": round(total_return, 2),
        "referral_bonus_credited_usd": bonus_credited,
    }


@app.get("/api/auth/robot-check")
def get_robot_check():
    """Returns a fresh robot check challenge for password recovery."""
    return generate_robot_challenge()


@app.post("/api/auth/request-reset-code")
def request_password_reset_code(payload: RequestResetCodeRequest, db: Session = Depends(get_db)):
    """Verifies robot check and generates a 6-digit password reset code valid for 10 minutes."""
    verify_robot_challenge(payload.robot_challenge_id, payload.robot_answer)

    email_key = str(payload.email).strip().lower()
    user = db.query(User).filter(User.email == email_key).first()
    if not user:
        raise HTTPException(status_code=404, detail="No investor account found with that email address.")

    reset_code = f"{secrets.randbelow(900000) + 100000}"
    PASSWORD_RESET_CODES[email_key] = {
        "code": reset_code,
        "expires_at": time.time() + 600,
    }

    return {
        "status": "success",
        "message": "Robot check passed! Use your new 6-digit code below to set your new password.",
        "reset_code": reset_code,
        "expires_in_seconds": 600,
    }


@app.post("/api/auth/reset-password")
def reset_client_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Updates a client's password after verifying the robot check and 6-digit reset code, then returns a session token."""
    if len(payload.new_password or "") < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters long.")

    verify_robot_challenge(payload.robot_challenge_id, payload.robot_answer)

    email_key = str(payload.email).strip().lower()
    user = db.query(User).filter(User.email == email_key).first()
    if not user:
        raise HTTPException(status_code=404, detail="No investor account found with that email address.")

    if not payload.reset_code or not payload.reset_code.strip():
        raise HTTPException(status_code=400, detail="Please enter your 6-digit password reset code.")

    code_entry = PASSWORD_RESET_CODES.get(email_key)
    if (
        not code_entry
        or time.time() > code_entry["expires_at"]
        or code_entry["code"] != payload.reset_code.strip()
    ):
        raise HTTPException(status_code=400, detail="Invalid or expired password reset code.")

    if payload.referral_code and payload.referral_code.strip():
        provided_code = payload.referral_code.strip().upper()
        if user.referral_code and provided_code != user.referral_code.upper():
            raise HTTPException(status_code=400, detail="Referral code does not match this account.")

    user.hashed_password = pwd_context.hash(payload.new_password)
    db.commit()
    PASSWORD_RESET_CODES.pop(email_key, None)

    login_token = create_access_token({"sub": user.email, "role": "user", "user_id": user.id})
    return {
        "status": "success",
        "message": f"Password updated for {user.email}. You are ready to log in.",
        "access_token": login_token,
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "selected_plan": user.selected_plan,
            "wallet_balance": round(user.wallet_balance or 0.0, 2),
            "total_profit_earned": round(user.total_profit_earned or 0.0, 2),
            "referral_code": user.referral_code,
            "referral_earnings": round(user.referral_earnings or 0.0, 2),
        },
    }


# ==========================================
# GATED ADMIN PANEL & ADMIN API ROUTES
# ==========================================
@app.get("/admin", response_class=HTMLResponse)
def serve_admin_panel(gate: Optional[str] = None):
    """Serves the Admin Control Panel only when ?gate= matches ADMIN_GATE_TOKEN."""
    if gate != ADMIN_GATE_TOKEN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Big Admin Control Panel | The House of Crypto_PuredgeTrade</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" />
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen font-sans">
  <div id="adminLoginScreen" class="min-h-screen flex items-center justify-center p-4">
    <div class="w-full max-w-md bg-slate-900 border border-amber-400/30 rounded-3xl p-8 shadow-2xl">
      <div class="flex items-center gap-3 mb-6">
        <div class="w-12 h-12 rounded-2xl bg-amber-400/15 border border-amber-400/40 flex items-center justify-center text-amber-400 text-xl">
          <i class="fa-solid fa-crown"></i>
        </div>
        <div>
          <span class="text-[10px] font-extrabold uppercase tracking-widest text-amber-400">Master Control Room</span>
          <h1 class="text-xl font-extrabold text-white">Big Giant Admin Panel</h1>
        </div>
      </div>
      <form onsubmit="handleAdminLogin(event)" class="space-y-4">
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">Admin Email</label>
          <input id="admEmail" type="email" required value="admin@houseofcryptopuredge.com" class="w-full px-4 py-3 rounded-xl bg-slate-950 border border-slate-700 text-sm text-white focus:border-amber-400 focus:outline-none" />
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">Admin Password</label>
          <input id="admPassword" type="password" required placeholder="Enter admin password" class="w-full px-4 py-3 rounded-xl bg-slate-950 border border-slate-700 text-sm text-white focus:border-amber-400 focus:outline-none" />
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-300 mb-1">Master Access Key</label>
          <input id="admKey" type="password" required placeholder="HOC-ADMIN-KEY-2026" class="w-full px-4 py-3 rounded-xl bg-slate-950 border border-slate-700 text-sm text-white focus:border-amber-400 focus:outline-none" />
        </div>
        <button type="submit" class="w-full py-3.5 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 font-extrabold text-sm transition">
          Unlock Admin Control Panel
        </button>
      </form>
      <p id="admError" class="text-rose-400 text-xs mt-3 hidden"></p>
      <div class="mt-5 pt-4 border-t border-slate-800 text-xs text-slate-400 flex justify-between">
        <a href="/" class="hover:text-amber-300">← Back to Website</a>
        <span>WhatsApp: +1 7623540698</span>
      </div>
    </div>
  </div>

  <div id="adminDashboard" class="hidden max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
    <div class="flex flex-wrap items-center justify-between gap-4 bg-slate-900 border border-amber-400/25 rounded-3xl p-6">
      <div>
        <span class="text-[11px] font-extrabold uppercase tracking-widest text-amber-400">The House of Crypto_PuredgeTrade • Full Control</span>
        <h1 class="text-2xl sm:text-3xl font-extrabold text-white mt-0.5">Command &amp; Balance Control Center</h1>
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <button type="button" onclick="runPayoutCycle()" class="px-5 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs uppercase tracking-wider transition">
          <i class="fa-solid fa-play mr-1"></i> Run 24h ROI Payout Now
        </button>
        <button type="button" onclick="refreshAdminData()" class="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs uppercase tracking-wider transition">
          <i class="fa-solid fa-rotate mr-1"></i> Refresh
        </button>
        <button type="button" onclick="logoutAdmin()" class="px-4 py-2.5 rounded-xl bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-500/30 font-bold text-xs uppercase tracking-wider transition">
          Lock Panel
        </button>
      </div>
    </div>

    <div id="kpiGrid" class="grid grid-cols-2 lg:grid-cols-5 gap-4"></div>

    <div class="bg-slate-900 border border-slate-800 rounded-3xl p-6">
      <h2 class="text-lg font-extrabold text-amber-400 mb-4"><i class="fa-solid fa-wallet mr-2"></i>Direct Client Balance, Profit &amp; Referral Controller</h2>
      <form onsubmit="saveUserBalance(event)" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
        <select id="editUserId" required class="px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white"></select>
        <input id="editWallet" type="number" step="0.01" placeholder="Set Wallet ($)" class="px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white" />
        <input id="editDelta" type="number" step="0.01" placeholder="Add/Sub (+/- $)" class="px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white" />
        <input id="editProfit" type="number" step="0.01" placeholder="Set Profit ($)" class="px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white" />
        <select id="editPlan" class="px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white">
          <option value="">Keep Plan</option>
          <option value="STARTER">STARTER</option>
          <option value="SILVER">SILVER</option>
          <option value="GOLD">GOLD</option>
          <option value="PLATINUM">PLATINUM</option>
        </select>
        <button type="submit" class="px-4 py-2.5 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 font-extrabold text-xs uppercase">
          Apply Update
        </button>
      </form>
      <p id="adminStatusBanner" class="text-xs text-emerald-400 mt-3 hidden"></p>
    </div>

    <div class="bg-slate-900 border border-slate-800 rounded-3xl p-6 overflow-x-auto">
      <h2 class="text-lg font-extrabold text-white mb-4"><i class="fa-solid fa-users text-amber-400 mr-2"></i>Registered Clients, Balances &amp; Referral Links</h2>
      <table class="w-full text-left text-xs">
        <thead class="text-slate-400 border-b border-slate-800 uppercase">
          <tr>
            <th class="py-3 pr-4">ID</th>
            <th class="py-3 pr-4">Client</th>
            <th class="py-3 pr-4">Plan</th>
            <th class="py-3 pr-4">Wallet Balance</th>
            <th class="py-3 pr-4">Total Profit</th>
            <th class="py-3 pr-4">Referral Code</th>
            <th class="py-3 pr-4">Referred By</th>
            <th class="py-3">Ref Bonus</th>
          </tr>
        </thead>
        <tbody id="usersTableBody" class="divide-y divide-slate-800/80"></tbody>
      </table>
    </div>

    <div class="bg-slate-900 border border-slate-800 rounded-3xl p-6 overflow-x-auto">
      <h2 class="text-lg font-extrabold text-white mb-4"><i class="fa-solid fa-chart-line text-emerald-400 mr-2"></i>Active &amp; Completed Investment Contracts</h2>
      <table class="w-full text-left text-xs">
        <thead class="text-slate-400 border-b border-slate-800 uppercase">
          <tr>
            <th class="py-3 pr-4">ID</th>
            <th class="py-3 pr-4">User ID</th>
            <th class="py-3 pr-4">Plan</th>
            <th class="py-3 pr-4">Principal</th>
            <th class="py-3 pr-4">Daily ROI</th>
            <th class="py-3 pr-4">Progress</th>
            <th class="py-3">Status</th>
          </tr>
        </thead>
        <tbody id="investmentsTableBody" class="divide-y divide-slate-800/80"></tbody>
      </table>
    </div>

    <div class="bg-slate-900 border border-amber-400/25 rounded-3xl p-6 overflow-x-auto">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
        <h2 class="text-lg font-extrabold text-amber-400"><i class="fa-solid fa-envelope-open-text mr-2"></i>Customer Service Inbox (support@houseofcryptopuredge.com)</h2>
        <span class="text-xs text-slate-400">Direct messages submitted from website customer service</span>
      </div>
      <table class="w-full text-left text-xs">
        <thead class="text-slate-400 border-b border-slate-800 uppercase">
          <tr>
            <th class="py-3 pr-4">Ticket</th>
            <th class="py-3 pr-4">Client</th>
            <th class="py-3 pr-4">Subject &amp; Message</th>
            <th class="py-3 pr-4">Routed To</th>
            <th class="py-3 pr-4">Status</th>
            <th class="py-3">Action</th>
          </tr>
        </thead>
        <tbody id="supportEmailsBody" class="divide-y divide-slate-800/80"></tbody>
      </table>
    </div>
  </div>

  <script>
    let adminToken = sessionStorage.getItem('hoc_admin_token') || '';
    if (adminToken) { showDashboard(); }

    async function handleAdminLogin(e) {
      e.preventDefault();
      const errEl = document.getElementById('admError');
      errEl.classList.add('hidden');
      try {
        const res = await fetch('/api/admin/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email: document.getElementById('admEmail').value,
            password: document.getElementById('admPassword').value,
            access_key: document.getElementById('admKey').value
          })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Authentication failed');
        adminToken = data.access_token;
        sessionStorage.setItem('hoc_admin_token', adminToken);
        showDashboard();
      } catch (err) {
        errEl.textContent = err.message;
        errEl.classList.remove('hidden');
      }
    }

    function showDashboard() {
      document.getElementById('adminLoginScreen').classList.add('hidden');
      document.getElementById('adminDashboard').classList.remove('hidden');
      refreshAdminData();
    }

    function logoutAdmin() {
      sessionStorage.removeItem('hoc_admin_token');
      adminToken = '';
      location.reload();
    }

    function notifyAdmin(msg) {
      const el = document.getElementById('adminStatusBanner');
      el.textContent = msg;
      el.classList.remove('hidden');
    }

    async function refreshAdminData() {
      const headers = { 'Authorization': `Bearer ${adminToken}` };
      const [ovRes, uRes, iRes, eRes] = await Promise.all([
        fetch('/api/admin/overview', { headers }),
        fetch('/api/admin/users', { headers }),
        fetch('/api/admin/investments', { headers }),
        fetch('/api/admin/support-emails', { headers })
      ]);
      if (ovRes.status === 401 || uRes.status === 401) { logoutAdmin(); return; }
      const ov = await ovRes.json();
      const users = await uRes.json();
      const investments = await iRes.json();
      const emails = eRes.ok ? await eRes.json() : [];

      document.getElementById('kpiGrid').innerHTML = `
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4"><span class="text-[10px] text-slate-400 uppercase">Total Clients</span><div class="text-2xl font-extrabold text-white mt-1">${ov.total_users}</div></div>
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4"><span class="text-[10px] text-slate-400 uppercase">Wallet Balances</span><div class="text-2xl font-extrabold text-amber-400 mt-1">$${Number(ov.total_wallet_balance).toLocaleString()}</div></div>
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4"><span class="text-[10px] text-slate-400 uppercase">Principal Locked</span><div class="text-2xl font-extrabold text-sky-400 mt-1">$${Number(ov.total_principal_invested).toLocaleString()}</div></div>
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4"><span class="text-[10px] text-slate-400 uppercase">Profits Paid</span><div class="text-2xl font-extrabold text-emerald-400 mt-1">$${Number(ov.total_profit_distributed).toLocaleString()}</div></div>
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4"><span class="text-[10px] text-slate-400 uppercase">Support Emails</span><div class="text-2xl font-extrabold text-purple-400 mt-1">${ov.total_support_emails ?? emails.length}</div></div>
      `;

      const select = document.getElementById('editUserId');
      select.innerHTML = users.map(u => `<option value="${u.id}">#${u.id} ${u.full_name} (${u.email})</option>`).join('');

      document.getElementById('usersTableBody').innerHTML = users.map(u => `
        <tr>
          <td class="py-3 pr-4 font-bold text-slate-400">#${u.id}</td>
          <td class="py-3 pr-4"><div class="font-bold text-white">${u.full_name}</div><div class="text-slate-400">${u.email}</div></td>
          <td class="py-3 pr-4"><span class="px-2 py-0.5 rounded bg-amber-400/15 text-amber-300 font-bold">${u.selected_plan}</span></td>
          <td class="py-3 pr-4 font-extrabold text-emerald-400">$${Number(u.wallet_balance).toLocaleString()}</td>
          <td class="py-3 pr-4 font-bold text-white">$${Number(u.total_profit_earned).toLocaleString()}</td>
          <td class="py-3 pr-4 font-mono text-sky-300">${u.referral_code || '-'}</td>
          <td class="py-3 pr-4 text-slate-300">${u.referred_by || '-'}</td>
          <td class="py-3 font-bold text-amber-300">$${Number(u.referral_earnings || 0).toLocaleString()}</td>
        </tr>
      `).join('');

      document.getElementById('investmentsTableBody').innerHTML = investments.map(inv => `
        <tr>
          <td class="py-3 pr-4 font-bold text-slate-400">#${inv.id}</td>
          <td class="py-3 pr-4 text-slate-300">User #${inv.user_id}</td>
          <td class="py-3 pr-4 font-bold text-amber-300">${inv.plan_name}</td>
          <td class="py-3 pr-4 font-extrabold text-white">$${Number(inv.principal_amount).toLocaleString()}</td>
          <td class="py-3 pr-4 text-emerald-400">${inv.daily_roi_percent}% / day</td>
          <td class="py-3 pr-4 text-slate-300">${inv.days_paid} / ${inv.total_days} days</td>
          <td class="py-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${inv.status === 'ACTIVE' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-slate-700 text-slate-200'}">${inv.status}</span></td>
        </tr>
      `).join('');

      document.getElementById('supportEmailsBody').innerHTML = emails.length ? emails.map(em => `
        <tr>
          <td class="py-3 pr-4 font-bold text-slate-400">#${em.id}</td>
          <td class="py-3 pr-4"><div class="font-bold text-white">${em.sender_name}</div><div class="text-sky-300">${em.sender_email}</div></td>
          <td class="py-3 pr-4"><div class="font-bold text-amber-300">${em.subject}</div><div class="text-slate-300 max-w-md">${em.message}</div></td>
          <td class="py-3 pr-4 text-slate-300">${em.target_email}</td>
          <td class="py-3 pr-4"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${em.status === 'RESOLVED' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-amber-500/20 text-amber-300'}">${em.status}</span></td>
          <td class="py-3">
            ${em.status !== 'RESOLVED' ? `<button type="button" onclick="markEmailResolved(${em.id})" class="px-2.5 py-1 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-[10px] uppercase">Resolve</button>` : `<span class="text-emerald-400 font-bold">Done</span>`}
          </td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="py-4 text-slate-400 text-center">No customer service emails yet.</td></tr>`;
    }

    async function saveUserBalance(e) {
      e.preventDefault();
      const userId = Number(document.getElementById('editUserId').value);
      const walletVal = document.getElementById('editWallet').value;
      const deltaVal = document.getElementById('editDelta').value;
      const profitVal = document.getElementById('editProfit').value;
      const planVal = document.getElementById('editPlan').value;

      const body = { user_id: userId };
      if (walletVal !== '') body.wallet_balance = Number(walletVal);
      if (deltaVal !== '') body.wallet_delta = Number(deltaVal);
      if (profitVal !== '') body.total_profit_earned = Number(profitVal);
      if (planVal !== '') body.selected_plan = planVal;

      const res = await fetch('/api/admin/users/balance', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${adminToken}`
        },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      if (!res.ok) {
        notifyAdmin(data.detail || 'Failed to update client account.');
        return;
      }
      document.getElementById('editWallet').value = '';
      document.getElementById('editDelta').value = '';
      document.getElementById('editProfit').value = '';
      notifyAdmin(data.message || 'Client account updated.');
      refreshAdminData();
    }

    async function markEmailResolved(ticketId) {
      const res = await fetch(`/api/admin/support-emails/${ticketId}/resolve`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${adminToken}` }
      });
      const data = await res.json();
      notifyAdmin(data.message || `Ticket #${ticketId} marked resolved.`);
      refreshAdminData();
    }

    async function runPayoutCycle() {
      const res = await fetch('/api/admin/payouts/run', {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${adminToken}` }
      });
      const data = await res.json();
      notifyAdmin(data.message || '24h ROI payout cycle executed.');
      refreshAdminData();
    }
  </script>
</body>
</html>"""


@app.post("/api/admin/login")
def admin_login(payload: AdminLoginRequest):
    """Authenticates admin email, password, and master access key and returns an admin JWT."""
    if (
        payload.email.lower() != ADMIN_EMAIL.lower()
        or payload.password != ADMIN_PASSWORD
        or payload.access_key != ADMIN_ACCESS_KEY
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin email, password, or master access key.",
        )
    token = create_access_token({"sub": ADMIN_EMAIL, "role": "admin"})
    return {
        "status": "success",
        "message": "Admin authenticated for The House of Crypto_PuredgeTrade.",
        "access_token": token,
        "admin_panel_url": f"/admin?gate={ADMIN_GATE_TOKEN}",
    }


@app.get("/api/admin/overview")
def admin_overview(_admin=Depends(verify_admin_token), db: Session = Depends(get_db)):
    """Returns platform-wide KPI totals across clients, investments, leads, and support emails."""
    users = db.query(User).all()
    investments = db.query(Investment).all()
    leads_count = db.query(LeadInquiry).count()
    support_emails_count = db.query(SupportEmailMessage).count()
    return {
        "total_users": len(users),
        "total_investments": len(investments),
        "total_leads": leads_count,
        "total_support_emails": support_emails_count,
        "total_wallet_balance": round(sum(u.wallet_balance or 0.0 for u in users), 2),
        "total_profit_distributed": round(sum(u.total_profit_earned or 0.0 for u in users), 2),
        "total_referral_earnings": round(sum(u.referral_earnings or 0.0 for u in users), 2),
        "total_principal_invested": round(sum(i.principal_amount or 0.0 for i in investments), 2),
    }


@app.get("/api/admin/support-emails")
def admin_list_support_emails(_admin=Depends(verify_admin_token), db: Session = Depends(get_db)):
    """Lists all incoming customer service messages ordered newest-first."""
    messages = db.query(SupportEmailMessage).order_by(SupportEmailMessage.id.desc()).all()
    return [
        {
            "id": m.id,
            "sender_name": m.sender_name,
            "sender_email": m.sender_email,
            "target_email": m.target_email,
            "subject": m.subject,
            "message": m.message,
            "status": m.status,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in messages
    ]


@app.post("/api/admin/support-emails/{ticket_id}/resolve")
def admin_resolve_support_email(ticket_id: int, _admin=Depends(verify_admin_token), db: Session = Depends(get_db)):
    """Marks a customer service ticket as RESOLVED."""
    msg = db.query(SupportEmailMessage).filter(SupportEmailMessage.id == ticket_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Support email ticket not found.")
    msg.status = "RESOLVED"
    db.commit()
    return {"status": "success", "message": f"Support ticket #{ticket_id} marked as RESOLVED."}


@app.get("/api/admin/users")
def admin_list_users(_admin=Depends(verify_admin_token), db: Session = Depends(get_db)):
    """Lists all registered clients with balances, profits, and referral metadata."""
    users = db.query(User).order_by(User.id.asc()).all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "selected_plan": u.selected_plan,
            "wallet_balance": round(u.wallet_balance or 0.0, 2),
            "total_profit_earned": round(u.total_profit_earned or 0.0, 2),
            "referral_code": u.referral_code,
            "referred_by": u.referred_by,
            "referral_earnings": round(u.referral_earnings or 0.0, 2),
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]


@app.get("/api/admin/investments")
def admin_list_investments(_admin=Depends(verify_admin_token), db: Session = Depends(get_db)):
    """Lists all investment contracts ordered newest-first."""
    investments = db.query(Investment).order_by(Investment.id.desc()).all()
    return [
        {
            "id": inv.id,
            "user_id": inv.user_id,
            "plan_name": inv.plan_name,
            "principal_amount": round(inv.principal_amount or 0.0, 2),
            "daily_roi_percent": inv.daily_roi_percent,
            "total_days": inv.total_days,
            "days_paid": inv.days_paid,
            "status": inv.status,
            "created_at": inv.created_at.isoformat() if inv.created_at else None,
        }
        for inv in investments
    ]


@app.post("/api/admin/users/balance")
def admin_update_user_balance(
    payload: AdminBalanceUpdateRequest,
    _admin=Depends(verify_admin_token),
    db: Session = Depends(get_db),
):
    """Updates a client's wallet balance, delta adjustment, profit total, referral earnings, or plan tier."""
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Client not found.")

    if payload.wallet_balance is not None:
        user.wallet_balance = round(payload.wallet_balance, 2)
    if payload.wallet_delta is not None:
        user.wallet_balance = round((user.wallet_balance or 0.0) + payload.wallet_delta, 2)
    if payload.total_profit_earned is not None:
        user.total_profit_earned = round(payload.total_profit_earned, 2)
    if payload.referral_earnings is not None:
        user.referral_earnings = round(payload.referral_earnings, 2)
    if payload.selected_plan:
        user.selected_plan = payload.selected_plan.upper()

    db.commit()
    db.refresh(user)
    return {
        "status": "success",
        "message": f"Updated {user.full_name} (#{user.id}) — Wallet: ${user.wallet_balance:,.2f}",
        "user": {
            "id": user.id,
            "wallet_balance": user.wallet_balance,
            "total_profit_earned": user.total_profit_earned,
            "referral_earnings": user.referral_earnings,
            "selected_plan": user.selected_plan,
        },
    }


@app.post("/api/admin/payouts/run")
def admin_trigger_payouts(_admin=Depends(verify_admin_token)):
    """Manually executes a 24-hour ROI payout pass across active investment contracts."""
    process_daily_roi_payouts()
    return {"status": "success", "message": "24-hour ROI payout cycle executed across active contracts."}
>>>>>>> 8a73d7c1e3d111ee1ecd2a822039560eada2307a
