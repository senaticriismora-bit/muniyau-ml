/* MuniYau ML — Lógica de interfaz
   Modern Web Guidance: <dialog>, View Transitions,
   :user-invalid con puente ARIA, live regions, drawer. */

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
  const cls = { APTO_PRIORITARIO: 'badge-ok', APTO: 'badge-info', NO_APTO: 'badge-critica' }[c] || 'badge-info';
  return `<span class="badge ${cls}">${c}</span>`;
}

function announce(msg) {
  const el = document.getElementById('announcer');
  if (!el) return;
  el.textContent = '';
  requestAnimationFrame(() => { el.textContent = msg; });
}

function switchView(viewName) {
  const apply = () => {
    document.querySelectorAll('.nav-item').forEach((b) => {
      const active = b.dataset.view === viewName;
      b.classList.toggle('is-active', active);
      if (active) b.setAttribute('aria-current', 'page');
      else b.removeAttribute('aria-current');
    });
    document.querySelectorAll('.view').forEach((v) => v.classList.toggle('is-active', v.id === `view-${viewName}`));
    const titles = {
      dashboard: ['Panel de control predictivo', 'Priorización de trámites críticos, detección de cuellos de botella y alertas en tiempo real.'],
      tramites: ['Mesa de partes y priorización ML', 'Clasificación automática de expedientes y gestión de estados con notificación inmediata.'],
      alertas: ['Alertas ciudadanas y transparencia', 'Seguimiento público protegido (Ley N.° 29733 y Ley N.° 27806) y canal de alertas en tiempo real.'],
      cvs: ['Selección de currículos CAS (ML)', 'Evaluación objetiva mediante similitud TF-IDF y RandomForest para convocatorias municipales.'],
      metricas: ['Métricas ML y feedback continuo', 'Evaluación real de los 4 modelos y reentrenamiento incremental con retroalimentación.'],
    };
    document.getElementById('viewTitle').textContent = titles[viewName][0];
    document.getElementById('viewSubtitle').textContent = titles[viewName][1];
    announce(titles[viewName][0]);
    closeDrawer();
  };

  // View Transitions API con fallback (Modern Web Guidance)
  if (document.startViewTransition && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    document.startViewTransition(apply);
  } else {
    apply();
  }

  if (viewName === 'dashboard') loadDashboard();
  if (viewName === 'tramites') loadTramites();
  if (viewName === 'alertas') loadAlertas();
  if (viewName === 'cvs') loadCvs();
  if (viewName === 'metricas') loadMetricas();
}

function riskBarClass(pct) {
  if (pct >= 70) return 'bar-fill bar-fill--danger';
  if (pct >= 45) return 'bar-fill bar-fill--warn';
  return 'bar-fill';
}

