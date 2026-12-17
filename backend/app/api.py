from datetime import datetime, timezone
from .services.workers import extract_in_worker, analyze_in_worker
from typing import Literal
from importlib.metadata import version, PackageNotFoundError
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Response
from sqlalchemy.orm import Session
from .database import get_session, engine
from sqlalchemy import text
from .models import Investigation, Source
from .schemas import CaseCreate, CaseChange, WebsiteInput, InvestigationRead, SourceCreate, SourceRead, CommunityReportCreate, CommunityReportRead
from . import repository
from .schemas import FindingRead
from .services.investigation import analyze, VERSION
from .services.classifier import metrics, _artifact
from .services.consistency import compare
from .services.documents import extract_pdf, MAX_BYTES as MAX_DOCUMENT_BYTES
from .services.graph import build_graph, scoped
from .services.report import markdown
from .schemas import CaseSummary, ArchiveChange, ModerationDecision
from .services.semantic import available as semantic_available, METHOD
from .services.similarity import similar
from .services.semantic import similar as semantic_similar
from .services.ocr import ocr_version, extract_image, MAX_BYTES as MAX_IMAGE_BYTES
from .services.network_verification import verify_network
from .services.web_extract import fetch_text

router = APIRouter(prefix='/api')

@router.get('/health')
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text('SELECT 1'))
        database = 'ready'
    except Exception:
        database = 'error'
    return {'status': 'ok' if database == 'ready' else 'degraded', 'version': '0.7.0', 'database': database, 'phase': 'local-investigations', 'analysis_available': True, 'ml_model_available': _artifact() is not None}

@router.get('/models/metrics')
def model_metrics():
    return metrics()

@router.get('/intelligence/graph')
def intelligence_graph(session: Session = Depends(get_session)):
    records = repository.analyzed(session)
    return build_graph(records,repository.comparison_texts(session,records))

@router.get('/investigations/{record_id}/graph')
def investigation_graph(record_id: str, session: Session = Depends(get_session)):
    target = session.get(Investigation, record_id)
    if target is None:
        raise HTTPException(404, 'Investigation not found')
    return scoped(intelligence_graph(session),record_id)


@router.get('/cases',response_model=list[CaseSummary])
def cases(session: Session=Depends(get_session)):
    return repository.summaries(session)


@router.post('/investigations/{record_id}/archive',response_model=CaseSummary)
def archive(record_id:str,data:ArchiveChange,session:Session=Depends(get_session)):
    record=session.get(Investigation,record_id)
    if record is None:
        raise HTTPException(404,'Investigation not found')
    if record.revision!=data.revision:
        raise HTTPException(409,'This case changed. Refresh before trying again.')
    repository.set_archive(session,record,data.archived)
    return record


@router.get('/statistics')
def statistics(session: Session = Depends(get_session)):
    records = session.query(Investigation).filter(Investigation.archived.is_(False)).all()
    analyzed = [record for record in records if record.status == 'analyzed']
    high = sum(1 for record in analyzed if (record.risk_score or 0) >= 75)
    return {'investigations': len(records), 'analyzed': len(analyzed), 'pending': len(records) - len(analyzed), 'high_detected_risk': high, 'average_coverage': round(sum(record.coverage or 0 for record in analyzed) / len(analyzed), 2) if analyzed else 0}

@router.get('/detectors')
def detectors():
    try:
        dns_version = 'dnspython ' + version('dnspython')
    except PackageNotFoundError:
        dns_version = None
    ocr = ocr_version()
    return {
        'rules': {'status':'available', 'version':VERSION},
        'ml_classifier': {'status':'available' if _artifact() is not None else 'unavailable',
                          'version':(metrics().get('metrics') or {}).get('model_version')},
        'domain_network': {'status':'available' if dns_version else 'unavailable','version':dns_version},
        'ocr': {'status':'available' if ocr else 'unavailable','version':ocr},
        'tfidf_similarity': {'status':'available','version':'tfidf-cosine-0.1'},
        'transformer_similarity': {'status':'available' if semantic_available() else 'unavailable','version':METHOD},
    }

@router.post('/investigations/{record_id}/network-verify')
def network_verify(record_id: str, session: Session = Depends(get_session)):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    result = verify_network(record.text)
    current = dict(record.verification or {})
    current['network'] = result
    record.verification = current
    session.commit()
    return result

@router.get('/investigations/{record_id}/network-verify')
def get_network_verify(record_id: str, session: Session = Depends(get_session)):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    return (record.verification or {}).get('network', {'status': 'unavailable', 'checks': []})

