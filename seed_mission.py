import os
from datetime import datetime, timedelta, timezone
from functools import wraps
from urllib.parse import quote_plus

import jwt
from asgiref.wsgi import WsgiToAsgi
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from werkzeug.security import check_password_hash, generate_password_hash

# Load environment variables from .env if present
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SQLITE_PATH = os.path.join(BASE_DIR, "vanguard.db")


def resolve_database_url() -> str:
    """Resolve DATABASE_URL from environment or fall back to local SQLite."""
    raw_url = (os.getenv("DATABASE_URL") or "").strip()
    if not raw_url:
        sqlite_file = os.getenv("SQLITE_PATH", DEFAULT_SQLITE_PATH)
        return f"sqlite:///{sqlite_file}"

    # Normalize legacy postgres:// scheme for SQLAlchemy
    if raw_url.startswith("postgres://"):
        raw_url = raw_url.replace("postgres://", "postgresql://", 1)

    # Support optional separate DB credentials if provided
    db_user = (os.getenv("DB_USER") or "").strip()
    db_pass = os.getenv("DB_PASSWORD")
    if db_user and db_pass is not None and "://" in raw_url and "@" not in raw_url.split("://", 1)[1]:
        scheme, rest = raw_url.split("://", 1)
        raw_url = f"{scheme}://{quote_plus(db_user)}:{quote_plus(db_pass)}@{rest}"

    return raw_url


