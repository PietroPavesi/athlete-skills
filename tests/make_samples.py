"""Generate synthetic activity files for testing EPICALLY skills.

All data is made up. GPS tracks sit on a fictional loop, not anyone's route.
Usage: python tests/make_samples.py [out_dir]
"""
import json
import math
import os
import random
import struct
import sys
from datetime import datetime, timedelta, timezone

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "samples")
os.makedirs(OUT, exist_ok=True)
START = datetime(2026, 11, 1, 8, 0, 0, tzinfo=timezone.utc)
LAT0, LON0 = 45.0, 9.0  # synthetic origin

# ---------------------------------------------------------------- helpers


def loop_position(dist_m, radius=800.0):
    """Point on a circular fictional loop for a given distance travelled."""
    ang = dist_m / radius
    dlat = (radius * math.sin(ang)) / 111320.0
    dlon = (radius * (1 - math.cos(ang))) / (111320.0 * math.cos(math.radians(LAT0)))
    return LAT0 + dlat, LON0 + dlon


def simulate(segments, hr_rest=60, seed=1, cad_fn=None):
    """segments: list of (duration_s, speed_ms, target_hr, power, grade, label).
    Returns per-second samples."""
    rnd = random.Random(seed)
    out, dist, alt, hr = [], 0.0, 120.0, 90.0
    t = 0
    for dur, spd, thr, pw, grade, label in segments:
        for _ in range(int(dur)):
            v = max(0.0, spd * (1 + rnd.gauss(0, 0.03)))
            dist += v
            alt += v * grade
            hr += (thr - hr) / 25.0 + rnd.gauss(0, 0.6)
            p = None if pw is None else max(0, pw * (1 + rnd.gauss(0, 0.08)))
            cad = cad_fn(v, label, rnd) if cad_fn else None
            out.append({"t": t, "dist": dist, "speed": v, "alt": alt, "hr": hr,
                        "power": p, "cad": cad, "label": label})
            t += 1
    for s in out:
        s["lat"], s["lon"] = loop_position(s["dist"])
        s["ts"] = START + timedelta(seconds=s["t"])
    return out


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- writers


def write_tcx(path, samples, sport, laps):
    """laps: list of (start_idx, end_idx_exclusive)."""
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2" '
             'xmlns:ns3="http://www.garmin.com/xmlschemas/ActivityExtension/v2">',
             f'<Activities><Activity Sport="{sport}"><Id>{iso(START)}</Id>']
    for a, b in laps:
        seg = samples[a:b]
        dur = seg[-1]["t"] - seg[0]["t"] + 1
        dist = seg[-1]["dist"] - (samples[a - 1]["dist"] if a > 0 else 0)
        ahr = sum(s["hr"] for s in seg) / len(seg)
        lines.append(f'<Lap StartTime="{iso(seg[0]["ts"])}"><TotalTimeSeconds>{dur}</TotalTimeSeconds>'
                     f'<DistanceMeters>{dist:.1f}</DistanceMeters>'
                     f'<AverageHeartRateBpm><Value>{int(ahr)}</Value></AverageHeartRateBpm><Track>')
        for s in seg:
            cad = f"<Cadence>{int(s['cad'])}</Cadence>" if s.get("cad") is not None else ""
            lines.append(f'<Trackpoint><Time>{iso(s["ts"])}</Time><Position><LatitudeDegrees>{s["lat"]:.7f}'
                         f'</LatitudeDegrees><LongitudeDegrees>{s["lon"]:.7f}</LongitudeDegrees></Position>'
                         f'<AltitudeMeters>{s["alt"]:.1f}</AltitudeMeters><DistanceMeters>{s["dist"]:.1f}'
                         f'</DistanceMeters><HeartRateBpm><Value>{int(s["hr"])}</Value></HeartRateBpm>{cad}'
                         f'</Trackpoint>')
        lines.append("</Track></Lap>")
    lines.append("</Activity></Activities></TrainingCenterDatabase>")
    with open(path, "w") as f:
        f.write("\n".join(lines))


