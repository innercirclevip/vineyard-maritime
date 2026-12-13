require('dotenv').config();
const fs = require('fs');
const path = require('path');
const express = require('express');
const initSqlJs = require('sql.js');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const cors = require('cors');

const app = express();
app.use(cors());
app.use(express.json());

const PORT = Number(process.env.PORT) || 3000;
const JWT_SECRET = process.env.JWT_SECRET || 'vanguard_super_secret_key_change_me_2026';
const ADMIN_USERNAME = process.env.ADMIN_USERNAME || 'admin';
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || 'AdminPassword123';

// Initialize SQLite database file in the project root using pure-JS sql.js
const dbPath = path.join(__dirname, 'vanguard.db');
let db;

function saveDatabase() {
    if (!db) return;
    const data = db.export();
    fs.writeFileSync(dbPath, Buffer.from(data));
}

function queryAll(sql, params = []) {
    const stmt = db.prepare(sql);
    stmt.bind(params);
    const rows = [];
    while (stmt.step()) {
        rows.push(stmt.getAsObject());
    }
    stmt.free();
    return rows;
}

function queryOne(sql, params = []) {
    const rows = queryAll(sql, params);
    return rows.length > 0 ? rows[0] : null;
}

function executeSql(sql, params = [], persist = true) {
    db.run(sql, params);
    const lastIdRow = queryOne('SELECT last_insert_rowid() AS id');
    const changesRow = queryOne('SELECT changes() AS changes');
    if (persist) {
        saveDatabase();
    }
    return {
        lastInsertRowid: lastIdRow ? lastIdRow.id : null,
        changes: changesRow ? changesRow.changes : 0
    };
}

async function initDatabase() {
    const SQL = await initSqlJs();
    if (fs.existsSync(dbPath)) {
        const fileBuffer = fs.readFileSync(dbPath);
        db = new SQL.Database(fileBuffer);
    } else {
        db = new SQL.Database();
    }

    // Create tables if they do not already exist
    db.run(`
        CREATE TABLE IF NOT EXISTS shipments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waybill_id TEXT UNIQUE NOT NULL,
            pin_hash TEXT NOT NULL,
            owner TEXT NOT NULL,
            route TEXT NOT NULL,
            total_days INTEGER NOT NULL DEFAULT 30,
            clearance_level TEXT NOT NULL DEFAULT 'VERIFIED CARGO',
            passenger_count INTEGER NOT NULL DEFAULT 0,
            passenger_manifest TEXT NOT NULL DEFAULT '',
            customs_status TEXT NOT NULL DEFAULT 'PENDING INSPECTION',
            license_code TEXT NOT NULL DEFAULT '',
            correspondent TEXT NOT NULL DEFAULT 'Vineyard Port Desk',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS shipment_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waybill_id TEXT NOT NULL,
            day INTEGER NOT NULL,
            date TEXT NOT NULL,
            sector TEXT NOT NULL,
            title TEXT NOT NULL,
            text TEXT NOT NULL,
            lat TEXT NOT NULL DEFAULT '',
            lon TEXT NOT NULL DEFAULT '',
            knots REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'EN ROUTE',
            UNIQUE(waybill_id, day)
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            consignment_id TEXT NOT NULL DEFAULT 'GENERAL',
            sender_email TEXT NOT NULL DEFAULT 'Not provided',
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
    `);

    // Ensure new columns exist on older SQLite databases safely
    const alterStatements = [
        "ALTER TABLE shipments ADD COLUMN passenger_count INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE shipments ADD COLUMN passenger_manifest TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE shipments ADD COLUMN customs_status TEXT NOT NULL DEFAULT 'PENDING INSPECTION'",
        "ALTER TABLE shipments ADD COLUMN license_code TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE shipments ADD COLUMN correspondent TEXT NOT NULL DEFAULT 'Vineyard Port Desk'"
    ];
    for (const stmt of alterStatements) {
        try {
            db.run(stmt);
        } catch (_e) {
            // Column already exists
        }
    }

    saveDatabase();
}

