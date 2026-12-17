"""COCO bbox AP and synchronized single-image timing for eval_model."""
from time import perf_counter
import numpy as np


def ap_metrics(evaluator):
    """Call after COCOeval.evaluate() and accumulate(), before rounding."""
    p = evaluator.params
    if (p.iouType != "bbox" or not p.useCats or
            not np.allclose(p.iouThrs, np.linspace(.5, .95, 10)) or
            not np.allclose(p.recThrs, np.linspace(0., 1., 101))):
        raise ValueError("Expected class-aware COCO bbox IoUs and 101 recall points")
    precision = evaluator.eval["precision"][:, :, :, list(p.areaRngLbl).index("all"),
                                            list(p.maxDets).index(100)]
    def mean_valid(values):
        valid = values[values > -1]
        return float(valid.mean()) if valid.size else None

    result = {"mAP": mean_valid(precision)}
    for i, threshold in enumerate(range(50, 100, 5)):
        result[f"AP{threshold}"] = mean_valid(precision[i])
    return result


def benchmark(step, loader, device, warmup=16, repeats=5):
    """step accepts one CPU batch, moves it to device and returns final detections.
    Pass a re-iterable batch-size-1 loader, model in eval mode and a torch device.
    Warm up separately so every image counts in every timed pass.
    """
    import torch
    device = torch.device(device)
    if device.type not in ("cpu", "cuda") or repeats < 1 or warmup < 0:
        raise ValueError("Expected CPU or CUDA, repeats >= 1 and warmup >= 0")
    if getattr(loader, "batch_size", 1) != 1:
        raise ValueError("Use batch_size=1")
    sync = (lambda: torch.cuda.synchronize(device)) if device.type == "cuda" else (lambda: None)
    durations = []
    counts = []
    with torch.no_grad():
        it = iter(loader)
        for _ in range(warmup):
            batch = next(it, None)
            if batch is None:
                it = iter(loader)
                batch = next(it, None)
                if batch is None:
                    raise ValueError("Empty loader")
            step(batch)
        del it
        for _ in range(repeats):
            start_count = len(durations)
            for batch in loader:
                sync()
                start = perf_counter()
                output = step(batch)
                sync()
                durations.append(perf_counter() - start)
                del output
            counts.append(len(durations) - start_count)
    if not durations or len(set(counts)) != 1 or not all(0 < x < float("inf") for x in durations):
        raise ValueError("Check timed samples and elapsed times")
    seconds = sum(durations)
    n = len(durations)
    return {"FPS": n / seconds, "latency_ms": seconds * 1000 / n,
            "timed_images": n, "images_per_pass": counts[0],
            "warmup": warmup, "repeats": repeats, "seconds": seconds}


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval

    parser = argparse.ArgumentParser(description="One split, COCO bbox predictions")
    parser.add_argument("annotations")
    parser.add_argument("predictions")
    parser.add_argument("output")
    args = parser.parse_args()
    gt = COCO(args.annotations)
    if any(a["id"] <= 0 for a in gt.dataset["annotations"]):
        raise ValueError("Use a copy with positive annotation IDs. Keep image and category IDs.")
    rows = json.loads(Path(args.predictions).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or any(row["category_id"] not in gt.cats for row in rows):
        raise ValueError("Expected COCO results with original category IDs")
    if rows:
        dt = gt.loadRes(rows)
    else:
        dt = COCO()
        dt.dataset = dict(images=gt.dataset["images"], categories=gt.dataset["categories"],
                          annotations=[])
        dt.createIndex()
    ev = COCOeval(gt, dt, "bbox")
    ev.evaluate()
    ev.accumulate()
    metrics = ap_metrics(ev)
    payload = json.dumps(metrics, indent=2, allow_nan=False)
    with open(args.output, "x", encoding="utf-8") as file:
        file.write(payload + "\n")
    print(payload)
