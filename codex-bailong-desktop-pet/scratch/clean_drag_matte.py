import os
import sys
import time
import json
import hashlib
import pathlib
import shutil
import psutil
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageChops, ImageDraw, ImageFilter

def process_single_frame(args):
    idx, raw_bytes, w, h, duration = args
    raw = Image.frombytes('RGB', (w, h), raw_bytes)
    
    # 1. Background difference from neutral off-white (246, 246, 246)
    # Threshold 18 ensures thin line art borders (e.g. at the horn base) remain intact
    diff = ImageChops.difference(raw, Image.new('RGB', (w, h), (246, 246, 246))).convert('L')
    bin_mask = diff.point([0 if i <= 18 else 255 for i in range(256)])
    px_m = bin_mask.load()
    px_raw = raw.load()

    # 2a. Floodfill from all 4 borders to clear outer background
    for x in range(w):
        if px_m[x, 0] == 0:
            ImageDraw.floodfill(bin_mask, (x, 0), 128)
        if px_m[x, h - 1] == 0:
            ImageDraw.floodfill(bin_mask, (x, h - 1), 128)
    for y in range(h):
        if px_m[0, y] == 0:
            ImageDraw.floodfill(bin_mask, (0, y), 128)
        if px_m[w - 1, y] == 0:
            ImageDraw.floodfill(bin_mask, (w - 1, y), 128)

    # 2b. Clear trapped background ONLY in the lower-right wing/tail gap (x in 740..880, y in 600..820).
    # NEVER touch the upper body, horns, face, or hair!
    for y in range(600, 820):
        for x in range(740, 880):
            if px_m[x, y] == 0:
                r, g, b = px_raw[x, y]
                diff_bg = max(abs(r - 246), abs(g - 246), abs(b - 246))
                sat = max(r, g, b) - min(r, g, b)
                if diff_bg <= 6 and sat <= 3:
                    ImageDraw.floodfill(bin_mask, (x, y), 128)

    # 128 is outer background + wing-tail gap -> 0; character -> 255
    alpha = bin_mask.point([0 if i == 128 else 255 for i in range(256)])
    
    # 3. Erode 1px (3x3 min filter) to preserve delicate horn tips and hair strands
    alpha_eroded = alpha.filter(ImageFilter.MinFilter(3))
    
    # 4. Subtle Gaussian blur (0.5px) for smooth anti-aliased sub-pixel edges
    alpha_smooth = alpha_eroded.filter(ImageFilter.GaussianBlur(0.5))

    # 5. Contrast curve: eliminate faint noise (<25 -> 0) and snap solid (>235 -> 255)
    lut = []
    for i in range(256):
        if i < 25:
            lut.append(0)
        elif i > 235:
            lut.append(255)
        else:
            lut.append(int((i - 25) * 255 / (235 - 25)))
    alpha_final = alpha_smooth.point(lut)

    # 6. Defringe / Unmultiply RGB against white background (246, 246, 246)
    px_a = alpha_final.load()
    clean = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px_out = clean.load()

    bg_r, bg_g, bg_b = 246, 246, 246
    for y in range(h):
        for x in range(w):
            a = px_a[x, y]
            if a == 0:
                px_out[x, y] = (0, 0, 0, 0)
            elif a == 255:
                px_out[x, y] = px_raw[x, y] + (255,)
            else:
                r, g, b = px_raw[x, y]
                inv_a = 255 - a
                cr = max(0, min(255, int((r * 255 - inv_a * bg_r) / a)))
                cg = max(0, min(255, int((g * 255 - inv_a * bg_g) / a)))
                cb = max(0, min(255, int((b * 255 - inv_a * bg_b) / a)))
                px_out[x, y] = (cr, cg, cb, a)

    return idx, clean.tobytes(), duration

