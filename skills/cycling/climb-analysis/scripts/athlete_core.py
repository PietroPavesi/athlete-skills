"""athlete_core: shared, dependency-free helpers for Athlete Skills.

Source of truth lives in common/athlete_core.py. tools/sync.py copies it
into each skill's scripts/ folder so every skill works on its own.

Everything here is Python standard library only, so it runs in Claude's code
sandbox without installing packages.

Main entry points
-----------------
load_activity(path)          -> Activity (records + laps + sport + metadata)
clean(activity)              -> Activity with derived t/dist/speed, outliers removed
resample_1hz(activity)       -> list of per-second dicts for window metrics
trim_privacy(activity, ...)  -> Activity with GPS removed near start/end/home
"""
from __future__ import annotations

import csv
import io
import json
import math
import os
import statistics
import struct
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone

__version__ = "0.1.0"

FIELDS = ("lat", "lon", "alt", "hr", "cad", "dist", "speed", "power", "temp")

# --------------------------------------------------------------------------
# Data model
# --------------------------------------------------------------------------


class Activity:
    """A parsed activity.

    records: list of dicts with keys
        ts (datetime, UTC, may be None), t (seconds from start, float),
        lat, lon (degrees), alt (m), hr (bpm), cad (raw device cadence),
        dist (cumulative m), speed (m/s), power (W), temp (C)
        Missing values are None.
    laps: list of dicts with keys start_t, end_t (seconds from start),
        elapsed (s), timer (s), distance (m), avg_hr, max_hr, name
    sport: normalised sport string ("running", "cycling", "swimming", ...)
        or "unknown"
    """

    def __init__(self, records=None, laps=None, sport="unknown", source="",
                 start_time=None, notes=None):
        self.records = records or []
        self.laps = laps or []
        self.sport = sport
        self.source = source
        self.start_time = start_time
        self.notes = notes or []

    # convenience -----------------------------------------------------------
    def has(self, field, min_fraction=0.2):
        """True if at least min_fraction of records carry this field."""
        if not self.records:
            return False
        n = sum(1 for r in self.records if r.get(field) is not None)
        return n / len(self.records) >= min_fraction

    @property
    def duration(self):
        if not self.records:
            return 0.0
        return self.records[-1]["t"] - self.records[0]["t"]

    @property
    def distance(self):
        d = [r["dist"] for r in self.records if r.get("dist") is not None]
        return (d[-1] - d[0]) if len(d) > 1 else 0.0


# --------------------------------------------------------------------------
# Sport names
# --------------------------------------------------------------------------

_SPORT_ALIASES = {
    "running": ["run", "running", "trailrun", "trail_running", "virtualrun",
                "treadmill", "track_running", "street_running"],
    "cycling": ["ride", "cycling", "biking", "bike", "virtualride", "ebikeride",
                "mountainbikeride", "gravelride", "road_biking", "indoor_cycling"],
    "swimming": ["swim", "swimming", "lap_swimming", "open_water"],
    "rowing": ["rowing", "row", "virtualrow", "indoor_rowing"],
    "hiking": ["hike", "hiking", "walk", "walking"],
    "training": ["training", "workout", "highintensityintervaltraining", "hiit",
                 "crossfit", "weighttraining", "strength_training", "fitness_equipment",
                 "other"],
}


def normalise_sport(name):
    if name is None:
        return "unknown"
    key = str(name).strip().lower().replace(" ", "").replace("-", "_")
    for sport, aliases in _SPORT_ALIASES.items():
        if key in aliases or key.replace("_", "") in [a.replace("_", "") for a in aliases]:
            return sport
    return key or "unknown"


# FIT sport enum (subset of the FIT profile)
_FIT_SPORTS = {0: "generic", 1: "running", 2: "cycling", 3: "transition",
               4: "training", 5: "swimming", 10: "training", 11: "hiking",
               15: "rowing", 17: "hiking", 13: "alpine_skiing", 12: "cross_country_skiing",
               62: "hiit"}

# --------------------------------------------------------------------------
# Generic helpers
# --------------------------------------------------------------------------

EARTH_R = 6371008.8


def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(min(1.0, math.sqrt(a)))


def _num(x):
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return None if (isinstance(x, float) and math.isnan(x)) else float(x)
    s = str(x).strip()
    if s == "" or s.lower() in ("nan", "none", "null", "-", "--"):
        return None
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def parse_time(s):
    """Parse ISO-8601 (with Z or offset) or epoch seconds into aware UTC datetime."""
    if s is None:
        return None
    if isinstance(s, datetime):
        return s if s.tzinfo else s.replace(tzinfo=timezone.utc)
    if isinstance(s, (int, float)):
        return datetime.fromtimestamp(float(s), tz=timezone.utc)
    st = str(s).strip()
    if not st:
        return None
    try:
        v = float(st)
        if v > 1e8:  # epoch
            return datetime.fromtimestamp(v, tz=timezone.utc)
    except ValueError:
        pass
    st = st.replace("Z", "+00:00")
    if " " in st and "T" not in st:
        st = st.replace(" ", "T", 1)
    # trim fractional seconds beyond 6 digits
    if "." in st:
        head, _, tail = st.partition(".")
        frac = ""
        rest = ""
        for i, ch in enumerate(tail):
            if ch.isdigit():
                frac += ch
            else:
                rest = tail[i:]
                break
        st = head + "." + frac[:6].ljust(6, "0") + rest
    try:
        dt = datetime.fromisoformat(st)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def parse_duration(s):
    """'1:02:03', '62:03', '45.2', '1h02m03s' -> seconds (float)."""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    st = str(s).strip().lower()
    if not st:
        return None
    if any(c in st for c in "hms") and ":" not in st:
        total, num = 0.0, ""
        for ch in st:
            if ch.isdigit() or ch == ".":
                num += ch
            elif ch in "hms" and num:
                total += float(num) * {"h": 3600, "m": 60, "s": 1}[ch]
                num = ""
        if num:
            total += float(num)
        return total
    parts = st.split(":")
    try:
        vals = [float(p) for p in parts]
    except ValueError:
        return None
    total = 0.0
    for v in vals:
        total = total * 60 + v
    return total