// --- Admin Authentication Middleware ---
function verifyAdmin(req, res, next) {
    const authHeader = req.headers.authorization;
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
        return res.status(401).json({ error: 'Unauthorized: Missing token' });
    }
    try {
        const token = authHeader.split(' ')[1];
        const decoded = jwt.verify(token, JWT_SECRET);
        if (decoded.role !== 'admin') {
            return res.status(401).json({ error: 'Unauthorized: Invalid role' });
        }
        req.admin = decoded;
        return next();
    } catch (err) {
        return res.status(401).json({ error: 'Unauthorized: Invalid or expired token' });
    }
}

// --- Frontend Page Routes ---
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'index.html'));
});

app.get('/admin.html', (req, res) => {
    res.sendFile(path.join(__dirname, 'admin.html'));
});

// --- Public Viewer Endpoints ---
app.post('/api/viewer/login', (req, res) => {
    try {
        const waybill = String(req.body.waybill || '').trim().toUpperCase();
        const pin = String(req.body.pin || '').trim();

        if (!waybill || !pin) {
            return res.status(400).json({ error: 'Tracking ID and Access PIN are required.' });
        }
        const shipment = queryOne('SELECT * FROM shipments WHERE waybill_id = ?', [waybill]);
        if (!shipment) {
            return res.status(404).json({ error: 'Consignment not found. Check your Tracking ID.' });
        }

        const validPin = bcrypt.compareSync(pin, shipment.pin_hash);
        if (!validPin) {
            return res.status(401).json({ error: 'Invalid Access PIN.' });
        }

        const events = queryAll(
            'SELECT day, date, sector, title, text, lat, lon, knots, status FROM shipment_events WHERE waybill_id = ? ORDER BY day ASC',
            [waybill]
        );

        return res.json({
            waybillId: shipment.waybill_id,
            owner: shipment.owner,
            route: shipment.route,
            totalDays: shipment.total_days,
            clearanceLevel: shipment.clearance_level,
            passengerCount: shipment.passenger_count || 0,
            passengerManifest: shipment.passenger_manifest || '',
            customsStatus: shipment.customs_status || 'PENDING INSPECTION',
            licenseCode: shipment.license_code || 'VYD-LIC-PENDING',
            correspondent: shipment.correspondent || 'Vineyard Port Desk',
            events
        });
    } catch (err) {
        console.error('Viewer login error:', err);
        return res.status(500).json({ error: 'Internal server error' });
    }
});

app.post('/api/customer/message', (req, res) => {
    try {
        const messageText = String(req.body.message || '').trim();
        if (!messageText) {
            return res.status(400).json({ error: 'Message content is required.' });
        }

        const consignmentId = String(req.body.consignmentId || 'GENERAL').trim().toUpperCase() || 'GENERAL';
        const senderEmail = String(req.body.senderEmail || 'Not provided').trim() || 'Not provided';
        const createdAt = new Date().toISOString();

        const info = executeSql(
            'INSERT INTO messages (consignment_id, sender_email, message, created_at) VALUES (?, ?, ?, ?)',
            [consignmentId, senderEmail, messageText, createdAt]
        );

        return res.json({ success: true, id: info.lastInsertRowid });
    } catch (err) {
        console.error('Message save error:', err);
        return res.status(500).json({ error: 'Failed to log dispatch message' });
    }
});

// --- Operator Admin Endpoints ---
app.post('/api/admin/login', (req, res) => {
    const username = String(req.body.username || '').trim();
    const password = String(req.body.password || '').trim();

    if (username === ADMIN_USERNAME && password === ADMIN_PASSWORD) {
        const token = jwt.sign(
            { role: 'admin', username },
            JWT_SECRET,
            { expiresIn: '12h' }
        );
        return res.json({ token });
    }
    return res.status(401).json({ error: 'Invalid operator credentials.' });
});

