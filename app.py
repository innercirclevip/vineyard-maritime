import os
import datetime
from functools import wraps

import jwt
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
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from werkzeug.security import check_password_hash, generate_password_hash

# Load environment variables from .env if present
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'vanguard.db')}")
JWT_SECRET = os.getenv("JWT_SECRET", "vanguard-maritime-dev-secret-change-in-prod")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "vanguard2026")
PORT = int(os.getenv("PORT", "3000"))

# Normalize postgres:// URLs for SQLAlchemy 2.x compatibility
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

app = Flask(__name__, static_folder=BASE_DIR, static_url_path="")
CORS(app)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


# ---------------------------------------------------------------------------
# Database Models
# ---------------------------------------------------------------------------
class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    waybill_id = Column(String(64), unique=True, nullable=False, index=True)
    pin_hash = Column(String(255), nullable=False)
    owner = Column(String(255), nullable=False)
    route = Column(String(255), nullable=False)
    total_days = Column(Integer, default=49)
    clearance_level = Column(String(120), default="MISSION CONFIDENTIAL")
    vessel_name = Column(String(120), default="MV VANGUARD SOVEREIGN")
    imo_number = Column(String(64), default="IMO-9842105")
    callsign = Column(String(32), default="5NVD8")
    passenger_count = Column(Integer, default=8)
    passenger_manifest = Column(Text, default="")
    customs_status = Column(String(120), default="RECLAMATION CONSIGNMENT CARGO")
    license_code = Column(String(120), default="VGD-MC-2026-8842")
    correspondent = Column(String(160), default="Vanguard Maritime Desk")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    events = relationship(
        "ShipmentEvent",
        back_populates="shipment",
        cascade="all, delete-orphan",
        order_by="ShipmentEvent.day.asc()",
    )

    def to_dict(self):
        return {
            "waybillId": self.waybill_id,
            "owner": self.owner,
            "route": self.route,
            "totalDays": self.total_days,
            "clearanceLevel": self.clearance_level,
            "vesselName": self.vessel_name,
            "imoNumber": self.imo_number,
            "callsign": self.callsign,
            "passengerCount": self.passenger_count,
            "passengerManifest": self.passenger_manifest,
            "customsStatus": self.customs_status,
            "licenseCode": self.license_code,
            "correspondent": self.correspondent,
            "events": [ev.to_dict() for ev in self.events],
        }


class ShipmentEvent(Base):
    __tablename__ = "shipment_events"

    id = Column(Integer, primary_key=True, index=True)
    waybill_id = Column(String(64), ForeignKey("shipments.waybill_id", ondelete="CASCADE"), nullable=False, index=True)
    day = Column(Integer, nullable=False)
    date = Column(String(32), nullable=False)
    sector = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    text = Column(Text, nullable=False)
    lat = Column(String(32), default="0.0000")
    lon = Column(String(32), default="0.0000")
    knots = Column(Float, default=0.0)
    heading = Column(Integer, default=0)
    sea_state = Column(String(160), default="Open Ocean • Moderate Swell")
    status = Column(String(64), default="EN ROUTE")

    shipment = relationship("Shipment", back_populates="events")

    def to_dict(self):
        return {
            "id": self.id,
            "day": self.day,
            "date": self.date,
            "sector": self.sector,
            "title": self.title,
            "text": self.text,
            "lat": self.lat,
            "lon": self.lon,
            "knots": self.knots,
            "heading": self.heading,
            "seaState": self.sea_state,
            "status": self.status,
        }


class CustomerMessage(Base):
    __tablename__ = "customer_messages"

    id = Column(Integer, primary_key=True, index=True)
    consignment_id = Column(String(64), default="GENERAL")
    sender_email = Column(String(255), default="")
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "consignmentId": self.consignment_id,
            "senderEmail": self.sender_email,
            "message": self.message,
            "createdAt": self.created_at.strftime("%Y-%m-%d %H:%M UTC") if self.created_at else "",
        }


