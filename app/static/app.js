async function postJson(url, payload) {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    let detail = await response.text();
    try {
      const parsed = JSON.parse(detail);
      detail = parsed.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return response.json();
}

function renderResultCard(hit) {
  return `
    <article class="result-card" data-doc-id="${hit.doc_id}">
      <p class="chip">${hit.source_type}</p>
      <h3>${hit.title}</h3>
      <p>${hit.excerpt}</p>
      <div class="score-row">
        <span>Combined ${hit.combined_score.toFixed(3)}</span>
        <span>Semantic ${hit.semantic_score.toFixed(3)}</span>
        <span>Keyword ${hit.keyword_score.toFixed(3)}</span>
        <span>${hit.page_label || 'Chunk'}</span>
      </div>
    </article>`;
}

function renderError(message) {
  return `<div class="empty-state">${message}</div>`;
}

async function refreshStatus() {
  const response = await fetch('/api/status');
  if (!response.ok) return;
  const status = await response.json();
  document.getElementById('status-vectorai')?.replaceChildren(document.createTextNode(status.vectorai_status));
  document.getElementById('status-vectorai-message')?.replaceChildren(document.createTextNode(status.vectorai_message));
  document.getElementById('status-documents')?.replaceChildren(document.createTextNode(String(status.documents)));
  document.getElementById('status-chunks')?.replaceChildren(document.createTextNode(String(status.chunks)));
  document.getElementById('status-embeddings')?.replaceChildren(document.createTextNode(status.embedding_backend));
  document.getElementById('status-llm')?.replaceChildren(document.createTextNode(`LLM ${status.llm_enabled ? 'ON' : 'OFF'}`));
}

async function showDocument(docId) {
  const response = await fetch(`/api/documents/${docId}`);
  if (!response.ok) return;
  const doc = await response.json();
  const viewer = document.getElementById('source-viewer');
  if (!viewer) return;
  viewer.innerHTML = `
    <div class="summary-box">
      <p class="chip">${doc.source_type}</p>
      <h3>${doc.title}</h3>
      <p class="muted small">${doc.source_path}</p>
      <p>${doc.summary}</p>
      <hr />
      <pre>${doc.raw_text}</pre>
    </div>`;
}

document.addEventListener('click', async (event) => {
  const card = event.target.closest('[data-doc-id]');
  if (card) {
    await showDocument(card.dataset.docId);
  }
});

const uploadInput = document.getElementById('upload-input');
const uploadButton = document.getElementById('upload-button');
const seedDemoButton = document.getElementById('seed-demo-button');
const uploadFeedback = document.getElementById('upload-feedback');
if (uploadButton && uploadInput) {
  uploadButton.addEventListener('click', async () => {
    if (!uploadInput.files.length) {
      uploadFeedback.textContent = 'Select at least one file.';
      return;
    }
    const formData = new FormData();
    for (const file of uploadInput.files) formData.append('files', file);
    try {
      uploadFeedback.textContent = 'Indexing files into Actian VectorAI DB...';
      const response = await fetch('/api/upload', { method: 'POST', body: formData });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || 'Upload failed');
      uploadFeedback.textContent = `Indexed ${payload.results.length} file(s). Refreshing catalog...`;
      await refreshStatus();
      setTimeout(() => window.location.reload(), 900);
    } catch (error) {
      uploadFeedback.innerHTML = renderError(error.message);
    }
  });
}
if (seedDemoButton) {
  seedDemoButton.addEventListener('click', async () => {
    try {
      uploadFeedback.textContent = 'Seeding demo dataset into Actian VectorAI DB...';
      const payload = await postJson('/api/seed-demo', {});
      uploadFeedback.textContent = `Seeded ${payload.indexed} demo sources. Refreshing catalog...`;
      await refreshStatus();
      setTimeout(() => window.location.reload(), 900);
    } catch (error) {
      uploadFeedback.innerHTML = renderError(error.message);
    }
  });
}