DATABASE_URL = resolve_database_url()
PORT = int(os.getenv("PORT", "3000"))
JWT_SECRET = os.getenv("JWT_SECRET", "vanguard_super_secret_key_change_me_2026")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "AdminPassword123")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite:///") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def utc_now() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Shipment(Base):
    """Maritime consignment and mission record."""

    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    waybill_id = Column(String(80), unique=True, nullable=False, index=True)
    pin_hash = Column(String(255), nullable=False)
    owner = Column(String(200), nullable=False)
    route = Column(String(300), nullable=False)
    total_days = Column(Integer, default=49, nullable=False)
    clearance_level = Column(String(80), default="MISSION CONFIDENTIAL", nullable=False)
    vessel_name = Column(String(120), default="MV VANGUARD SOVEREIGN", nullable=False)
    imo_number = Column(String(40), default="IMO-9842105", nullable=False)
    callsign = Column(String(32), default="5NVD8", nullable=False)
    passenger_count = Column(Integer, default=0, nullable=False)
    passenger_manifest = Column(String(1000), default="", nullable=False)
    customs_status = Column(String(80), default="RECLAMATION CONSIGNMENT CARGO", nullable=False)
    license_code = Column(String(80), default="", nullable=False)
    correspondent = Column(String(120), default="Vanguard Maritime Desk", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    events = relationship(
        "ShipmentEvent",
        back_populates="shipment",
        cascade="all, delete-orphan",
        order_by="ShipmentEvent.day.asc()",
    )


class ShipmentEvent(Base):
    """Telemetry checkpoint logged along a shipment's voyage."""

    __tablename__ = "shipment_events"
    __table_args__ = (UniqueConstraint("waybill_id", "day", name="uq_shipment_event_day"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    waybill_id = Column(
        String(80),
        ForeignKey("shipments.waybill_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    day = Column(Integer, nullable=False)
    date = Column(String(32), nullable=False)
    sector = Column(String(200), nullable=False)
    title = Column(String(200), nullable=False)
    text = Column(String(2000), nullable=False)
    lat = Column(String(40), default="", nullable=False)
    lon = Column(String(40), default="", nullable=False)
    knots = Column(Float, default=0.0, nullable=False)
    heading = Column(Integer, default=0, nullable=False)
    sea_state = Column(String(120), default="", nullable=False)
    status = Column(String(40), default="EN ROUTE", nullable=False)

    shipment = relationship("Shipment", back_populates="events")


class Message(Base):
    """Client dispatch / concierge inquiry associated with a consignment."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    consignment_id = Column(String(80), default="GENERAL", nullable=False)
    sender_email = Column(String(200), default="Not provided", nullable=False)
    message = Column(String(2000), nullable=False)
    created_at = Column(String(64), nullable=False)


def ensure_schema_columns() -> None:
    """Create tables and safely add any missing columns on existing SQLite/SQL tables."""
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)

    expected_shipment_cols = {
        "vessel_name": "VARCHAR(120) NOT NULL DEFAULT 'MV VANGUARD SOVEREIGN'",
        "imo_number": "VARCHAR(40) NOT NULL DEFAULT 'IMO-9842105'",
        "callsign": "VARCHAR(32) NOT NULL DEFAULT '5NVD8'",
        "passenger_count": "INTEGER NOT NULL DEFAULT 0",
        "passenger_manifest": "VARCHAR(1000) NOT NULL DEFAULT ''",
        "customs_status": "VARCHAR(80) NOT NULL DEFAULT 'RECLAMATION CONSIGNMENT CARGO'",
        "license_code": "VARCHAR(80) NOT NULL DEFAULT ''",
        "correspondent": "VARCHAR(120) NOT NULL DEFAULT 'Vanguard Maritime Desk'",
    }

    existing_shipment_cols = {col["name"] for col in inspector.get_columns("shipments")}
    with engine.begin() as conn:
        for col_name, col_def in expected_shipment_cols.items():
            if col_name not in existing_shipment_cols:
                conn.execute(text(f"ALTER TABLE shipments ADD COLUMN {col_name} {col_def}"))

    expected_event_cols = {
        "heading": "INTEGER NOT NULL DEFAULT 0",
        "sea_state": "VARCHAR(120) NOT NULL DEFAULT ''",
    }
    existing_event_cols = {col["name"] for col in inspector.get_columns("shipment_events")}
    with engine.begin() as conn:
        for col_name, col_def in expected_event_cols.items():
            if col_name not in existing_event_cols:
                conn.execute(text(f"ALTER TABLE shipment_events ADD COLUMN {col_name} {col_def}"))


ensure_schema_columns()


def ensure_default_mission() -> None:
    """Seed VGD-2026-SUD-LA (PIN 8842) automatically if missing so live deployments work out-of-the-box."""
    db = SessionLocal()
    try:
        if db.query(Shipment).filter_by(waybill_id="VGD-2026-SUD-LA").first():
            return

        mission = Shipment(
            waybill_id="VGD-2026-SUD-LA",
            pin_hash=generate_password_hash("8842"),
            owner="Mission Confidential — Reclamation Consignment Cargo",
            route="Port Sudan (Red Sea) → Suez Canal → Mediterranean → North Atlantic → Panama Canal → Port of Los Angeles, CA",
            total_days=49,
            clearance_level="MISSION CONFIDENTIAL",
            vessel_name="MV VANGUARD SOVEREIGN",
            imo_number="IMO-9842105",
            callsign="5NVD8",
            passenger_count=8,
            passenger_manifest="Mission Confidential Escort & Reclamation Consignment Cargo (8 authorized personnel + sealed reclamation consignment).",
            customs_status="RECLAMATION CONSIGNMENT CARGO • ACTIVE SEA TRANSIT",
            license_code="VGD-MC-RCC-2026-8842",
            correspondent="Vanguard Maritime Desk",
        )
        db.add(mission)
        db.commit()

        checkpoints = [
            (1, "2026-11-23", "Port Sudan — Red Sea Departure", "Departed Port Sudan into Red Sea Shipping Lane", "Past route leg: departed Port Sudan on Monday, Nov 23, 2026 and entered the Red Sea corridor northbound.", "19.6158", "37.2164", 15.8, 335, "Red Sea • Douglas 2 Smooth", "EN ROUTE"),
            (4, "2026-11-26", "Northern Red Sea Corridor", "Completed Red Sea Northbound Leg", "Past route leg: transited the central and northern Red Sea toward the Gulf of Suez.", "25.4200", "35.6800", 16.4, 330, "Red Sea • Douglas 3 Moderate Swell", "EN ROUTE"),
            (8, "2026-11-30", "Suez Canal & Eastern Mediterranean", "Cleared Red Sea & Suez into Mediterranean Sea", "Past route leg: passed through the Suez Canal into the Mediterranean Sea on a westbound course.", "31.2653", "32.3019", 16.5, 292, "Mediterranean Sea • Douglas 3 Moderate Swell", "EN ROUTE"),
            (14, "2026-12-06", "Strait of Gibraltar to Eastern North Atlantic", "Entered Open North Atlantic Ocean", "Past route leg: cleared the Strait of Gibraltar into the open North Atlantic Ocean.", "35.9600", "-5.6100", 16.8, 258, "North Atlantic Ocean • Douglas 4 Swell", "EN ROUTE"),
            (21, "2026-12-14", "Open North Atlantic Ocean (Day 21 of 49)", "At Sea — Day 21 Elapsed, 28 Days Remaining (Total Voyage: 49 Days)", "Current position on Monday, Dec 14, 2026: at sea in the North Atlantic Ocean (21 days elapsed from Nov 23, 2026; 28 days remaining in the 49-day voyage toward Los Angeles).", "26.8500", "-52.4000", 16.5, 252, "Open Ocean • Douglas 3 Moderate Swell", "EN ROUTE"),
            (31, "2026-12-24", "Western Atlantic / Caribbean Approach (Day 31 of 49)", "Upcoming Ocean Leg — Approaching Caribbean & Panama Corridor", "Upcoming route leg (10 days after Dec 14): continuing westward across open ocean toward the Panama corridor.", "14.5000", "-68.5000", 16.2, 248, "Open Ocean • Douglas 3 Moderate Swell", "EN ROUTE"),
            (42, "2027-01-04", "Eastern Pacific Ocean (3 Weeks from Today — Day 42 of 49)", "3 Weeks from Today (Jan 4, 2027) — Eastern Pacific Transit", "3-week mark from Dec 14, 2026 (Day 42 of 49 total days): transiting open Eastern Pacific waters with 7 days left in the 49-day voyage.", "18.2000", "-106.4000", 16.5, 318, "Pacific Ocean • Douglas 3 Moderate Swell", "EN ROUTE"),
            (49, "2027-01-11", "Port of Los Angeles Approach (Day 49 of 49)", "End of 49-Day Voyage Window — Los Angeles Approach", "Day 49 of 49 total days (Monday, Jan 11, 2027): final plotted leg at the end of the 49-day transit window.", "33.7405", "-118.2720", 16.0, 325, "Coastal Ocean • Douglas 2–3 Swell", "EN ROUTE"),
        ]
        for day, dt, sector, title, txt, lat, lon, knots, hdg, sea, status in checkpoints:
            db.add(ShipmentEvent(
                waybill_id="VGD-2026-SUD-LA",
                day=day,
                date=dt,
                sector=sector,
                title=title,
                text=txt,
                lat=lat,
                lon=lon,
                knots=knots,
                heading=hdg,
                sea_state=sea,
                status=status,
            ))
        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"Default mission seed skipped: {exc}")
    finally:
        db.close()


ensure_default_mission()

app = Flask(__name__, static_folder=BASE_DIR, static_url_path="")
CORS(app)
asgi_app = WsgiToAsgi(app)


def serialize_event(ev: ShipmentEvent) -> dict:
    """Serialize a ShipmentEvent model into JSON-ready dictionary."""
    return {
        "day": ev.day,
        "date": ev.date,
        "sector": ev.sector,
        "title": ev.title,
        "text": ev.text,
        "lat": ev.lat,
        "lon": ev.lon,
        "knots": ev.knots,
        "heading": ev.heading,
        "seaState": ev.sea_state,
        "status": ev.status,
    }


def serialize_shipment(s: Shipment, include_events: bool = True) -> dict:
    """Serialize a Shipment model into JSON-ready dictionary."""
    payload = {
        "waybillId": s.waybill_id,
        "owner": s.owner,
        "route": s.route,
        "totalDays": s.total_days,
        "clearanceLevel": s.clearance_level,
        "vesselName": s.vessel_name or "MV VANGUARD SOVEREIGN",
        "imoNumber": s.imo_number or "IMO-9842105",
        "callsign": s.callsign or "5NVD8",
        "passengerCount": s.passenger_count or 0,
        "passengerManifest": s.passenger_manifest or "",
        "customsStatus": s.customs_status or "RECLAMATION CONSIGNMENT CARGO",
        "licenseCode": s.license_code or "",
        "correspondent": s.correspondent or "Vanguard Maritime Desk",
    }
    if include_events:
        payload["events"] = [serialize_event(ev) for ev in s.events]
    return payload


def verify_admin_token(fn):
    """Decorator enforcing Bearer JWT authentication for operator endpoints."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Unauthorized: Missing token"}), 401

        token = auth_header.split(" ", 1)[1].strip()
        try:
            decoded = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            if decoded.get("role") != "admin":
                return jsonify({"error": "Unauthorized: Invalid role"}), 401
            request.admin = decoded
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Unauthorized: Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Unauthorized: Invalid token"}), 401

        return fn(*args, **kwargs)

    return wrapper


@app.get("/")
def serve_index():
    """Serve the client voyage tracking portal."""
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/admin.html")
def serve_admin():
    """Serve the Vanguard Command Desk."""
    return send_from_directory(BASE_DIR, "admin.html")


@app.post("/api/viewer/login")
def viewer_login():
    """Authenticate a client viewer with Tracking ID and PIN."""
    db = SessionLocal()
    try:
        data = request.get_json(silent=True) or {}
        waybill = str(data.get("waybill") or "").strip().upper()
        pin = str(data.get("pin") or "").strip()

        if not waybill or not pin:
            return jsonify({"error": "Tracking ID and Access PIN are required."}), 400

        shipment = db.query(Shipment).filter_by(waybill_id=waybill).first()
        if not shipment:
            return jsonify({"error": "Consignment not found. Check your Tracking ID."}), 404

        if not check_password_hash(shipment.pin_hash, pin):
            return jsonify({"error": "Invalid Access PIN."}), 401

        return jsonify(serialize_shipment(shipment, include_events=True))
    except Exception as exc:
        app.logger.error("Viewer login error: %s", exc)
        return jsonify({"error": "Internal server error"}), 500
    finally:
        db.close()


@app.post("/api/customer/message")
def customer_message():
    """Store a client concierge inquiry."""
    db = SessionLocal()
    try:
        data = request.get_json(silent=True) or {}
        message_text = str(data.get("message") or "").strip()
        if not message_text:
            return jsonify({"error": "Message content is required."}), 400

        consignment_id = str(data.get("consignmentId") or "GENERAL").strip().upper() or "GENERAL"
        sender_email = str(data.get("senderEmail") or "Not provided").strip() or "Not provided"
        created_at = utc_now().isoformat()

        msg = Message(
            consignment_id=consignment_id,
            sender_email=sender_email,
            message=message_text,
            created_at=created_at,
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)

        return jsonify({"success": True, "id": msg.id})
    except Exception as exc:
        db.rollback()
        app.logger.error("Customer message error: %s", exc)
        return jsonify({"error": "Failed to log dispatch message"}), 500
    finally:
        db.close()


@app.post("/api/admin/login")
def admin_login():
    """Authenticate an operator and issue a signed JWT token."""
    data = request.get_json(silent=True) or {}
    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "").strip()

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
@verify_admin_token
def list_shipments():
    """Return all registered shipments and their ordered checkpoints."""
    db = SessionLocal()
    try:
        shipments = db.query(Shipment).order_by(Shipment.id.desc()).all()
        return jsonify([serialize_shipment(s, include_events=True) for s in shipments])
    except Exception as exc:
        app.logger.error("Fetch shipments error: %s", exc)
        return jsonify({"error": "Failed to fetch shipments"}), 500
    finally:
        db.close()


@app.post("/api/admin/shipments")
@verify_admin_token
def create_shipment():
    """Create a new consignment and manifest record."""
    db = SessionLocal()
    try:
        data = request.get_json(silent=True) or {}
        waybill_id = str(data.get("waybillId") or "").strip().upper()
        pin = str(data.get("pin") or "").strip()
        owner = str(data.get("owner") or "").strip()
        route = str(data.get("route") or "").strip()

        if not waybill_id or not pin or not owner or not route:
            return jsonify({"error": "Tracking ID, PIN, Client, and Route are required."}), 400

        existing = db.query(Shipment).filter_by(waybill_id=waybill_id).first()
        if existing:
            return jsonify({"error": "A consignment with that Tracking ID already exists."}), 409

        try:
            total_days = int(data.get("totalDays") or 49)
        except (ValueError, TypeError):
            total_days = 49

        try:
            passenger_count = max(0, int(data.get("passengerCount") or 0))
        except (ValueError, TypeError):
            passenger_count = 0

        clearance_level = (
            str(data.get("clearanceLevel") or "MISSION CONFIDENTIAL").strip() or "MISSION CONFIDENTIAL"
        )
        vessel_name = (
            str(data.get("vesselName") or "MV VANGUARD SOVEREIGN").strip().upper() or "MV VANGUARD SOVEREIGN"
        )
        imo_number = str(data.get("imoNumber") or "IMO-9842105").strip().upper() or "IMO-9842105"
        callsign = str(data.get("callsign") or "5NVD8").strip().upper() or "5NVD8"
        passenger_manifest = str(data.get("passengerManifest") or "").strip()
        customs_status = (
            str(data.get("customsStatus") or "RECLAMATION CONSIGNMENT CARGO").strip()
            or "RECLAMATION CONSIGNMENT CARGO"
        )
        license_code = str(data.get("licenseCode") or "").strip()
        correspondent = (
            str(data.get("correspondent") or "Vanguard Maritime Desk").strip() or "Vanguard Maritime Desk"
        )

        shipment = Shipment(
            waybill_id=waybill_id,
            pin_hash=generate_password_hash(pin),
            owner=owner,
            route=route,
            total_days=total_days,
            clearance_level=clearance_level,
            vessel_name=vessel_name,
            imo_number=imo_number,
            callsign=callsign,
            passenger_count=passenger_count,
            passenger_manifest=passenger_manifest,
            customs_status=customs_status,
            license_code=license_code,
            correspondent=correspondent,
        )
        db.add(shipment)
        db.commit()

        return jsonify({"success": True, "waybillId": waybill_id})
    except Exception as exc:
        db.rollback()
        app.logger.error("Create shipment error: %s", exc)
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@app.put("/api/admin/shipments/<waybill_id>/terminal")
@verify_admin_token
def update_terminal_clearance(waybill_id: str):
    """Update vessel, passenger, license, correspondent, and customs status for a shipment."""
    db = SessionLocal()
    try:
        clean_id = str(waybill_id or "").strip().upper()
        shipment = db.query(Shipment).filter_by(waybill_id=clean_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404

        data = request.get_json(silent=True) or {}
        try:
            passenger_count = max(0, int(data.get("passengerCount") or 0))
        except (ValueError, TypeError):
            passenger_count = 0

        shipment.vessel_name = (
            str(data.get("vesselName") or shipment.vessel_name or "MV VANGUARD SOVEREIGN").strip().upper()
        )
        shipment.imo_number = (
            str(data.get("imoNumber") or shipment.imo_number or "IMO-9842105").strip().upper()
        )
        shipment.callsign = str(data.get("callsign") or shipment.callsign or "5NVD8").strip().upper()
        shipment.passenger_count = passenger_count
        shipment.passenger_manifest = str(data.get("passengerManifest") or "").strip()
        shipment.customs_status = (
            str(data.get("customsStatus") or "RECLAMATION CONSIGNMENT CARGO").strip()
            or "RECLAMATION CONSIGNMENT CARGO"
        )
        shipment.license_code = str(data.get("licenseCode") or "").strip()
        shipment.correspondent = (
            str(data.get("correspondent") or "Vanguard Maritime Desk").strip() or "Vanguard Maritime Desk"
        )
        shipment.clearance_level = (
            str(data.get("clearanceLevel") or "MISSION CONFIDENTIAL").strip() or "MISSION CONFIDENTIAL"
        )

        db.commit()
        return jsonify({"success": True, "waybillId": clean_id})
    except Exception as exc:
        db.rollback()
        app.logger.error("Update terminal clearance error: %s", exc)
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@app.post("/api/admin/shipments/<waybill_id>/events")
@verify_admin_token
def upsert_shipment_event(waybill_id: str):
    """Insert or update a telemetry checkpoint for a given shipment and day."""
    db = SessionLocal()
    try:
        clean_id = str(waybill_id or "").strip().upper()
        shipment = db.query(Shipment).filter_by(waybill_id=clean_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404

        data = request.get_json(silent=True) or {}
        try:
            day_num = int(data.get("day") or 0)
        except (ValueError, TypeError):
            day_num = 0

        date_str = str(data.get("date") or "").strip()
        sector = str(data.get("sector") or "").strip()
        title = str(data.get("title") or "").strip()
        text_notes = str(data.get("text") or "").strip()

        if day_num <= 0 or not date_str or not sector or not title or not text_notes:
            return jsonify({"error": "Day, Date, Sector, Headline, and Notes are required."}), 400

        lat = str(data.get("lat") or "").strip()
        lon = str(data.get("lon") or "").strip()
        try:
            knots = float(data.get("knots") or 0.0)
        except (ValueError, TypeError):
            knots = 0.0

        try:
            heading = int(data.get("heading") or 0) % 360
        except (ValueError, TypeError):
            heading = 0

        sea_state = str(data.get("seaState") or "").strip()
        status = str(data.get("status") or "EN ROUTE").strip().upper() or "EN ROUTE"

        existing_event = (
            db.query(ShipmentEvent).filter_by(waybill_id=clean_id, day=day_num).first()
        )
        if existing_event:
            existing_event.date = date_str
            existing_event.sector = sector
            existing_event.title = title
            existing_event.text = text_notes
            existing_event.lat = lat
            existing_event.lon = lon
            existing_event.knots = knots
            existing_event.heading = heading
            existing_event.sea_state = sea_state
            existing_event.status = status
        else:
            db.add(
                ShipmentEvent(
                    waybill_id=clean_id,
                    day=day_num,
                    date=date_str,
                    sector=sector,
                    title=title,
                    text=text_notes,
                    lat=lat,
                    lon=lon,
                    knots=knots,
                    heading=heading,
                    sea_state=sea_state,
                    status=status,
                )
            )

        db.commit()
        return jsonify({"success": True})
    except Exception as exc:
        db.rollback()
        app.logger.error("Upsert event error: %s", exc)
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@app.delete("/api/admin/shipments/<waybill_id>")
@verify_admin_token
def delete_shipment(waybill_id: str):
    """Revoke/delete a consignment and its associated telemetry checkpoints."""
    db = SessionLocal()
    try:
        clean_id = str(waybill_id or "").strip().upper()
        shipment = db.query(Shipment).filter_by(waybill_id=clean_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404

        db.delete(shipment)
        db.commit()
        return jsonify({"success": True})
    except Exception as exc:
        db.rollback()
        app.logger.error("Delete shipment error: %s", exc)
        return jsonify({"error": "Failed to delete shipment"}), 500
    finally:
        db.close()


@app.get("/api/admin/messages")
@verify_admin_token
def list_messages():
    """Return the most recent 50 client dispatch messages."""
    db = SessionLocal()
    try:
        rows = db.query(Message).order_by(Message.id.desc()).limit(50).all()
        return jsonify(
            [
                {
                    "consignmentId": m.consignment_id,
                    "senderEmail": m.sender_email,
                    "message": m.message,
                    "createdAt": m.created_at,
                }
                for m in rows
            ]
        )
    except Exception as exc:
        app.logger.error("Fetch messages error: %s", exc)
        return jsonify({"error": "Failed to load messages"}), 500
    finally:
        db.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)