# ---------------------------------------------------------------------------
# Auto-Seed Default Mission (Day 37 — Dec 30, 2026)
# ---------------------------------------------------------------------------
def ensure_default_mission():
    """Ensure the default VGD-2026-SUD-LA mission exists and is updated to Day 37."""
    db = SessionLocal()
    try:
        waybill = "VGD-2026-SUD-LA"
        mission = db.query(Shipment).filter_by(waybill_id=waybill).first()
        if not mission:
            mission = Shipment(
                waybill_id=waybill,
                pin_hash=generate_password_hash("8842"),
                owner="Confidential Consultation Delegation",
                route="Port Sudan → Red Sea / Suez / Atlantic / Panama → Los Angeles, CA",
                total_days=49,
                clearance_level="MISSION CONFIDENTIAL",
                vessel_name="MV VANGUARD SOVEREIGN",
                imo_number="IMO-9842105",
                callsign="5NVD8",
                passenger_count=8,
                passenger_manifest="8-member confidential delegation & reclamation consignment manifest.",
                customs_status="RECLAMATION CONSIGNMENT CARGO",
                license_code="VGD-MC-2026-8842",
                correspondent="Vanguard Maritime Desk",
            )
            db.add(mission)
            db.commit()

        checkpoints = [
            (1, "2026-11-23", "Port Sudan — Red Sea Departure", "Departed Port Sudan into Red Sea Shipping Lane", "Past route leg: departed Port Sudan on Monday, Nov 23, 2026 and entered the Red Sea corridor northbound.", "19.6158", "37.2164", 15.8, 335, "Red Sea • Douglas 2 Smooth", "EN ROUTE"),
            (4, "2026-11-26", "Northern Red Sea Corridor", "Completed Red Sea Northbound Leg", "Past route leg: transited the central and northern Red Sea toward the Gulf of Suez.", "25.4200", "35.6800", 16.4, 330, "Red Sea • Douglas 3 Moderate Swell", "EN ROUTE"),
            (8, "2026-11-30", "Suez Canal & Eastern Mediterranean", "Cleared Red Sea & Suez into Mediterranean Sea", "Past route leg: passed through the Suez Canal into the Mediterranean Sea on a westbound course.", "31.2653", "32.3019", 16.5, 292, "Mediterranean Sea • Douglas 3 Moderate Swell", "EN ROUTE"),
            (14, "2026-12-06", "Strait of Gibraltar to Eastern North Atlantic", "Entered Open North Atlantic Ocean", "Past route leg: cleared the Strait of Gibraltar into the open North Atlantic Ocean.", "35.9600", "-5.6100", 16.8, 258, "North Atlantic Ocean • Douglas 4 Swell", "EN ROUTE"),
            (21, "2026-12-14", "Open North Atlantic Ocean (Day 21 of 49)", "Past Leg — Mid-Atlantic Crossing", "Past route leg: transited the central North Atlantic Ocean on Monday, Dec 14, 2026.", "26.8500", "-52.4000", 16.5, 252, "Open Ocean • Douglas 3 Moderate Swell", "EN ROUTE"),
            (33, "2026-12-26", "Caribbean Sea / Panama Approach (Day 33 of 49)", "Past Leg — Caribbean Approach", "Past route leg from Dec 26, 2026 (4 days ago): transited the Caribbean Sea approaching the Panama Canal.", "12.9000", "-73.2000", 16.2, 246, "Caribbean Sea • Douglas 3 Moderate Swell", "EN ROUTE"),
            (37, "2026-12-30", "Eastern Pacific Ocean / Central America Approach (Today — Day 37 of 49)", "LIVE TODAY: Day 37 Elapsed, 12 Days Remaining (76% Complete)", "Current position on Wednesday, Dec 30, 2026: 4 days since Dec 26 update; 37 days elapsed since Nov 23, 2026; 12 days remaining in the 49-day voyage toward Los Angeles.", "11.2000", "-88.5000", 16.4, 305, "Eastern Pacific Ocean • Douglas 3 Moderate Swell", "EN ROUTE"),
            (42, "2027-01-04", "Eastern Pacific Ocean (Day 42 of 49)", "Upcoming Leg — Eastern Pacific Transit", "Upcoming leg (5 days from today): transiting open Eastern Pacific waters with 7 days left in the 49-day voyage.", "18.2000", "-106.4000", 16.5, 318, "Pacific Ocean • Douglas 3 Moderate Swell", "EN ROUTE"),
            (49, "2027-01-11", "Port of Los Angeles Approach (Day 49 of 49)", "End of 49-Day Voyage Window — Los Angeles Approach", "Day 49 of 49 total days (Monday, Jan 11, 2027): final plotted leg at the end of the 49-day transit window.", "33.7405", "-118.2720", 16.0, 325, "Coastal Ocean • Douglas 2–3 Swell", "EN ROUTE"),
        ]

        # Refresh checkpoints for VGD-2026-SUD-LA so live deploys always reflect Day 37
        db.query(ShipmentEvent).filter_by(waybill_id=waybill).delete()
        for cp in checkpoints:
            db.add(
                ShipmentEvent(
                    waybill_id=waybill,
                    day=cp[0],
                    date=cp[1],
                    sector=cp[2],
                    title=cp[3],
                    text=cp[4],
                    lat=cp[5],
                    lon=cp[6],
                    knots=cp[7],
                    heading=cp[8],
                    sea_state=cp[9],
                    status=cp[10],
                )
            )
        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"[startup] Default mission seed skipped: {exc}")
    finally:
        db.close()