app.get('/api/admin/shipments', verifyAdmin, (req, res) => {
    try {
        const shipments = queryAll(
            'SELECT waybill_id, owner, route, total_days, clearance_level, passenger_count, passenger_manifest, customs_status, license_code, correspondent FROM shipments ORDER BY id DESC'
        );

        const formatted = shipments.map((s) => ({
            waybillId: s.waybill_id,
            owner: s.owner,
            route: s.route,
            totalDays: s.total_days,
            clearanceLevel: s.clearance_level,
            passengerCount: s.passenger_count || 0,
            passengerManifest: s.passenger_manifest || '',
            customsStatus: s.customs_status || 'PENDING INSPECTION',
            licenseCode: s.license_code || '',
            correspondent: s.correspondent || 'Vineyard Port Desk',
            events: queryAll(
                'SELECT day, date, sector, title, text, lat, lon, knots, status FROM shipment_events WHERE waybill_id = ? ORDER BY day ASC',
                [s.waybill_id]
            )
        }));

        return res.json(formatted);
    } catch (err) {
        console.error('Fetch shipments error:', err);
        return res.status(500).json({ error: 'Failed to fetch shipments' });
    }
});

app.post('/api/admin/shipments', verifyAdmin, (req, res) => {
    try {
        const waybillId = String(req.body.waybillId || '').trim().toUpperCase();
        const pin = String(req.body.pin || '').trim();
        const owner = String(req.body.owner || '').trim();
        const route = String(req.body.route || '').trim();

        if (!waybillId || !pin || !owner || !route) {
            return res.status(400).json({ error: 'Tracking ID, PIN, Client, and Route are required.' });
        }

        const existing = queryOne('SELECT id FROM shipments WHERE waybill_id = ?', [waybillId]);
        if (existing) {
            return res.status(409).json({ error: 'A consignment with that Tracking ID already exists.' });
        }

        const totalDays = Number(req.body.totalDays) || 30;
        const clearanceLevel = String(req.body.clearanceLevel || 'VERIFIED CARGO').trim() || 'VERIFIED CARGO';
        const passengerCount = Math.max(0, Number(req.body.passengerCount) || 0);
        const passengerManifest = String(req.body.passengerManifest || '').trim();
        const customsStatus = String(req.body.customsStatus || 'PENDING INSPECTION').trim() || 'PENDING INSPECTION';
        const licenseCode = String(req.body.licenseCode || '').trim();
        const correspondent = String(req.body.correspondent || 'Vineyard Port Desk').trim() || 'Vineyard Port Desk';
        const pinHash = bcrypt.hashSync(pin, 10);
        const createdAt = new Date().toISOString();

        executeSql(`
            INSERT INTO shipments (
                waybill_id, pin_hash, owner, route, total_days, clearance_level,
                passenger_count, passenger_manifest, customs_status, license_code, correspondent, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        `, [
            waybillId, pinHash, owner, route, totalDays, clearanceLevel,
            passengerCount, passengerManifest, customsStatus, licenseCode, correspondent, createdAt
        ]);

        return res.json({ success: true, waybillId });
    } catch (err) {
        console.error('Create shipment error:', err);
        return res.status(400).json({ error: err.message });
    }
});

app.put('/api/admin/shipments/:waybillId/terminal', verifyAdmin, (req, res) => {
    try {
        const cleanId = String(req.params.waybillId || '').trim().toUpperCase();
        const shipment = queryOne('SELECT waybill_id FROM shipments WHERE waybill_id = ?', [cleanId]);
        if (!shipment) {
            return res.status(404).json({ error: 'Consignment not found.' });
        }

        const passengerCount = Math.max(0, Number(req.body.passengerCount) || 0);
        const passengerManifest = String(req.body.passengerManifest || '').trim();
        const customsStatus = String(req.body.customsStatus || 'PENDING INSPECTION').trim() || 'PENDING INSPECTION';
        const licenseCode = String(req.body.licenseCode || '').trim();
        const correspondent = String(req.body.correspondent || 'Vineyard Port Desk').trim() || 'Vineyard Port Desk';
        const clearanceLevel = String(req.body.clearanceLevel || 'VERIFIED CARGO').trim() || 'VERIFIED CARGO';

        executeSql(`
            UPDATE shipments
            SET passenger_count = ?,
                passenger_manifest = ?,
                customs_status = ?,
                license_code = ?,
                correspondent = ?,
                clearance_level = ?
            WHERE waybill_id = ?
        `, [passengerCount, passengerManifest, customsStatus, licenseCode, correspondent, clearanceLevel, cleanId]);

        return res.json({ success: true, waybillId: cleanId });
    } catch (err) {
        console.error('Update terminal clearance error:', err);
        return res.status(400).json({ error: err.message });
    }
});

