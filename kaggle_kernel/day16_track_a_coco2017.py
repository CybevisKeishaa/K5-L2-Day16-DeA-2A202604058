"""
Day 16 - Track A (2A202604058):
Finding more images with missed small persons (height < 32 px) on COCO 2017 val2017.
Compares SAHI-style 2x2 Tiled Inference Disagreement (proposed, unsupervised, deterministic)
against Random Sampling (baseline, seed=16) on an isolated unlabeled candidate pool.
"""

import csv
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

# Install ultralytics if not available
try:
    import ultralytics
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "ultralytics"])
    import ultralytics

import numpy as np
import torch
from PIL import Image, ImageDraw
from ultralytics import YOLO

# =========================
# 1. Configuration
# =========================
GROUP_ID = "2A202604058"
CHECKED_DATE = "2026-11-30"
CHECKED_BY = "2A202604058"

SPLIT_SEED = 42
DEV_SIZE = 1000  # 1,000 dev images; remaining 4,000 -> pool
BASELINE_SEED = 16
TOP_K = 50

SMALL_H_MAX = 32.0        # Person bbox height < 32 px
STD_CONF_THR = 0.30       # Standard detector confidence threshold
IOU_MATCH_THR = 0.50      # IoU threshold for verifying a detection matches GT
TILE_OVERLAP = 0.20       # 2x2 grid with 20% overlap
TILE_BASE_CONF = 0.20     # Minimum conf stored during tiled pass for dev tuning
IMGSZ = 640
BATCH_SIZE = 32

# Flickr licenses that allow derivative works + redistribution with attribution
# 4: CC BY 2.0, 5: CC BY-SA 2.0, 7: No known copyright restrictions, 8: US Gov Work
SHAREABLE_LICENSE_IDS = {4, 5, 7, 8}

OUTPUT_DIR = Path(".")
EVIDENCE_DIR = OUTPUT_DIR / "evidence"
EXAMPLES_DIR = EVIDENCE_DIR / "examples"
EXAMPLES_DIR.mkdir(parents=True, exist_ok=True)


# =========================
# 2. Locate COCO 2017 val2017
# =========================
def find_coco_paths():
    candidates = [
        Path("/kaggle/input/coco-2017-dataset/coco2017"),
        Path("/kaggle/input/datasets/awsaf49/coco-2017-dataset/coco2017"),
        Path("data/raw/coco2017"),
    ]
    for root in candidates:
        ann = root / "annotations" / "instances_val2017.json"
        imgs = root / "val2017"
        if ann.exists() and imgs.exists():
            return ann, imgs

    # Fallback: search under /kaggle/input
    kaggle_input = Path("/kaggle/input")
    if kaggle_input.exists():
        for ann in kaggle_input.rglob("instances_val2017.json"):
            imgs = ann.parent.parent / "val2017"
            if imgs.exists():
                return ann, imgs
    raise FileNotFoundError("Could not locate COCO 2017 instances_val2017.json and val2017/")


# =========================
# 3. Geometry & Matching Helpers
# =========================
def compute_iou_matrix(boxes_a: np.ndarray, boxes_b: np.ndarray) -> np.ndarray:
    """Compute IoU matrix between boxes_a (N, 4) and boxes_b (M, 4) in xyxy format."""
    if len(boxes_a) == 0 or len(boxes_b) == 0:
        return np.zeros((len(boxes_a), len(boxes_b)), dtype=np.float32)
    x1 = np.maximum(boxes_a[:, None, 0], boxes_b[None, :, 0])
    y1 = np.maximum(boxes_a[:, None, 1], boxes_b[None, :, 1])
    x2 = np.minimum(boxes_a[:, None, 2], boxes_b[None, :, 2])
    y2 = np.minimum(boxes_a[:, None, 3], boxes_b[None, :, 3])
    inter = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    area_a = np.maximum(0.0, boxes_a[:, 2] - boxes_a[:, 0]) * np.maximum(0.0, boxes_a[:, 3] - boxes_a[:, 1])
    area_b = np.maximum(0.0, boxes_b[:, 2] - boxes_b[:, 0]) * np.maximum(0.0, boxes_b[:, 3] - boxes_b[:, 1])
    union = area_a[:, None] + area_b[None, :] - inter
    return np.where(union > 0, inter / union, 0.0)