def write_gpx(path, samples, sport):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<gpx version="1.1" creator="synthetic" xmlns="http://www.topografix.com/GPX/1/1" '
             'xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1">',
             f'<trk><type>{sport}</type><trkseg>']
    for s in samples:
        ext = f"<gpxtpx:hr>{int(s['hr'])}</gpxtpx:hr>"
        if s.get("cad") is not None:
            ext += f"<gpxtpx:cad>{int(s['cad'])}</gpxtpx:cad>"
        lines.append(f'<trkpt lat="{s["lat"]:.7f}" lon="{s["lon"]:.7f}"><ele>{s["alt"]:.1f}</ele>'
                     f'<time>{iso(s["ts"])}</time><extensions><gpxtpx:TrackPointExtension>{ext}'
                     f'</gpxtpx:TrackPointExtension></extensions></trkpt>')
    lines.append("</trkseg></trk></gpx>")
    with open(path, "w") as f:
        f.write("\n".join(lines))


# FIT encoder (minimal) ---------------------------------------------------
_CRC = [0x0000, 0xCC01, 0xD801, 0x1400, 0xF001, 0x3C00, 0x2800, 0xE401,
        0xA001, 0x6C00, 0x7800, 0xB401, 0x5000, 0x9C01, 0x8801, 0x4400]


def fit_crc(data, crc=0):
    for byte in data:
        tmp = _CRC[crc & 0xF]
        crc = (crc >> 4) & 0x0FFF
        crc = crc ^ tmp ^ _CRC[byte & 0xF]
        tmp = _CRC[crc & 0xF]
        crc = (crc >> 4) & 0x0FFF
        crc = crc ^ tmp ^ _CRC[(byte >> 4) & 0xF]
    return crc


_BT = {"enum": (0x00, "B", 0xFF), "u8": (0x02, "B", 0xFF), "u16": (0x84, "H", 0xFFFF),
       "s32": (0x85, "i", 0x7FFFFFFF), "u32": (0x86, "I", 0xFFFFFFFF)}


class FitWriter:
    def __init__(self):
        self.body = bytearray()
        self.defs = {}

    def define(self, local, gnum, fields):
        """fields: list of (field_num, type_name)."""
        self.defs[local] = fields
        self.body += bytes([0x40 | local, 0, 0]) + struct.pack("<H", gnum) + bytes([len(fields)])
        for num, tn in fields:
            bt, fmt, _ = _BT[tn]
            self.body += bytes([num, struct.calcsize(fmt), bt])

    def data(self, local, values, compressed_offset=None):
        if compressed_offset is not None:
            self.body.append(0x80 | (local << 5) | (compressed_offset & 0x1F))
        else:
            self.body.append(local)
        for num, tn in self.defs[local]:
            _, fmt, inv = _BT[tn]
            v = values.get(num)
            self.body += struct.pack("<" + fmt, inv if v is None else int(round(v)))

    def save(self, path):
        hdr = bytearray([14, 0x20]) + struct.pack("<H", 2132) + struct.pack("<I", len(self.body)) + b".FIT"
        hdr += struct.pack("<H", fit_crc(hdr))
        data = bytes(hdr) + bytes(self.body)
        data += struct.pack("<H", fit_crc(data))
        with open(path, "wb") as f:
            f.write(data)


FIT_EPOCH = datetime(1989, 12, 31, tzinfo=timezone.utc)


def fts(dt):
    return int((dt - FIT_EPOCH).total_seconds())