@router.get('/investigations/{record_id}/similar')
def similar_investigations(record_id: str, limit: int = Query(5, ge=1, le=20), session: Session = Depends(get_session)):
    target = session.get(Investigation, record_id)
    if target is None:
        raise HTTPException(404, 'Investigation not found')
    records = repository.analyzed(session)
    return similar(target, records, limit)

@router.get('/investigations/{record_id}/semantic-similar')
def semantic_similar_investigations(record_id: str, limit: int = Query(5, ge=1, le=20), session: Session = Depends(get_session)):
    target = session.get(Investigation, record_id)
    if target is None:
        raise HTTPException(404, 'Investigation not found')
    records = repository.analyzed(session)
    return semantic_similar(target, records, limit, repository.comparison_texts(session,records))

@router.delete('/investigations/{record_id}', status_code=204)
def delete_investigation(record_id: str, session: Session = Depends(get_session), revision: int | None = None):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    if revision is not None and record.revision!=revision:
        raise HTTPException(409,'This case changed. Reload before deleting.')
    session.query(Source).filter(Source.investigation_id == record_id).delete()
    session.delete(record)
    session.commit()

@router.get('/investigations/{record_id}/export')
def export_investigation(record_id: str, session: Session = Depends(get_session)):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    if record.status == 'stale':
        raise HTTPException(409, 'Rerun analysis before export.')
    body = markdown(record, repository.evidence(session,record))
    return Response(body, media_type='text/markdown', headers={'Content-Disposition': f'attachment; filename="hireguard-{record.id}.md"'})

@router.post('/reports', response_model=CommunityReportRead, status_code=201)
def submit_report(data: CommunityReportCreate, session: Session = Depends(get_session)):
    return repository.save_report(session, data.description)


@router.get('/reports', response_model=list[CommunityReportRead])
def list_reports(session: Session = Depends(get_session)):
    return repository.reports(session,'approved')


@router.get('/moderation', response_model=list[CommunityReportRead])
def queue(status: Literal['pending','rejected']='pending',session: Session=Depends(get_session)):
    return repository.reports(session,status)


@router.post('/reports/{report_id}/decision', response_model=CommunityReportRead)
def decide(report_id: str, data: ModerationDecision, session: Session=Depends(get_session)):
    changed, report = repository.moderate(session,report_id,data.status)
    if report is None:
        raise HTTPException(404,'Report not found')
    if not changed:
        raise HTTPException(409,'Report was already reviewed. Refresh the list.')
    return report


@router.delete('/reports/{report_id}',status_code=204)
def remove_report(report_id: str,session: Session=Depends(get_session)):
    if not repository.delete_report(session,report_id):
        raise HTTPException(404,'Report not found')


@router.post('/demo')
def demo(data: CaseCreate):
    sources = [dict(id=f'demo-{i}', **source.model_dump()) for i,source in enumerate(data.sources)]
    return analyze_in_worker(analyze, data.text, sources)