Base.metadata.create_all(bind=engine)
ensure_default_mission()


# ---------------------------------------------------------------------------
# Auth Helper
# ---------------------------------------------------------------------------
def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Unauthorized"}), 401
        token = auth_header.split(" ", 1)[1].strip()
        try:
            jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        except jwt.PyJWTError:
            return jsonify({"error": "Invalid or expired token"}), 401
        return fn(*args, **kwargs)

    return wrapper


# ---------------------------------------------------------------------------
# Static Frontend Routes
# ---------------------------------------------------------------------------
@app.route("/")
def serve_index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/admin.html")
@app.route("/command-desk")
def serve_admin():
    return send_from_directory(BASE_DIR, "admin.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "date": "2026-12-30", "day": 37})


# ---------------------------------------------------------------------------
# Viewer API
# ---------------------------------------------------------------------------
@app.route("/api/viewer/login", methods=["POST"])
def viewer_login():
    data = request.get_json(silent=True) or {}
    waybill_id = str(data.get("waybillId", "")).strip()
    pin = str(data.get("pin", "")).strip()

    if not waybill_id or not pin:
        return jsonify({"error": "Tracking ID and Security PIN are required."}), 400

    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter_by(waybill_id=waybill_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found. Check your Tracking ID."}), 404
        if not check_password_hash(shipment.pin_hash, pin):
            return jsonify({"error": "Invalid Security PIN."}), 401
        return jsonify(shipment.to_dict())
    finally:
        db.close()


@app.route("/api/customer/message", methods=["POST"])
def customer_message():
    data = request.get_json(silent=True) or {}
    consignment_id = str(data.get("consignmentId", "GENERAL")).strip() or "GENERAL"
    sender_email = str(data.get("senderEmail", "")).strip()
    message_text = str(data.get("message", "")).strip()

    if not message_text:
        return jsonify({"error": "Message text is required."}), 400

    db = SessionLocal()
    try:
        msg = CustomerMessage(
            consignment_id=consignment_id,
            sender_email=sender_email,
            message=message_text,
        )
        db.add(msg)
        db.commit()
        return jsonify({"status": "sent", "id": msg.id}), 201
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Admin API
# ---------------------------------------------------------------------------
@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", "")).strip()

    if username != ADMIN_USERNAME or password != ADMIN_PASSWORD:
        return jsonify({"error": "Invalid operator credentials"}), 401

    token = jwt.encode(
        {
            "sub": username,
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=12),
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    return jsonify({"token": token})


@app.route("/api/admin/shipments", methods=["GET"])
@require_admin
def list_shipments():
    db = SessionLocal()
    try:
        items = db.query(Shipment).order_by(Shipment.created_at.desc()).all()
        return jsonify([s.to_dict() for s in items])
    finally:
        db.close()


@app.route("/api/admin/shipments", methods=["POST"])
@require_admin
def create_shipment():
    data = request.get_json(silent=True) or {}
    waybill_id = str(data.get("waybillId", "")).strip()
    pin = str(data.get("pin", "")).strip()
    if not waybill_id or not pin:
        return jsonify({"error": "waybillId and pin are required."}), 400

    db = SessionLocal()
    try:
        if db.query(Shipment).filter_by(waybill_id=waybill_id).first():
            return jsonify({"error": f"Manifest {waybill_id} already exists."}), 409

        shipment = Shipment(
            waybill_id=waybill_id,
            pin_hash=generate_password_hash(pin),
            owner=str(data.get("owner", "Confidential Delegation")).strip(),
            route=str(data.get("route", "Port Sudan → Los Angeles, CA")).strip(),
            total_days=int(data.get("totalDays") or 49),
            clearance_level=str(data.get("clearanceLevel", "MISSION CONFIDENTIAL")).strip(),
            vessel_name=str(data.get("vesselName", "MV VANGUARD SOVEREIGN")).strip(),
            imo_number=str(data.get("imoNumber", "IMO-9842105")).strip(),
            callsign=str(data.get("callsign", "5NVD8")).strip(),
            passenger_count=int(data.get("passengerCount") or 0),
            passenger_manifest=str(data.get("passengerManifest", "")).strip(),
            customs_status=str(data.get("customsStatus", "RECLAMATION CONSIGNMENT CARGO")).strip(),
            license_code=str(data.get("licenseCode", "")).strip(),
            correspondent=str(data.get("correspondent", "Vanguard Maritime Desk")).strip(),
        )
        db.add(shipment)
        db.commit()
        return jsonify(shipment.to_dict()), 201
    finally:
        db.close()


@app.route("/api/admin/shipments/<waybill_id>/terminal", methods=["PUT"])
@require_admin
def update_terminal(waybill_id):
    data = request.get_json(silent=True) or {}
    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter_by(waybill_id=waybill_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404

        shipment.vessel_name = str(data.get("vesselName", shipment.vessel_name)).strip()
        shipment.imo_number = str(data.get("imoNumber", shipment.imo_number)).strip()
        shipment.callsign = str(data.get("callsign", shipment.callsign)).strip()
        shipment.license_code = str(data.get("licenseCode", shipment.license_code)).strip()
        shipment.correspondent = str(data.get("correspondent", shipment.correspondent)).strip()
        shipment.clearance_level = str(data.get("clearanceLevel", shipment.clearance_level)).strip()
        shipment.passenger_count = int(data.get("passengerCount") or 0)
        shipment.customs_status = str(data.get("customsStatus", shipment.customs_status)).strip()
        shipment.passenger_manifest = str(data.get("passengerManifest", shipment.passenger_manifest)).strip()
        db.commit()
        return jsonify(shipment.to_dict())
    finally:
        db.close()


@app.route("/api/admin/shipments/<waybill_id>/events", methods=["POST"])
@require_admin
def add_event(waybill_id):
    data = request.get_json(silent=True) or {}
    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter_by(waybill_id=waybill_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404

        ev = ShipmentEvent(
            waybill_id=waybill_id,
            day=int(data.get("day") or 1),
            date=str(data.get("date", "2026-12-30")).strip(),
            sector=str(data.get("sector", "Open Ocean")).strip(),
            title=str(data.get("title", "Checkpoint Update")).strip(),
            text=str(data.get("text", "")).strip(),
            lat=str(data.get("lat", "0.0000")).strip(),
            lon=str(data.get("lon", "0.0000")).strip(),
            knots=float(data.get("knots") or 0.0),
            heading=int(data.get("heading") or 0),
            sea_state=str(data.get("seaState", "Moderate Swell")).strip(),
            status=str(data.get("status", "EN ROUTE")).strip(),
        )
        db.add(ev)
        db.commit()
        return jsonify(ev.to_dict()), 201
    finally:
        db.close()


@app.route("/api/admin/shipments/<waybill_id>", methods=["DELETE"])
@require_admin
def delete_shipment(waybill_id):
    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter_by(waybill_id=waybill_id).first()
        if not shipment:
            return jsonify({"error": "Consignment not found."}), 404
        db.delete(shipment)
        db.commit()
        return jsonify({"deleted": waybill_id})
    finally:
        db.close()


@app.route("/api/admin/messages", methods=["GET"])
@require_admin
def list_messages():
    db = SessionLocal()
    try:
        msgs = db.query(CustomerMessage).order_by(CustomerMessage.created_at.desc()).all()
        return jsonify([m.to_dict() for m in msgs])
    finally:
        db.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)