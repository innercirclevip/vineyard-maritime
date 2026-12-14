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
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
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
    vessel_name = Column(String(120), default="MV VANGUARD SOVEREIGN", nullable=False)
    imo_number = Column(String(40), default="IMO-9842105", nullable=False)
    callsign = Column(String(32), default="5NVD8", nullable=False)
    passenger_count = Column(Integer, default=0, nullable=False)
    passenger_manifest = Column(String(1000), default="", nullable=False)
    customs_status = Column(String(80), default="PENDING INSPECTION", nullable=False)
    license_code = Column(String(80), default="", nullable=False)
    correspondent = Column(String(120), default="Vanguard Port Desk", nullable=False)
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
        "ALTER TABLE shipments ADD COLUMN vessel_name VARCHAR(120) NOT NULL DEFAULT 'MV VANGUARD SOVEREIGN'",
        "ALTER TABLE shipments ADD COLUMN imo_number VARCHAR(40) NOT NULL DEFAULT 'IMO-9842105'",
        "ALTER TABLE shipments ADD COLUMN callsign VARCHAR(32) NOT NULL DEFAULT '5NVD8'",
        "ALTER TABLE shipments ADD COLUMN passenger_count INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE shipments ADD COLUMN passenger_manifest VARCHAR(1000) NOT NULL DEFAULT ''",
        "ALTER TABLE shipments ADD COLUMN customs_status VARCHAR(80) NOT NULL DEFAULT 'PENDING INSPECTION'",
        "ALTER TABLE shipments ADD COLUMN license_code VARCHAR(80) NOT NULL DEFAULT ''",
        "ALTER TABLE shipments ADD COLUMN correspondent VARCHAR(120) NOT NULL DEFAULT 'Vanguard Port Desk'",
        "ALTER TABLE shipment_events ADD COLUMN heading INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE shipment_events ADD COLUMN sea_state VARCHAR(80) NOT NULL DEFAULT 'Douglas 3 • Moderate Swell'",
    ]:
        try:
            conn.execute(text(ddl))
        except Exception:
            pass


def ensure_default_confidential_mission():
    """Auto-seed or refresh the Port Sudan (Red Sea) -> Los Angeles 49-day mission confidential & reclamation consignment cargo record."""
    db = SessionLocal()
    try:
        waybill_id = "VGD-2026-SUD-LA"
        existing = db.query(Shipment).filter_by(waybill_id=waybill_id).first()
        if existing:
            if (
                "Overland Road" in (existing.route or "")
                or "RECLAMATION CONSIGNMENT CARGO" not in (existing.customs_status or "").upper()
                or "MISSION CONFIDENTIAL" not in (existing.clearance_level or "").upper()
                or "VINEYARD" in (existing.vessel_name or "").upper()
                or "VINEYARD" in (existing.correspondent or "").upper()
                or (existing.total_days or 0) != 49
                or any((ev.status or "").upper() == "ARRIVED" for ev in existing.events)
            ):
                db.delete(existing)
                db.commit()
            else:
                return

        mission = Shipment(
            waybill_id=waybill_id,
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
            {
                "day": 1,
                "date": "2026-11-23",
                "sector": "Port Sudan — Red Sea Departure",
                "title": "Departed Port Sudan into Red Sea Shipping Lane",
                "text": "Past route leg: departed Port Sudan on Monday, Nov 23, 2026 and entered the Red Sea corridor northbound.",
                "lat": "19.6158",
                "lon": "37.2164",
                "knots": 15.8,
                "heading": 335,
                "sea_state": "Red Sea • Douglas 2 Smooth",
                "status": "EN ROUTE",
            },
            {
                "day": 4,
                "date": "2026-11-26",
                "sector": "Northern Red Sea Corridor",
                "title": "Completed Red Sea Northbound Leg",
                "text": "Past route leg: transited the central and northern Red Sea toward the Gulf of Suez.",
                "lat": "25.4200",
                "lon": "35.6800",
                "knots": 16.4,
                "heading": 330,
                "sea_state": "Red Sea • Douglas 3 Moderate Swell",
                "status": "EN ROUTE",
            },
            {
                "day": 8,
                "date": "2026-11-30",
                "sector": "Suez Canal & Eastern Mediterranean",
                "title": "Cleared Red Sea & Suez into Mediterranean Sea",
                "text": "Past route leg: passed through the Suez Canal into the Mediterranean Sea on a westbound course.",
                "lat": "31.2653",
                "lon": "32.3019",
                "knots": 16.5,
                "heading": 292,
                "sea_state": "Mediterranean Sea • Douglas 3 Moderate Swell",
                "status": "EN ROUTE",
            },
            {
                "day": 14,
                "date": "2026-12-06",
                "sector": "Strait of Gibraltar to Eastern North Atlantic",
                "title": "Entered Open North Atlantic Ocean",
                "text": "Past route leg: cleared the Strait of Gibraltar into the open North Atlantic Ocean.",
                "lat": "35.9600",
                "lon": "-5.6100",
                "knots": 16.8,
                "heading": 258,
                "sea_state": "North Atlantic Ocean • Douglas 4 Swell",
                "status": "EN ROUTE",
            },
            {
                "day": 21,
                "date": "2026-12-14",
                "sector": "Open North Atlantic Ocean (Day 21 of 49)",
                "title": "At Sea — Day 21 Elapsed, 28 Days Remaining (Total Voyage: 49 Days)",
                "text": "Current position on Monday, Dec 14, 2026: at sea in the North Atlantic Ocean (21 days elapsed from Nov 23, 2026; 28 days remaining in the 49-day voyage toward Los Angeles).",
                "lat": "26.8500",
                "lon": "-52.4000",
                "knots": 16.5,
                "heading": 252,
                "sea_state": "Open Ocean • Douglas 3 Moderate Swell",
                "status": "EN ROUTE",
            },
            {
                "day": 31,
                "date": "2026-12-24",
                "sector": "Western Atlantic / Caribbean Approach (Day 31 of 49)",
                "title": "Upcoming Ocean Leg — Approaching Caribbean & Panama Corridor",
                "text": "Upcoming route leg (10 days after Dec 14): continuing westward across open ocean toward the Panama corridor.",
                "lat": "14.5000",
                "lon": "-68.5000",
                "knots": 16.2,
                "heading": 248,
                "sea_state": "Open Ocean • Douglas 3 Moderate Swell",
                "status": "EN ROUTE",
            },
            {
                "day": 42,
                "date": "2027-01-04",
                "sector": "Eastern Pacific Ocean (3 Weeks from Today — Day 42 of 49)",
                "title": "3 Weeks from Today (Jan 4, 2027) — Eastern Pacific Transit",
                "text": "3-week mark from Dec 14, 2026 (Day 42 of 49 total days): transiting open Eastern Pacific waters with 7 days left in the 49-day voyage.",
                "lat": "18.2000",
                "lon": "-106.4000",
                "knots": 16.5,
                "heading": 318,
                "sea_state": "Pacific Ocean • Douglas 3 Moderate Swell",
                "status": "EN ROUTE",
            },
            {
                "day": 49,
                "date": "2027-01-11",
                "sector": "Port of Los Angeles Approach (Day 49 of 49)",
                "title": "End of 49-Day Voyage Window — Los Angeles Approach",
                "text": "Day 49 of 49 total days (Monday, Jan 11, 2027): final plotted leg at the end of the 49-day transit window.",
                "lat": "33.7405",
                "lon": "-118.2720",
                "knots": 16.0,
                "heading": 325,
                "sea_state": "Coastal Ocean • Douglas 2–3 Swell",
                "status": "EN ROUTE",
            },
        ]

        for cp in checkpoints:
            db.add(
                ShipmentEvent(
                    waybill_id=waybill_id,
                    day=cp["day"],
                    date=cp["date"],
                    sector=cp["sector"],
                    title=cp["title"],
                    text=cp["text"],
                    lat=cp["lat"],
                    lon=cp["lon"],
                    knots=cp["knots"],
                    heading=cp["heading"],
                    sea_state=cp["sea_state"],
                    status=cp["status"],
                )
            )
        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"Default mission seed warning: {exc}")
    finally:
        db.close()


