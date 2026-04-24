from types import SimpleNamespace

from app.api.routes import search_page, triage_page, upload_page


class FakeTemplates:
    def __init__(self):
        self.calls = []

    def TemplateResponse(self, request, name, context):
        self.calls.append((request, name, context))
        return {'template': name, 'context': context}


def build_request():
    templates = FakeTemplates()
    runtime = SimpleNamespace(
        catalog=SimpleNamespace(list_documents=lambda: [], count=lambda: 0),
        embeddings=SimpleNamespace(active_backend='hash'),
        llm=SimpleNamespace(enabled=False),
        vectorai=SimpleNamespace(health=lambda: ('VDSS 1.0.0 / VDE 1.0.0', '0'), count=lambda: 0),
    )
    app_state = SimpleNamespace(templates=templates, runtime=runtime)
    app = SimpleNamespace(state=app_state)
    request = SimpleNamespace(app=app, url=SimpleNamespace(path='/'))
    return request, templates


def test_upload_page_uses_current_starlette_template_signature():
    request, templates = build_request()
    response = upload_page(request)
    assert response['template'] == 'index.html'
    _, template_name, context = templates.calls[0]
    assert template_name == 'index.html'
    assert context['request'] is request


def test_search_and_triage_pages_render_without_signature_errors():
    request, _ = build_request()
    assert search_page(request)['template'] == 'search.html'
    assert triage_page(request)['template'] == 'triage.html'