async function loadDashboard() {
  const data = await apiFetch('/api/dashboard');
  const k = data.kpis;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi-card">
      <div class="kpi-card__top"><p class="kpi-title">Trámites activos / total</p><span class="kpi-dot kpi-dot--brand" aria-hidden="true"></span></div>
      <p class="kpi-value">${k.total_tramites}</p>
      <p class="kpi-sub">${k.tramites_resueltos} resueltos · ${k.tramites_criticos} críticos</p>
    </div>
    <div class="kpi-card">
      <div class="kpi-card__top"><p class="kpi-title">Riesgo prom. de retraso</p><span class="kpi-dot kpi-dot--warn" aria-hidden="true"></span></div>
      <p class="kpi-value">${k.riesgo_retraso_promedio_pct}%</p>
      <p class="kpi-sub">Tiempo estimado prom.: ${k.tiempo_estimado_promedio_dias} días</p>
    </div>
    <div class="kpi-card">
      <div class="kpi-card__top"><p class="kpi-title">Alertas enviadas</p><span class="kpi-dot kpi-dot--ok" aria-hidden="true"></span></div>
      <p class="kpi-value">${k.alertas_enviadas}</p>
      <p class="kpi-sub">Notificaciones por correo, SMS y portal</p>
    </div>
    <div class="kpi-card">
      <div class="kpi-card__top"><p class="kpi-title">CVs evaluados (CAS)</p><span class="kpi-dot kpi-dot--accent" aria-hidden="true"></span></div>
      <p class="kpi-value">${k.cvs_evaluados}</p>
      <p class="kpi-sub">${k.cvs_apto_prioritario} candidatos aptos prioritarios</p>
    </div>
  `;

  document.getElementById('bottlenecksChart').innerHTML = data.cuellos_botella
    .map((b) => `
      <div class="bar-row">
        <div class="bar-meta">
          <strong>${b.area_codigo} · ${b.area_nombre}</strong>
          <span>${b.riesgo_promedio_pct}% riesgo (${b.criticos_o_altos}/${b.cantidad} críticos/altos · ${b.tiempo_estimado_prom_dias}d)</span>
        </div>
        <div class="bar-track" role="img" aria-label="Riesgo ${b.riesgo_promedio_pct} por ciento para ${b.area_nombre}"><div class="${riskBarClass(b.riesgo_promedio_pct)}" style="width:${b.riesgo_promedio_pct}%"></div></div>
      </div>
    `).join('');

  const m = data.metricas_ml;
  document.getElementById('mlSummaryList').innerHTML = `
    <li class="ml-item">
      <div><p class="ml-item__name">1. Enrutador documental NLP</p><p class="ml-item__tech">TF-IDF + Regresión Logística · ${m.modelo_enrutamiento.muestras_prueba} en prueba</p></div>
      <span class="ml-pill">Acc ${(m.modelo_enrutamiento.accuracy * 100).toFixed(1)}%</span>
    </li>
    <li class="ml-item">
      <div><p class="ml-item__name">2. Priorización de trámites</p><p class="ml-item__tech">GradientBoosting · ROC-AUC ${(m.modelo_prioridad.roc_auc_ovr * 100).toFixed(1)}%</p></div>
      <span class="ml-pill">F1 ${(m.modelo_prioridad.f1_macro * 100).toFixed(1)}%</span>
    </li>
    <li class="ml-item">
      <div><p class="ml-item__name">3. Estimador de tiempo de atención</p><p class="ml-item__tech">GradientBoostingRegressor · MAE ${m.modelo_tiempo.mae_dias} días</p></div>
      <span class="ml-pill">R² ${m.modelo_tiempo.r2}</span>
    </li>
    <li class="ml-item">
      <div><p class="ml-item__name">4. Selector de currículos CAS</p><p class="ml-item__tech">TF-IDF + RandomForest · ${m.modelo_curriculos.muestras_prueba} en prueba</p></div>
      <span class="ml-pill">Acc ${(m.modelo_curriculos.accuracy * 100).toFixed(1)}%</span>
    </li>
  `;

  document.getElementById('criticalQueueBody').innerHTML = data.cola_critica
    .map((t) => `
      <tr>
        <td><span class="exp">${t.expediente}</span></td>
        <td>${t.tipo_nombre}<br><small>${t.asunto.slice(0, 62)}…</small></td>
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
        <td><span class="exp">${t.expediente}</span></td>
        <td>${t.ciudadano_nombre}<br><small>${t.dni_enmascarado}</small></td>
        <td>${t.tipo_nombre}<br><small>${t.asunto.slice(0, 52)}…</small></td>
        <td><span class="badge badge-info">${t.area_derivada_ml}</span></td>
        <td>${prioBadge(t.prioridad_ml)}</td>
        <td>${(t.score_riesgo_retraso * 100).toFixed(1)}%</td>
        <td>${t.tiempo_estimado_dias}d</td>
        <td>${t.estado}</td>
        <td>
          <label class="visually-hidden" for="est-${t.id}">Cambiar estado de ${t.expediente}</label>
          <select id="est-${t.id}" onchange="cambiarEstado(${t.id}, this.value)">
            <option value="">Cambiar…</option>
            <option value="EN_EVALUACION">En evaluación</option>
            <option value="OBSERVADO">Observado</option>
            <option value="RESUELTO">Resuelto</option>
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
  announce('Estado actualizado.');
  loadTramites();
}