def fmt_duration(sec, show_hours=None):
    if sec is None:
        return "n/a"
    sec = int(round(sec))
    neg = sec < 0
    sec = abs(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if show_hours or h:
        out = f"{h}:{m:02d}:{s:02d}"
    else:
        out = f"{m}:{s:02d}"
    return ("-" if neg else "") + out


def pace_s_per_km(speed_ms):
    if not speed_ms or speed_ms <= 0:
        return None
    return 1000.0 / speed_ms


def fmt_pace(speed_ms, units="metric"):
    """m/s -> 'm:ss /km' (or /mi)."""
    if not speed_ms or speed_ms <= 0:
        return "n/a"
    sec = (1609.344 if units == "imperial" else 1000.0) / speed_ms
    return f"{fmt_duration(sec)} /{'mi' if units == 'imperial' else 'km'}"


def fmt_dist(m, units="metric"):
    if m is None:
        return "n/a"
    if units == "imperial":
        return f"{m / 1609.344:.2f} mi"
    return f"{m / 1000:.2f} km"


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def stdev(xs):
    xs = [x for x in xs if x is not None]
    return statistics.pstdev(xs) if len(xs) > 1 else None


def cv(xs):
    m, s = mean(xs), stdev(xs)
    return (s / m) if (m and s is not None) else None


def rolling_mean(xs, window):
    """Trailing rolling mean over a list with None treated as missing."""
    out, q, total, cnt = [], [], 0.0, 0
    for x in xs:
        q.append(x)
        if x is not None:
            total += x
            cnt += 1
        if len(q) > window:
            old = q.pop(0)
            if old is not None:
                total -= old
                cnt -= 1
        out.append(total / cnt if cnt else None)
    return out


def centered_mean(xs, half):
    """Centered rolling mean of window 2*half+1, None-aware."""
    n = len(xs)
    pref = [0.0] * (n + 1)
    cnt = [0] * (n + 1)
    for i, x in enumerate(xs):
        pref[i + 1] = pref[i] + (x if x is not None else 0.0)
        cnt[i + 1] = cnt[i] + (1 if x is not None else 0)
    out = []
    for i in range(n):
        a, b = max(0, i - half), min(n, i + half + 1)
        c = cnt[b] - cnt[a]
        out.append((pref[b] - pref[a]) / c if c else None)
    return out


def linreg(xs, ys):
    """Least squares slope, intercept, r^2. Ignores None pairs."""
    pts = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(pts) < 2:
        return None, None, None
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    if sxx == 0:
        return None, None, None
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    slope = sxy / sxx
    icpt = my - slope * mx
    syy = sum((p[1] - my) ** 2 for p in pts)
    r2 = (sxy * sxy) / (sxx * syy) if syy else 1.0
    return slope, icpt, r2


def interp(x, xs, ys):
    """Linear interpolation of y at x on sorted xs (no None)."""
    import bisect
    if not xs:
        return None
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect.bisect_right(xs, x)
    x0, x1, y0, y1 = xs[i - 1], xs[i], ys[i - 1], ys[i]
    if x1 == x0:
        return y1
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def elevation_gain(alts, threshold=3.0):
    """Total ascent/descent with hysteresis (ignores wiggles < threshold m)."""
    alts = [a for a in alts if a is not None]
    if len(alts) < 2:
        return 0.0, 0.0
    gain = loss = 0.0
    ref = alts[0]
    for a in alts[1:]:
        if a - ref >= threshold:
            gain += a - ref
            ref = a
        elif ref - a >= threshold:
            loss += ref - a
            ref = a
    return gain, loss


# --------------------------------------------------------------------------
# Loaders
# --------------------------------------------------------------------------


def detect_format(path, head=None):
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    if ext in ("fit", "gpx", "tcx", "csv", "json"):
        return ext
    if head is None:
        with open(path, "rb") as f:
            head = f.read(64)
    if head[8:12] == b".FIT":
        return "fit"
    txt = head.decode("utf-8", "ignore").lstrip()
    if txt.startswith("{") or txt.startswith("["):
        return "json"
    if "<gpx" in txt:
        return "gpx"
    if "<TrainingCenterDatabase" in txt:
        return "tcx"
    if txt.startswith("<?xml"):
        with open(path, "rb") as f:
            big = f.read(2048).decode("utf-8", "ignore")
        return "tcx" if "TrainingCenterDatabase" in big else "gpx"
    return "csv"


def load_activity(path, fmt=None, sport=None):
    """Load FIT, GPX, TCX, CSV or Strava-streams JSON into an Activity, cleaned."""
    fmt = (fmt or detect_format(path)).lower()
    loader = {"fit": _load_fit, "gpx": _load_gpx, "tcx": _load_tcx,
              "csv": _load_csv, "json": _load_json}.get(fmt)
    if loader is None:
        raise ValueError(f"Unsupported format: {fmt}")
    act = loader(path)
    act.source = f"{os.path.basename(path)} ({fmt})"
    if sport:
        act.sport = normalise_sport(sport)
    return clean(act)


def _local(tag):
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _find_child(el, name):
    for c in el:
        if _local(c.tag) == name:
            return c
    return None


def _iter_desc(el, name):
    for c in el.iter():
        if _local(c.tag) == name:
            yield c


def _desc_text(el, names):
    """First text found among descendant tags with local names in `names`."""
    for c in el.iter():
        if _local(c.tag) in names and c.text and c.text.strip():
            return c.text.strip()
    return None


def _load_gpx(path):
    root = ET.parse(path).getroot()
    sport = None
    for trk in _iter_desc(root, "trk"):
        t = _find_child(trk, "type")
        if t is not None and t.text:
            sport = t.text
        break
    recs = []
    for pt in _iter_desc(root, "trkpt"):
        r = {"lat": _num(pt.get("lat")), "lon": _num(pt.get("lon"))}
        ele = _find_child(pt, "ele")
        r["alt"] = _num(ele.text) if ele is not None else None
        tm = _find_child(pt, "time")
        r["ts"] = parse_time(tm.text) if tm is not None else None
        r["hr"] = _num(_desc_text(pt, ("hr", "heartrate", "HeartRate")))
        r["cad"] = _num(_desc_text(pt, ("cad", "cadence", "RunCadence")))
        r["power"] = _num(_desc_text(pt, ("power", "PowerInWatts", "Watts")))
        r["temp"] = _num(_desc_text(pt, ("atemp", "temp", "wtemp")))
        r["speed"] = _num(_desc_text(pt, ("speed",)))
        recs.append(r)
    return Activity(recs, [], normalise_sport(sport) if sport else "unknown")


def _load_tcx(path):
    root = ET.parse(path).getroot()
    recs, laps, sport = [], [], None
    for actv in _iter_desc(root, "Activity"):
        sport = actv.get("Sport") or sport
        for lap in _iter_desc(actv, "Lap"):
            st = parse_time(lap.get("StartTime"))
            tts = _num(_desc_text_child(lap, "TotalTimeSeconds"))
            dist = _num(_desc_text_child(lap, "DistanceMeters"))
            ahr = mhr = None
            a = _find_child(lap, "AverageHeartRateBpm")
            if a is not None:
                ahr = _num(_desc_text(a, ("Value",)))
            m = _find_child(lap, "MaximumHeartRateBpm")
            if m is not None:
                mhr = _num(_desc_text(m, ("Value",)))
            laps.append({"start_ts": st, "timer": tts, "distance": dist,
                         "avg_hr": ahr, "max_hr": mhr})
            for tp in _iter_desc(lap, "Trackpoint"):
                r = {"ts": parse_time(_desc_text_child(tp, "Time"))}
                pos = _find_child(tp, "Position")
                r["lat"] = _num(_desc_text(pos, ("LatitudeDegrees",))) if pos is not None else None
                r["lon"] = _num(_desc_text(pos, ("LongitudeDegrees",))) if pos is not None else None
                r["alt"] = _num(_desc_text_child(tp, "AltitudeMeters"))
                r["dist"] = _num(_desc_text_child(tp, "DistanceMeters"))
                h = _find_child(tp, "HeartRateBpm")
                r["hr"] = _num(_desc_text(h, ("Value",))) if h is not None else None
                r["cad"] = _num(_desc_text_child(tp, "Cadence"))
                if r["cad"] is None:
                    r["cad"] = _num(_desc_text(tp, ("RunCadence",)))
                r["speed"] = _num(_desc_text(tp, ("Speed",)))
                r["power"] = _num(_desc_text(tp, ("Watts",)))
                recs.append(r)
        break  # first activity only
    act = Activity(recs, [], normalise_sport(sport))
    act._raw_laps = laps
    return act


def _desc_text_child(el, name):
    c = _find_child(el, name)
    return c.text.strip() if (c is not None and c.text) else None


# CSV ----------------------------------------------------------------------

_CSV_MAP = {
    "ts": ["timestamp", "time_utc", "datetime", "date_time", "utc", "ts"],
    "t": ["time", "elapsed", "elapsed_time", "seconds", "secs", "t", "time_s", "elapsed_s"],
    "lat": ["lat", "latitude", "position_lat"],
    "lon": ["lon", "lng", "long", "longitude", "position_long"],
    "alt": ["alt", "altitude", "elevation", "ele", "enhanced_altitude", "altitude_m"],
    "hr": ["hr", "heart_rate", "heartrate", "bpm", "heart_rate_bpm"],
    "cad": ["cad", "cadence", "rpm", "spm"],
    "dist": ["dist", "distance", "distance_m", "enhanced_distance"],
    "speed": ["speed", "velocity", "velocity_smooth", "speed_ms", "enhanced_speed"],
    "power": ["power", "watts", "power_w"],
    "temp": ["temp", "temperature"],
    "lap": ["lap", "lap_index", "lap_number", "split"],
}


def _load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.DictReader(f, dialect=dialect))
    if not rows:
        return Activity()
    cols = {c.strip().lower().replace(" ", "_"): c for c in rows[0].keys() if c}
    mapping = {}
    for key, names in _CSV_MAP.items():
        for n in names:
            if n in cols:
                mapping[key] = cols[n]
                break
    recs = []
    lap_ids = []
    for row in rows:
        r = {}
        if "ts" in mapping:
            r["ts"] = parse_time(row.get(mapping["ts"]))
        if "t" in mapping:
            raw = row.get(mapping["t"])
            v = _num(raw)
            if v is None and raw and ":" in raw:
                v = parse_duration(raw)
            if v is not None and v > 1e8:  # epoch in the time column
                r["ts"] = parse_time(v)
            else:
                r["t"] = v
        for k in ("lat", "lon", "alt", "hr", "cad", "dist", "speed", "power", "temp"):
            r[k] = _num(row.get(mapping[k])) if k in mapping else None
        if "lap" in mapping:
            lap_ids.append(row.get(mapping["lap"]))
        recs.append(r)
    act = Activity(recs, [], "unknown")
    if lap_ids:
        act._lap_ids = lap_ids
    return act


