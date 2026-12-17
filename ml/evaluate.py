"""Print stored, actual held-out metrics from a trained artifact."""
import argparse
import json
from pathlib import Path

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--metrics', type=Path, default=Path('ml/artifacts/metrics.json'))
    args = parser.parse_args()
    print(json.dumps(json.loads(args.metrics.read_text(encoding='utf-8')), indent=2))