def write_fit(path, samples, sport_enum, laps, gps=True, compressed_every=0):
    w = FitWriter()
    w.define(0, 0, [(0, "enum"), (1, "u16"), (4, "u32")])
    w.data(0, {0: 4, 1: 255, 4: fts(START)})
    rec_fields = [(253, "u32"), (3, "u8"), (4, "u8"), (5, "u32"), (7, "u16"), (78, "u32"), (73, "u32")]
    if gps:
        rec_fields += [(0, "s32"), (1, "s32")]
    w.define(1, 20, rec_fields)
    # local 3 = record without timestamp, for compressed timestamp headers
    w.define(3, 20, [f for f in rec_fields if f[0] != 253])
    k = 2 ** 31 / 180.0
    for i, s in enumerate(samples):
        vals = {253: fts(s["ts"]), 3: s["hr"], 4: s.get("cad"), 5: s["dist"] * 100,
                7: s.get("power"), 78: (s["alt"] + 500) * 5, 73: s["speed"] * 1000}
        if gps:
            vals[0], vals[1] = s["lat"] * k, s["lon"] * k
        if compressed_every and i % compressed_every and i > 0:
            w.data(3, vals, compressed_offset=fts(s["ts"]) & 0x1F)
        else:
            w.data(1, vals)
    w.define(2, 19, [(253, "u32"), (2, "u32"), (7, "u32"), (8, "u32"), (9, "u32"), (15, "u8")])
    for a, b in laps:
        seg = samples[a:b]
        dur = seg[-1]["t"] - seg[0]["t"] + 1
        dist = seg[-1]["dist"] - (samples[a - 1]["dist"] if a > 0 else 0)
        w.data(2, {253: fts(seg[-1]["ts"]), 2: fts(seg[0]["ts"]), 7: dur * 1000, 8: dur * 1000,
                   9: dist * 100, 15: sum(s["hr"] for s in seg) / len(seg)})
    w.define(4, 18, [(253, "u32"), (2, "u32"), (5, "enum"), (7, "u32")])
    w.data(4, {253: fts(samples[-1]["ts"]), 2: fts(START), 5: sport_enum,
               7: (samples[-1]["t"] + 1) * 1000})
    w.save(path)


def laps_by_label(samples):
    laps, a = [], 0
    for i in range(1, len(samples) + 1):
        if i == len(samples) or samples[i]["label"] != samples[a]["label"]:
            laps.append((a, i))
            a = i
    return laps


# ---------------------------------------------------------------- samples

def run_cad(v, label, rnd):
    return 0 if v < 0.3 else 78 + 6 * v + rnd.gauss(0, 1)  # per-leg, like FIT/TCX


def make_intervals():
    segs = [(600, 2.78, 140, None, 0, "wu")]
    for i in range(6):
        segs.append((180, 4.44 - 0.03 * i, 172, None, 0, f"rep{i}"))  # ~800 m
        segs.append((90, 2.0, 135, None, 0, f"rec{i}"))
    segs.append((480, 2.7, 138, None, 0, "cd"))
    s = simulate(segs, seed=2, cad_fn=run_cad)
    write_tcx(os.path.join(OUT, "run_intervals.tcx"), s, "Running", [(0, len(s))])


def make_long_run():
    s = simulate([(4200, 3.12, 150, None, 0, "steady")], seed=3, cad_fn=run_cad)
    # add HR drift: +0.0035 bpm per second after 10 min (~ +20 bpm by end)
    for x in s:
        x["hr"] += max(0, x["t"] - 600) * 0.0035
    write_gpx(os.path.join(OUT, "run_long_drift.gpx"), s, "running")


def make_race():
    """10 km race, fast start and a fade: about 4:10/km for 5 km, then slower."""
    segs = [(1250, 4.0, 172, None, 0, "first5"), (779, 3.85, 178, None, 0, "km6to8"),
            (552, 3.62, 182, None, 0, "km9to10")]
    s = simulate(segs, seed=7, cad_fn=run_cad)
    write_gpx(os.path.join(OUT, "race_10k.gpx"), s, "running")


def make_indoor_workout():
    """Trainer ride as CSV: 10 min @150 W, 4 x (5 min @280 W, 3 min @140 W), 5 min @130 W.
    The last two efforts fade a little; recording starts 40 s before the plan."""
    segs = [(40, 5.0, 100, 90, 0, "pre"), (600, 8.0, 125, 150, 0, "wu")]
    for i, pw in enumerate([282, 279, 268, 255]):
        segs.append((300, 9.5, 160 + 3 * i, pw, 0, f"on{i}"))
        segs.append((180, 7.5, 135, 140, 0, f"off{i}"))
    segs.append((300, 7.2, 120, 130, 0, "cd"))
    s = simulate(segs, seed=8, cad_fn=lambda v, label, rnd: 88 + rnd.gauss(0, 2))
    with open(os.path.join(OUT, "ride_indoor_workout.csv"), "w") as f:
        f.write("time,distance,speed,power,heart_rate,cadence\n")
        for x in s:
            f.write(f"{x['t']},{x['dist']:.1f},{x['speed']:.2f},{x['power']:.0f},{x['hr']:.0f},{x['cad']:.0f}\n")