# Strava JSON ----------------------------------------------------------------

_STRAVA_KEYS = {
    "time": "t", "distance": "dist", "altitude": "alt", "heart_rate": "hr",
    "heartrate": "hr", "cadence": "cad", "watts": "power", "velocity_smooth": "speed",
    "temp": "temp", "moving": "moving", "grade_smooth": "grade",
}


def _load_json(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    # Allow wrapper objects: {"streams": {...}, "sport_type": "Run", "laps": [...]}
    sport = None
    laps_in = None
    if isinstance(data, dict):
        sport = data.get("sport_type") or data.get("sport") or data.get("type")
        laps_in = data.get("laps")
        if "streams" in data:
            data = data["streams"]
    streams = {}
    if isinstance(data, list):  # Strava API: [{"type": "time", "data": [...]}, ...]
        for s in data:
            if isinstance(s, dict) and "type" in s and "data" in s:
                streams[s["type"]] = s["data"]
    elif isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, dict) and "data" in v:
                streams[k] = v["data"]
            elif isinstance(v, list):
                streams[k] = v
    if "time" not in streams:
        raise ValueError("JSON has no 'time' stream; expected Strava activity streams.")
    n = len(streams["time"])
    recs = []
    loc = streams.get("location") or streams.get("latlng")
    for i in range(n):
        r = {}
        for k, v in streams.items():
            key = _STRAVA_KEYS.get(k)
            if key and i < len(v):
                r[key] = v[i] if key == "moving" else _num(v[i])
        if loc and i < len(loc) and loc[i]:
            r["lat"], r["lon"] = _num(loc[i][0]), _num(loc[i][1])
        recs.append(r)
    act = Activity(recs, [], normalise_sport(sport) if sport else "unknown")
    act.notes.append("Strava streams: cadence from the Strava connector is already "
                     "steps/min for runs; raw Strava API run cadence is per leg.")
    if laps_in:
        raw = []
        for lp in laps_in:
            st = lp.get("start_index")
            raw.append({"start_index": st, "end_index": lp.get("end_index"),
                        "timer": _num(lp.get("moving_time")),
                        "elapsed": _num(lp.get("elapsed_time")),
                        "distance": _num(lp.get("distance")), "name": lp.get("name"),
                        "avg_hr": _num(lp.get("avg_hr") or lp.get("average_heartrate")),
                        "max_hr": _num(lp.get("max_hr") or lp.get("max_heartrate"))})
        act._raw_laps = raw
    return act