const searchButton = document.getElementById('search-button');
if (searchButton) {
  searchButton.addEventListener('click', async () => {
    const results = document.getElementById('search-results');
    results.innerHTML = '<div class="empty-state">Searching Actian VectorAI DB...</div>';
    const payload = {
      query: document.getElementById('search-query').value,
      top_k: 8,
      filters: {
        source_type: document.getElementById('filter-source-type').value || null,
        equipment: document.getElementById('filter-equipment').value || null,
        date_from: document.getElementById('filter-date-from').value || null,
        date_to: document.getElementById('filter-date-to').value || null,
        tag: document.getElementById('filter-tag').value || null,
      },
    };
    try {
      const response = await postJson('/api/search', payload);
      if (!response.results.length) {
        results.innerHTML = '<div class="empty-state">No matches. Try a different asset name, source type, or date filter.</div>';
        return;
      }
      results.innerHTML = response.results.map(renderResultCard).join('');
    } catch (error) {
      results.innerHTML = renderError(error.message);
    }
  });
}

const askButton = document.getElementById('ask-button');
if (askButton) {
  askButton.addEventListener('click', async () => {
    const target = document.getElementById('ask-results');
    target.innerHTML = '<div class="empty-state">Generating grounded answer...</div>';
    const payload = {
      question: document.getElementById('ask-question').value,
      top_k: 6,
      filters: {
        source_type: document.getElementById('filter-source-type')?.value || null,
        equipment: document.getElementById('filter-equipment')?.value || null,
        date_from: document.getElementById('filter-date-from')?.value || null,
        date_to: document.getElementById('filter-date-to')?.value || null,
        tag: document.getElementById('filter-tag')?.value || null,
      },
    };
    try {
      const answer = await postJson('/api/ask', payload);
      const citations = answer.citations.map((citation) => `
        <div class="citation" data-doc-id="${citation.chunk_uid.split(':chunk-')[0]}">
          <strong>${citation.title}</strong>
          <p>${citation.excerpt}</p>
          <small>${citation.source_type} · ${citation.page_label || 'chunk'} · ${citation.score.toFixed(3)}</small>
        </div>`).join('');
      const checklist = answer.checklist.map((item) => `<li>${item}</li>`).join('');
      target.innerHTML = `
        <div class="summary-box">
          <p class="chip">Confidence ${answer.confidence}</p>
          <p>${answer.answer}</p>
          <p class="muted">${answer.uncertainty}</p>
          <h4>Recommended checklist</h4>
          <ul class="bullet-list compact">${checklist}</ul>
          <div class="citation-list">${citations}</div>
        </div>`;
    } catch (error) {
      target.innerHTML = renderError(error.message);
    }
  });
}

const triageButton = document.getElementById('triage-button');
if (triageButton) {
  triageButton.addEventListener('click', async () => {
    const target = document.getElementById('triage-results');
    target.innerHTML = '<div class="empty-state">Retrieving similar incidents...</div>';
    const payload = {
      issue: document.getElementById('triage-issue').value,
      equipment: document.getElementById('triage-equipment').value || null,
      severity: document.getElementById('triage-severity').value || null,
      top_k: 6,
    };
    try {
      const result = await postJson('/api/triage', payload);
      const causes = result.probable_causes.map((item) => `<li>${item}</li>`).join('');
      const checks = result.recommended_checks.map((item) => `<li>${item}</li>`).join('');
      const checklist = result.action_checklist.map((item) => `<li>${item}</li>`).join('');
      const cases = result.similar_cases.map((item) => `<li><strong>${item.title}</strong> · score ${item.score.toFixed(3)}<br/><span class="muted">${item.resolution}</span></li>`).join('');
      target.innerHTML = `
        <div class="summary-box">
          <p class="chip">Confidence ${result.confidence}</p>
          <p>${result.summary}</p>
          <h4>Probable causes</h4>
          <ul class="bullet-list compact">${causes}</ul>
          <h4>Recommended checks</h4>
          <ul class="bullet-list compact">${checks}</ul>
          <h4>Action checklist</h4>
          <ul class="bullet-list compact">${checklist}</ul>
          <h4>Similar cases</h4>
          <ul class="bullet-list compact">${cases}</ul>
        </div>`;
    } catch (error) {
      target.innerHTML = renderError(error.message);
    }
  });
}

refreshStatus().catch(() => {});