def make_ride(faster=False):
    def ride_cad(v, label, rnd):
        return 0 if label.startswith("desc") else 88 + rnd.gauss(0, 3)
    if faster:  # same route, climbs ridden harder: same distances, shorter times
        segs = [(1200, 8.3, 135, 190, 0.0, "flat1"), (1400, 3.643, 165, 275, 0.06, "climb1"),
                (420, 12.0, 120, 0, -0.06, "desc1"), (960, 8.3, 138, 195, 0.0, "flat2"),
                (650, 3.123, 172, 295, 0.08, "climb2"), (200, 11.0, 118, 0, -0.07, "desc2"),
                (300, 7.5, 125, 150, 0.0, "flat3")]
        s = simulate(segs, seed=4, cad_fn=ride_cad)
        write_fit(os.path.join(OUT, "ride_climbs_later.fit"), s, 2, laps_by_label(s), compressed_every=4)
        return
    segs = [
        (1200, 8.3, 135, 190, 0.0, "flat1"),       # 10 km flat
        (1500, 3.4, 160, 255, 0.06, "climb1"),     # ~5.1 km @ 6%
        (420, 12.0, 120, 0, -0.06, "desc1"),       # ~5 km descent, coasting
        (960, 8.3, 138, 195, 0.0, "flat2"),        # ~8 km flat
        (700, 2.9, 168, 275, 0.08, "climb2"),      # ~2 km @ 8%
        (200, 11.0, 118, 0, -0.07, "desc2"),
        (300, 7.5, 125, 150, 0.0, "flat3"),
    ]
    s = simulate(segs, seed=4, cad_fn=ride_cad)
    write_fit(os.path.join(OUT, "ride_climbs.fit"), s, 2, laps_by_label(s), compressed_every=4)


HYROX_STATIONS = [("skierg", 270), ("sled_push", 200), ("sled_pull", 260), ("burpee_broad_jumps", 330),
                  ("row", 285), ("farmers_carry", 110), ("sandbag_lunges", 300), ("wall_balls", 400)]


def make_hyrox(with_rox=False):
    segs = []
    for i, (name, dur) in enumerate(HYROX_STATIONS):
        run_speed = 1000.0 / (285 + 9 * i)  # fading runs: 4:45 -> 5:48 /km
        segs.append((1000.0 / run_speed, run_speed, 165 + i, None, 0, f"run{i + 1}"))
        if with_rox:
            segs.append((35 + i, 1.5, 160, None, 0, f"roxin{i + 1}"))
        station_speed = {"sled_push": 0.25, "sled_pull": 0.2, "burpee_broad_jumps": 0.24,
                         "farmers_carry": 1.8, "sandbag_lunges": 0.33}.get(name, 0.0)
        segs.append((dur, station_speed, 172, None, 0, name))
        if with_rox:
            segs.append((25 + i, 1.5, 165, None, 0, f"roxout{i + 1}"))
    s = simulate(segs, seed=5, cad_fn=run_cad)
    laps = laps_by_label(s)
    if with_rox:
        write_tcx(os.path.join(OUT, "hyrox_sim_32laps.tcx"), s, "Other", laps)
    else:
        write_fit(os.path.join(OUT, "hyrox_sim_16laps.fit"), s, 4, laps, gps=False)


def make_hyrox_splits():
    rows = ["segment,time"]
    times = [("Run 1", "4:31"), ("SkiErg", "4:20"), ("Run 2", "4:52"), ("Sled Push", "3:05"),
             ("Run 3", "5:01"), ("Sled Pull", "4:30"), ("Run 4", "5:10"), ("Burpee Broad Jumps", "5:40"),
             ("Run 5", "5:05"), ("Row", "4:45"), ("Run 6", "5:15"), ("Farmers Carry", "1:55"),
             ("Run 7", "5:22"), ("Sandbag Lunges", "5:10"), ("Run 8", "5:30"), ("Wall Balls", "6:45"),
             ("Roxzone", "7:40")]
    rows += [f"{a},{b}" for a, b in times]
    with open(os.path.join(OUT, "hyrox_splits_sim2.csv"), "w") as f:
        f.write("\n".join(rows) + "\n")
    # an earlier, slower sim for progress comparison
    slower = []
    for a, b in times:
        m, s = b.split(":")
        sec = int(m) * 60 + int(s)
        sec = int(sec * (1.06 if a.startswith("Run") else 1.10))
        slower.append(f"{a},{sec // 60}:{sec % 60:02d}")
    with open(os.path.join(OUT, "hyrox_splits_sim1.csv"), "w") as f:
        f.write("segment,time\n" + "\n".join(slower) + "\n")