def nms_xyxy(boxes: np.ndarray, scores: np.ndarray, iou_thr: float = 0.50):
    """Simple class-agnostic NMS returning kept indices."""
    if len(boxes) == 0:
        return []
    order = np.argsort(-scores)
    keep = []
    while len(order) > 0:
        i = order[0]
        keep.append(int(i))
        if len(order) == 1:
            break
        ious = compute_iou_matrix(boxes[i : i + 1], boxes[order[1:]])[0]
        order = order[1:][ious < iou_thr]
    return keep


def get_missed_small_gt(gt_boxes_xyxy: np.ndarray, pred_boxes_xyxy: np.ndarray):
    """Return indices of GT small person boxes (h < SMALL_H_MAX) missed by pred_boxes (IoU < IOU_MATCH_THR)."""
    if len(gt_boxes_xyxy) == 0:
        return []
    heights = gt_boxes_xyxy[:, 3] - gt_boxes_xyxy[:, 1]
    small_indices = np.where(heights < SMALL_H_MAX)[0]
    if len(small_indices) == 0:
        return []
    if len(pred_boxes_xyxy) == 0:
        return small_indices.tolist()
    ious = compute_iou_matrix(gt_boxes_xyxy[small_indices], pred_boxes_xyxy)
    max_ious = ious.max(axis=1)
    missed = [int(small_indices[k]) for k in range(len(small_indices)) if max_ious[k] < IOU_MATCH_THR]
    return missed


# =========================
# 4. Standard & Tiled Inference (UNSUPERVISED - NO LABELS USED)
# =========================
def make_2x2_tiles(img: Image.Image, overlap: float = TILE_OVERLAP):
    """Split PIL image into 4 overlapping quadrants; return list of (crop_pil, x_off, y_off)."""
    w, h = img.size
    tw = int(round(w * (0.5 + overlap / 2.0)))
    th = int(round(h * (0.5 + overlap / 2.0)))
    tw = max(1, min(tw, w))
    th = max(1, min(th, h))
    xs = [0, max(0, w - tw)]
    ys = [0, max(0, h - th)]
    tiles = []
    for y0 in ys:
        for x0 in xs:
            crop = img.crop((x0, y0, x0 + tw, y0 + th))
            tiles.append((crop, x0, y0))
    return tiles


