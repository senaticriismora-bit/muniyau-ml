let authToken = null;
let currentUser = null;

async function ensureAuth() {
  if (authToken) return authToken;
  const res = await fetch('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: 'admin@muniyau.gob.pe', password: 'AdminYau2026!' }),
  });
  const data = await res.json();
  authToken = data.token;
  currentUser = data.usuario;
  document.getElementById('userName').textContent = currentUser.nombre;
  document.getElementById('userRole').textContent = `${currentUser.rol} · ${currentUser.area_codigo}`;
  return authToken;
}

async function apiFetch(url, opts = {}) {
  await ensureAuth();
  const headers = { ...(opts.headers || {}), Authorization: `Bearer ${authToken}` };
  if (opts.body && !headers['Content-Type']) headers['Content-Type'] = 'application/json';
  const res = await fetch(url, { ...opts, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Error de servidor' }));
    throw new Error(err.detail || 'Error en solicitud');
  }
  return res.json();
}

function prioBadge(p) {
  const cls = { CRITICA: 'badge-critica', ALTA: 'badge-alta', MEDIA: 'badge-media', BAJA: 'badge-baja' }[p] || 'badge-info';
  return `<span class="badge ${cls}">${p}</span>`;
}

function cvBadge(c) {
  const cls = { APTO_PRIORITARIO: 'badge-success', APTO: 'badge-info', NO_APTO: 'badge-critica' }[c] || 'badge-info';
  return `<span class="badge ${cls}">${c}</span>`;
}

function switchView(viewName) {
  document.querySelectorAll('.nav-item').forEach((b) => b.classList.toggle('active', b.dataset.view === viewName));
  document.querySelectorAll('.view').forEach((v) => v.classList.toggle('active', v.id === `view-${viewName}`));
  const titles = {
    dashboard: ['Panel de Control Predictivo', 'Priorización de trámites críticos, detección de cuellos de botella y alertas en tiempo real'],
    tramites: ['Mesa de Partes y Priorización ML', 'Clasificación automática de expedientes y gestión de estados con notificación inmediata'],
    alertas: ['Alertas Ciudadanas y Transparencia', 'Seguimiento público protegido (Ley N.° 29733 y Ley N.° 27806) y canal de alertas en tiempo real'],
    cvs: ['Selección de Currículos CAS (ML)', 'Evaluación objetiva mediante similitud TF-IDF y RandomForest para convocatorias municipales'],
    metricas: ['Métricas ML y Feedback Continuo', 'Evaluación real de los 4 modelos y reentrenamiento incremental con retroalimentación'],
  };
  document.getElementById('viewTitle').textContent = titles[viewName][0];
  document.getElementById('viewSubtitle').textContent = titles[viewName][1];

  if (viewName === 'dashboard') loadDashboard();
  if (viewName === 'tramites') loadTramites();
  if (viewName === 'alertas') loadAlertas();
  if (viewName === 'cvs') loadCvs();
  if (viewName === 'metricas') loadMetricas();
}

async function loadDashboard() {
  const data = await apiFetch('/api/dashboard');
  const k = data.kpis;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi-card">
      <div class="kpi-title">Trámites Activos / Total</div>
      <div class="kpi-value">${k.total_tramites}</div>
      <div class="kpi-sub">${k.tramites_resueltos} resueltos · ${k.tramites_criticos} críticos</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-title">Riesgo Promedio de Retraso</div>
      <div class="kpi-value">${k.riesgo_retraso_promedio_pct}%</div>
      <div class="kpi-sub">Tiempo estimado prom.: ${k.tiempo_estimado_promedio_dias} días</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-title">Alertas Ciudadanas Enviadas</div>
      <div class="kpi-value">${k.alertas_enviadas}</div>
      <div class="kpi-sub">Notificaciones EMAIL / SMS / PORTAL</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-title">Currículos Evaluados (CAS)</div>
      <div class="kpi-value">${k.cvs_evaluados}</div>
      <div class="kpi-sub">${k.cvs_apto_prioritario} candidatos Apto Prioritario</div>
    </div>
  `;

  document.getElementById('bottlenecksChart').innerHTML = data.cuellos_botella
    .map((b) => `
      <div class="bar-row">
        <div class="bar-meta">
          <strong>${b.area_codigo} · ${b.area_nombre}</strong>
          <span>${b.riesgo_promedio_pct}% riesgo (${b.criticos_o_altos}/${b.cantidad} críticos/altos · ${b.tiempo_estimado_prom_dias}d)</span>
        </div>
        <div class="bar-track"><div class="bar-fill" style="width:${b.riesgo_promedio_pct}%"></div></div>
      </div>
    `).join('');

  const m = data.metricas_ml;
  document.getElementById('mlSummaryList').innerHTML = `
    <div class="ml-item">
      <div><strong>1. Enrutador Documental NLP</strong><br><span>TF-IDF + Regresión Logística (${m.modelo_enrutamiento.muestras_prueba} test)</span></div>
      <div class="ml-metric-pill">Acc ${(m.modelo_enrutamiento.accuracy * 100).toFixed(1)}%</div>
    </div>
    <div class="ml-item">
      <div><strong>2. Priorización de Trámites</strong><br><span>GradientBoostingClassifier · ROC-AUC ${(m.modelo_prioridad.roc_auc_ovr * 100).toFixed(1)}%</span></div>
      <div class="ml-metric-pill">F1 ${(m.modelo_prioridad.f1_macro * 100).toFixed(1)}%</div>
    </div>
    <div class="ml-item">
      <div><strong>3. Estimador de Tiempo de Atención</strong><br><span>GradientBoostingRegressor · MAE ${m.modelo_tiempo.mae_dias} días</span></div>
      <div class="ml-metric-pill">R² ${m.modelo_tiempo.r2}</div>
    </div>
    <div class="ml-item">
      <div><strong>4. Selector de Currículos CAS</strong><br><span>TF-IDF + RandomForestClassifier (${m.modelo_curriculos.muestras_prueba} test)</span></div>
      <div class="ml-metric-pill">Acc ${(m.modelo_curriculos.accuracy * 100).toFixed(1)}%</div>
    </div>
  `;

  document.getElementById('criticalQueueBody').innerHTML = data.cola_critica
    .map((t) => `
      <tr>
        <td><strong>${t.expediente}</strong></td>
        <td>${t.tipo_nombre}<br><small style="color:#64748b">${t.asunto.slice(0, 62)}...</small></td>
        <td><span class="badge badge-info">${t.area_derivada_ml}</span></td>
        <td>${prioBadge(t.prioridad_ml)}</td>
        <td><strong>${(t.score_riesgo_retraso * 100).toFixed(1)}%</strong></td>
        <td>${t.tiempo_estimado_dias} días</td>
        <td>${t.estado}</td>
      </tr>
    `).join('');
}

async function loadTramites() {
  const p = document.getElementById('filterPrioridad').value;
  const a = document.getElementById('filterArea').value;
  const e = document.getElementById('filterEstado').value;
  const qs = new URLSearchParams();
  if (p) qs.set('prioridad', p);
  if (a) qs.set('area', a);
  if (e) qs.set('estado', e);
  const rows = await apiFetch(`/api/tramites?${qs.toString()}`);
  document.getElementById('tramitesBody').innerHTML = rows
    .map((t) => `
      <tr>
        <td><strong>${t.expediente}</strong></td>
        <td>${t.ciudadano_nombre}<br><small style="color:#64748b">${t.dni_enmascarado}</small></td>
        <td>${t.tipo_nombre}<br><small style="color:#64748b">${t.asunto.slice(0, 52)}</small></td>
        <td><span class="badge badge-info">${t.area_derivada_ml}</span></td>
        <td>${prioBadge(t.prioridad_ml)}</td>
        <td>${(t.score_riesgo_retraso * 100).toFixed(1)}%</td>
        <td>${t.tiempo_estimado_dias}d</td>
        <td>${t.estado}</td>
        <td>
          <select onchange="cambiarEstado(${t.id}, this.value)">
            <option value="">Cambiar...</option>
            <option value="EN_EVALUACION">EN_EVALUACION</option>
            <option value="OBSERVADO">OBSERVADO</option>
            <option value="RESUELTO">RESUELTO</option>
          </select>
        </td>
      </tr>
    `).join('');
}

async function cambiarEstado(id, estado) {
  if (!estado) return;
  await apiFetch(`/api/tramites/${id}/estado`, {
    method: 'PATCH',
    body: JSON.stringify({ estado, observacion: 'Actualizado desde panel operativo' }),
  });
  loadTramites();
}

async function loadAlertas() {
  const rows = await apiFetch('/api/alertas');
  document.getElementById('alertsFeed').innerHTML = rows
    .map((a) => `
      <div class="alert-item">
        <div class="meta"><strong>${a.expediente}</strong> · ${a.canal} · ${a.fecha_envio} · ${prioBadge(a.prioridad_ml)}</div>
        <div>${a.mensaje}</div>
      </div>
    `).join('');
  searchPublicTrack();
}

async function searchPublicTrack() {
  const exp = document.getElementById('trackInput').value.trim();
  if (!exp) return;
  const res = await fetch(`/api/public/seguimiento/${encodeURIComponent(exp)}`);
  const box = document.getElementById('trackResult');
  if (!res.ok) {
    box.innerHTML = 'Expediente no encontrado.';
    return;
  }
  const data = await res.json();
  const t = data.expediente;
  box.innerHTML = `
    <p><strong>Expediente:</strong> ${t.expediente} · <strong>DNI Ciudadano:</strong> ${t.dni_enmascarado}</p>
    <p><strong>Trámite:</strong> ${t.tipo_tramite} (${t.area_responsable})</p>
    <p><strong>Estado actual:</strong> <span class="badge badge-info">${t.estado}</span> · <strong>Prioridad ML:</strong> ${prioBadge(t.prioridad_ml)} · <strong>Estimado:</strong> ${t.tiempo_estimado_dias} días</p>
    <hr style="margin:8px 0;border:none;border-top:1px solid #e2e8f0">
    <strong>Notificaciones emitidas (${data.historial_alertas.length}):</strong>
    ${data.historial_alertas.map((h) => `<div style="margin-top:4px;font-size:12px">• [${h.canal}] ${h.mensaje}</div>`).join('')}
  `;
}

async function loadCvs() {
  const cas = document.getElementById('filterCas').value;
  const qs = cas ? `?codigo_cas=${encodeURIComponent(cas)}` : '';
  const rows = await apiFetch(`/api/cvs${qs}`);
  document.getElementById('cvsBody').innerHTML = rows
    .map((c) => `
      <tr>
        <td><strong>${c.codigo_cas}</strong><br><small style="color:#64748b">${c.puesto}</small></td>
        <td>${c.postulante_nombre}<br><small style="color:#64748b">${c.dni_enmascarado}</small></td>
        <td>${c.grado_academico}</td>
        <td>${c.anios_experiencia} años</td>
        <td>${c.certificaciones_clave}</td>
        <td><strong>${c.score_afinidad_ml}%</strong></td>
        <td>${cvBadge(c.categoria_ml)}</td>
      </tr>
    `).join('');
}

async function loadMetricas() {
  const [m, fb] = await Promise.all([apiFetch('/api/ml/metrics'), apiFetch('/api/feedback')]);
  const p = m.modelo_prioridad;
  const cmRows = p.confusion_matrix
    .map((row, i) => `<tr><th>Real ${p.labels[i]}</th>${row.map((v) => `<td>${v}</td>`).join('')}</tr>`)
    .join('');

  document.getElementById('metricsDetail').innerHTML = `
    <p style="margin-bottom:8px"><strong>Último entrenamiento:</strong> ${m.entrenado_en} · <strong>Feedback extra:</strong> ${m.registros_feedback_extra}</p>
    <table class="cm-table" style="margin-bottom:12px">
      <thead><tr><th>Matriz Confusión</th>${p.labels.map((l) => `<th>Pred ${l}</th>`).join('')}</tr></thead>
      <tbody>${cmRows}</tbody>
    </table>
    <h4 style="margin-bottom:6px;font-size:13px">Importancia de Variables (Modelo Prioridad)</h4>
    <div class="bars-list">
      ${p.feature_importance.slice(0, 5).map((f) => `
        <div class="bar-row">
          <div class="bar-meta"><span>${f.feature}</span><strong>${(f.importance * 100).toFixed(1)}%</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.min(f.importance * 200, 100)}%;background:#1d4ed8"></div></div>
        </div>
      `).join('')}
    </div>
  `;

  document.getElementById('feedbackList').innerHTML = fb
    .map((f) => `
      <div class="alert-item" style="border-left-color:#059669">
        <div class="meta"><strong>${f.expediente}</strong> · ${f.autor_tipo} · ★ ${f.calificacion}/5 · Confirmada: ${f.prioridad_real_confirmada || '-'}</div>
        <div>${f.comentario}</div>
      </div>
    `).join('');
}

function openModal(id) { document.getElementById(id).classList.remove('hidden'); }
function closeModal(id) { document.getElementById(id).classList.add('hidden'); }

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.nav-item').forEach((btn) =>
    btn.addEventListener('click', () => switchView(btn.dataset.view))
  );
  document.getElementById('btnNewTramite').addEventListener('click', () => {
    document.getElementById('tramiteResultBox').classList.add('hidden');
    openModal('modalTramite');
  });
  document.getElementById('btnQuickTrack').addEventListener('click', () => switchView('alertas'));
  document.getElementById('btnRefreshTramites').addEventListener('click', loadTramites);
  document.getElementById('btnTrackSearch').addEventListener('click', searchPublicTrack);
  document.getElementById('filterCas').addEventListener('change', loadCvs);
  document.getElementById('btnNewCv').addEventListener('click', () => {
    document.getElementById('cvResultBox').classList.add('hidden');
    openModal('modalCv');
  });
  document.getElementById('btnNewFeedback').addEventListener('click', () => openModal('modalFeedback'));
  document.getElementById('btnRetrain').addEventListener('click', async () => {
    const res = await apiFetch('/api/ml/retrain', { method: 'POST' });
    alert(`${res.mensaje} (Feedback aplicado: ${res.metricas.registros_feedback_extra})`);
    loadMetricas();
  });

  document.getElementById('formTramite').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = {
      dni: fd.get('dni'),
      nombres_ciudadano: fd.get('nombres_ciudadano'),
      correo: fd.get('correo'),
      telefono: fd.get('telefono'),
      consentimiento_datos: fd.get('consentimiento_datos') === 'on',
      tipo_codigo: fd.get('tipo_codigo'),
      canal_ingreso: fd.get('canal_ingreso'),
      asunto: fd.get('asunto'),
      descripcion: fd.get('descripcion'),
      folios: Number(fd.get('folios')),
      documentos_completos: fd.get('documentos_completos') === 'true',
    };
    const res = await apiFetch('/api/tramites', { method: 'POST', body: JSON.stringify(body) });
    const box = document.getElementById('tramiteResultBox');
    box.innerHTML = `<strong>${res.expediente}</strong> registrado. Área ML: <strong>${res.prediccion_ml.area_derivada_nombre}</strong> · Prioridad: <strong>${res.prediccion_ml.prioridad_ml}</strong> (${(res.prediccion_ml.score_riesgo_retraso * 100).toFixed(1)}%) · Tiempo est.: <strong>${res.prediccion_ml.tiempo_estimado_dias} días</strong>.<br>${res.alerta_generada}`;
    box.classList.remove('hidden');
    loadDashboard();
  });

  document.getElementById('formCv').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = {
      codigo_cas: fd.get('codigo_cas'),
      postulante_nombre: fd.get('postulante_nombre'),
      dni: fd.get('dni'),
      grado_academico: fd.get('grado_academico'),
      anios_experiencia: Number(fd.get('anios_experiencia')),
      certificaciones_clave: Number(fd.get('certificaciones_clave')),
      texto_cv: fd.get('texto_cv'),
    };
    const res = await apiFetch('/api/cvs/evaluar', { method: 'POST', body: JSON.stringify(body) });
    const box = document.getElementById('cvResultBox');
    box.innerHTML = `Evaluación ML completada: <strong>${res.categoria_ml}</strong> · Score de afinidad: <strong>${res.score_afinidad_ml}%</strong> · Competencias: ${res.competencias_detectadas.join(', ')}`;
    box.classList.remove('hidden');
    loadCvs();
  });

  document.getElementById('formFeedback').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await apiFetch('/api/feedback', {
      method: 'POST',
      body: JSON.stringify({
        tramite_id: Number(fd.get('tramite_id')),
        autor_tipo: fd.get('autor_tipo'),
        calificacion: Number(fd.get('calificacion')),
        prioridad_real_confirmada: fd.get('prioridad_real_confirmada'),
        comentario: fd.get('comentario'),
      }),
    });
    closeModal('modalFeedback');
    loadMetricas();
  });

  const initialView = new URLSearchParams(window.location.search).get('view');
  if (initialView && ['dashboard', 'tramites', 'alertas', 'cvs', 'metricas'].includes(initialView)) {
    switchView(initialView);
  } else {
    loadDashboard();
  }
});