def make_strava_json():
    s = simulate([(300, 2.6, 135, None, 0, "a"), (1500, 3.0, 152, None, 0.0, "b")], seed=6)
    data = {"sport_type": "Run",
            "streams": {"time": [x["t"] for x in s], "distance": [round(x["dist"], 1) for x in s],
                        "heart_rate": [int(x["hr"]) for x in s],
                        "velocity_smooth": [round(x["speed"], 2) for x in s],
                        "altitude": [round(x["alt"], 1) for x in s]}}
    with open(os.path.join(OUT, "strava_streams_run.json"), "w") as f:
        json.dump(data, f)


def make_activity_list():
    """Synthetic list_activities-style summaries for trend analysis (12 weeks)."""
    rnd = random.Random(9)
    acts = []
    day = datetime(2026, 8, 10, 7, 0)
    for d in range(84):
        dt = day + timedelta(days=d)
        if dt.weekday() in (0, 2, 4, 6):
            km = rnd.uniform(6, 10) if dt.weekday() != 6 else rnd.uniform(14, 20)
            km *= 1 + d / 200
            spd = rnd.uniform(2.9, 3.2) + d / 2000
            acts.append({"id": str(1000 + d), "name": "Run", "sport_type": "Run",
                         "start_local": dt.isoformat(),
                         "summary": {"distance": km * 1000, "moving_time": km * 1000 / spd,
                                     "elapsed_time": km * 1000 / spd + 60, "elevation_gain": rnd.uniform(5, 80),
                                     "avg_speed": spd, "relative_effort": int(km * 7)}})
        if dt.weekday() == 3:
            acts.append({"id": str(5000 + d), "name": "Ride", "sport_type": "Ride",
                         "start_local": dt.replace(hour=18).isoformat(),
                         "summary": {"distance": 30000, "moving_time": 3600, "elapsed_time": 3700,
                                     "elevation_gain": 300, "avg_speed": 8.3, "relative_effort": 60}})
    with open(os.path.join(OUT, "strava_activity_list.json"), "w") as f:
        json.dump({"activities": acts}, f)


def make_strava_hyrox_with_laps():
    """Connector-shaped JSON (streams + laps with start/end indices) built from the 16-lap FIT."""
    import bisect
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "common"))
    import athlete_core as ec
    a = ec.load_activity(os.path.join(OUT, "hyrox_sim_16laps.fit"))
    ts = [r["t"] for r in a.records]
    streams = {"time": ts, "distance": [round(r["dist"], 1) for r in a.records],
               "heart_rate": [int(r["hr"]) for r in a.records]}
    laps = []
    for lp in a.laps:
        si = bisect.bisect_left(ts, lp["start_t"])
        ei = min(len(ts) - 1, bisect.bisect_left(ts, lp["end_t"]))
        laps.append({"elapsed_time": lp["end_t"] - lp["start_t"], "moving_time": lp["end_t"] - lp["start_t"],
                     "start_index": si, "end_index": ei, "distance": 0, "avg_hr": 150})
    with open(os.path.join(OUT, "strava_hyrox_with_laps.json"), "w") as f:
        json.dump({"sport_type": "Workout", "streams": streams, "laps": laps}, f)


if __name__ == "__main__":
    make_intervals()
    make_long_run()
    make_ride()
    make_ride(faster=True)
    make_race()
    make_indoor_workout()
    make_hyrox(False)
    make_hyrox(True)
    make_hyrox_splits()
    make_strava_json()
    make_activity_list()
    make_strava_hyrox_with_laps()
    print("Samples written to", os.path.abspath(OUT))
    for n in sorted(os.listdir(OUT)):
        print(" ", n, os.path.getsize(os.path.join(OUT, n)), "bytes")