def run_inference_on_ids(model: YOLO, image_ids, img_meta, img_dir: Path, device: str):
    """
    Runs:
      1) Standard YOLOv8n inference (imgsz=640, conf=0.30, class=person)
      2) SAHI-style 2x2 tiled YOLOv8n inference (imgsz=640, conf=TILE_BASE_CONF, class=person)
    Returns dicts mapping image_id -> np.ndarray of shape (N, 5) [x1, y1, x2, y2, conf].
    Uses ONLY raw images (zero ground-truth access).
    """
    std_preds = {}
    tile_preds = {}
    t0 = time.time()

    for start in range(0, len(image_ids), BATCH_SIZE):
        batch_ids = image_ids[start : start + BATCH_SIZE]
        pil_imgs = []
        for iid in batch_ids:
            p = img_dir / img_meta[iid]["file_name"]
            with Image.open(p) as im:
                pil_imgs.append(im.convert("RGB"))

        # Pass 1: Standard inference (conf >= STD_CONF_THR)
        std_results = model.predict(
            pil_imgs,
            imgsz=IMGSZ,
            conf=STD_CONF_THR,
            classes=[0],  # COCO person class in YOLO
            device=device,
            verbose=False,
        )
        for iid, res in zip(batch_ids, std_results):
            if res.boxes is not None and len(res.boxes) > 0:
                xyxy = res.boxes.xyxy.cpu().numpy().astype(np.float32)
                confs = res.boxes.conf.cpu().numpy().astype(np.float32)[:, None]
                std_preds[iid] = np.hstack([xyxy, confs])
            else:
                std_preds[iid] = np.zeros((0, 5), dtype=np.float32)

        # Pass 2: 2x2 Tiled inference (SAHI-style)
        all_crops = []
        crop_meta = []  # (iid, x_off, y_off)
        for iid, im in zip(batch_ids, pil_imgs):
            for crop, x0, y0 in make_2x2_tiles(im, overlap=TILE_OVERLAP):
                all_crops.append(crop)
                crop_meta.append((iid, x0, y0))

        tile_results = model.predict(
            all_crops,
            imgsz=IMGSZ,
            conf=TILE_BASE_CONF,
            classes=[0],
            device=device,
            batch=64,
            verbose=False,
        )

        per_img_boxes = defaultdict(list)
        for (iid, x0, y0), res in zip(crop_meta, tile_results):
            if res.boxes is not None and len(res.boxes) > 0:
                xyxy = res.boxes.xyxy.cpu().numpy().astype(np.float32)
                confs = res.boxes.conf.cpu().numpy().astype(np.float32)
                xyxy[:, [0, 2]] += x0
                xyxy[:, [1, 3]] += y0
                for b, c in zip(xyxy, confs):
                    per_img_boxes[iid].append([b[0], b[1], b[2], b[3], c])

        for iid in batch_ids:
            raw = per_img_boxes.get(iid, [])
            if len(raw) == 0:
                tile_preds[iid] = np.zeros((0, 5), dtype=np.float32)
            else:
                arr = np.array(raw, dtype=np.float32)
                keep = nms_xyxy(arr[:, :4], arr[:, 4], iou_thr=0.50)
                tile_preds[iid] = arr[keep]

        done = min(start + BATCH_SIZE, len(image_ids))
        if done % 512 == 0 or done == len(image_ids):
            elapsed = time.time() - t0
            print(f"  Processed {done}/{len(image_ids)} images in {elapsed:.1f}s")

    return std_preds, tile_preds


def score_image_proposed(std_arr: np.ndarray, tile_arr: np.ndarray, tile_conf_thr: float):
    """
    Unsupervised score for how likely an image contains missed small persons:
    Finds tiled person detections with height < SMALL_H_MAX and conf >= tile_conf_thr
    that have NO matching standard detection (IoU < IOU_MATCH_THR).
    Score = max_conf + 0.15 * count_unmatched_small (0.0 if none).
    """
    if len(tile_arr) == 0:
        return 0.0, np.zeros((0, 5), dtype=np.float32)
    heights = tile_arr[:, 3] - tile_arr[:, 1]
    mask = (heights < SMALL_H_MAX) & (tile_arr[:, 4] >= tile_conf_thr)
    cand = tile_arr[mask]
    if len(cand) == 0:
        return 0.0, np.zeros((0, 5), dtype=np.float32)

    if len(std_arr) > 0:
        ious = compute_iou_matrix(cand[:, :4], std_arr[:, :4])
        unmatched_mask = ious.max(axis=1) < IOU_MATCH_THR
        unmatched = cand[unmatched_mask]
    else:
        unmatched = cand

    if len(unmatched) == 0:
        return 0.0, np.zeros((0, 5), dtype=np.float32)

    score = float(unmatched[:, 4].max() + 0.15 * len(unmatched))
    return score, unmatched


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def draw_example_image(
    img_path: Path,
    out_path: Path,
    gt_boxes: np.ndarray,
    missed_gt_idx: list,
    std_arr: np.ndarray,
    unmatched_tile_arr: np.ndarray,
    title_text: str,
):
    """Render annotated visual evidence image with legend banner."""
    with Image.open(img_path) as im:
        img = im.convert("RGB")

    w, h = img.size
    banner_h = 44
    canvas = Image.new("RGB", (w, h + banner_h), (20, 24, 30))
    canvas.paste(img, (0, banner_h))
    draw = ImageDraw.Draw(canvas)

    # Banner text
    draw.text((8, 6), title_text, fill=(255, 255, 255))
    draw.text(
        (8, 24),
        "RED: Missed small GT (<32px) | GREEN: Tiled proposal | BLUE: Std YOLOv8n (>=0.30)",
        fill=(210, 220, 230),
    )

    # Blue: standard YOLOv8n predictions
    for b in std_arr:
        draw.rectangle([b[0], b[1] + banner_h, b[2], b[3] + banner_h], outline=(60, 160, 255), width=2)

    # Green: unmatched small tiled proposals
    for b in unmatched_tile_arr:
        draw.rectangle([b[0], b[1] + banner_h, b[2], b[3] + banner_h], outline=(50, 230, 100), width=2)

    # Red: missed small GT persons
    for idx in missed_gt_idx:
        b = gt_boxes[idx]
        draw.rectangle([b[0] - 1, b[1] + banner_h - 1, b[2] + 1, b[3] + banner_h + 1], outline=(255, 60, 60), width=3)

    canvas.save(out_path, format="PNG")


