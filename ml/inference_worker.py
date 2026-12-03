import json
import sys
from pathlib import Path

from predict_leaf import load_model_and_classes, predict_image


def main() -> int:
    root_dir = Path(__file__).resolve().parent.parent
    try:
        model, class_names = load_model_and_classes(root_dir)
    except Exception as exc:
        sys.stderr.write(f"Failed to load model: {exc}\n")
        return 2

    # Signal readiness to Node parent process
    sys.stdout.write(json.dumps({"ready": True}) + "\n")
    sys.stdout.flush()

    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
            req_id = req.get("id")
            image_path = Path(req.get("imagePath", ""))
            if not image_path.is_file():
                resp = {"id": req_id, "error": f"Image file not found: {image_path}"}
            else:
                result = predict_image(model, class_names, image_path)
                resp = {"id": req_id, "result": result}
        except Exception as exc:
            resp = {"id": req.get("id") if "req" in locals() and isinstance(req, dict) else None, "error": str(exc)}

        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
