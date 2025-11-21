
# postprocess_pipeline.py
# Tailored pipeline to process captures from CineLR7 inspection missions.
import os, glob, json, math, shutil, subprocess
import numpy as np, cv2
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

BASE = os.getcwd()
CAPDIR = os.path.join(BASE, "captures")
OUTDIR = os.path.join(BASE, "output")
os.makedirs(OUTDIR, exist_ok=True)

def load_pairs(capdir):
    metas = sorted(glob.glob(os.path.join(capdir, "meta_*.json")))
    pairs = []
    for m in metas:
        meta = json.load(open(m))
        pairs.append({"meta": meta, "rgb": os.path.join(capdir, meta["rgb"]), "thermal": os.path.join(capdir, meta["thermal"])})
    return pairs

def simple_thermal_mosaic(pairs, out_path):
    # simplified mosaic: place normalized thermal patches using lat/lon offsets (planar approx)
    lats = [p["meta"]["lat"] for p in pairs if p["meta"]["lat"]]
    lons = [p["meta"]["lon"] for p in pairs if p["meta"]["lon"]]
    if not lats: raise RuntimeError("No GPS metadata")
    meanlat = sum(lats)/len(lats)
    meters_per_deg_lat = 111132.92 - 559.82*math.cos(2*math.radians(meanlat))
    meters_per_deg_lon = 111412.84*math.cos(math.radians(meanlat))
    def ll_to_xy(lat, lon):
        x = (lon - min(lons)) * meters_per_deg_lon
        y = (max(lats) - lat) * meters_per_deg_lat
        return x, y
    coords = [ll_to_xy(p["meta"]["lat"], p["meta"]["lon"]) for p in pairs]
    xs = [c[0] for c in coords]; ys = [c[1] for c in coords]
    pad = 10
    minx, maxx = min(xs)-pad, max(xs)+pad
    miny, maxy = min(ys)-pad, max(ys)+pad
    res = 0.05
    wpx = int(math.ceil((maxx-minx)/res)); hpx = int(math.ceil((maxy-miny)/res))
    mosaic = np.zeros((hpx, wpx), dtype=np.float32); count = np.zeros_like(mosaic, dtype=np.uint16)
    for p, (cx, cy) in zip(pairs, coords):
        th = np.load(p["thermal"])
        thn = (th - th.min())/(th.max()-th.min()+1e-6)
        th_img = (thn*255).astype(np.uint8)
        th_large = cv2.resize(th_img, (50,50))
        ix = int((cx-minx)/res); iy = int((cy-miny)/res)
        x0 = max(0, ix-25); x1 = min(wpx, ix+25); y0 = max(0, iy-25); y1 = min(hpx, iy+25)
        sx0 = 25-(ix-x0); sy0 = 25-(iy-y0); sx1 = sx0+(x1-x0); sy1 = sy0+(y1-y0)
        mosaic[y0:y1, x0:x1] += th_large[sy0:sy1, sx0:sx1]; count[y0:y1, x0:x1] += 1
    avg = np.zeros_like(mosaic); mask = count>0; avg[mask] = mosaic[mask]/count[mask]
    out_png = out_path
    cv2.imwrite(out_png, (avg).astype(np.uint8))
    return out_png

def detect_hotspots(image_path, threshold=30):
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    blur = cv2.GaussianBlur(img, (9,9), 0)
    _, th = cv2.threshold(blur, threshold, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    hotspots = [cv2.boundingRect(c) for c in contours]
    return hotspots

def generate_report(mosaic_png, hotspots, out_pdf):
    c = canvas.Canvas(out_pdf, pagesize=A4)
    c.drawString(40, 820, "CineLR7 Automated Inspection Report")
    c.drawString(40, 800, "Date: " + datetime.utcnow().isoformat()+"Z")
    c.drawString(40, 780, f"Thermal mosaic: {mosaic_png}")
    c.drawString(40, 760, f"Detected hotspots: {len(hotspots)}")
    y = 720
    for i, h in enumerate(hotspots[:20]):
        c.drawString(40, y, f"{i+1}. bbox: {h}")
        y -= 16
    c.showPage(); c.save()
    return out_pdf

if __name__ == "__main__":
    pairs = load_pairs(CAPDIR)
    print("Pairs found:", len(pairs))
    mosaic = os.path.join(OUTDIR, "thermal_mosaic.png")
    simple_thermal_mosaic(pairs, mosaic)
    hotspots = detect_hotspots(mosaic, threshold=30)
    report = generate_report(mosaic, hotspots, os.path.join(OUTDIR, "report.pdf"))
    print("Report:", report)
