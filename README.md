<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vanguard Maritime | Sovereign Terminal &amp; Voyage Telemetry</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body {
            background-color: #051014;
            color: #f3f7f5;
            font-family: 'Plus Jakarta Sans', sans-serif;
            background-image:
                radial-gradient(circle at 82% 8%, rgba(224, 190, 104, 0.08), transparent 36%),
                radial-gradient(circle at 12% 85%, rgba(14, 165, 233, 0.09), transparent 42%),
                linear-gradient(rgba(56, 189, 248, 0.025) 1px, transparent 1px),
                linear-gradient(90deg, rgba(56, 189, 248, 0.025) 1px, transparent 1px);
            background-size: 100% 100%, 100% 100%, 44px 44px, 44px 44px;
        }
        .font-serif-luxury { font-family: 'Playfair Display', serif; }
        .font-mono-tech { font-family: 'JetBrains Mono', monospace; }
        .glass-panel {
            background: rgba(9, 22, 27, 0.86);
            border: 1px solid rgba(255, 255, 255, 0.09);
            box-shadow: 0 24px 48px -12px rgba(0, 0, 0, 0.72);
            backdrop-filter: blur(18px);
        }
        .gold-border { border: 1px solid rgba(224, 190, 104, 0.34); }
        .btn-gold {
            background: linear-gradient(135deg, #e0be68 0%, #b98f32 100%);
            color: #051014;
            font-weight: 700;
            transition: all 0.2s ease;
        }
        .btn-gold:hover { filter: brightness(1.08); transform: translateY(-1px); }

        /* Deep Ocean Water Map Styling (No API Key Required) */
        #voyageMap {
            height: 410px;
            width: 100%;
            border-radius: 1rem;
            background: radial-gradient(circle at 50% 45%, #0b3954 0%, #072538 55%, #041724 100%);
            z-index: 10;
        }
        .ocean-water-tiles {
            filter: hue-rotate(15deg) saturate(1.8) brightness(0.68) contrast(1.25);
        }
        .leaflet-container {
            background: #062133 !important;
            font-family: 'JetBrains Mono', monospace !important;
        }
        .leaflet-control-attribution {
            background: rgba(5, 16, 20, 0.75) !important;
            color: #94a3b8 !important;
            font-size: 9px !important;
        }
        .leaflet-control-attribution a { color: #e0be68 !important; }

        /* Pulsing Active Tracking Spot */
        @keyframes sonarPulse {
            0% { transform: scale(0.85); opacity: 0.9; }
            70% { transform: scale(2.35); opacity: 0; }
            100% { transform: scale(2.35); opacity: 0; }
        }
        .live-pulse-ring {
            position: absolute;
            inset: -6px;
            border-radius: 9999px;
            border: 2px solid #34d399;
            animation: sonarPulse 2s infinite ease-out;
            pointer-events: none;
        }

        /* Custom Range Scrubber */
        input[type="range"].voyage-slider {
            -webkit-appearance: none;
            appearance: none;
            height: 6px;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.12);
            outline: none;
        }
        input[type="range"].voyage-slider::-webkit-slider-thumb {
            -webkit-appearance: none;
            appearance: none;
            width: 18px;
            height: 18px;
            border-radius: 50%;
            background: #e0be68;
            border: 2px solid #051014;
            cursor: pointer;
            box-shadow: 0 0 12px rgba(224, 190, 104, 0.75);
        }
    </style>
</head>
<body class="min-h-screen flex flex-col">

    <!-- Top Sovereign Navigation Bar -->
    <header class="border-b border-white/[0.08] bg-[#040d11]/90 backdrop-blur-xl sticky top-0 z-40">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
            <div class="flex items-center gap-3.5">
                <div class="w-11 h-11 rounded-xl bg-[#071921] border border-amber-300/45 flex items-center justify-center p-1.5 shadow-lg">
                    <svg viewBox="0 0 64 64" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Vanguard Maritime Solutions Logo">
                        <path d="M12 10V25C12 37 22 45 32 53C42 45 52 37 52 25V10" stroke="#e0be68" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M12 10L8 16M12 10L16 16" stroke="#e0be68" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M32 7V15M32 7L28 12M32 7L36 12" stroke="#e0be68" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M52 10L48 16M52 10L56 16" stroke="#e0be68" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M25 22H39M28 18H36M22 26L32 45L42 26H22Z" stroke="#f8fafc" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                </div>
                <div>
                    <div class="flex items-center gap-2">
                        <span class="font-serif-luxury text-lg sm:text-xl font-bold tracking-wide text-white">VANGUARD</span>
                        <span class="text-[10px] font-mono-tech uppercase tracking-[0.22em] px-2 py-0.5 rounded bg-amber-300/15 text-amber-300 border border-amber-300/30">MARITIME</span>
                    </div>
                    <p class="text-[10px] font-mono-tech uppercase tracking-[0.2em] text-slate-400">Sovereign Terminal &amp; Route Telemetry</p>
                </div>
            </div>

            <div class="flex items-center gap-2.5 sm:gap-4 text-[11px] font-mono-tech">
                <span class="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-400/30 text-emerald-300">
                    <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                    VANGUARD AIS &amp; TERMINAL LINK
                </span>
                <a href="admin.html" class="px-3 py-1.5 rounded-xl bg-white/[0.04] hover:bg-white/[0.09] border border-white/10 text-amber-300 transition">
                    <i class="fa-solid fa-compass mr-1.5"></i>Command Desk
                </a>
            </div>
        </div>
    </header>

    <!-- Viewer Authentication View -->
    <main id="loginSection" class="flex-1 flex items-center justify-center px-4 py-12">
        <div class="glass-panel gold-border rounded-3xl max-w-md w-full p-7 sm:p-9 space-y-6">
            <div class="text-center space-y-2.5">
                <div class="w-16 h-16 mx-auto rounded-2xl bg-[#071921] border border-amber-300/45 flex items-center justify-center p-2.5 shadow-xl">
                    <svg viewBox="0 0 64 64" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Vanguard Maritime Solutions Logo">
                        <path d="M12 10V25C12 37 22 45 32 53C42 45 52 37 52 25V10" stroke="#e0be68" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M12 10L8 16M12 10L16 16" stroke="#e0be68" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M32 7V15M32 7L28 12M32 7L36 12" stroke="#e0be68" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M52 10L48 16M52 10L56 16" stroke="#e0be68" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M25 22H39M28 18H36M22 26L32 45L42 26H22Z" stroke="#f8fafc" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                </div>
                <p class="text-[11px] font-mono-tech uppercase tracking-[0.25em] text-amber-300">Vanguard Manifest Access</p>
                <h1 class="font-serif-luxury text-2xl sm:text-3xl font-bold text-white">Terminal &amp; Voyage Tracker</h1>
                <p class="text-xs text-slate-400 leading-relaxed">
                    Authenticate with your Bill of Lading / Tracking ID and Security PIN to inspect live water coordinates, step-by-step maritime routes, and reclamation consignment status.
                </p>
            </div>

            <div id="loginError" class="hidden text-xs text-rose-200 bg-rose-950/80 border border-rose-500/40 rounded-xl p-3 text-center"></div>

            <form onsubmit="handleViewerLogin(event)" class="space-y-4">
                <div>
                    <div class="flex items-center justify-between mb-1.5">
                        <label for="waybillInput" class="text-[11px] font-mono-tech uppercase tracking-wider text-slate-300">Bill of Lading / Tracking ID</label>
                        <button type="button" onclick="fillSampleCredentials()" class="text-[11px] font-mono-tech text-amber-300 hover:underline">Fill Sample ID</button>
                    </div>
                    <input id="waybillInput" type="text" required placeholder="VGD-2026-SUD-LA" class="w-full bg-[#040d11] border border-white/15 focus:border-amber-300/75 rounded-xl px-4 py-3 text-sm font-mono-tech uppercase tracking-wider text-white outline-none">
                </div>

                <div>
                    <label for="pinInput" class="block text-[11px] font-mono-tech uppercase tracking-wider text-slate-300 mb-1.5">Private Security PIN</label>
                    <input id="pinInput" type="password" required placeholder="••••" class="w-full bg-[#040d11] border border-white/15 focus:border-amber-300/75 rounded-xl px-4 py-3 text-sm font-mono-tech tracking-widest text-white outline-none">
                </div>

                <button type="submit" id="loginSubmitBtn" class="w-full btn-gold py-3.5 rounded-xl text-xs uppercase tracking-[0.2em] shadow-lg">
                    Authenticate &amp; Locate Vessel
                </button>
            </form>

            <div class="pt-2 border-t border-white/[0.07] flex items-center justify-between text-[10px] font-mono-tech text-slate-500">
                <span>TLS 1.3 ENCRYPTED</span>
                <span>VANGUARD MARITIME SOLUTIONS</span>
            </div>
        </div>
    </main>

    <!-- Live Voyage Telemetry Dashboard -->
    <main id="dashboardSection" class="hidden flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-6">

        <!-- Top Consignment Summary Banner -->
        <section class="glass-panel gold-border rounded-3xl p-6 sm:p-7 space-y-5">
            <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div class="space-y-1.5">
                    <div class="flex flex-wrap items-center gap-2">
                        <span id="badgeTier" class="px-3 py-1 rounded-full text-[10px] font-mono-tech uppercase tracking-widest bg-amber-300/15 text-amber-300 border border-amber-300/40 font-bold">
                            MISSION CONFIDENTIAL
                        </span>
                        <span id="badgeWaybill" class="px-3 py-1 rounded-full text-[10px] font-mono-tech uppercase tracking-widest bg-white/[0.06] text-white border border-white/15">
                            VGD-2026-SUD-LA
                        </span>
                        <span id="badgeVessel" class="px-3 py-1 rounded-full text-[10px] font-mono-tech uppercase tracking-widest bg-sky-500/15 text-sky-200 border border-sky-400/30">
                            MV VANGUARD SOVEREIGN • IMO-9842105
                        </span>
                    </div>
                    <h1 id="consigneeTitle" class="font-serif-luxury text-2xl sm:text-3xl font-bold text-white">
                        Mission Confidential — Reclamation Consignment Cargo
                    </h1>
                    <p id="routeSubtitle" class="text-xs sm:text-sm text-emerald-200/90 font-medium">
                        Port Sudan (Red Sea) &rarr; Suez Canal &rarr; Mediterranean &rarr; North Atlantic &rarr; Panama Canal &rarr; Port of Los Angeles, CA
                    </p>
                </div>

                <div class="flex flex-wrap items-center gap-2.5">
                    <span id="activeDayBadge" class="px-3.5 py-2 rounded-xl bg-emerald-500/15 border border-emerald-400/40 text-emerald-200 text-xs font-mono-tech font-bold">
                        STEP 5 OF 8 • DAY 21 OF 49 (28D REMAINING)
                    </span>
                    <button onclick="logoutViewer()" class="px-4 py-2 rounded-xl bg-white/[0.05] hover:bg-white/[0.1] border border-white/15 text-xs font-mono-tech uppercase tracking-wider text-slate-200 transition">
                        Sign Out
                    </button>
                </div>
            </div>

            <!-- Step-by-Step Voyage Completion Bar (Never 100% Until Final Step Arrives) -->
            <div class="space-y-2">
                <div class="flex items-center justify-between text-[11px] font-mono-tech">
                    <span class="text-slate-400 uppercase tracking-wider">Voyage Transit Completion (Step-by-Step Calculated)</span>
                    <span id="progressPct" class="text-amber-300 font-bold">43% (21d / 49d)</span>
                </div>
                <div class="w-full h-2.5 rounded-full bg-[#040d11] border border-white/10 overflow-hidden">
                    <div id="progressBar" class="h-full rounded-full bg-gradient-to-r from-sky-400 via-emerald-400 to-amber-300 transition-all duration-300" style="width: 43%;"></div>
                </div>
            </div>

            <!-- 4 Operational Status Boxes -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
                <div class="bg-[#040d11]/85 border border-white/[0.08] rounded-2xl p-4 space-y-1">
                    <p class="text-[10px] font-mono-tech uppercase tracking-wider text-slate-400">Escort &amp; Personnel</p>
                    <p id="paxCountDisplay" class="text-base font-bold text-white">8 Personnel</p>
                    <p id="paxManifestDisplay" class="text-[11px] text-slate-400 line-clamp-2">Mission Confidential Escort &amp; Reclamation Consignment Cargo</p>
                </div>

                <div class="bg-[#040d11]/85 border border-white/[0.08] rounded-2xl p-4 space-y-1">
                    <p class="text-[10px] font-mono-tech uppercase tracking-wider text-slate-400">Consignment &amp; Terminal Status</p>
                    <p id="customsStatusDisplay" class="text-sm font-mono-tech font-bold text-emerald-300">RECLAMATION CONSIGNMENT CARGO</p>
                    <p id="licenseCodeDisplay" class="text-[11px] font-mono-tech text-slate-400">PERMIT: VGD-MC-RCC-2026-8842</p>
                </div>

                <div class="bg-[#040d11]/85 border border-white/[0.08] rounded-2xl p-4 space-y-1">
                    <p class="text-[10px] font-mono-tech uppercase tracking-wider text-slate-400">Live Coordinates &amp; Sea State</p>
                    <p id="liveCoordsDisplay" class="text-sm font-mono-tech font-bold text-sky-300">26.8500° N, 52.4000° W</p>
                    <p id="liveSeaStateDisplay" class="text-[11px] text-slate-400">Open Ocean • Douglas 3 Moderate Swell</p>
                </div>

                <div class="bg-[#040d11]/85 border border-white/[0.08] rounded-2xl p-4 space-y-1">
                    <p class="text-[10px] font-mono-tech uppercase tracking-wider text-slate-400">Active Correspondent</p>
                    <p id="correspondentDisplay" class="text-base font-bold text-white">Vanguard Maritime Desk</p>
                    <p id="speedHeadingDisplay" class="text-[11px] font-mono-tech text-amber-300">16.5 KTS • HDG 252°</p>
                </div>
            </div>
        </section>

        <!-- Interactive Sea Map + Step-by-Step Scrubber & Voyage Log -->
        <section class="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <!-- Left 7 Cols: Maritime Water Map & Step-by-Step Controls -->
            <div class="lg:col-span-7 glass-panel rounded-3xl p-5 sm:p-6 space-y-4">
                <div class="flex flex-wrap items-center justify-between gap-2">
                    <div>
                        <span class="text-[10px] font-mono-tech uppercase tracking-[0.22em] text-sky-300">Zero-API Maritime Water Chart</span>
                        <h2 class="font-serif-luxury text-xl font-bold text-white">Live Ocean Coordinates &amp; Step-by-Step Route</h2>
                    </div>
                    <div class="flex items-center gap-2">
                        <button type="button" onclick="stepCheckpoint(-1)" class="px-3 py-1.5 rounded-xl bg-white/[0.05] hover:bg-white/[0.12] border border-white/15 text-xs font-mono-tech text-slate-200 transition">
                            &larr; Prev Step
                        </button>
                        <button type="button" onclick="stepCheckpoint(1)" class="px-3 py-1.5 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-400/40 text-xs font-mono-tech text-emerald-200 font-bold transition">
                            Next Step &rarr;
                        </button>
                    </div>
                </div>

                <!-- Step-by-Step Timeline Scrubber -->
                <div class="bg-[#040d11]/90 border border-white/[0.08] rounded-2xl p-4 space-y-3">
                    <div class="flex items-center justify-between text-[11px] font-mono-tech">
                        <span class="text-slate-400">STEP-BY-STEP ROUTE PROGRESSION</span>
                        <span id="checkpointCounter" class="text-amber-300 font-semibold">Step 5 of 8 • 2026-12-14</span>
                    </div>
                    <input id="timeSlider" type="range" min="0" max="7" value="4" oninput="scrubToIndex(this.value)" class="w-full voyage-slider">
                    <div id="stepPillsContainer" class="flex flex-wrap gap-1.5 pt-1"></div>
                </div>

                <!-- Water Map Container -->
                <div class="relative rounded-2xl overflow-hidden border border-sky-400/25">
                    <div id="voyageMap"></div>
                    <div class="absolute bottom-3 left-3 z-20 bg-[#040d11]/90 backdrop-blur-md border border-white/15 rounded-xl px-3 py-2 text-[10px] font-mono-tech space-y-0.5 pointer-events-none">
                        <div class="flex items-center gap-2 text-emerald-300 font-bold">
                            <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 inline-block"></span>
                            <span id="mapSpotLabel">ACTIVE SPOT: STEP 5 (DAY 21)</span>
                        </div>
                        <div id="mapCoordOverlay" class="text-slate-300">26.8500° N, 52.4000° W • 16.5 KTS</div>
                        <div id="mapCalcOverlay" class="text-amber-300/95">LEG: 0.0 NM • ETA NEXT: --</div>
                    </div>
                </div>
            </div>

            <!-- Right 5 Cols: Voyage Log & Past Route Legs -->
            <div class="lg:col-span-5 glass-panel rounded-3xl p-5 sm:p-6 flex flex-col justify-between space-y-4">
                <div class="space-y-3">
                    <div class="flex items-center justify-between">
                        <div>
                            <span class="text-[10px] font-mono-tech uppercase tracking-[0.22em] text-amber-300">Dispatches &amp; Past Legs</span>
                            <h2 class="font-serif-luxury text-xl font-bold text-white">Voyage Telemetry Log</h2>
                        </div>
                        <span class="text-[11px] font-mono-tech text-slate-400">49-DAY VOYAGE</span>
                    </div>

                    <div id="eventsTimelineList" class="space-y-2.5 max-h-[455px] overflow-y-auto pr-1"></div>
                </div>

                <!-- Concierge Dispatch Box -->
                <div class="pt-3 border-t border-white/[0.08] space-y-2.5">
                    <div class="flex items-center justify-between">
                        <span class="text-[11px] font-mono-tech uppercase tracking-wider text-amber-300">Vanguard Maritime Dispatch</span>
                        <span id="dispatchStatus" class="text-[10px] font-mono-tech text-emerald-300 hidden">DISPATCH LOGGED</span>
                    </div>
                    <div class="flex gap-2">
                        <input id="conciergeInput" type="text" placeholder="Send inquiry to Vanguard Bridge..." onkeypress="if(event.key==='Enter') submitConciergeMessage()" class="flex-1 bg-[#040d11] border border-white/15 focus:border-amber-300/70 rounded-xl px-3.5 py-2.5 text-xs text-white outline-none">
                        <button type="button" onclick="submitConciergeMessage()" class="btn-gold px-4 py-2.5 rounded-xl text-xs uppercase tracking-wider">Send</button>
                    </div>
                </div>
            </div>
        </section>
    </main>

    <script>
        const API_BASE = window.location.origin;
        let currentShipment = null;
        let activeEventIndex = 0;
        let voyageMap = null;
        let mapRouteLayer = null;

        // Built-in fallback manifest (49 days total: Nov 23, 2026 -> Jan 11, 2027; Day 21 = Dec 14, 2026)
        const DEFAULT_MISSION_DATA = {
            waybillId: 'VGD-2026-SUD-LA',
            owner: 'Mission Confidential — Reclamation Consignment Cargo',
            route: 'Port Sudan (Red Sea) → Suez Canal → Mediterranean → North Atlantic → Panama Canal → Port of Los Angeles, CA',
            totalDays: 49,
            clearanceLevel: 'MISSION CONFIDENTIAL',
            vesselName: 'MV VANGUARD SOVEREIGN',
            imoNumber: 'IMO-9842105',
            callsign: '5NVD8',
            passengerCount: 8,
            passengerManifest: 'Mission Confidential Escort & Reclamation Consignment Cargo (8 authorized personnel + sealed reclamation consignment).',
            customsStatus: 'RECLAMATION CONSIGNMENT CARGO • ACTIVE SEA TRANSIT',
            licenseCode: 'VGD-MC-RCC-2026-8842',
            correspondent: 'Vanguard Maritime Desk',
            events: [
                {
                    day: 1,
                    date: '2026-11-23',
                    sector: 'Port Sudan — Red Sea Departure',
                    title: 'Departed Port Sudan into Red Sea Shipping Lane',
                    text: 'Past route leg: departed Port Sudan on Monday, Nov 23, 2026 and entered the Red Sea corridor northbound.',
                    lat: '19.6158',
                    lon: '37.2164',
                    knots: 15.8,
                    heading: 335,
                    seaState: 'Red Sea • Douglas 2 Smooth',
                    status: 'EN ROUTE'
                },
                {
                    day: 4,
                    date: '2026-11-26',
                    sector: 'Northern Red Sea Corridor',
                    title: 'Completed Red Sea Northbound Leg',
                    text: 'Past route leg: transited the central and northern Red Sea toward the Gulf of Suez.',
                    lat: '25.4200',
                    lon: '35.6800',
                    knots: 16.4,
                    heading: 330,
                    seaState: 'Red Sea • Douglas 3 Moderate Swell',
                    status: 'EN ROUTE'
                },
                {
                    day: 8,
                    date: '2026-11-30',
                    sector: 'Suez Canal & Eastern Mediterranean',
                    title: 'Cleared Red Sea & Suez into Mediterranean Sea',
                    text: 'Past route leg: passed through the Suez Canal into the Mediterranean Sea on a westbound course.',
                    lat: '31.2653',
                    lon: '32.3019',
                    knots: 16.5,
                    heading: 292,
                    seaState: 'Mediterranean Sea • Douglas 3 Moderate Swell',
                    status: 'EN ROUTE'
                },
                {
                    day: 14,
                    date: '2026-12-06',
                    sector: 'Strait of Gibraltar to Eastern North Atlantic',
                    title: 'Entered Open North Atlantic Ocean',
                    text: 'Past route leg: cleared the Strait of Gibraltar into the open North Atlantic Ocean.',
                    lat: '35.9600',
                    lon: '-5.6100',
                    knots: 16.8,
                    heading: 258,
                    seaState: 'North Atlantic Ocean • Douglas 4 Swell',
                    status: 'EN ROUTE'
                },
                {
                    day: 21,
                    date: '2026-12-14',
                    sector: 'Open North Atlantic Ocean (Day 21 of 49)',
                    title: 'At Sea — Day 21 Elapsed, 28 Days Remaining (Total Voyage: 49 Days)',
                    text: 'Current position on Monday, Dec 14, 2026: at sea in the North Atlantic Ocean (21 days elapsed from Nov 23, 2026; 28 days remaining in the 49-day voyage toward Los Angeles).',
                    lat: '26.8500',
                    lon: '-52.4000',
                    knots: 16.5,
                    heading: 252,
                    seaState: 'Open Ocean • Douglas 3 Moderate Swell',
                    status: 'EN ROUTE'
                },
                {
                    day: 31,
                    date: '2026-12-24',
                    sector: 'Western Atlantic / Caribbean Approach (Day 31 of 49)',
                    title: 'Upcoming Ocean Leg — Approaching Caribbean & Panama Corridor',
                    text: 'Upcoming route leg (10 days after Dec 14): continuing westward across open ocean toward the Panama corridor.',
                    lat: '14.5000',
                    lon: '-68.5000',
                    knots: 16.2,
                    heading: 248,
                    seaState: 'Open Ocean • Douglas 3 Moderate Swell',
                    status: 'EN ROUTE'
                },
                {
                    day: 42,
                    date: '2027-01-04',
                    sector: 'Eastern Pacific Ocean (3 Weeks from Today — Day 42 of 49)',
                    title: '3 Weeks from Today (Jan 4, 2027) — Eastern Pacific Transit',
                    text: '3-week mark from Dec 14, 2026 (Day 42 of 49 total days): transiting open Eastern Pacific waters with 7 days left in the 49-day voyage.',
                    lat: '18.2000',
                    lon: '-106.4000',
                    knots: 16.5,
                    heading: 318,
                    seaState: 'Pacific Ocean • Douglas 3 Moderate Swell',
                    status: 'EN ROUTE'
                },
                {
                    day: 49,
                    date: '2027-01-11',
                    sector: 'Port of Los Angeles Approach (Day 49 of 49)',
                    title: 'End of 49-Day Voyage Window — Los Angeles Approach',
                    text: 'Day 49 of 49 total days (Monday, Jan 11, 2027): final plotted leg at the end of the 49-day transit window.',
                    lat: '33.7405',
                    lon: '-118.2720',
                    knots: 16.0,
                    heading: 325,
                    seaState: 'Coastal Ocean • Douglas 2–3 Swell',
                    status: 'EN ROUTE'
                }
            ]
        };

        function fillSampleCredentials() {
            document.getElementById('waybillInput').value = 'VGD-2026-SUD-LA';
            document.getElementById('pinInput').value = '8842';
        }

        function formatCoord(latVal, lonVal) {
            const lat = parseFloat(latVal);
            const lon = parseFloat(lonVal);
            if (Number.isNaN(lat) || Number.isNaN(lon)) return 'AT SEA • COORDINATES PENDING';
            const latDir = lat >= 0 ? 'N' : 'S';
            const lonDir = lon >= 0 ? 'E' : 'W';
            return `${Math.abs(lat).toFixed(4)}° ${latDir}, ${Math.abs(lon).toFixed(4)}° ${lonDir}`;
        }

        async function handleViewerLogin(e) {
            e.preventDefault();
            const waybill = document.getElementById('waybillInput').value.trim().toUpperCase();
            const pin = document.getElementById('pinInput').value.trim();
            const errBox = document.getElementById('loginError');
            const btn = document.getElementById('loginSubmitBtn');
            errBox.classList.add('hidden');
            btn.textContent = 'AUTHENTICATING...';

            try {
                const res = await fetch(`${API_BASE}/api/viewer/login`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ waybill, pin })
                });
                const data = await res.json();
                if (!res.ok) {
                    errBox.textContent = data.error || 'Authentication denied.';
                    errBox.classList.remove('hidden');
                    return;
                }
                localStorage.setItem('vanguard_viewer_session', JSON.stringify(data));
                showDashboard(data);
            } catch (_err) {
                if (waybill === 'VGD-2026-SUD-LA' && pin === '8842') {
                    localStorage.setItem('vanguard_viewer_session', JSON.stringify(DEFAULT_MISSION_DATA));
                    showDashboard(DEFAULT_MISSION_DATA);
                } else {
                    errBox.textContent = 'Unable to connect to Vanguard server. Check your connection.';
                    errBox.classList.remove('hidden');
                }
            } finally {
                btn.textContent = 'AUTHENTICATE & LOCATE VESSEL';
            }
        }

        function logoutViewer() {
            localStorage.removeItem('vanguard_viewer_session');
            document.getElementById('dashboardSection').classList.add('hidden');
            document.getElementById('loginSection').classList.remove('hidden');
        }

        function initWaterMap() {
            if (voyageMap) {
                setTimeout(() => voyageMap.invalidateSize(), 100);
                return;
            }
            voyageMap = L.map('voyageMap', {
                zoomControl: true,
                worldCopyJump: true
            }).setView([26.85, -52.40], 3);

            // OpenStreetMap tile layer styled as deep ocean water (Zero API Keys)
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                maxZoom: 18,
                className: 'ocean-water-tiles',
                attribution: '&copy; OpenStreetMap • Vanguard Maritime Water Chart'
            }).addTo(voyageMap);

            // Draw latitude & longitude coordinate graticule lines across the sea
            const gridLayer = L.layerGroup().addTo(voyageMap);
            for (let lat = -60; lat <= 75; lat += 15) {
                L.polyline([[lat, -180], [lat, 180]], {
                    color: lat === 0 ? '#e0be68' : '#38bdf8',
                    weight: lat === 0 ? 1.2 : 0.7,
                    opacity: lat === 0 ? 0.35 : 0.18,
                    dashArray: '4, 6'
                }).addTo(gridLayer);
            }
            for (let lon = -180; lon <= 180; lon += 30) {
                L.polyline([[-75, lon], [80, lon]], {
                    color: lon === 0 ? '#e0be68' : '#38bdf8',
                    weight: lon === 0 ? 1.2 : 0.7,
                    opacity: lon === 0 ? 0.35 : 0.18,
                    dashArray: '4, 6'
                }).addTo(gridLayer);
            }

            mapRouteLayer = L.layerGroup().addTo(voyageMap);
        }

        function showDashboard(data) {
            currentShipment = data;
            document.getElementById('loginSection').classList.add('hidden');
            document.getElementById('dashboardSection').classList.remove('hidden');

            document.getElementById('badgeTier').textContent = data.clearanceLevel || 'MISSION CONFIDENTIAL';
            document.getElementById('badgeWaybill').textContent = data.waybillId || 'VGD-2026-SUD-LA';
            document.getElementById('badgeVessel').textContent = `${data.vesselName || 'MV VANGUARD SOVEREIGN'} • ${data.imoNumber || 'IMO-9842105'}`;
            document.getElementById('consigneeTitle').textContent = data.owner || 'Mission Confidential — Reclamation Consignment Cargo';
            document.getElementById('routeSubtitle').textContent = data.route || DEFAULT_MISSION_DATA.route;

            const paxCount = Number(data.passengerCount) || 0;
            document.getElementById('paxCountDisplay').textContent = `${paxCount} Personnel`;
            document.getElementById('paxManifestDisplay').textContent = data.passengerManifest || 'Mission Confidential Escort & Reclamation Consignment Cargo';
            document.getElementById('customsStatusDisplay').textContent = data.customsStatus || 'RECLAMATION CONSIGNMENT CARGO';
            document.getElementById('licenseCodeDisplay').textContent = `PERMIT: ${data.licenseCode || 'VGD-MC-RCC-2026-8842'}`;
            document.getElementById('correspondentDisplay').textContent = data.correspondent || 'Vanguard Maritime Desk';

            const events = Array.isArray(data.events) && data.events.length ? data.events : DEFAULT_MISSION_DATA.events;
            currentShipment.events = events;

            const slider = document.getElementById('timeSlider');
            slider.min = '0';
            slider.max = String(Math.max(0, events.length - 1));

            // Render numbered step pills (1, 2, 3...)
            const pillsContainer = document.getElementById('stepPillsContainer');
            pillsContainer.innerHTML = events.map((ev, idx) => `
                <button type="button" data-step-pill="${idx}" onclick="scrubToIndex(${idx})"
                    class="px-3 py-1.5 rounded-lg text-[11px] font-mono-tech border border-white/10 bg-white/[0.03] text-slate-400 transition">
                    Step ${idx + 1} • Day ${ev.day}
                </button>
            `).join('');

            initWaterMap();

            // Default to live Day 21 (2026-12-14) checkpoint so future legs are never shown as completed
            const liveIdx = events.findIndex((ev) => ev.date === '2026-12-14' || Number(ev.day) === 21);
            const initialIdx = liveIdx !== -1 ? liveIdx : Math.max(0, events.length - 1);
            scrubToIndex(initialIdx);
        }

        function stepCheckpoint(delta) {
            const events = currentShipment?.events || [];
            if (!events.length) return;
            const nextIdx = Math.max(0, Math.min(events.length - 1, activeEventIndex + delta));
            scrubToIndex(nextIdx);
        }

        function scrubToIndex(idx) {
            const events = currentShipment?.events || [];
            if (!events.length) return;

            activeEventIndex = Math.max(0, Math.min(events.length - 1, Number(idx) || 0));
            const ev = events[activeEventIndex];
            const totalDays = Math.max(1, Number(currentShipment.totalDays) || 49);
            const currentDay = Math.min(totalDays, Math.max(1, Number(ev.day) || 1));
            const remainingDays = Math.max(0, totalDays - currentDay);
            const isFinalComplete = (ev.status || '').toUpperCase() === 'ARRIVED' && currentDay >= totalDays;
            const pct = isFinalComplete ? 100 : Math.min(99, Math.max(1, Math.round((currentDay / totalDays) * 100)));

            const slider = document.getElementById('timeSlider');
            if (slider) slider.value = String(activeEventIndex);

            document.getElementById('progressPct').textContent = `${pct}% (${currentDay}d / ${totalDays}d)`;
            document.getElementById('progressBar').style.width = `${pct}%`;
            document.getElementById('activeDayBadge').textContent =
                `STEP ${activeEventIndex + 1} OF ${events.length} • DAY ${currentDay} OF ${totalDays} (${remainingDays}D REMAINING)`;
            document.getElementById('checkpointCounter').textContent =
                `Step ${activeEventIndex + 1} of ${events.length} • ${ev.date}`;

            const coordStr = formatCoord(ev.lat, ev.lon);
            const knots = Number(ev.knots) || 0;
            const heading = Number(ev.heading) || 0;
            const totalNm = calcCumulativeDistanceNm(events, events.length - 1);
            const elapsedNm = calcCumulativeDistanceNm(events, activeEventIndex);
            const legMetrics = calcLegMetrics(events, activeEventIndex, knots);

            document.getElementById('liveCoordsDisplay').textContent = coordStr;
            document.getElementById('liveSeaStateDisplay').textContent = ev.seaState || 'Open Ocean • Douglas 3 Swell';
            document.getElementById('speedHeadingDisplay').textContent = `${knots.toFixed(1)} KTS • HDG ${heading}° • ${elapsedNm.toFixed(0)}/${totalNm.toFixed(0)} NM`;
            document.getElementById('mapSpotLabel').textContent = `ACTIVE SPOT: STEP ${activeEventIndex + 1} (DAY ${currentDay})`;
            document.getElementById('mapCoordOverlay').textContent = `${coordStr} • ${knots.toFixed(1)} KTS`;
            document.getElementById('mapCalcOverlay').textContent = legMetrics.overlayText;

            document.querySelectorAll('[data-step-pill]').forEach((btn, i) => {
                if (i < activeEventIndex) {
                    btn.className = 'px-3 py-1.5 rounded-lg text-[11px] font-mono-tech border border-emerald-400/50 bg-emerald-500/15 text-emerald-200 transition';
                } else if (i === activeEventIndex) {
                    btn.className = 'px-3 py-1.5 rounded-lg text-[11px] font-mono-tech border border-amber-300 bg-amber-300/20 text-amber-200 font-bold shadow transition';
                } else {
                    btn.className = 'px-3 py-1.5 rounded-lg text-[11px] font-mono-tech border border-white/10 bg-white/[0.03] text-slate-400 hover:border-white/25 transition';
                }
            });

            renderTimelineList(events, activeEventIndex);
            renderVoyageMap(events, activeEventIndex);
        }

        function renderTimelineList(events, selectedIdx) {
            const listEl = document.getElementById('eventsTimelineList');
            listEl.innerHTML = events.map((ev, idx) => {
                const isPast = idx < selectedIdx;
                const isCurrent = idx === selectedIdx;
                const tag = isCurrent ? 'ACTIVE SPOT' : isPast ? 'COMPLETED LEG' : 'PLOTTED LEG';
                const legDist = idx > 0
                    ? calcLegDistanceNm(events[idx - 1].lat, events[idx - 1].lon, ev.lat, ev.lon)
                    : 0;
                const legHours = legDist > 0 && (Number(ev.knots) || 0) > 0
                    ? legDist / Number(ev.knots)
                    : 0;
                const calcSummary = idx > 0
                    ? `Leg: ${legDist.toFixed(0)} NM (~${legHours.toFixed(1)}h @ ${Number(ev.knots || 0).toFixed(1)} kts)`
                    : 'Origin Departure';
                const cardClass = isCurrent
                    ? 'bg-emerald-950/55 border-amber-300/60 shadow-lg'
                    : isPast
                        ? 'bg-[#040d11]/90 border-emerald-400/25'
                        : 'bg-[#040d11]/55 border-white/[0.07] opacity-75';

                return `
                    <div onclick="scrubToIndex(${idx})" class="cursor-pointer rounded-2xl border p-3.5 transition ${cardClass}">
                        <div class="flex items-center justify-between gap-2 text-[10px] font-mono-tech mb-1">
                            <span class="${isCurrent ? 'text-amber-300 font-bold' : isPast ? 'text-emerald-300' : 'text-slate-400'}">
                                STEP ${idx + 1} • DAY ${ev.day} (${ev.date})
                            </span>
                            <span class="px-2 py-0.5 rounded bg-white/[0.06] text-slate-200">${tag}</span>
                        </div>
                        <p class="text-xs sm:text-sm font-bold text-white">${ev.title}</p>
                        <p class="text-[11px] text-slate-300 mt-0.5 leading-relaxed">${ev.text}</p>
                        <div class="mt-2 flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono-tech text-sky-300/90">
                            <span>${ev.sector} • ${calcSummary}</span>
                            <span>${formatCoord(ev.lat, ev.lon)}</span>
                        </div>
                    </div>
                `;
            }).join('');
        }

        // Haversine great-circle distance in nautical miles (Earth mean radius = 3440.065 NM)
        function calcLegDistanceNm(lat1, lon1, lat2, lon2) {
            const aLat = parseFloat(lat1);
            const aLon = parseFloat(lon1);
            const bLat = parseFloat(lat2);
            const bLon = parseFloat(lon2);
            if ([aLat, aLon, bLat, bLon].some(Number.isNaN)) return 0;

            const toRad = (deg) => (deg * Math.PI) / 180;
            const dLat = toRad(bLat - aLat);
            const dLon = toRad(bLon - aLon);
            const h =
                Math.sin(dLat / 2) * Math.sin(dLat / 2) +
                Math.cos(toRad(aLat)) * Math.cos(toRad(bLat)) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
            const c = 2 * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
            return 3440.065 * c;
        }

        function calcCumulativeDistanceNm(events, upToIdx) {
            let total = 0;
            const limit = Math.min(events.length - 1, Math.max(0, upToIdx));
            for (let i = 1; i <= limit; i += 1) {
                total += calcLegDistanceNm(events[i - 1].lat, events[i - 1].lon, events[i].lat, events[i].lon);
            }
            return total;
        }

        function calcLegMetrics(events, currentIdx, currentKnots) {
            const prevLegNm = currentIdx > 0
                ? calcLegDistanceNm(events[currentIdx - 1].lat, events[currentIdx - 1].lon, events[currentIdx].lat, events[currentIdx].lon)
                : 0;
            const hasNext = currentIdx < events.length - 1;
            const nextLegNm = hasNext
                ? calcLegDistanceNm(events[currentIdx].lat, events[currentIdx].lon, events[currentIdx + 1].lat, events[currentIdx + 1].lon)
                : 0;
            const speed = Number(currentKnots) > 0 ? Number(currentKnots) : 15.0;
            const nextHours = hasNext ? nextLegNm / speed : 0;
            const nextDays = (nextHours / 24).toFixed(1);

            return {
                prevLegNm,
                nextLegNm,
                overlayText: hasNext
                    ? `PREV LEG: ${prevLegNm.toFixed(0)} NM • NEXT LEG: ${nextLegNm.toFixed(0)} NM (~${nextHours.toFixed(0)}h / ${nextDays}d @ ${speed.toFixed(1)} KTS)`
                    : `PREV LEG: ${prevLegNm.toFixed(0)} NM • FINAL PLOT REACHED`
            };
        }

        function renderVoyageMap(events, selectedIdx) {
            if (!voyageMap || !mapRouteLayer) return;
            mapRouteLayer.clearLayers();

            const validPoints = [];
            events.forEach((ev, idx) => {
                const lat = parseFloat(ev.lat);
                const lon = parseFloat(ev.lon);
                if (!Number.isNaN(lat) && !Number.isNaN(lon)) {
                    validPoints.push({ lat, lon, ev, idx });
                }
            });

            if (!validPoints.length) return;

            // Draw completed route line step-by-step ONLY from Step 1 up to the active step
            const completedLatLngs = validPoints
                .filter((p) => p.idx <= selectedIdx)
                .map((p) => [p.lat, p.lon]);

            if (completedLatLngs.length >= 2) {
                L.polyline(completedLatLngs, {
                    color: '#34d399',
                    weight: 3.5,
                    opacity: 0.95
                }).addTo(mapRouteLayer);
            }

            // Draw remaining uncompleted steps faintly so incomplete legs are never shown as finished
            const remainingLatLngs = validPoints
                .filter((p) => p.idx >= selectedIdx)
                .map((p) => [p.lat, p.lon]);

            if (remainingLatLngs.length >= 2) {
                L.polyline(remainingLatLngs, {
                    color: '#94a3b8',
                    weight: 2,
                    opacity: 0.35,
                    dashArray: '5, 8'
                }).addTo(mapRouteLayer);
            }

            // Render numbered step markers (1, 2, 3...) with pulsing active tracking spot
            validPoints.forEach(({ lat, lon, ev, idx }) => {
                const isPast = idx < selectedIdx;
                const isCurrent = idx === selectedIdx;
                const stepNum = idx + 1;
                const size = isCurrent ? 30 : 22;
                const badgeBg = isCurrent ? '#10b981' : isPast ? '#065f46' : '#0f172a';
                const badgeBorder = isCurrent ? '#fde68a' : isPast ? '#34d399' : '#64748b';
                const textColor = isCurrent ? '#04121a' : '#f8fafc';

                const icon = L.divIcon({
                    className: 'vanguard-step-pin',
                    html: `<div style="position:relative;width:${size}px;height:${size}px;border-radius:9999px;background:${badgeBg};border:2px solid ${badgeBorder};color:${textColor};font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center;box-shadow:${isCurrent ? '0 0 20px rgba(16,185,129,0.95)' : '0 2px 6px rgba(0,0,0,0.65)'};cursor:pointer;">${isCurrent ? '<span class="live-pulse-ring"></span>' : ''}${stepNum}</div>`,
                    iconSize: [size, size],
                    iconAnchor: [size / 2, size / 2]
                });

                const marker = L.marker([lat, lon], { icon }).addTo(mapRouteLayer);
                marker.bindTooltip(
                    `Step ${stepNum} (Day ${ev.day}): ${ev.sector}<br>${formatCoord(ev.lat, ev.lon)}`,
                    { direction: 'top' }
                );
                marker.on('click', () => scrubToIndex(idx));
            });

            const activePoint = validPoints.find((p) => p.idx === selectedIdx) || validPoints[validPoints.length - 1];
            if (activePoint) {
                voyageMap.setView([activePoint.lat, activePoint.lon], Math.max(voyageMap.getZoom(), 3), { animate: true });
            }
        }

        async function submitConciergeMessage() {
            const input = document.getElementById('conciergeInput');
            const statusEl = document.getElementById('dispatchStatus');
            const text = input.value.trim();
            if (!text) return;

            input.value = '';
            try {
                await fetch(`${API_BASE}/api/customer/message`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        consignmentId: currentShipment?.waybillId || 'VGD-2026-SUD-LA',
                        senderEmail: 'Client Portal',
                        message: text
                    })
                });
            } catch (_e) {
                // Keep UI responsive even offline
            }
            statusEl.classList.remove('hidden');
            setTimeout(() => statusEl.classList.add('hidden'), 3000);
        }

        window.addEventListener('DOMContentLoaded', () => {
            fillSampleCredentials();
            const saved = localStorage.getItem('vanguard_viewer_session');
            if (saved) {
                try {
                    const parsed = JSON.parse(saved);
                    if (parsed && parsed.waybillId) {
                        if (parsed.waybillId === 'VGD-2026-SUD-LA') {
                            fetch(`${API_BASE}/api/viewer/login`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ waybill: 'VGD-2026-SUD-LA', pin: '8842' })
                            })
                                .then((r) => (r.ok ? r.json() : DEFAULT_MISSION_DATA))
                                .then((fresh) => {
                                    localStorage.setItem('vanguard_viewer_session', JSON.stringify(fresh));
                                    showDashboard(fresh);
                                })
                                .catch(() => showDashboard(DEFAULT_MISSION_DATA));
                        } else {
                            showDashboard(parsed);
                        }
                    }
                } catch (_e) {
                    localStorage.removeItem('vanguard_viewer_session');
                }
            }
        });
    </script>
</body>
</html>