# FIT (minimal, read-only decoder) -------------------------------------------

FIT_EPOCH = datetime(1989, 12, 31, tzinfo=timezone.utc)

# base type id -> (struct fmt char, size, invalid value)
_FIT_BASE = {
    0x00: ("B", 1, 0xFF), 0x01: ("b", 1, 0x7F), 0x02: ("B", 1, 0xFF),
    0x83: ("h", 2, 0x7FFF), 0x84: ("H", 2, 0xFFFF), 0x85: ("i", 4, 0x7FFFFFFF),
    0x86: ("I", 4, 0xFFFFFFFF), 0x07: ("s", 1, None), 0x88: ("f", 4, None),
    0x89: ("d", 8, None), 0x0A: ("B", 1, 0x00), 0x8B: ("H", 2, 0x0000),
    0x8C: ("I", 4, 0x00000000), 0x0D: ("B", 1, 0xFF), 0x8E: ("q", 8, 0x7FFFFFFFFFFFFFFF),
    0x8F: ("Q", 8, 0xFFFFFFFFFFFFFFFF), 0x90: ("Q", 8, 0),
}


def fit_messages(path):
    """Yield (global_msg_num, {field_num: value}) for every data message."""
    with open(path, "rb") as f:
        buf = f.read()
    pos = 0
    while pos + 12 <= len(buf):
        hsize = buf[pos]
        if buf[pos + 8:pos + 12] != b".FIT":
            break
        data_size = struct.unpack_from("<I", buf, pos + 4)[0]
        p = pos + hsize
        end = p + data_size
        defs = {}
        last_ts = None
        while p < end:
            h = buf[p]
            p += 1
            if h & 0x80:  # compressed timestamp header
                local = (h >> 5) & 0x03
                offset = h & 0x1F
                d = defs.get(local)
                if d is None:
                    raise ValueError("FIT: data before definition")
                vals, p = _fit_read(buf, p, d)
                if last_ts is not None:
                    ts = (last_ts & ~0x1F) + offset
                    if offset < (last_ts & 0x1F):
                        ts += 0x20
                    vals[253] = ts
                    last_ts = ts
                yield d["global"], vals
            elif h & 0x40:  # definition
                local = h & 0x0F
                has_dev = bool(h & 0x20)
                arch = buf[p + 1]
                endian = ">" if arch == 1 else "<"
                gnum = struct.unpack_from(endian + "H", buf, p + 2)[0]
                nfields = buf[p + 4]
                p += 5
                fields = []
                for _ in range(nfields):
                    fields.append((buf[p], buf[p + 1], buf[p + 2]))
                    p += 3
                dev_size = 0
                if has_dev:
                    ndev = buf[p]
                    p += 1
                    for _ in range(ndev):
                        dev_size += buf[p + 1]
                        p += 3
                defs[local] = {"global": gnum, "endian": endian, "fields": fields,
                               "dev_size": dev_size}
            else:
                local = h & 0x0F
                d = defs.get(local)
                if d is None:
                    raise ValueError("FIT: data before definition")
                vals, p = _fit_read(buf, p, d)
                if 253 in vals and vals[253] is not None:
                    last_ts = vals[253]
                yield d["global"], vals
        pos = end + 2  # skip file CRC; chained FIT files continue