ensure_default_confidential_mission()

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

        if waybill == "VGD-2026-SUD-LA":
            ensure_default_confidential_mission()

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
            "vesselName": shipment.vessel_name or "MV VANGUARD SOVEREIGN",
            "imoNumber": shipment.imo_number or "IMO-9842105",
            "callsign": shipment.callsign or "5NVD8",
            "passengerCount": shipment.passenger_count or 0,
            "passengerManifest": shipment.passenger_manifest or "",
            "customsStatus": shipment.customs_status or "PENDING INSPECTION",
            "licenseCode": shipment.license_code or "VGD-LIC-PENDING",
            "correspondent": shipment.correspondent or "Vanguard Port Desk",
            "events": events_payload,
        })
    except Exception as exc:
        return jsonify({"error": f"Internal server error: {exc}"}), 500
    finally:
        db.close()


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
    finally:
        db.close()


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
                "vesselName": s.vessel_name or "MV VANGUARD SOVEREIGN",
                "imoNumber": s.imo_number or "IMO-9842105",
                "callsign": s.callsign or "5NVD8",
                "passengerCount": s.passenger_count or 0,
                "passengerManifest": s.passenger_manifest or "",
                "customsStatus": s.customs_status or "PENDING INSPECTION",
                "licenseCode": s.license_code or "",
                "correspondent": s.correspondent or "Vanguard Port Desk",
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
            vessel_name=(data.get("vesselName") or "MV VANGUARD SOVEREIGN").strip().upper() or "MV VANGUARD SOVEREIGN",
            imo_number=(data.get("imoNumber") or "IMO-9842105").strip().upper() or "IMO-9842105",
            callsign=(data.get("callsign") or "5NVD8").strip().upper() or "5NVD8",
            passenger_count=passenger_count,
            passenger_manifest=(data.get("passengerManifest") or "").strip(),
            customs_status=(data.get("customsStatus") or "PENDING INSPECTION").strip() or "PENDING INSPECTION",
            license_code=(data.get("licenseCode") or "").strip(),
            correspondent=(data.get("correspondent") or "Vanguard Port Desk").strip() or "Vanguard Port Desk",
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

        shipment.vessel_name = (data.get("vesselName") or shipment.vessel_name or "MV VANGUARD SOVEREIGN").strip().upper()
        shipment.imo_number = (data.get("imoNumber") or shipment.imo_number or "IMO-9842105").strip().upper()
        shipment.callsign = (data.get("callsign") or shipment.callsign or "5NVD8").strip().upper()
        shipment.passenger_manifest = (data.get("passengerManifest") or "").strip()
        shipment.customs_status = (data.get("customsStatus") or "PENDING INSPECTION").strip() or "PENDING INSPECTION"
        shipment.license_code = (data.get("licenseCode") or "").strip()
        shipment.correspondent = (data.get("correspondent") or "Vanguard Port Desk").strip() or "Vanguard Port Desk"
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