@router.post('/evidence/preview')
async def preview(file: UploadFile = File(...)):
    content = await file.read(MAX_DOCUMENT_BYTES + 1)
    try:
        if file.content_type == 'application/pdf':
            return await extract_in_worker(extract_pdf,content)
        if file.content_type == 'text/plain':
            if len(content)>200000:
                raise ValueError('Text file too large')
            text = content.decode('utf-8-sig').strip()
            if not text or len(text)>50000 or '\x00' in text:
                raise ValueError('Expected up to 50,000 characters of plain text')
            return {'text':text}
        return await extract_in_worker(extract_image,content,file.content_type or '')
    except RuntimeError as exc:
        raise HTTPException(503,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@router.post('/evidence/website')
async def preview_website(data: WebsiteInput):
    try:
        return await fetch_text(data.url)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@router.post('/investigations/{record_id}/evidence',response_model=InvestigationRead)
def change_case(record_id:str, data:CaseChange, session:Session=Depends(get_session)):
    record=session.get(Investigation,record_id)
    if record is None:
        raise HTTPException(404,'Investigation not found')
    if not repository.change(session,record,data):
        raise HTTPException(409,'This case changed. Reload to review the latest version.')
    return record


@router.post('/investigations', response_model=InvestigationRead, status_code=201)
def create(data: CaseCreate, session: Session = Depends(get_session)):
    return repository.create(session, data)

@router.get('/investigations', response_model=list[InvestigationRead])
def history(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    return repository.list_recent(session, limit, offset)

@router.get('/investigations/{record_id}', response_model=InvestigationRead)
def detail(record_id: str, session: Session = Depends(get_session)):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    return record

@router.post('/investigations/{record_id}/run', response_model=InvestigationRead)
def run(record_id: str, session: Session = Depends(get_session), revision: int | None = None):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    if revision is not None and record.revision != revision:
        raise HTTPException(409,'Evidence changed. Review the latest version before running.')
    result = analyze_in_worker(analyze, record.text, repository.evidence(session, record))
    for name,value in result.items():
        setattr(record,name,value)
    record.status = 'analyzed'
    record.analysis_version = VERSION
    record.run_history = [*record.run_history, {
        'version':VERSION, 'evidence_version':record.evidence_version,
        'at':datetime.now(timezone.utc).isoformat(), 'score':record.risk_score,
        'model':record.detectors['ml_classifier'].get('model_version'),
        'finding_count':len(record.findings)}]
    session.commit()
    session.refresh(record)
    return record

@router.get('/investigations/{record_id}/findings', response_model=list[FindingRead])
def findings(record_id: str, session: Session = Depends(get_session)):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    return record.findings or []

@router.get('/investigations/{record_id}/detectors')
def investigation_detectors(record_id: str, session: Session = Depends(get_session)):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    return record.detectors or {'status': 'unavailable'}

@router.post('/investigations/{record_id}/sources', response_model=SourceRead, status_code=201)
def add_source(record_id: str, data: SourceCreate, session: Session = Depends(get_session)):
    if session.get(Investigation, record_id) is None:
        raise HTTPException(404, 'Investigation not found')
    source = Source(investigation_id=record_id, **data.model_dump())
    return repository.attach(session,source)

@router.get('/investigations/{record_id}/sources', response_model=list[SourceRead])
def sources(record_id: str, session: Session = Depends(get_session)):
    if session.get(Investigation, record_id) is None:
        raise HTTPException(404, 'Investigation not found')
    return session.query(Source).filter(Source.investigation_id == record_id).order_by(Source.created_at.asc()).all()

@router.delete('/sources/{source_id}', status_code=204)
def delete_source(source_id: str, session: Session = Depends(get_session)):
    source = session.get(Source, source_id)
    if source is None:
        raise HTTPException(404, 'Source not found')
    repository.invalidate(session.get(Investigation,source.investigation_id))
    session.delete(source)
    session.commit()

@router.post('/investigations/{record_id}/documents', response_model=SourceRead, status_code=201)
async def add_document(record_id: str, document: UploadFile = File(...), session: Session = Depends(get_session)):
    if session.get(Investigation, record_id) is None:
        raise HTTPException(404, 'Investigation not found')
    if document.content_type != 'application/pdf':
        raise HTTPException(415, 'Only application/pdf documents are accepted')
    content = await document.read(MAX_DOCUMENT_BYTES + 1)
    try:
        extracted = await extract_in_worker(extract_pdf,content)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    source = Source(investigation_id=record_id, source_type='offer_letter', content=extracted['text'])
    return repository.attach(session,source)

@router.post('/investigations/{record_id}/screenshots', response_model=SourceRead, status_code=201)
async def add_screenshot(record_id: str, screenshot: UploadFile = File(...), session: Session = Depends(get_session)):
    if session.get(Investigation, record_id) is None:
        raise HTTPException(404, 'Investigation not found')
    content = await screenshot.read(MAX_IMAGE_BYTES + 1)
    try:
        extracted = await extract_in_worker(extract_image,content, screenshot.content_type or '')
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    source = Source(investigation_id=record_id, source_type='recruiter_message', content=extracted['text'])
    return repository.attach(session,source)

@router.post('/investigations/{record_id}/website', response_model=SourceRead, status_code=201)
async def add_website(record_id: str, url: str = Query(..., min_length=8, max_length=2048), session: Session = Depends(get_session)):
    if session.get(Investigation, record_id) is None:
        raise HTTPException(404, 'Investigation not found')
    try:
        extracted = await fetch_text(url)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    source = Source(investigation_id=record_id, source_type='url', content=extracted['text'])
    return repository.attach(session,source)

@router.post('/investigations/{record_id}/consistency')
def consistency(record_id: str, session: Session = Depends(get_session)):
    if session.get(Investigation, record_id) is None:
        raise HTTPException(404, 'Investigation not found')
    investigation = session.get(Investigation, record_id)
    result = compare([{'id':'original','source_type':'text','content':investigation.text},
                      *repository.evidence(session, investigation)])
    investigation.consistency = result
    session.commit()
    return result

@router.get('/investigations/{record_id}/consistency')
def get_consistency(record_id: str, session: Session = Depends(get_session)):
    record = session.get(Investigation, record_id)
    if record is None:
        raise HTTPException(404, 'Investigation not found')
    return record.consistency or {'status': 'insufficient_evidence', 'sources': [], 'conflicts': []}