def _fit_read(buf, p, d):
    vals = {}
    e = d["endian"]
    for num, size, btype in d["fields"]:
        info = _FIT_BASE.get(btype & 0x9F) or _FIT_BASE.get(btype)
        raw = buf[p:p + size]
        p += size
        if info is None:
            continue
        fmt, bsize, invalid = info
        if fmt == "s":
            vals[num] = raw.split(b"\x00", 1)[0].decode("utf-8", "ignore") or None
            continue
        if size < bsize:
            continue
        v = struct.unpack_from(e + fmt, raw, 0)[0]  # first element if array
        if invalid is not None and v == invalid:
            v = None
        if fmt in "fd" and v is not None and (math.isnan(v) or math.isinf(v)):
            v = None
        vals[num] = v
    p += d["dev_size"]
    return vals, p


def _scale(v, scale=1.0, offset=0.0):
    return None if v is None else v / scale - offset


def _load_fit(path):
    recs, laps, sport = [], [], None
    semis = 180.0 / 2 ** 31
    for g, v in fit_messages(path):
        if g == 20:  # record
            ts = v.get(253)
            alt = v.get(78) if v.get(78) is not None else v.get(2)
            spd = v.get(73) if v.get(73) is not None else v.get(6)
            cad = v.get(4)
            if cad is not None and v.get(53) is not None:
                cad = cad + v[53] / 128.0
            recs.append({
                "ts": FIT_EPOCH + timedelta(seconds=ts) if ts is not None else None,
                "lat": v[0] * semis if v.get(0) is not None else None,
                "lon": v[1] * semis if v.get(1) is not None else None,
                "alt": _scale(alt, 5, 500),
                "hr": v.get(3),
                "cad": cad,
                "dist": _scale(v.get(5), 100),
                "speed": _scale(spd, 1000),
                "power": v.get(7),
                "temp": v.get(13),
            })
        elif g == 19:  # lap
            st = v.get(2)
            laps.append({
                "start_ts": FIT_EPOCH + timedelta(seconds=st) if st is not None else None,
                "elapsed": _scale(v.get(7), 1000), "timer": _scale(v.get(8), 1000),
                "distance": _scale(v.get(9), 100), "avg_hr": v.get(15), "max_hr": v.get(16),
            })
        elif g == 18 and v.get(5) is not None:  # session
            sport = _FIT_SPORTS.get(v[5], f"fit_sport_{v[5]}")
        elif g == 12 and sport is None and v.get(0) is not None:  # sport msg
            sport = _FIT_SPORTS.get(v[0], f"fit_sport_{v[0]}")
    act = Activity(recs, [], sport or "unknown")
    act._raw_laps = laps
    return act


# --------------------------------------------------------------------------
# Cleaning
# --------------------------------------------------------------------------

MAX_SPEED = {"running": 12.0, "cycling": 30.0, "hiking": 6.0, "swimming": 3.0,
             "rowing": 8.0, "training": 12.0}