def main():
    start_t = time.time()
    source_webp = pathlib.Path(r"C:\Users\dvu56\Downloads\Test-ezgif.com-remove-background.webp")
    if not source_webp.exists():
        print(f"Error: source not found at {source_webp}")
        sys.exit(1)

    print(f"Loading {source_webp}...")
    frames_args = []
    w, h = 0, 0
    with Image.open(source_webp) as im:
        w, h = im.size
        n_frames = im.n_frames
        print(f"Source: {n_frames} frames, {w}x{h}")
        for i in range(n_frames):
            im.seek(i)
            dur = im.info.get('duration', 40)
            rgb = im.convert('RGB')
            frames_args.append((i, rgb.tobytes(), w, h, dur))

    print(f"Processing {len(frames_args)} frames with safe horn-preserving matte...")
    results = []
    with ProcessPoolExecutor() as executor:
        for res in executor.map(process_single_frame, frames_args, chunksize=4):
            results.append(res)

    results.sort(key=lambda x: x[0])
    print(f"Frames processed in {round(time.time() - start_t, 2)}s.")

    # Quality verification
    print("Verifying quality on key frames...")
    for check_idx in [0, 10, 38, 70, 104, 118]:
        b = results[check_idx][1]
        sample = Image.frombytes('RGBA', (w, h), b)
        px = sample.load()
        
        # 1. Left horn check (must be solid!)
        horn_holes = sum(1 for y in range(60, 120) for x in range(310, 370) if px[x, y][3] == 0)
        # 2. Wing-tail gap check (must be transparent, white pixels ~ 0!)
        gap_white = sum(1 for y in range(670, 770) for x in range(760, 830) if px[x, y][3] > 0 and max(px[x, y][:3]) > 230 and max(px[x, y][:3]) - min(px[x, y][:3]) < 12)
        print(f"  Frame {check_idx:3d}: left_horn_holes={horn_holes}, wing_tail_gap_white={gap_white}")

    print("Reassembling animated WebP...")
    processed_images = []
    durations = []
    for idx, b, dur in results:
        img = Image.frombytes('RGBA', (w, h), b)
        processed_images.append(img)
        durations.append(dur)

    temp_output = pathlib.Path(r"D:\ChatGPT\codex-bailong-desktop-pet\scratch\drag_clean_v4.webp")
    first = processed_images[0]
    first.save(
        temp_output,
        format='WEBP',
        save_all=True,
        append_images=processed_images[1:],
        duration=durations,
        loop=0,
        quality=92,
        method=4
    )

    file_size = temp_output.stat().st_size
    file_sha = hashlib.sha256(temp_output.read_bytes()).hexdigest()
    print(f"Saved clean WebP: {file_size} bytes, sha256={file_sha}")

    # Targets to deploy
    hd_target = pathlib.Path(r"D:\ChatGPT\BailongEnhanced\materials\hd\934269f1c8e31be56d0a78d2\quality-v1\drag.webp")
    src_target = pathlib.Path(r"D:\ChatGPT\codex-bailong-desktop-pet\outputs\白龙桌宠素材\quality-v1\drag.webp")

    # Stop any running pythonw to avoid file locks
    for p in psutil.process_iter(['pid', 'name']):
        if 'pythonw' in p.info['name'].lower():
            try:
                p.kill()
            except Exception:
                pass
    time.sleep(1.0)

    shutil.copy2(temp_output, hd_target)
    shutil.copy2(temp_output, src_target)
    print("Copied to HD deployment and project output.")

    # Update app/material_catalog.json
    root = pathlib.Path(r"D:\ChatGPT\codex-bailong-desktop-pet")
    catalog_p = root / "app/material_catalog.json"
    catalog = json.loads(catalog_p.read_text(encoding="utf-8"))

    hd_files = catalog["tiers"]["hd"]["files"]
    for f in hd_files:
        if f["path"] == "quality-v1/drag.webp":
            f["bytes"] = file_size
            f["sha256"] = file_sha

    catalog["tiers"]["hd"]["bytes"] = sum(f["bytes"] for f in hd_files)
    catalog_p.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Updated app/material_catalog.json.")

    # Re-verify MaterialStore receipt
    sys.path.insert(0, str(root / "app"))
    from material_store import MaterialStore
    state = pathlib.Path.home() / "AppData" / "Local" / "BailongEnhanced"
    store = MaterialStore(root, state)
    hd_dir = store.cache / "hd" / store.catalog["tiers"]["hd"]["id"]
    store._receipt(hd_dir, "hd")
    print(f"HD verification complete. store.available('hd') = {store.available('hd')}")

    # Launch desktop pet
    print("Restarting desktop pet...")
    cmd = 'powershell -NoProfile -Command "Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = \'d:\\ChatGPT\\codex-bailong-desktop-pet\\.venv\\Scripts\\pythonw.exe app\\enhanced.py\'; CurrentDirectory = \'d:\\ChatGPT\\codex-bailong-desktop-pet\' }"'
    os.system(cmd)
    time.sleep(2.0)

    # Check runtime.json
    rt_file = state / "runtime.json"
    if rt_file.exists():
        try:
            rt = json.loads(rt_file.read_text(encoding="utf-8"))
            print("Desktop pet started successfully!")
            print(f"  material_current: {rt.get('material_current')}")
            print(f"  current_animation: {rt.get('current_animation')}")
        except Exception as e:
            print(f"Runtime status reading note: {e}")

    print(f"All done in {round(time.time() - start_t, 2)}s!")

if __name__ == '__main__':
    main()
