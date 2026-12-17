"""Seed clearly labelled synthetic investigations for an offline demonstration."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.database import ensure_dev_schema, SessionLocal
from app.models import Investigation
from app.services.investigation import analyze, VERSION

SAMPLES = [
    ('SYNTHETIC — Remote internship deposit', 'Example hiring team asks candidates to pay a refundable onboarding deposit of ₹1,999. Contact hr@careers-example.test on WhatsApp.'),
    ('SYNTHETIC — Data entry activation fee', 'Your data entry selection is confirmed. Pay a refundable activation fee of ₹2,499 today. Contact hr@careers-example.test.'),
    ('SYNTHETIC — Legitimate interview invitation', 'Example Labs invites you to a technical interview for a software intern role. There is no fee. Contact recruiting@examplelabs.test.'),
]

def main():
    ensure_dev_schema()
    with SessionLocal() as session:
        for title, text in SAMPLES:
            if session.query(Investigation).filter_by(title=title).first():
                continue
            result = analyze(text)
            session.add(Investigation(title=title, text=text, status='analyzed', analysis_version=VERSION, **result))
        session.commit()
    print('Synthetic demo data seeded. It is labelled synthetic and must not be presented as real reports.')

if __name__ == '__main__':
    main()