app.post('/api/admin/shipments/:waybillId/events', verifyAdmin, (req, res) => {
    try {
        const cleanId = String(req.params.waybillId || '').trim().toUpperCase();
        const shipment = queryOne('SELECT waybill_id FROM shipments WHERE waybill_id = ?', [cleanId]);
        if (!shipment) {
            return res.status(404).json({ error: 'Consignment not found.' });
        }

        const dayNum = Number(req.body.day);
        const dateStr = String(req.body.date || '').trim();
        const sector = String(req.body.sector || '').trim();
        const title = String(req.body.title || '').trim();
        const text = String(req.body.text || '').trim();

        if (!dayNum || dayNum <= 0 || !dateStr || !sector || !title || !text) {
            return res.status(400).json({ error: 'Day, Date, Sector, Headline, and Notes are required.' });
        }

        const lat = String(req.body.lat || '').trim();
        const lon = String(req.body.lon || '').trim();
        const knots = Number(req.body.knots) || 0;
        const status = String(req.body.status || 'EN ROUTE').trim() || 'EN ROUTE';

        executeSql(`
            INSERT INTO shipment_events (waybill_id, day, date, sector, title, text, lat, lon, knots, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(waybill_id, day) DO UPDATE SET
                date = excluded.date,
                sector = excluded.sector,
                title = excluded.title,
                text = excluded.text,
                lat = excluded.lat,
                lon = excluded.lon,
                knots = excluded.knots,
                status = excluded.status
        `, [cleanId, dayNum, dateStr, sector, title, text, lat, lon, knots, status]);

        return res.json({ success: true });
    } catch (err) {
        console.error('Upsert event error:', err);
        return res.status(400).json({ error: err.message });
    }
});

app.delete('/api/admin/shipments/:waybillId', verifyAdmin, (req, res) => {
    try {
        const cleanId = String(req.params.waybillId || '').trim().toUpperCase();
        const result = executeSql('DELETE FROM shipments WHERE waybill_id = ?', [cleanId], false);
        if (result.changes === 0) {
            return res.status(404).json({ error: 'Consignment not found.' });
        }
        executeSql('DELETE FROM shipment_events WHERE waybill_id = ?', [cleanId], true);
        return res.json({ success: true });
    } catch (err) {
        console.error('Delete shipment error:', err);
        return res.status(500).json({ error: 'Failed to delete shipment' });
    }
});

app.get('/api/admin/messages', verifyAdmin, (req, res) => {
    try {
        const rows = queryAll(
            'SELECT consignment_id, sender_email, message, created_at FROM messages ORDER BY id DESC LIMIT 50'
        );

        const formatted = rows.map((m) => ({
            consignmentId: m.consignment_id,
            senderEmail: m.sender_email,
            message: m.message,
            createdAt: m.created_at
        }));

        return res.json(formatted);
    } catch (err) {
        console.error('Fetch messages error:', err);
        return res.status(500).json({ error: 'Failed to load messages' });
    }
});

initDatabase()
    .then(() => {
        app.listen(PORT, () => {
            console.log(`Vanguard Maritime API (Node + SQLite) running on http://localhost:${PORT}`);
        });
    })
    .catch((err) => {
        console.error('Failed to initialize SQLite database:', err);
        process.exit(1);
    });