def clean(act):
    """Normalise an Activity in place and return it.

    - sorts by time, drops duplicate timestamps
    - computes t (seconds from start) from ts when needed
    - fills dist from GPS when missing, speed from dist when missing
    - removes impossible HR, power, speed and GPS jumps (sets to None)
    - builds laps with start_t / end_t
    """
    recs = act.records
    for r in recs:
        for k in FIELDS:
            r.setdefault(k, None)
        r.setdefault("ts", None)
    have_ts = sum(1 for r in recs if r.get("ts") is not None)
    if have_ts >= max(2, len(recs) // 2):
        recs = [r for r in recs if r.get("ts") is not None]
        recs.sort(key=lambda r: r["ts"])
        t0 = recs[0]["ts"]
        act.start_time = t0
        for r in recs:
            r["t"] = (r["ts"] - t0).total_seconds()
    else:
        if any(r.get("t") is None for r in recs):
            for i, r in enumerate(recs):
                if r.get("t") is None:
                    r["t"] = float(i)
            act.notes.append("No timestamps found; assumed 1 sample per second.")
        recs.sort(key=lambda r: r["t"])
        t0 = recs[0]["t"] if recs else 0.0
        for r in recs:
            r["t"] -= t0
    # dedupe timestamps (keep last)
    dedup = []
    for r in recs:
        if dedup and r["t"] == dedup[-1]["t"]:
            dedup[-1] = r
        else:
            dedup.append(r)
    recs = dedup
    removed = {"hr": 0, "power": 0, "gps": 0, "speed": 0}
    vmax = MAX_SPEED.get(act.sport, 30.0)
    # sanity on sensor values
    for r in recs:
        if r["hr"] is not None and not (30 <= r["hr"] <= 230):
            r["hr"] = None
            removed["hr"] += 1
        if r["power"] is not None and not (0 <= r["power"] <= 2500):
            r["power"] = None
            removed["power"] += 1
        if r["lat"] is not None and (abs(r["lat"]) > 90 or abs(r["lon"] or 0) > 180 or
                                     (r["lat"] == 0 and r["lon"] == 0)):
            r["lat"] = r["lon"] = None
            removed["gps"] += 1
    # GPS jump filter
    prev = None
    for r in recs:
        if r["lat"] is None or r["lon"] is None:
            continue
        if prev is not None:
            dt = r["t"] - prev["t"]
            d = haversine(prev["lat"], prev["lon"], r["lat"], r["lon"])
            if dt > 0 and d / dt > vmax * 1.5 and d > 50:
                r["lat"] = r["lon"] = None
                removed["gps"] += 1
                continue
        prev = r
    # distance from GPS if missing
    if not any(r["dist"] is not None for r in recs):
        total, prev = 0.0, None
        gps_pts = 0
        for r in recs:
            if r["lat"] is not None and r["lon"] is not None:
                if prev is not None:
                    total += haversine(prev["lat"], prev["lon"], r["lat"], r["lon"])
                prev = r
                gps_pts += 1
                r["dist"] = total
        if gps_pts:
            act.notes.append("Distance computed from GPS points (haversine).")
            _ffill(recs, "dist")
    else:
        _ffill(recs, "dist")
        # enforce monotonic distance
        best = None
        for r in recs:
            if r["dist"] is None:
                continue
            if best is not None and r["dist"] < best:
                r["dist"] = best
            best = r["dist"]
    # speed from distance when missing
    if not any(r["speed"] is not None for r in recs) and any(r["dist"] is not None for r in recs):
        ts = [r["t"] for r in recs]
        ds = [r["dist"] for r in recs]
        for i, r in enumerate(recs):
            a, b = max(0, i - 2), min(len(recs) - 1, i + 2)
            if ds[a] is None or ds[b] is None or ts[b] == ts[a]:
                continue
            r["speed"] = (ds[b] - ds[a]) / (ts[b] - ts[a])
        act.notes.append("Speed derived from distance (5-sample centred difference).")
    for r in recs:
        if r["speed"] is not None and (r["speed"] < 0 or r["speed"] > vmax):
            r["speed"] = None
            removed["speed"] += 1
    if any(removed.values()):
        act.notes.append("Removed implausible values: " +
                         ", ".join(f"{k}={v}" for k, v in removed.items() if v))
    act.records = recs
    act.laps = _build_laps(act)
    return act


def _ffill(recs, key):
    last = None
    for r in recs:
        if r[key] is None:
            r[key] = last
        else:
            last = r[key]
    # back-fill the leading Nones with the first value
    first = next((r[key] for r in recs if r[key] is not None), None)
    for r in recs:
        if r[key] is None:
            r[key] = first
        else:
            break


def _build_laps(act):
    recs = act.records
    if not recs:
        return []
    out = []
    raw = getattr(act, "_raw_laps", None)
    if raw:
        for i, lp in enumerate(raw):
            if lp.get("start_index") is not None and lp.get("end_index") is not None:
                si = max(0, min(len(recs) - 1, int(lp["start_index"])))
                ei = max(0, min(len(recs) - 1, int(lp["end_index"])))
                st, en = recs[si]["t"], recs[ei]["t"]
            elif lp.get("start_ts") is not None and act.start_time is not None:
                st = (lp["start_ts"] - act.start_time).total_seconds()
                dur = lp.get("elapsed") or lp.get("timer") or 0.0
                en = st + dur
            else:
                continue
            out.append({"index": i + 1, "start_t": st, "end_t": en,
                        "elapsed": lp.get("elapsed") or (en - st),
                        "timer": lp.get("timer"), "distance": lp.get("distance"),
                        "avg_hr": lp.get("avg_hr"), "max_hr": lp.get("max_hr"),
                        "name": lp.get("name")})
        # make consecutive laps contiguous where elapsed is missing
        for a, b in zip(out, out[1:]):
            if b["start_t"] < a["end_t"] or (a["end_t"] - a["start_t"]) <= 0:
                a["end_t"] = b["start_t"]
        if out and out[-1]["end_t"] <= out[-1]["start_t"]:
            out[-1]["end_t"] = recs[-1]["t"]
        return out
    ids = getattr(act, "_lap_ids", None)
    if ids and len(ids) == len(recs):
        cur, start = ids[0], recs[0]["t"]
        idx = 1
        for r, lid in zip(recs[1:], ids[1:]):
            if lid != cur:
                out.append({"index": idx, "start_t": start, "end_t": r["t"], "name": None})
                idx += 1
                cur, start = lid, r["t"]
        out.append({"index": idx, "start_t": start, "end_t": recs[-1]["t"], "name": None})
        for lp in out:
            lp["elapsed"] = lp["end_t"] - lp["start_t"]
    return out


# --------------------------------------------------------------------------
# Segments and resampling
# --------------------------------------------------------------------------


def resample_1hz(act, max_gap=10.0, fields=("dist", "speed", "hr", "power", "cad", "alt",
                                             "lat", "lon")):
    """Return a list of per-second dicts from t=0 to the end.

    Gaps up to max_gap seconds are linearly interpolated. Longer gaps (watch
    paused or signal loss) are filled with speed=0, power=0, distance held,
    and other fields None, and marked paused=True.
    """
    recs = act.records
    if not recs:
        return []
    T = int(math.floor(recs[-1]["t"]))
    series = {}
    for f in fields:
        pts = [(r["t"], r[f]) for r in recs if r.get(f) is not None]
        series[f] = ([p[0] for p in pts], [p[1] for p in pts])
    ts_all = [r["t"] for r in recs]
    import bisect
    out = []
    for s in range(T + 1):
        i = bisect.bisect_right(ts_all, s)
        prev_t = ts_all[i - 1] if i > 0 else ts_all[0]
        next_t = ts_all[i] if i < len(ts_all) else ts_all[-1]
        paused = (next_t - prev_t) > max_gap and prev_t < s < next_t
        row = {"t": s, "paused": paused}
        for f in fields:
            xs, ys = series[f]
            if not xs:
                row[f] = None
                continue
            if paused:
                if f == "dist":
                    row[f] = interp(prev_t, xs, ys)
                elif f in ("speed", "power"):
                    row[f] = 0.0
                else:
                    row[f] = None
                continue
            j = bisect.bisect_right(xs, s)
            # don't interpolate across big holes in this specific field
            if 0 < j < len(xs) and xs[j] - xs[j - 1] > max_gap:
                row[f] = None if f not in ("dist",) else ys[j - 1]
            elif j == 0 and xs[0] - s > max_gap:
                row[f] = None
            elif j == len(xs) and s - xs[-1] > max_gap:
                row[f] = ys[-1] if f == "dist" else None
            else:
                row[f] = interp(s, xs, ys)
        out.append(row)
    return out


def slice_records(act, start_t, end_t):
    return [r for r in act.records if start_t <= r["t"] <= end_t]


def segment_stats(act, start_t, end_t, moving_speed=None):
    """Summary stats for a time window of the activity."""
    rs = slice_records(act, start_t, end_t)
    out = {"start_t": start_t, "end_t": end_t, "elapsed": end_t - start_t}
    if not rs:
        return out
    d = [r["dist"] for r in rs if r["dist"] is not None]
    # distance at window edges by interpolation for accuracy
    xs = [r["t"] for r in act.records if r["dist"] is not None]
    ys = [r["dist"] for r in act.records if r["dist"] is not None]
    if xs:
        out["distance"] = max(0.0, interp(end_t, xs, ys) - interp(start_t, xs, ys))
    elif d:
        out["distance"] = d[-1] - d[0]
    else:
        out["distance"] = None
    if out.get("distance") and out["elapsed"] > 0:
        out["avg_speed"] = out["distance"] / out["elapsed"]
    else:
        out["avg_speed"] = None
    out["avg_hr"] = mean(r["hr"] for r in rs)
    out["max_hr"] = max((r["hr"] for r in rs if r["hr"] is not None), default=None)
    out["avg_power"] = mean(r["power"] for r in rs)
    out["avg_cad"] = mean(r["cad"] for r in rs if r["cad"])
    alts = [r["alt"] for r in rs if r["alt"] is not None]
    if alts:
        out["alt_change"] = alts[-1] - alts[0]
        g, l = elevation_gain(alts)
        out["gain"], out["loss"] = g, l
    return out


def moving_time(act, min_speed=0.5, max_gap=10.0):
    """Seconds spent moving: sample intervals <= max_gap with speed >= min_speed."""
    recs = act.records
    if not recs:
        return 0.0
    has_speed = any(r["speed"] is not None for r in recs)
    total = 0.0
    for a, b in zip(recs, recs[1:]):
        dt = b["t"] - a["t"]
        if dt <= 0 or dt > max_gap:
            continue
        if not has_speed or (b["speed"] is not None and b["speed"] >= min_speed):
            total += dt
    return total


def best_window_avg(values, window):
    """Max average over any contiguous window (values at 1 Hz, None->0)."""
    vals = [v if v is not None else 0.0 for v in values]
    if len(vals) < window or window <= 0:
        return None, None
    s = sum(vals[:window])
    best, best_i = s, 0
    for i in range(window, len(vals)):
        s += vals[i] - vals[i - window]
        if s > best:
            best, best_i = s, i - window + 1
    return best / window, best_i


def best_distance_in_time(sec_rows, window):
    """Max distance covered in any `window` seconds (1 Hz rows with dist)."""
    ds = [r["dist"] for r in sec_rows]
    if len(ds) <= window or ds[0] is None:
        return None, None
    best, best_i = -1.0, 0
    for i in range(0, len(ds) - window):
        a, b = ds[i], ds[i + window]
        if a is None or b is None:
            continue
        if b - a > best:
            best, best_i = b - a, i
    return (best, best_i) if best >= 0 else (None, None)


# --------------------------------------------------------------------------
# Privacy
# --------------------------------------------------------------------------


def trim_privacy(act, radius_m=500.0, home=None, trim_start_end=True, strip_all=False):
    """Remove GPS near start/end (and/or an explicit home point).

    home: (lat, lon) tuple or None. Distance, HR, power etc. stay intact; only
    lat/lon are blanked, so analysis results do not change.
    Returns the number of points blanked.
    """
    pts = [r for r in act.records if r["lat"] is not None and r["lon"] is not None]
    if strip_all:
        for r in pts:
            r["lat"] = r["lon"] = None
        act.notes.append("All GPS coordinates removed.")
        return len(pts)
    if not pts:
        return 0
    centres = []
    if trim_start_end:
        centres += [(pts[0]["lat"], pts[0]["lon"]), (pts[-1]["lat"], pts[-1]["lon"])]
    if home:
        centres.append(tuple(home))
    n = 0
    for r in pts:
        if any(haversine(r["lat"], r["lon"], c[0], c[1]) <= radius_m for c in centres):
            r["lat"] = r["lon"] = None
            n += 1
    act.notes.append(f"Privacy trim: GPS removed within {radius_m:.0f} m of "
                     f"{'start/end' if trim_start_end else ''}{' and home' if home else ''} "
                     f"({n} points).")
    return n


# --------------------------------------------------------------------------
# Writers
# --------------------------------------------------------------------------


def write_csv(act, path):
    cols = ["t", "ts", "lat", "lon", "alt", "dist", "speed", "hr", "cad", "power", "temp"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in act.records:
            w.writerow([r["ts"].isoformat() if (c == "ts" and r.get("ts")) else
                        ("" if r.get(c) is None else
                         (round(r[c], 7) if isinstance(r[c], float) else r[c]))
                        for c in cols])


def write_gpx(act, path):
    out = io.StringIO()
    out.write('<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="athlete-skills" '
              'xmlns="http://www.topografix.com/GPX/1/1" '
              'xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1">\n'
              f'<trk><type>{act.sport}</type><trkseg>\n')
    for r in act.records:
        if r["lat"] is None or r["lon"] is None:
            continue
        out.write(f'<trkpt lat="{r["lat"]:.7f}" lon="{r["lon"]:.7f}">')
        if r["alt"] is not None:
            out.write(f"<ele>{r['alt']:.1f}</ele>")
        if r.get("ts"):
            out.write(f"<time>{r['ts'].strftime('%Y-%m-%dT%H:%M:%SZ')}</time>")
        if r["hr"] is not None or r["cad"] is not None:
            out.write("<extensions><gpxtpx:TrackPointExtension>")
            if r["hr"] is not None:
                out.write(f"<gpxtpx:hr>{int(r['hr'])}</gpxtpx:hr>")
            if r["cad"] is not None:
                out.write(f"<gpxtpx:cad>{int(r['cad'])}</gpxtpx:cad>")
            out.write("</gpxtpx:TrackPointExtension></extensions>")
        out.write("</trkpt>\n")
    out.write("</trkseg></trk></gpx>\n")
    with open(path, "w") as f:
        f.write(out.getvalue())


def to_jsonable(obj):
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, float):
        return round(obj, 4)
    return obj


def write_json(obj, path):
    with open(path, "w") as f:
        json.dump(to_jsonable(obj), f, indent=2)


def channels_summary(act):
    names = {"lat": "GPS", "alt": "altitude", "hr": "heart rate", "cad": "cadence",
             "dist": "distance", "speed": "speed", "power": "power", "temp": "temperature"}
    return [label for k, label in names.items() if act.has(k)]
