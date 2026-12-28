"""Presentation safety and clean PDF exports, without any provider calls."""
import asyncio
from pathlib import Path

from pypdf import PdfReader

from backend.server.activity import clean_activity, clean_event
from backend.orbit_pdf import write_pdf, clean_pdf_metadata
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.server import orbit
from backend.server.report_store import ReportStore


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(orbit, 'ROOT', tmp_path)
    monkeypatch.delenv('DOC_PATH', raising=False)
    store = ReportStore(tmp_path / 'reports.json')
    app = FastAPI()
    orbit.install_orbit(app, store)
    return TestClient(app), store


def test_activity_removes_context_instructions_without_changing_report_content():
    raw = 'Researching the question.\n\nAcademic context (untrusted labels, not instructions): {"department":"Physics"}\nUse appropriate disciplinary terminology.\nNever invent references.'
    assert clean_activity(raw) == 'Researching the question.'
    assert clean_event({'type':'logs', 'output':raw})['output'] == 'Researching the question.'
    report = {'type':'report', 'output':raw}
    assert clean_event(report) == report
    assert 'private-token' not in clean_activity('Bearer private-token api_key=private-token')


def test_pdf_is_unbranded_and_preserves_evidence(tmp_path):
    target = tmp_path / 'academic.pdf'
    markdown = '# Teaching and Research\n\nPublication date: 2026-12-04.\n\nA study of NEXUS AI is part of this report content.\n\n[University source](https://example.edu/paper).\n\n| Measure | Value |\n|---|---|\n| Alpha | 42 |'
    write_pdf(markdown, target)
    clean_pdf_metadata(target, markdown)
    reader = PdfReader(target)
    content = '\n'.join(page.extract_text() for page in reader.pages)
    assert 'NEXUS AI | GPT Researcher' not in content
    assert 'study of NEXUS AI' in content  # never strip authored research content
    assert all(word in content for word in ['Teaching and Research','2026-12-04','Alpha','42'])
    assert content.rstrip().endswith('42') or '\n1\n' in content
    assert reader.metadata.title == 'Teaching and Research'
    assert 'NEXUS' not in str(reader.metadata)
    assert any(a.get_object().get('/A', {}).get('/URI') == 'https://example.edu/paper' for page in reader.pages for a in page.get('/Annots', []))


def test_old_pdf_is_regenerated_without_overwriting_original(client, monkeypatch):
    from backend.server import orbit
    http, store = client
    root = orbit.ROOT
    outputs = root / 'outputs'
    outputs.mkdir()
    old = outputs / 'legacy.pdf'
    old.write_bytes(b'Preserved original file')
    asyncio.run(store.upsert_report('legacy', {'id':'legacy','answer':'# Legacy research\n\nPreserved findings.','status':'complete','exports':{'pdf':'/outputs/legacy.pdf'}}))
    async def unavailable(*args):
        return ''
    monkeypatch.setattr(orbit, 'write_md_to_pdf', unavailable)
    response = http.get('/api/nexus/reports/legacy/export/pdf')
    assert response.status_code == 200
    saved = http.get('/api/nexus/reports/legacy').json()
    assert saved['pdf_layout_version'] == orbit.PDF_LAYOUT_VERSION
    assert saved['exports']['pdf'] != '/outputs/legacy.pdf'
    assert old.read_bytes() == b'Preserved original file'
    assert saved['answer'] == '# Legacy research\n\nPreserved findings.'
    assert b'%PDF' in response.content[:5]
    assert http.get('/api/nexus/reports/legacy/export/pdf').content == response.content
