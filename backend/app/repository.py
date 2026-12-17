from sqlalchemy import select, update
from sqlalchemy.orm import Session
from .models import Investigation, Source, CommunityReport
from .schemas import CaseCreate, CaseChange

def create(session: Session, data: CaseCreate):
    record = Investigation(title=data.title, text=data.text)
    session.add(record)
    session.flush()
    for source in data.sources:
        session.add(Source(investigation_id=record.id, **source.model_dump()))
    session.commit()
    session.refresh(record)
    return record

def list_recent(session: Session, limit: int, offset: int):
    return session.scalars(select(Investigation).where(Investigation.archived.is_(False)).order_by(Investigation.created_at.desc()).limit(limit).offset(offset)).all()

def attachments(session, record_id):
    return session.scalars(select(Source).where(Source.investigation_id==record_id)
                           .order_by(Source.created_at, Source.id)).all()


def evidence(session, record):
    return [dict(id=s.id, source_type=s.source_type,content=s.content) for s in attachments(session,record.id)]


def invalidate(record):
    record.evidence_version += 1
    if record.status != 'draft':
        record.status = 'stale'
        record.assessment = 'Reanalysis required'
    record.risk_score = None
    record.analysis_version = None
    record.coverage = 0
    record.findings = []
    record.entities = {}
    record.detectors = {}
    record.verification = {}
    record.consistency = {}


def attach(session, source):
    record = session.get(Investigation,source.investigation_id)
    invalidate(record)
    session.add(source)
    session.commit()
    session.refresh(source)
    return source


def change(session, record, data: CaseChange):
    if record.revision != data.revision:
        return False
    existing = {s.id:s for s in attachments(session, record.id)}
    if not set(data.remove).issubset(existing):
        return False
    if record.text != data.text or data.remove or data.sources:
        invalidate(record)
    record.title = data.title
    record.text = data.text
    for sid in set(data.remove):
        session.delete(existing[sid])
    for source in data.sources:
        session.add(Source(investigation_id=record.id, **source.model_dump()))
    session.commit()
    return True

def summaries(session):
    from sqlalchemy.orm import load_only
    return session.scalars(select(Investigation).options(load_only(
        Investigation.id, Investigation.title, Investigation.created_at,
        Investigation.status, Investigation.revision, Investigation.archived,
        Investigation.assessment, Investigation.risk_score
    )).order_by(Investigation.created_at.desc())).all()


def analyzed(session):
    return session.scalars(select(Investigation).where(
        Investigation.status == 'analyzed', Investigation.archived.is_(False)
    ).order_by(Investigation.created_at.desc())).all()


def comparison_texts(session, records):
    texts = {record.id:[record.text] for record in records}
    for sid,content in session.execute(select(Source.investigation_id, Source.content)
            .join(Investigation).where(Investigation.archived.is_(False),
                Investigation.status=='analyzed').order_by(Source.created_at,Source.id)):
        if sid in texts:
            texts[sid].append(content)
    return texts


def set_archive(session, record, value):
    record.archived=value
    session.commit()


def save_report(session, description):
    report = CommunityReport(description=description)
    session.add(report)
    session.commit()
    session.refresh(report)
    return report


def reports(session, status):
    return session.scalars(select(CommunityReport).where(CommunityReport.moderation_status==status)
                           .order_by(CommunityReport.created_at.desc())).all()


def moderate(session, report_id, status):
    result = session.execute(update(CommunityReport).where(
        CommunityReport.id==report_id, CommunityReport.moderation_status=='pending'
    ).values(moderation_status=status))
    session.commit()
    return result.rowcount == 1, session.get(CommunityReport,report_id)


def delete_report(session, report_id):
    report = session.get(CommunityReport,report_id)
    if not report:
        return False
    session.delete(report)
    session.commit()
    return True
