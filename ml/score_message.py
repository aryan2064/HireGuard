"""Read a single UTF-8 message locally from stdin. Never echo the message."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.message_classifier import predict


if __name__ == "__main__":
    try:
        message = sys.stdin.buffer.read(200001).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise SystemExit("Expected UTF-8 text")
    if not message.strip() or len(message) > 50000:
        raise SystemExit("Expected one message of 1 to 50,000 characters")
    result = predict(message)
    print(json.dumps(result))
    sys.exit(0 if result["status"] == "available" else 1)