# =========================
# 5. Main Pipeline
# =========================
def main():
    t_start = time.time()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    gpu_name = torch.cuda.get_device_name(0) if device == "cuda" else "CPU"
    print(f"Device: {device} ({gpu_name})")
    print(f"Versions: torch={torch.__version__}, ultralytics={ultralytics.__version__}, numpy={np.__version__}")

    ann_path, img_dir = find_coco_paths()
    print(f"COCO annotations: {ann_path}")
    print(f"COCO images dir : {img_dir}")

    with open(ann_path, "r", encoding="utf-8") as f:
        coco = json.load(f)

    license_map = {lic["id"]: lic for lic in coco["licenses"]}
    img_meta = {im["id"]: im for im in coco["images"]}
    all_img_ids = sorted(img_meta.keys())
    assert len(all_img_ids) == 5000, f"Expected 5000 val2017 images, found {len(all_img_ids)}"

    # Build GT person boxes (category_id == 1, iscrowd == 0) AND crowd flags for error analysis
    gt_person_noncrowd = defaultdict(list)
    gt_person_crowd = defaultdict(list)
    for ann in coco["annotations"]:
        if ann["category_id"] == 1:
            x, y, bw, bh = ann["bbox"]
            box = [x, y, x + bw, y + bh]
            if ann.get("iscrowd", 0) == 0:
                gt_person_noncrowd[ann["image_id"]].append(box)
            else:
                gt_person_crowd[ann["image_id"]].append(box)

    gt_boxes_map = {
        iid: np.array(gt_person_noncrowd[iid], dtype=np.float32)
        if len(gt_person_noncrowd[iid]) > 0
        else np.zeros((0, 4), dtype=np.float32)
        for iid in all_img_ids
    }

    # Deterministic split: dev (1,000) vs pool (4,000)
    rng_split = random.Random(SPLIT_SEED)
    shuffled_ids = list(all_img_ids)
    rng_split.shuffle(shuffled_ids)
    dev_ids = sorted(shuffled_ids[:DEV_SIZE])
    pool_ids = sorted(shuffled_ids[DEV_SIZE:])
    print(f"Split complete: dev={len(dev_ids)}, pool={len(pool_ids)}")

    # Load YOLOv8n pretrained COCO model
    model = YOLO("yolov8n.pt")

    # -------------------------
    # Stage A: Tune on DEV (1,000 images)
    # -------------------------
    print("\n[Stage A] Running standard + 2x2 tiled inference on DEV (1,000 images)...")
    dev_std, dev_tile = run_inference_on_ids(model, dev_ids, img_meta, img_dir, device)

    dev_gt_failure = {
        iid: (len(get_missed_small_gt(gt_boxes_map[iid], dev_std[iid][:, :4])) > 0)
        for iid in dev_ids
    }
    dev_base_rate = sum(dev_gt_failure.values()) / len(dev_ids)
    print(f"DEV base rate of missed small person (<32px): {sum(dev_gt_failure.values())}/{len(dev_ids)} ({dev_base_rate*100:.2f}%)")

    tuning_results = []
    best_thr = 0.30
    best_dev_hits = -1
    for thr in [0.25, 0.30, 0.35, 0.40]:
        scored = []
        for iid in dev_ids:
            sc, _ = score_image_proposed(dev_std[iid], dev_tile[iid], tile_conf_thr=thr)
            scored.append((sc, iid))
        scored.sort(key=lambda x: (-x[0], x[1]))
        top_k_ids = [iid for _, iid in scored[:TOP_K]]
        hits = sum(1 for iid in top_k_ids if dev_gt_failure[iid])
        tuning_results.append({"tile_conf_thr": thr, "dev_hits_at_50": hits, "dev_precision_at_50": hits / TOP_K})
        print(f"  DEV tuning tile_conf_thr={thr:.2f} -> Precision@{TOP_K} = {hits}/{TOP_K} ({hits/TOP_K*100:.1f}%)")
        if hits > best_dev_hits:
            best_dev_hits = hits
            best_thr = thr

    print(f"Frozen tile_conf_thr from DEV: {best_thr:.2f} (DEV Precision@{TOP_K} = {best_dev_hits}/{TOP_K})")

    # -------------------------
    # Stage B: Unlabeled Selection on POOL (4,000 images) - NO GT ACCESS
    # -------------------------
    print("\n[Stage B] Running standard + 2x2 tiled inference on POOL (4,000 images, labels hidden)...")
    pool_std, pool_tile = run_inference_on_ids(model, pool_ids, img_meta, img_dir, device)

    # Baseline: Random sampling without replacement (seed=16)
    rng_base = random.Random(BASELINE_SEED)
    baseline_top_k = rng_base.sample(pool_ids, TOP_K)

    # Proposed: Deterministic ranking using frozen scoring rule
    pool_scored = []
    pool_unmatched_tiles = {}
    for iid in pool_ids:
        sc, unm = score_image_proposed(pool_std[iid], pool_tile[iid], tile_conf_thr=best_thr)
        pool_scored.append((sc, iid))
        pool_unmatched_tiles[iid] = unm
    pool_scored.sort(key=lambda x: (-x[0], x[1]))
    proposed_top_k = [iid for _, iid in pool_scored[:TOP_K]]
    proposed_score_map = {iid: sc for sc, iid in pool_scored}

    # Lists are now LOCKED before opening pool GT labels!
    print(f"Locked Top-{TOP_K} lists for baseline and proposed.")

    # -------------------------
    # Stage C: Unlock POOL GT labels & Verify
    # -------------------------
    print("\n[Stage C] Unlocking POOL GT labels to verify Top-K lists...")
    pool_missed_gt = {}
    pool_verified = {}
    for iid in set(baseline_top_k) | set(proposed_top_k):
        missed_idx = get_missed_small_gt(gt_boxes_map[iid], pool_std[iid][:, :4])
        pool_missed_gt[iid] = missed_idx
        pool_verified[iid] = len(missed_idx) > 0

    # Also compute true pool base rate for reporting context
    all_pool_failures = sum(
        1 for iid in pool_ids if len(get_missed_small_gt(gt_boxes_map[iid], pool_std[iid][:, :4])) > 0
    )

    baseline_hits = sum(1 for iid in baseline_top_k if pool_verified[iid])
    proposed_hits = sum(1 for iid in proposed_top_k if pool_verified[iid])
    baseline_rate = baseline_hits / TOP_K * 100.0
    proposed_rate = proposed_hits / TOP_K * 100.0
    diff_pp = proposed_rate - baseline_rate

    print(f"POOL true failure prevalence: {all_pool_failures}/{len(pool_ids)} ({all_pool_failures/len(pool_ids)*100:.2f}%)")
    print(f"Baseline (Random, seed={BASELINE_SEED}): {baseline_hits}/{TOP_K} ({baseline_rate:.1f}%)")
    print(f"Proposed (SAHI 2x2 Tiled, thr={best_thr:.2f}): {proposed_hits}/{TOP_K} ({proposed_rate:.1f}%)")
    print(f"Improvement: {diff_pp:+.1f} percentage points")

    # -------------------------
    # Stage D: Error Analysis of Proposed False Positives
    # -------------------------
    fp_details = []
    for rank, iid in enumerate(proposed_top_k, start=1):
        if not pool_verified[iid]:
            gt_b = gt_boxes_map[iid]
            heights = (gt_b[:, 3] - gt_b[:, 1]).tolist() if len(gt_b) > 0 else []
            has_crowd = len(gt_person_crowd[iid]) > 0
            # Check if there's a missed medium person (32 <= h < 48)
            near_small_missed = 0
            if len(gt_b) > 0:
                std_b = pool_std[iid][:, :4]
                ious = compute_iou_matrix(gt_b, std_b) if len(std_b) > 0 else np.zeros((len(gt_b), 1))
                max_ious = ious.max(axis=1) if len(std_b) > 0 else np.zeros(len(gt_b))
                for h_val, miou in zip(heights, max_ious):
                    if 32.0 <= h_val < 48.0 and miou < IOU_MATCH_THR:
                        near_small_missed += 1
            fp_details.append({
                "rank": rank,
                "image_id": iid,
                "sample_id": f"coco-val-{iid:012d}",
                "score": round(proposed_score_map[iid], 4),
                "num_gt_person": len(gt_b),
                "has_crowd_person": has_crowd,
                "near_small_missed_32_48px": near_small_missed,
                "license_id": img_meta[iid]["license"],
                "share_allowed": img_meta[iid]["license"] in SHAREABLE_LICENSE_IDS,
            })

    # -------------------------
    # Stage E: Generate Visual Evidence (strictly from share_allowed=yes images!)
    # -------------------------
    example_refs = {}  # iid -> relative path
    example_records = []

    # 1) Pick 2 shareable True Positives from proposed
    tp_picked = 0
    for rank, iid in enumerate(proposed_top_k, start=1):
        if pool_verified[iid] and img_meta[iid]["license"] in SHAREABLE_LICENSE_IDS:
            fname = f"proposed_tp_rank{rank:02d}_id{iid:012d}.png"
            out_p = EXAMPLES_DIR / fname
            rel_p = f"evidence/examples/{fname}"
            draw_example_image(
                img_dir / img_meta[iid]["file_name"],
                out_p,
                gt_boxes_map[iid],
                pool_missed_gt[iid],
                pool_std[iid],
                pool_unmatched_tiles[iid],
                f"Proposed TP | Rank #{rank} | COCO ID {iid} | Missed small GT: {len(pool_missed_gt[iid])}",
            )
            example_refs[iid] = rel_p
            example_records.append({
                "type": "proposed_tp",
                "rank": rank,
                "image_id": iid,
                "sample_id": f"coco-val-{iid:012d}",
                "file": rel_p,
                "license": license_map[img_meta[iid]["license"]]["name"],
                "flickr_url": img_meta[iid].get("flickr_url", ""),
                "missed_small_count": len(pool_missed_gt[iid]),
            })
            tp_picked += 1
            if tp_picked >= 2:
                break

    # 2) Pick 1 shareable False Positive from proposed
    for rank, iid in enumerate(proposed_top_k, start=1):
        if (not pool_verified[iid]) and img_meta[iid]["license"] in SHAREABLE_LICENSE_IDS and iid not in example_refs:
            fname = f"proposed_fp_rank{rank:02d}_id{iid:012d}.png"
            out_p = EXAMPLES_DIR / fname
            rel_p = f"evidence/examples/{fname}"
            draw_example_image(
                img_dir / img_meta[iid]["file_name"],
                out_p,
                gt_boxes_map[iid],
                pool_missed_gt[iid],
                pool_std[iid],
                pool_unmatched_tiles[iid],
                f"Proposed FP | Rank #{rank} | COCO ID {iid} | Missed small GT: 0",
            )
            example_refs[iid] = rel_p
            example_records.append({
                "type": "proposed_fp",
                "rank": rank,
                "image_id": iid,
                "sample_id": f"coco-val-{iid:012d}",
                "file": rel_p,
                "license": license_map[img_meta[iid]["license"]]["name"],
                "flickr_url": img_meta[iid].get("flickr_url", ""),
                "missed_small_count": 0,
            })
            break

    # 3) Pick 1 shareable Baseline negative (or positive if needed)
    for rank, iid in enumerate(baseline_top_k, start=1):
        if (not pool_verified[iid]) and img_meta[iid]["license"] in SHAREABLE_LICENSE_IDS and iid not in example_refs:
            fname = f"baseline_neg_rank{rank:02d}_id{iid:012d}.png"
            out_p = EXAMPLES_DIR / fname
            rel_p = f"evidence/examples/{fname}"
            draw_example_image(
                img_dir / img_meta[iid]["file_name"],
                out_p,
                gt_boxes_map[iid],
                pool_missed_gt[iid],
                pool_std[iid],
                pool_unmatched_tiles[iid],
                f"Baseline Sample | Rank #{rank} | COCO ID {iid} | Verified: False",
            )
            example_refs[iid] = rel_p
            example_records.append({
                "type": "baseline_neg",
                "rank": rank,
                "image_id": iid,
                "sample_id": f"coco-val-{iid:012d}",
                "file": rel_p,
                "license": license_map[img_meta[iid]["license"]]["name"],
                "flickr_url": img_meta[iid].get("flickr_url", ""),
                "missed_small_count": 0,
            })
            break

    # -------------------------
    # Stage F: Write evidence/selected.csv
    # -------------------------
    selected_csv_path = EVIDENCE_DIR / "selected.csv"
    with open(selected_csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["method", "rank", "sample_id", "verified", "reference"])
        for rank, iid in enumerate(baseline_top_k, start=1):
            writer.writerow([
                "baseline",
                rank,
                f"coco-val-{iid:012d}",
                "true" if pool_verified[iid] else "false",
                example_refs.get(iid, "README.md"),
            ])
        for rank, iid in enumerate(proposed_top_k, start=1):
            writer.writerow([
                "proposed",
                rank,
                f"coco-val-{iid:012d}",
                "true" if pool_verified[iid] else "false",
                example_refs.get(iid, "README.md"),
            ])

    # -------------------------
    # Stage G: Write data_manifest.csv (all unique selected samples)
    # -------------------------
    unique_selected_ids = sorted(set(baseline_top_k) | set(proposed_top_k))
    manifest_path = OUTPUT_DIR / "data_manifest.csv"
    with open(manifest_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "sample_id", "source_name", "source_url", "source_version",
            "source_item_id", "access_date", "license_ref", "rights_status",
            "approved_use", "rights_checked_on", "rights_checked_by",
            "share_allowed", "transformations", "checksum", "role", "group_id",
        ])
        for iid in unique_selected_ids:
            meta = img_meta[iid]
            lic = license_map[meta["license"]]
            share_flag = "yes" if meta["license"] in SHAREABLE_LICENSE_IDS else "no"
            checksum = sha256_file(img_dir / meta["file_name"])
            writer.writerow([
                f"coco-val-{iid:012d}",
                "COCO 2017 val2017",
                meta.get("coco_url", f"http://images.cocodataset.org/val2017/{meta['file_name']}"),
                "2017",
                str(iid),
                CHECKED_DATE,
                f"{lic['name']} ({lic['url']})",
                "allowed",
                "lab",
                CHECKED_DATE,
                CHECKED_BY,
                share_flag,
                "none",
                checksum,
                "pool",
                "unknown",
            ])

    # -------------------------
    # Stage H: Write submission.json & evidence/metrics_summary.json
    # -------------------------
    submission = {
        "schema": "day16-codex-v1",
        "group_id": GROUP_ID,
        "track": "A",
        "status": "completed",
        "protocol": {
            "pool": "coco-2017-val2017-pool-4000",
            "evaluation_unit": "image",
            "baseline": {
                "name": "Lấy mẫu ngẫu nhiên không hoàn lại (Random Sampling)",
                "seed": BASELINE_SEED,
            },
            "proposed": {
                "name": f"SAHI-style 2x2 Tiled Inference Disagreement (YOLOv8n, overlap=0.20, tile_conf>={best_thr:.2f})",
                "seed": None,
            },
            "split_rule": f"Tách cố định COCO 2017 val2017 (5.000 ảnh) bằng seed={SPLIT_SEED} thành tập dev (1.000 ảnh) để chọn ngưỡng tile_conf và kho ứng viên pool (4.000 ảnh) độc lập; không dùng nhãn của pool trong bước chọn mẫu.",
            "verification_rule": f"Chỉ mở nhãn COCO instances_val2017.json (category_id=1, iscrowd=0) sau khi đã khóa danh sách Top-{TOP_K}. Đối chiếu với dự đoán YOLOv8n chuẩn (ultralytics {ultralytics.__version__}, imgsz={IMGSZ}, conf={STD_CONF_THR:.2f}, IoU={IOU_MATCH_THR:.2f}).",
            "k": TOP_K,
            "target_failure": f"Ảnh có ít nhất một người (category_id=1, iscrowd=0) với chiều cao khung bao < {int(SMALL_H_MAX)} px bị YOLOv8n (imgsz={IMGSZ}, conf={STD_CONF_THR:.2f}) bỏ sót (IoU < {IOU_MATCH_THR:.2f} với mọi dự đoán lớp person).",
        },
    }
    with open(OUTPUT_DIR / "submission.json", "w", encoding="utf-8") as f:
        json.dump(submission, f, ensure_ascii=False, indent=2)

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "runtime_seconds": round(time.time() - t_start, 2),
        "device": device,
        "gpu_name": gpu_name,
        "versions": {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "ultralytics": ultralytics.__version__,
            "numpy": np.__version__,
        },
        "dataset": {
            "name": "COCO 2017 val2017",
            "total_images": len(all_img_ids),
            "dev_images": len(dev_ids),
            "pool_images": len(pool_ids),
            "dev_failure_count": sum(dev_gt_failure.values()),
            "pool_failure_count": all_pool_failures,
        },
        "dev_tuning": tuning_results,
        "frozen_tile_conf_thr": best_thr,
        "results": {
            "k": TOP_K,
            "baseline_hits": baseline_hits,
            "baseline_rate_pct": round(baseline_rate, 2),
            "proposed_hits": proposed_hits,
            "proposed_rate_pct": round(proposed_rate, 2),
            "diff_percentage_points": round(diff_pp, 2),
            "overlap_between_lists": len(set(baseline_top_k) & set(proposed_top_k)),
            "unique_selected_samples": len(unique_selected_ids),
        },
        "examples": example_records,
        "proposed_false_positives": fp_details,
    }
    with open(EVIDENCE_DIR / "metrics_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n=== DONE! All submission artifacts written successfully. ===")
    print(json.dumps(summary["results"], indent=2))


if __name__ == "__main__":
    main()
