"""Build the Dubai vector map used by index.html.

Source: Overture Maps Foundation open data (release 2026-12-16.0), read straight
from the public S3 bucket. Roads, coastline and water are derived from
OpenStreetMap (ODbL); district points come from Overture divisions.

    pip install pyarrow shapely
    python tools/build_dubai_map.py            # writes data/dubai-map.json and data/dubai-streets.json

Set HTTPS_PROXY if your network needs one; pyarrow's S3 client is pointed at it.
"""
import json, os, pickle, sys
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as pafs
import shapely
from shapely import box, wkb
from shapely.ops import linemerge, unary_union

RELEASE = "2026-12-16.0"
W, S, E, N = 55.10, 25.02, 55.45, 25.31          # Dubai, Marina to Mirdif
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"overture-dubai-{RELEASE}.pkl")

# District labels shown on the map (Overture division names, English).
DISTRICTS = ["Deira", "Bur Dubai", "Al Karama", "Al Satwa", "Jumeirah 1", "Jumeirah 2", "Jumeirah 3", "Al Wasl",
             "Downtown Dubai", "Business Bay", "Al Quoz", "Al Barsha", "Dubai Marina", "Palm Jumeirah",
             "Umm Suqeim", "Al Safa", "Mirdif", "Al Rashidiya", "Al Warqa", "Al Qusais", "Hor Al Anz",
             "Nad Al Sheba", "Dubai Hills", "Dubai Festival City", "Ras Al Khor", "International City",
             "Dubai Silicon Oasis", "Al Garhoud", "Oud Metha", "Zabeel", "Emirates Hills", "Jumeirah Lakes Towers",
             "Al Sufouh", "Dubai International Airport", "Al Mamzar", "Al Nahda", "Muhaisnah", "Al Twar",
             "Jumeirah Village Circle", "Al Barsha South", "Meydan", "Al Jaddaf", "Trade Centre", "Port Rashid",
             "World Islands", "Dubai Design District", "Al Mizhar", "Arabian Ranches", "The Springs"]


def download():
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", **({"proxy_options": proxy} if proxy else {}))
    base = f"overturemaps-us-west-2/release/{RELEASE}/"
    inb = ((pc.field("bbox", "xmax") >= W) & (pc.field("bbox", "xmin") <= E)
           & (pc.field("bbox", "ymax") >= S) & (pc.field("bbox", "ymin") <= N))

    def get(path, cols, extra=None):
        d = ds.dataset(base + path, filesystem=fs, format="parquet")
        t = d.to_table(filter=inb if extra is None else inb & extra, columns=cols)
        print(path, t.num_rows, file=sys.stderr)
        return t.to_pylist()

    return {
        "div": get("theme=divisions/type=division", ["names", "subtype", "geometry"]),
        "water": get("theme=base/type=water", ["names", "subtype", "class", "geometry"]),
        "land": get("theme=base/type=land", ["subtype", "class", "geometry"]),
        "seg": get("theme=transportation/type=segment", ["class", "geometry"], pc.field("subtype") == "road"),
    }


def enc_num(v):
    v = ~(v << 1) if v < 0 else (v << 1)
    out = ""
    while v >= 0x20:
        out += chr((0x20 | (v & 0x1F)) + 63)
        v >>= 5
    return out + chr(v + 63)


def enc(coords):
    """Google encoded polyline, precision 5, lat/lon order."""
    s, plat, plon = "", 0, 0
    for x, y in coords:
        la, lo = round(y * 1e5), round(x * 1e5)
        s += enc_num(la - plat) + enc_num(lo - plon)
        plat, plon = la, lo
    return s


def lines(g):
    if g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [g]
    return [l for p in getattr(g, "geoms", []) for l in lines(p)]


def rings(g):
    polys = [g] if g.geom_type == "Polygon" else [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]
    return [[enc(p.exterior.coords)] + [enc(i.coords) for i in p.interiors if shapely.Polygon(i).area > 2e-7]
            for p in polys if p.area >= 4e-7]


def main():
    if os.path.exists(CACHE):
        o = pickle.load(open(CACHE, "rb"))
    else:
        o = download()
        pickle.dump(o, open(CACHE, "wb"))
    B = box(W, S, E, N)
    out = {"bounds": [[S, W], [N, E]]}

    land = [wkb.loads(r["geometry"]) for r in o["land"] if r["subtype"] == "land"]
    out["land"] = rings(unary_union([g.intersection(B) for g in land]).simplify(0.00006))

    water = []
    for r in o["water"]:
        if r["subtype"] in ("ocean", "human_made") or r["class"] in ("swimming_pool", "reflecting_pool", "wastewater"):
            continue
        g = wkb.loads(r["geometry"])
        if g.geom_type in ("Polygon", "MultiPolygon") and g.area >= 1.5e-6:
            water.append(g.intersection(B))
    out["water"] = rings(unary_union(water).simplify(0.00004))

    groups = {"m": ["motorway"], "t": ["trunk", "primary"], "s": ["secondary"], "q": ["tertiary"],
              "r": ["residential", "unclassified", "living_street"]}
    tol = {"m": 0.00004, "t": 0.00004, "s": 0.00004, "q": 0.00005, "r": 0.00008}
    minlen = {"m": 0, "t": 0, "s": 0.0002, "q": 0.0002, "r": 0.0005}
    by = {k: [] for k in groups}
    for r in o["seg"]:
        for k, cl in groups.items():
            if r["class"] in cl:
                by[k].append(wkb.loads(r["geometry"]))
                break
    roads = {}
    for k, gs in by.items():
        merged = linemerge(unary_union(gs).intersection(B))
        roads[k] = [enc(l.simplify(tol[k]).coords) for l in lines(merged) if l.length > minlen[k]]
    streets = roads.pop("r")
    out["roads"] = roads

    seen, labels = set(), []
    for r in o["div"]:
        nm = r["names"] or {}
        en = dict(nm.get("common") or []).get("en") or nm.get("primary")
        if r["subtype"] in ("macrohood", "neighborhood", "locality") and en in DISTRICTS and en not in seen:
            p = wkb.loads(r["geometry"])
            if p.geom_type == "Point" and B.contains(p):
                seen.add(en)
                labels.append([en, round(p.y, 4), round(p.x, 4)])
    out["districts"] = labels

    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    out["source"] = "(c) OpenStreetMap contributors (ODbL) and Overture Maps Foundation, release " + RELEASE
    with open(os.path.join(ROOT, "data", "dubai-map.json"), "w") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    with open(os.path.join(ROOT, "data", "dubai-streets.json"), "w") as f:
        json.dump(streets, f, separators=(",", ":"))
    print("districts:", len(labels), "missing:", sorted(set(DISTRICTS) - seen), file=sys.stderr)


if __name__ == "__main__":
    main()
