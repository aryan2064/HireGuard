"""Render local investigation data without interpreting submitted Markdown or HTML."""
import json
import re


def literal(value):
    text = str(value).replace('\r\n','\n').replace('\r','\n')
    width = max((len(m) for m in re.findall(r'`+',text)),default=0)
    fence = '`' * max(3,width+1)
    return f'{fence}text\n{text}\n{fence}\n'


def markdown(record, sources):
    score = 'unavailable' if record.risk_score is None else f'{record.risk_score}/100'
    lines = ['# HireGuard investigation', '', literal(record.title),
             f'- Status: {record.status}', f'- Archived: {record.archived}',
             f'- Risk score: {score}', f'- Evidence version: {record.evidence_version}',
             f'- Analysis: {record.analysis_version or "pending"}',
             f'- Assessment: {record.assessment}', '',
             'This score prioritizes review. It cannot confirm legitimacy.', '',
             '## Findings', '']
    for finding in record.findings or []:
        lines.extend([f"### {finding.get('severity','unknown').upper()} — {finding.get('category','finding')}",
                      f"Source: {finding.get('source_id','legacy')} · {finding.get('method','')}",
                      literal(finding.get('evidence','')),literal(finding.get('explanation','')),
                      literal(finding.get('action',''))])
    lines.extend(['## Submitted evidence','### Original',literal(record.text)])
    for source in sources:
        lines.extend([f"### {source['source_type']} · {source['id']}",literal(source['content'])])
    for name, value in [('Checks',record.detectors), ('Extracted entities',record.entities),
                        ('Verification',record.verification), ('Consistency',record.consistency),
                        ('Analysis history',record.run_history)]:
        lines.extend(['## '+name,literal(json.dumps(value,ensure_ascii=False,indent=2))])
    return '\n'.join(lines)