async function loadAlertas() {
  const rows = await apiFetch('/api/alertas');
  document.getElementById('alertsFeed').innerHTML = rows
    .map((a) => `
      <div class="feed-item">
        <div class="feed-item__meta"><strong>${a.expediente}</strong><span>${a.canal}</span><span>${a.fecha_envio}</span>${prioBadge(a.prioridad_ml)}</div>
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
    box.innerHTML = '<p>Expediente no encontrado. Verifique el número e intente de nuevo.</p>';
    announce('Expediente no encontrado.');
    return;
  }
  const data = await res.json();
  const t = data.expediente;
  box.innerHTML = `
    <p><strong>Expediente:</strong> ${t.expediente} · <strong>DNI:</strong> ${t.dni_enmascarado}</p>
    <p><strong>Trámite:</strong> ${t.tipo_tramite} (${t.area_responsable})</p>
    <p><strong>Estado actual:</strong> <span class="badge badge-info">${t.estado}</span> · <strong>Prioridad ML:</strong> ${prioBadge(t.prioridad_ml)} · <strong>Estimado:</strong> ${t.tiempo_estimado_dias} días</p>
    <hr>
    <p><strong>Notificaciones emitidas (${data.historial_alertas.length}):</strong></p>
    ${data.historial_alertas.map((h) => `<div style="margin-top:4px;font-size:0.8125rem">• [${h.canal}] ${h.mensaje}</div>`).join('')}
  `;
  announce(`Expediente ${t.expediente} encontrado. Estado: ${t.estado}.`);
}

async function loadCvs() {
  const cas = document.getElementById('filterCas').value;
  const qs = cas ? `?codigo_cas=${encodeURIComponent(cas)}` : '';
  const rows = await apiFetch(`/api/cvs${qs}`);
  document.getElementById('cvsBody').innerHTML = rows
    .map((c) => `
      <tr>
        <td><strong>${c.codigo_cas}</strong><br><small>${c.puesto}</small></td>
        <td>${c.postulante_nombre}<br><small>${c.dni_enmascarado}</small></td>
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
    .map((row, i) => `<tr><th scope="row">Real ${p.labels[i]}</th>${row.map((v, j) => `<td class="${i === j ? 'cm-diag' : ''}">${v}</td>`).join('')}</tr>`)
    .join('');

  document.getElementById('metricsDetail').innerHTML = `
    <p style="margin:0 0 0.75rem;font-size:0.875rem"><strong>Último entrenamiento:</strong> ${m.entrenado_en} · <strong>Feedback extra:</strong> ${m.registros_feedback_extra}</p>
    <div class="cm-wrap">
      <table class="cm-table">
        <caption class="visually-hidden">Matriz de confusión del modelo de priorización</caption>
        <thead><tr><th scope="col">Matriz de confusión</th>${p.labels.map((l) => `<th scope="col">Pred ${l}</th>`).join('')}</tr></thead>
        <tbody>${cmRows}</tbody>
      </table>
    </div>
    <h3 style="margin:0 0 0.5rem;font-size:0.875rem">Importancia de variables (modelo de prioridad)</h3>
    <div class="bars-list">
      ${p.feature_importance.slice(0, 5).map((f) => `
        <div class="bar-row">
          <div class="bar-meta"><span>${f.feature}</span><strong>${(f.importance * 100).toFixed(1)}%</strong></div>
          <div class="bar-track" role="img" aria-label="${f.feature}: ${(f.importance * 100).toFixed(1)} por ciento"><div class="bar-fill" style="width:${Math.min(f.importance * 200, 100)}%"></div></div>
        </div>
      `).join('')}
    </div>
  `;

  document.getElementById('feedbackList').innerHTML = fb
    .map((f) => `
      <div class="feed-item feed-item--ok">
        <div class="feed-item__meta"><strong>${f.expediente}</strong><span>${f.autor_tipo}</span><span>★ ${f.calificacion}/5</span><span>Confirmada: ${f.prioridad_real_confirmada || '—'}</span></div>
        <div>${f.comentario}</div>
      </div>
    `).join('');
}

/* ── Diálogos nativos (<dialog> + ::backdrop) ──────────── */
function openModal(id) {
  const dlg = document.getElementById(id);
  if (!dlg.open) dlg.showModal();
}
function closeModal(id) {
  const dlg = document.getElementById(id);
  if (dlg.open) dlg.close();
}
window.openModal = openModal;
window.closeModal = closeModal;
window.switchView = switchView;
window.cambiarEstado = cambiarEstado;

/* ── Cajón de navegación móvil ──────────────────────────── */
function closeDrawer() {
  const sidebar = document.getElementById('sidebar');
  const scrim = document.getElementById('scrim');
  const btn = document.getElementById('btnMenu');
  if (!sidebar.classList.contains('is-open')) return;
  sidebar.classList.remove('is-open');
  scrim.hidden = true;
  btn.setAttribute('aria-expanded', 'false');
}

/* ── Puente ARIA para :user-invalid ───────────────────────
   Sincroniza aria-invalid y aria-describedby con el estado
   visual, y anuncia el error por live region. */
function syncAriaInvalid(el) {
  const shown = el.matches(':user-invalid');
  el.setAttribute('aria-invalid', shown ? 'true' : 'false');
  const errorId = el.dataset.error;
  if (!errorId) return;
  const ids = (el.getAttribute('aria-describedby') || '').split(/\s+/).filter((id) => id && id !== errorId);
  if (shown) ids.push(errorId);
  if (ids.length) el.setAttribute('aria-describedby', ids.join(' '));
  else el.removeAttribute('aria-describedby');
  if (shown) {
    const errEl = document.getElementById(errorId);
    if (errEl) announce(errEl.textContent.trim());
  }
}

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.nav-item').forEach((btn) =>
    btn.addEventListener('click', () => switchView(btn.dataset.view))
  );

  // Cajón móvil
  const sidebar = document.getElementById('sidebar');
  const scrim = document.getElementById('scrim');
  const btnMenu = document.getElementById('btnMenu');
  btnMenu.addEventListener('click', () => {
    const open = sidebar.classList.toggle('is-open');
    scrim.hidden = !open;
    btnMenu.setAttribute('aria-expanded', String(open));
  });
  scrim.addEventListener('click', closeDrawer);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeDrawer(); });

  // Tema claro/oscuro (respeta preferencia del sistema por defecto)
  document.getElementById('btnTheme').addEventListener('click', () => {
    const root = document.documentElement;
    const current = root.style.colorScheme;
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const effective = current || (prefersDark ? 'dark' : 'light');
    root.style.colorScheme = effective === 'dark' ? 'light' : 'dark';
    announce(effective === 'dark' ? 'Modo claro activado.' : 'Modo oscuro activado.');
  });

  document.getElementById('btnNewTramite').addEventListener('click', () => {
    document.getElementById('tramiteResultBox').hidden = true;
    openModal('modalTramite');
  });
  document.getElementById('btnQuickTrack').addEventListener('click', () => switchView('alertas'));
  document.getElementById('filterForm').addEventListener('submit', (e) => { e.preventDefault(); loadTramites(); });
  document.getElementById('trackForm').addEventListener('submit', (e) => { e.preventDefault(); searchPublicTrack(); });
  document.getElementById('filterCas').addEventListener('change', loadCvs);
  document.getElementById('btnNewCv').addEventListener('click', () => {
    document.getElementById('cvResultBox').hidden = true;
    openModal('modalCv');
  });
  document.getElementById('btnNewFeedback').addEventListener('click', () => openModal('modalFeedback'));
  document.getElementById('btnRetrain').addEventListener('click', async () => {
    const res = await apiFetch('/api/ml/retrain', { method: 'POST' });
    alert(`${res.mensaje} (Feedback aplicado: ${res.metricas.registros_feedback_extra})`);
    loadMetricas();
  });

  // Botones de cierre dentro de diálogos
  document.querySelectorAll('[data-close]').forEach((b) =>
    b.addEventListener('click', () => closeModal(b.dataset.close))
  );
  // Cerrar al hacer clic en el backdrop
  document.querySelectorAll('dialog.dialog').forEach((dlg) => {
    dlg.addEventListener('click', (e) => {
      const rect = dlg.getBoundingClientRect();
      const inDialog = e.clientX >= rect.left && e.clientX <= rect.right && e.clientY >= rect.top && e.clientY <= rect.bottom;
      if (!inDialog) dlg.close();
    });
  });

  // Sincronización ARIA para validación
  document.querySelectorAll('[data-error]').forEach((el) => {
    el.addEventListener('blur', () => syncAriaInvalid(el));
    el.addEventListener('change', () => syncAriaInvalid(el));
  });

  document.getElementById('formTramite').addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    if (!form.checkValidity()) {
      form.querySelectorAll('[data-error]').forEach(syncAriaInvalid);
      const firstInvalid = form.querySelector(':user-invalid');
      if (firstInvalid) firstInvalid.focus();
      return;
    }
    const fd = new FormData(form);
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
    box.hidden = false;
    announce(`Trámite ${res.expediente} registrado.`);
    loadDashboard();
  });

  document.getElementById('formCv').addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    if (!form.checkValidity()) {
      form.querySelectorAll('[data-error]').forEach(syncAriaInvalid);
      const firstInvalid = form.querySelector(':user-invalid');
      if (firstInvalid) firstInvalid.focus();
      return;
    }
    const fd = new FormData(form);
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
    box.hidden = false;
    announce('Evaluación de CV completada.');
    loadCvs();
  });

  document.getElementById('formFeedback').addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    if (!form.checkValidity()) {
      form.querySelectorAll('[data-error]').forEach(syncAriaInvalid);
      const firstInvalid = form.querySelector(':user-invalid');
      if (firstInvalid) firstInvalid.focus();
      return;
    }
    const fd = new FormData(form);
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
    announce('Feedback registrado.');
    loadMetricas();
  });

  const initialView = new URLSearchParams(window.location.search).get('view');
  if (initialView && ['dashboard', 'tramites', 'alertas', 'cvs', 'metricas'].includes(initialView)) {
    switchView(initialView);
  } else {
    loadDashboard();
  }
});
