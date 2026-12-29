/* TASA Lab — Frontend vanilla JS (sin dependencias externas) */
(() => {
  "use strict";

  const state = {
    catalogs: null,
    jobs: [],
    currentJobId: null,
    currentJob: null,
    draftExtraction: null,
    eventSource: null,
    // Estado vista nuevo expediente
    newTasFile: null,
    newTasMeta: null,
    newDocs: [],
    newFotos: [],
  };

  // =========================================================================
  // Utilidades DOM / formato / toast
  // =========================================================================
  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function toast(msg, kind = "info") {
    const c = $("#toast-container");
    const el = document.createElement("div");
    el.className = `toast ${kind === "ok" ? "toast-ok" : kind === "err" ? "toast-err" : ""}`;
    el.textContent = msg;
    c.appendChild(el);
    setTimeout(() => el.remove(), 4200);
  }

  function formatBytes(n) {
    if (!n) return "0 B";
    if (n < 1024) return `${n} B`;
    if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
    return `${(n / (1024 * 1024)).toFixed(2)} MB`;
  }

  function enumOptionsHtml(enumName, currentVal) {
    const opts = (state.catalogs?.enums?.[enumName]) || [];
    const cur = String(currentVal ?? "").trim();
    const curCode = cur.split(" - ")[0].trim().toUpperCase();
    return opts
      .map((o) => {
        const selected = o.value === cur || o.code.toUpperCase() === curCode ? "selected" : "";
        return `<option value="${esc(o.value)}" ${selected}>${esc(o.value)}</option>`;
      })
      .join("");
  }

  function showView(viewName) {
    $("#view-new").classList.toggle("hidden", viewName !== "new");
    $("#view-review").classList.toggle("hidden", viewName !== "review");
  }

  function openModal(title, innerHtml) {
    $("#modal-title").textContent = title;
    $("#modal-body").innerHTML = innerHtml;
    $("#media-modal").classList.remove("hidden");
  }

  function closeModal() {
    $("#media-modal").classList.add("hidden");
    $("#modal-body").innerHTML = "";
  }

  // =========================================================================
  // Carga inicial: catálogos + historial
  // =========================================================================
  async function loadCatalogs() {
    const res = await fetch("/api/catalogs");
    if (!res.ok) throw new Error("No se pudieron cargar los catálogos TASA.");
    state.catalogs = await res.json();
  }

  async function loadJobsList() {
    const res = await fetch("/api/jobs");
    const data = await res.json();
    state.jobs = data.jobs || [];
    renderJobsSidebar();
  }

  function renderJobsSidebar() {
    const clearErrBtn = $("#btn-clear-error-jobs");
    const errCount = state.jobs.filter((j) => j.status === "error").length;
    if (clearErrBtn) {
      clearErrBtn.classList.toggle("hidden", errCount === 0);
    }

    const box = $("#jobs-list");
    if (!state.jobs.length) {
      box.innerHTML = `<div class="empty-hint">Aún no hay expedientes guardados.<br/>Pulsa <b>+ Nuevo expediente</b> para comenzar.</div>`;
      return;
    }
    box.innerHTML = state.jobs
      .map((j) => {
        const active = j.job_id === state.currentJobId ? "active" : "";
        const perfilTxt = j.perfil_principal === "LOCAL_COMERCIAL" ? "Local" : j.perfil_principal === "VIVIENDA" ? "Vivienda" : j.perfil_principal;
        const stBadge =
          j.status === "done"
            ? `<span class="badge badge-ok">Listo</span>`
            : j.status === "error"
            ? `<span class="badge badge-err">Error</span>`
            : `<span class="badge badge-warn">En curso</span>`;
        const delBtn =
          j.status !== "running"
            ? `<button type="button" class="job-delete-btn" data-delete-job-id="${esc(j.job_id)}" data-delete-label="${esc(j.nnro || j.job_id)}" title="Eliminar expediente" aria-label="Eliminar expediente">&times;</button>`
            : "";
        return `
          <div class="job-item ${active}" data-job-id="${esc(j.job_id)}">
            <div class="job-item-top">
              <span class="job-nnro">${esc(j.nnro || j.job_id)}</span>
              <div class="job-item-top-right">
                ${stBadge}
                ${delBtn}
              </div>
            </div>
            <div class="job-loc">${esc(j.localidad || "Sin localidad")}${j.calle ? " · " + esc(j.calle) : ""}</div>
            <div class="job-badges">
              <span class="badge badge-navy">${esc(j.formato)}</span>
              <span class="badge badge-dark">${esc(perfilTxt)}</span>
            </div>
          </div>`;
      })
      .join("");

    $$(".job-item").forEach((el) => {
      el.addEventListener("click", () => openJob(el.dataset.jobId));
    });
    $$(".job-delete-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        deleteJob(btn.dataset.deleteJobId, btn.dataset.deleteLabel);
      });
    });
  }

  async function deleteJob(jobId, label) {
    if (!window.confirm(`¿Eliminar el expediente "${label}" del historial local? Esta acción borra sus archivos locales y no se puede deshacer.`)) {
      return;
    }
    try {
      const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`, { method: "DELETE" });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        toast(err.detail || "No se pudo eliminar el expediente.", "err");
        return;
      }
      if (state.currentJobId === jobId) {
        state.currentJobId = null;
        state.currentJob = null;
        state.draftExtraction = null;
        showView("new");
      }
      toast("Expediente eliminado del historial.", "ok");
      await loadJobsList();
    } catch (err) {
      toast(err.message || "Error al eliminar el expediente.", "err");
    }
  }

  async function clearErrorJobs() {
    const errJobs = state.jobs.filter((j) => j.status === "error");
    if (!errJobs.length) return;
    if (!window.confirm(`¿Eliminar ${errJobs.length} expediente(s) con error del historial local?`)) {
      return;
    }
    let deleted = 0;
    let deletedCurrent = false;
    for (const j of errJobs) {
      try {
        const res = await fetch(`/api/jobs/${encodeURIComponent(j.job_id)}`, { method: "DELETE" });
        if (res.ok) {
          deleted += 1;
          if (state.currentJobId === j.job_id) deletedCurrent = true;
        }
      } catch (_err) {
        // continuar con el resto
      }
    }
    if (deletedCurrent) {
      state.currentJobId = null;
      state.currentJob = null;
      state.draftExtraction = null;
      showView("new");
    }
    await loadJobsList();
    toast(`Eliminado(s) ${deleted} expediente(s) con error.`, "ok");
  }

  // =========================================================================
  // Vista 1: Nuevo Expediente (Drag & Drop + /api/inspect-tas + SSE)
  // =========================================================================
  function bindDropzone(dropEl, inputEl, onFiles) {
    dropEl.addEventListener("click", () => inputEl.click());
    inputEl.addEventListener("change", () => {
      if (inputEl.files?.length) onFiles(Array.from(inputEl.files));
      inputEl.value = "";
    });
    ["dragenter", "dragover"].forEach((ev) =>
      dropEl.addEventListener(ev, (e) => {
        e.preventDefault();
        dropEl.classList.add("dragover");
      })
    );
    ["dragleave", "drop"].forEach((ev) =>
      dropEl.addEventListener(ev, (e) => {
        e.preventDefault();
        dropEl.classList.remove("dragover");
      })
    );
    dropEl.addEventListener("drop", (e) => {
      const files = Array.from(e.dataTransfer?.files || []);
      if (files.length) onFiles(files);
    });
  }

  async function handleTasFileSelected(files) {
    const tas = files.find((f) => f.name.toLowerCase().endsWith(".tas")) || files[0];
    if (!tas) return;
    state.newTasFile = tas;
    $("#tas-status-pill").textContent = "Inspeccionando...";
    $("#tas-status-pill").className = "badge badge-warn";

    const fd = new FormData();
    fd.append("tas_file", tas);
    try {
      const res = await fetch("/api/inspect-tas", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Error al inspeccionar el archivo.");
      state.newTasMeta = data;
      renderTasInspectCard(tas.name, data);
      $("#tas-status-pill").textContent = `${data.formato} · ${data.perfil_principal}`;
      $("#tas-status-pill").className = "badge badge-ok";
      updateSubmitButton();
    } catch (err) {
      state.newTasFile = null;
      state.newTasMeta = null;
      $("#tas-inspect-card").classList.add("hidden");
      $("#tas-status-pill").textContent = "Error";
      $("#tas-status-pill").className = "badge badge-err";
      toast(err.message, "err");
      updateSubmitButton();
    }
  }

  function renderTasInspectCard(fileName, info) {
    const enc = info.encargo || {};
    const units = info.unidades_precreadas || [];
    const rows = units
      .map(
        (u) => `<tr>
          <td><code>${u.UNIDADID}</code></td>
          <td>${esc(u.NOMBREUNI)}</td>
          <td>${esc(u.TIPOLOGIA)}</td>
          <td>${u.VINCULADO > 0 ? `Vinculado a #${u.VINCULADO}` : "Independiente / Principal"}</td>
          <td><code>${esc(u.FINCA || "-")}</code></td>
        </tr>`
      )
      .join("");
    const card = $("#tas-inspect-card");
    card.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
        <div>
          <strong>${esc(fileName)}</strong> — NNRO <code>${esc(enc.NNRO || "-")}</code> ·
          ${esc(enc.LOCAL || "")} (${esc(enc.TIPOCALLE || "")} ${esc(enc.CALLE || "")} ${esc(enc.DATO1 || "")})
        </div>
        <div style="display:flex;gap:6px;">
          <span class="badge badge-navy">Formato: ${esc(info.formato)}</span>
          <span class="badge badge-slate">Perfil: ${esc(info.perfil_principal)}</span>
          <span class="badge badge-neutral">${units.length} unidad(es) pre-creada(s)</span>
        </div>
      </div>
      <table class="data-table">
        <thead><tr><th>ID</th><th>Nombre</th><th>Tipología</th><th>Vínculo</th><th>Finca entrada</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
    card.classList.remove("hidden");
  }

  function renderNewDocs() {
    $("#docs-count-pill").textContent = `${state.newDocs.length} archivo(s)`;
    const ul = $("#docs-file-list");
    ul.innerHTML = state.newDocs
      .map(
        (f, i) => `<li>
          <span>&#128196; ${esc(f.name)} <span class="muted small">(${formatBytes(f.size)})</span></span>
          <button class="btn btn-sm btn-danger-ghost" data-rm-doc="${i}">Quitar</button>
        </li>`
      )
      .join("");
    $$("[data-rm-doc]").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.newDocs.splice(Number(btn.dataset.rmDoc), 1);
        renderNewDocs();
        updateSubmitButton();
      })
    );
  }

  function renderNewFotos() {
    $("#fotos-count-pill").textContent = `${state.newFotos.length} foto(s)`;
    const grid = $("#fotos-thumb-grid");
    grid.innerHTML = "";
    state.newFotos.forEach((f, i) => {
      const url = URL.createObjectURL(f);
      const div = document.createElement("div");
      div.className = "thumb-item";
      div.innerHTML = `
        <img src="${url}" alt="${esc(f.name)}" />
        <button class="thumb-remove" title="Quitar">&times;</button>
        <div class="thumb-caption">${esc(f.name)}</div>`;
      div.querySelector(".thumb-remove").addEventListener("click", () => {
        URL.revokeObjectURL(url);
        state.newFotos.splice(i, 1);
        renderNewFotos();
        updateSubmitButton();
      });
      grid.appendChild(div);
    });
  }

  function updateSubmitButton() {
    const ok = Boolean(state.newTasFile) && state.newDocs.length > 0;
    $("#btn-submit-job").disabled = !ok;
  }

  async function submitNewJob() {
    if (!state.newTasFile) return;
    stopNotasDictation();
    const btn = $("#btn-submit-job");
    btn.disabled = true;
    btn.textContent = "Enviando expediente...";

    const fd = new FormData();
    fd.append("tas_file", state.newTasFile);
    state.newDocs.forEach((f) => fd.append("docs", f));
    state.newFotos.forEach((f) => fd.append("fotos", f));
    fd.append("notas_visita", $("#input-notas").value || "");
    fd.append("effort", $("#input-effort").value || "medium");
    fd.append("nuevo_nnro", ($("#input-nnro").value || "").trim());

    try {
      const res = await fetch("/api/jobs", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "No se pudo lanzar el expediente.");
      state.currentJobId = data.job_id;
      await loadJobsList();
      startProgressStream(data.job_id);
    } catch (err) {
      toast(err.message, "err");
      btn.disabled = false;
      btn.textContent = "Analizar y generar .tas";
    }
  }

  function startProgressStream(jobId) {
    if (state.eventSource) {
      state.eventSource.close();
      state.eventSource = null;
    }
    const panel = $("#progress-panel");
    const log = $("#progress-log");
    panel.classList.remove("hidden");
    log.innerHTML = "";
    $$("#progress-steps .step-pill").forEach((p) => p.classList.remove("active", "done", "error"));

    const order = ["inspect", "documental", "inspeccion", "tabulado", "redaccion", "maps", "patch"];
    const es = new EventSource(`/api/jobs/${encodeURIComponent(jobId)}/events`);
    state.eventSource = es;

    es.onmessage = async (evt) => {
      const ev = JSON.parse(evt.data);
      const stg = ev.stage;
      const idx = order.indexOf(stg);

      $$("#progress-steps .step-pill").forEach((pill) => {
        const pIdx = order.indexOf(pill.dataset.stage);
        pill.classList.remove("active");
        if (stg === "done") {
          pill.classList.add("done");
        } else if (stg === "error") {
          if (pIdx === idx) pill.classList.add("error");
        } else if (pIdx < idx) {
          pill.classList.add("done");
        } else if (pIdx === idx) {
          pill.classList.add("active");
        }
      });

      const line = document.createElement("div");
      line.textContent = `[${(ev.stage || "").toUpperCase()}] ${ev.message || ""}`;
      log.appendChild(line);
      log.scrollTop = log.scrollHeight;

      if (ev.usage && (ev.usage.input_tokens || ev.usage.output_tokens)) {
        const tot = (ev.usage.input_tokens || 0) + (ev.usage.output_tokens || 0);
        const usd = Number(ev.usage.estimated_cost_usd || 0).toFixed(4);
        $("#progress-usage").textContent = `Tokens acumulados: ${tot.toLocaleString("es-ES")} · $${usd} USD`;
      }

      if (stg === "done") {
        es.close();
        state.eventSource = null;
        toast("Tasación completada y verificada.", "ok");
        $("#btn-submit-job").disabled = false;
        $("#btn-submit-job").textContent = "Analizar y generar .tas";
        await loadJobsList();
        await openJob(jobId);
      } else if (stg === "error") {
        es.close();
        state.eventSource = null;
        toast(`Error en el proceso: ${ev.message}`, "err");
        $("#btn-submit-job").disabled = false;
        $("#btn-submit-job").textContent = "Analizar y generar .tas";
        await loadJobsList();
      }
    };

    es.onerror = () => {
      es.close();
      state.eventSource = null;
    };
  }

  // =========================================================================
  // Vista 2: Revisión y Edición (Human-in-the-loop)
  // =========================================================================
  async function openJob(jobId) {
    const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
    if (!res.ok) {
      toast("No se pudo abrir el expediente.", "err");
      return;
    }
    const job = await res.json();
    state.currentJobId = jobId;
    state.currentJob = job;
    state.draftExtraction = job.extraction ? JSON.parse(JSON.stringify(job.extraction)) : null;
    renderJobsSidebar();

    if (job.meta?.status === "running" && !job.extraction) {
      showView("new");
      startProgressStream(jobId);
      return;
    }
    if (!state.draftExtraction) {
      toast(job.meta?.error || "Este expediente aún no tiene extracción disponible.", "err");
      return;
    }

    showView("review");
    renderReviewHeader();
    renderTabResumen();
    renderTabUnidades();
    renderTabInspeccion();
    renderTabTabulado();
    renderTabRedaccion();
    renderTabEvidencias();
    renderTabAdjuntos();
  }

  function renderReviewHeader() {
    const job = state.currentJob;
    const me = job.meta_entrada || {};
    const enc = me.encargo || {};
    const br = job.build_report || {};
    const formato = me.formato || "TNT";
    const perfil = me.perfil_principal || "VIVIENDA";
    const nnro = job.meta?.nuevo_nnro || enc.NNRO || job.job_id;

    $("#rev-title").textContent = `Expediente ${nnro}`;
    $("#rev-badge-formato").textContent = formato;
    $("#rev-badge-perfil").textContent = perfil === "LOCAL_COMERCIAL" ? "LOCAL COMERCIAL" : perfil;
    const nUnits = (state.draftExtraction?.documental?.unidades || []).length;
    $("#rev-badge-unidades").textContent = `${nUnits} unidad${nUnits === 1 ? "" : "es"}`;

    const supAlert = br.cruce_superficies?.inyectar_advertencia_dif_superficie;
    const nAdv = (br.advertencias_aplicadas || []).length;
    const badgeAl = $("#rev-badge-alertas");
    if (supAlert) {
      badgeAl.textContent = `Desv. sup >5% · ${nAdv} adv.`;
      badgeAl.className = "badge badge-warn";
    } else if (nAdv > 0) {
      badgeAl.textContent = `${nAdv} advertencia(s)`;
      badgeAl.className = "badge badge-slate";
    } else {
      badgeAl.textContent = "Sin alertas";
      badgeAl.className = "badge badge-ok";
    }

    const uTot = job.usage?.total || {};
    const tokStr = uTot.input_tokens || uTot.output_tokens
      ? `Tokens: ${((uTot.input_tokens || 0) + (uTot.output_tokens || 0)).toLocaleString("es-ES")} · $${Number(uTot.estimated_cost_usd || 0).toFixed(4)} USD`
      : "Tokens: N/D (cargado desde disco)";
    $("#rev-subtitle").textContent = `${enc.LOCAL || ""} — ${enc.TIPOCALLE || ""} ${enc.CALLE || ""} ${enc.DATO1 || ""} · ${tokStr}`;

    $("#rev-nnro").value = typeof job.meta?.nuevo_nnro === "string" ? job.meta.nuevo_nnro : "";
    const dl = $("#btn-download");
    dl.href = `/api/jobs/${encodeURIComponent(job.job_id)}/download`;
    dl.classList.toggle("hidden", !job.has_resultado);

    $("#tab-btn-tabulado").classList.toggle("hidden", formato !== "TNT");
  }

  // ---- TAB 1: RESUMEN Y ALERTAS ----
  function renderTabResumen() {
    const br = state.currentJob.build_report || {};
    const sc = br.cruce_superficies || {};
    const ver = br.verificacion_tas || {};
    const ro = br.auditoria_reglas_obligatorias || {};
    const hi = br.highlights_tas || {};
    const advs = state.draftExtraction.documental.advertencias_aev || [];

    const bannerHtml = sc.inyectar_advertencia_dif_superficie
      ? `<div class="alert-banner alert-warn"><strong>Alerta automática de superficies (&gt; 5%):</strong> ${esc(sc.mensaje_advertencia)}</div>`
      : `<div class="alert-banner alert-ok"><strong>Control de superficies correcto:</strong> desviación máxima ${Number(sc.max_desviacion_pct || 0).toFixed(2)}% (&le; 5%).</div>`;

    const compRows = (sc.comparaciones || [])
      .map(
        (c) => `<tr>
          <td>${esc(c.comparacion)}</td>
          <td>${Number(c.valor_a_m2).toFixed(2)} m²</td>
          <td>${Number(c.valor_b_m2).toFixed(2)} m²</td>
          <td>${Number(c.diferencia_m2).toFixed(2)} m²</td>
          <td><strong>${Number(c.desviacion_pct).toFixed(2)}%</strong></td>
          <td>${c.supera_5_pct ? `<span class="badge badge-warn">SÍ (&gt;5%)</span>` : `<span class="badge badge-ok">OK</span>`}</td>
        </tr>`
      )
      .join("") || `<tr><td colspan="6" class="muted">Sin comparaciones aplicables con dos medidas simultáneas.</td></tr>`;

    const advRows = advs
      .map(
        (a, i) => `<tr>
          <td style="width:36%"><select data-adv-code="${i}">${enumOptionsHtml("CodigoAdvertenciaAEV", a.codigo_aev)}</select></td>
          <td><input type="text" data-adv-det="${i}" value="${esc(a.detalle_ampliado)}" /></td>
          <td style="width:76px"><button class="btn btn-sm btn-danger-ghost" data-rm-adv="${i}">Quitar</button></td>
        </tr>`
      )
      .join("");

    const tablasChips = (br.tablas_modificadas || []).map((t) => `<span class="chip">${esc(t)}</span>`).join("");
    const jid = state.currentJob.job_id;
    const geo = state.draftExtraction.geo || null;
    const mapOrder = ["mapa_1_aerea.jpg", "mapa_4_entorno.jpg", "mapa_3_municipio.jpg", "mapa_2_provincia.jpg"];
    const mapItems = (state.draftExtraction.adjuntos || [])
      .filter((a) => a.categoria === "mapa")
      .slice()
      .sort((a, b) => {
        const ia = mapOrder.indexOf(String(a.archivo || "").toLowerCase());
        const ib = mapOrder.indexOf(String(b.archivo || "").toLowerCase());
        return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
      });
    const mapsCacheBust = state._mapsVersion || Date.now();
    const hasGeoCoords = Boolean(geo && Number.isFinite(Number(geo.lat)) && Number.isFinite(Number(geo.lon)));
    const osmLinkHtml = hasGeoCoords
      ? `<a class="btn btn-sm btn-outline" href="https://www.openstreetmap.org/?mlat=${encodeURIComponent(geo.lat)}&mlon=${encodeURIComponent(geo.lon)}#map=18/${encodeURIComponent(geo.lat)}/${encodeURIComponent(geo.lon)}" target="_blank" rel="noopener">Abrir mapa interactivo</a>`
      : "";
    const geoSourceBadge = geo?.source_label
      ? `<span class="badge badge-ok">${esc(geo.source_label)}</span>`
      : `<span class="badge badge-neutral">Sin generar</span>`;
    const geoLabelHtml = geo?.label
      ? `<div class="muted small" style="margin-bottom:10px;">${esc(geo.label)}</div>`
      : "";
    const mapsGridHtml = mapItems.length
      ? `<div class="maps-grid">${mapItems
          .map((m) => {
            const url = `/api/jobs/${encodeURIComponent(jid)}/files/mapas/${encodeURIComponent(m.archivo)}?t=${mapsCacheBust}`;
            const statusTag = m.incluir ? `<span class="badge badge-ok">PLSIT</span>` : `<span class="badge badge-neutral">Omitido</span>`;
            return `<div class="map-card" data-map-zoom="${esc(url)}" data-map-title="${esc(m.descri || m.archivo)}">
              <img src="${url}" alt="${esc(m.descri || m.archivo)}" loading="lazy" />
              <div class="map-card-caption">
                <span>${esc(m.descri || m.archivo)}</span>
                ${statusTag}
              </div>
            </div>`;
          })
          .join("")}</div>`
      : `<div class="muted small">Aún no se han generado los planos de situación para este expediente. Pulsa <strong>Generar mapas</strong> para localizarlo automáticamente con Catastro / IGN.</div>`;

    $("#tab-resumen").innerHTML = `
      ${bannerHtml}
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Tablas parcheadas</div>
          <div class="kpi-value">${(br.tablas_modificadas || []).length}</div>
          <div class="kpi-sub">${br.columnas_unicas_count || 0} columnas únicas</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">TMRESPU / Instalaciones</div>
          <div class="kpi-value">${hi.tmrespu_total ?? 0} / ${(hi.instalaciones_concepto || []).length}</div>
          <div class="kpi-sub">Respuestas tabuladas · Concepto</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Integridad INTOCABLE</div>
          <div class="kpi-value">${ver.intocable_files_verified ?? "-"} SHA-256</div>
          <div class="kpi-sub">0 bits NULL verificados</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Reglas obligatorias</div>
          <div class="kpi-value">${ro.cumplidas_count ?? "-"} / ${ro.total_reglas_activas ?? "-"}</div>
          <div class="kpi-sub">${ro.pendientes_testigos_count ?? 0} testigos · ${ro.pendientes_tasacion_campos_count ?? 0} ESG/val.</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Adjuntos en .tas</div>
          <div class="kpi-value">${(br.adjuntos_empaquetados || []).length}</div>
          <div class="kpi-sub">Total filas Imagenes.DBF: ${hi.imagenes_rows ?? "-"}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
            <h2>Localización y Planos de Situación (IGN)</h2>
            ${geoSourceBadge}
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            ${osmLinkHtml}
            <button id="btn-generate-maps" class="btn btn-sm btn-outline">${mapItems.length ? "Regenerar mapas" : "Generar mapas"}</button>
          </div>
        </div>
        ${geoLabelHtml}
        ${mapsGridHtml}
      </div>

      <div class="card">
        <div class="card-header">
          <h2>Cruce determinista de superficies</h2>
          <div class="muted small">Adoptada mercado: <strong>${Number(sc.superficie_adoptada_mercado_m2 || 0).toFixed(2)} m²</strong> · Adoptada coste: <strong>${Number(sc.superficie_adoptada_coste_m2 || 0).toFixed(2)} m²</strong></div>
        </div>
        <table class="data-table">
          <thead><tr><th>Comparación</th><th>Valor A</th><th>Valor B</th><th>Diferencia</th><th>Desviación</th><th>Estado</th></tr></thead>
          <tbody>${compRows}</tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-header">
          <h2>Advertencias en <code>Adverten.DBF</code></h2>
          <button id="btn-add-adv" class="btn btn-sm btn-outline">+ Añadir advertencia</button>
        </div>
        <table class="data-table">
          <thead><tr><th>Código AEV</th><th>Detalle ampliado</th><th></th></tr></thead>
          <tbody>${advRows || `<tr><td colspan="3" class="muted">Sin advertencias manuales.</td></tr>`}</tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-header"><h2>Tablas modificadas en el <code>.tas</code></h2></div>
        <div class="chips-wrap">${tablasChips || `<span class="muted">Aún no se ha generado el .tas.</span>`}</div>
      </div>`;

    $$("[data-adv-code]").forEach((sel) =>
      sel.addEventListener("change", () => {
        state.draftExtraction.documental.advertencias_aev[Number(sel.dataset.advCode)].codigo_aev = sel.value;
      })
    );
    $$("[data-adv-det]").forEach((inp) =>
      inp.addEventListener("input", () => {
        state.draftExtraction.documental.advertencias_aev[Number(inp.dataset.advDet)].detalle_ampliado = inp.value;
      })
    );
    $$("[data-rm-adv]").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.draftExtraction.documental.advertencias_aev.splice(Number(btn.dataset.rmAdv), 1);
        renderTabResumen();
      })
    );
    $("#btn-add-adv")?.addEventListener("click", () => {
      const defCode = state.catalogs?.enums?.CodigoAdvertenciaAEV?.[0]?.value || "[ODC9][A1] - Sin certificado de eficiencia energética";
      state.draftExtraction.documental.advertencias_aev.push({ codigo_aev: defCode, detalle_ampliado: "" });
      renderTabResumen();
    });
    $("#btn-generate-maps")?.addEventListener("click", () => generateMapsForCurrentJob());
    $$("[data-map-zoom]").forEach((card) =>
      card.addEventListener("click", () => {
        openModal(card.dataset.mapTitle, `<img src="${card.dataset.mapZoom}" alt="${esc(card.dataset.mapTitle)}" />`);
      })
    );
  }

  async function generateMapsForCurrentJob() {
    if (!state.currentJobId) return;
    const btn = $("#btn-generate-maps");
    const origTxt = btn ? btn.textContent : "";
    if (btn) {
      btn.disabled = true;
      btn.textContent = "Generando mapas...";
    }
    try {
      const res = await fetch(`/api/jobs/${encodeURIComponent(state.currentJobId)}/generate-maps`, {
        method: "POST",
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "No se pudieron generar los mapas.");
      state.currentJob.extraction = data.extraction;
      state.currentJob.build_report = data.build_report;
      state.currentJob.mapas = data.mapas || [];
      state.currentJob.has_resultado = data.has_resultado;
      state.draftExtraction = JSON.parse(JSON.stringify(data.extraction));
      state._mapsVersion = Date.now();
      renderReviewHeader();
      renderTabResumen();
      renderTabAdjuntos();
      toast("Planos de situación generados e incrustados en el .tas.", "ok");
    } catch (err) {
      toast(err.message || "Error al generar los mapas.", "err");
      if (btn) {
        btn.disabled = false;
        btn.textContent = origTxt;
      }
    }
  }

  // ---- TAB 2: UNIDADES Y REGISTRO ----
  function renderTabUnidades() {
    const d = state.draftExtraction.documental;
    const units = d.unidades || [];
    d.situacion_urbanistica = d.situacion_urbanistica || [];
    const siturbMap = {};
    d.situacion_urbanistica.forEach((it) => {
      const code = String(it.codigo || "").split(" - ", 1)[0].trim().toUpperCase();
      if (code) siturbMap[code] = it.descripcion || "";
    });
    const SITURB_LABELS = {
      PLAVI: "PLAVI - Planeamiento vigente",
      FECAP: "FECAP - Fecha de aprobación definitiva",
      CLASI: "CLASI - Clasificación",
      CALIF: "CALIF - Calificación",
      ORAPL: "ORAPL - Ordenanza aplicable",
      OBSGE: "OBSGE - Observaciones generales",
      FUEOR: "FUEOR - Inmueble fuera de ordenación",
    };
    const tits = d.titulares || [];

    const unitCards = units
      .map(
        (u, i) => `
      <div class="card unit-card rol-${esc(u.rol)}">
        <div class="card-header">
          <h3>Unidad #${i + 1}: ${esc(u.nombre_identificativo || u.tipo)}</h3>
          <div style="display:flex;gap:8px;align-items:center;">
            <span class="badge badge-navy">${esc(u.rol)}</span>
            ${i > 0 ? `<button class="btn btn-sm btn-danger-ghost" data-rm-unit="${i}">Eliminar</button>` : ""}
          </div>
        </div>
        <div class="grid-4">
          <div class="form-group"><label>Rol jurídico</label><select data-u="${i}" data-f="rol">${enumOptionsHtml("RolUnidad", u.rol)}</select></div>
          <div class="form-group"><label>Tipología</label><select data-u="${i}" data-f="tipo">${enumOptionsHtml("TipoUnidadDoc", u.tipo)}</select></div>
          <div class="form-group"><label>Nombre identificativo</label><input type="text" data-u="${i}" data-f="nombre_identificativo" value="${esc(u.nombre_identificativo)}" /></div>
          <div class="form-group"><label>Vinculada a (si anejo)</label><input type="text" data-u="${i}" data-f="vinculada_a_nombre" value="${esc(u.vinculada_a_nombre)}" placeholder="Ej.: Piso 5ºJ" /></div>
        </div>
        <div class="grid-4">
          <div class="form-group"><label>Finca registral</label><input type="text" data-u="${i}" data-f="finca_registral" value="${esc(u.finca_registral)}" /></div>
          <div class="form-group"><label>Tomo/Libro/Folio/Inscr.</label><input type="text" data-u="${i}" data-f="datos_inscripcion" value="${esc(u.datos_inscripcion)}" placeholder="1234/56/78/4" /></div>
          <div class="form-group"><label>CRU / IDUFIR</label><input type="text" data-u="${i}" data-f="cru_idufir" value="${esc(u.cru_idufir)}" /></div>
          <div class="form-group"><label>Ref. Catastral (20 chars)</label><input type="text" data-u="${i}" data-f="referencia_catastral_20" value="${esc(u.referencia_catastral_20)}" /></div>
        </div>
        <div class="grid-5">
          <div class="form-group"><label>Planta</label><input type="text" data-u="${i}" data-f="planta" value="${esc(u.planta)}" /></div>
          <div class="form-group"><label>Puerta</label><input type="text" data-u="${i}" data-f="puerta" value="${esc(u.puerta)}" /></div>
          <div class="form-group"><label>Sup. útil reg. (m²)</label><input type="number" step="0.01" data-u="${i}" data-f="superficie_util_registral_m2" value="${u.superficie_util_registral_m2 ?? 0}" /></div>
          <div class="form-group"><label>Sup. cons. reg. (m²)</label><input type="number" step="0.01" data-u="${i}" data-f="superficie_construida_registral_m2" value="${u.superficie_construida_registral_m2 ?? 0}" /></div>
          <div class="form-group"><label>Sup. cat. priv. (m²)</label><input type="number" step="0.01" data-u="${i}" data-f="superficie_construida_catastral_m2" value="${u.superficie_construida_catastral_m2 ?? 0}" /></div>
        </div>
        <div class="grid-3">
          <div class="form-group"><label>Sup. cat. con pp.cc. (m²)</label><input type="number" step="0.01" data-u="${i}" data-f="superficie_construida_ppcc_catastral_m2" value="${u.superficie_construida_ppcc_catastral_m2 ?? 0}" /></div>
          <div class="form-group"><label>Valor catastral (€)</label><input type="number" step="0.01" data-u="${i}" data-f="valor_catastral_eur" value="${u.valor_catastral_eur ?? 0}" /></div>
          <div class="form-group"></div>
        </div>
      </div>`
      )
      .join("");

    const titRows = tits
      .map(
        (t, i) => `<tr>
          <td><input type="text" data-t="${i}" data-f="nombre" value="${esc(t.nombre)}" /></td>
          <td style="width:130px"><input type="text" data-t="${i}" data-f="nif" value="${esc(t.nif)}" /></td>
          <td style="width:90px"><input type="number" step="0.01" data-t="${i}" data-f="porcentaje" value="${t.porcentaje ?? 100}" /></td>
          <td style="width:230px"><select data-t="${i}" data-f="derecho">${enumOptionsHtml("DerechoPropiedad", t.derecho)}</select></td>
          <td style="width:140px"><input type="text" data-t="${i}" data-f="caracter" value="${esc(t.caracter)}" /></td>
          <td style="width:70px"><button class="btn btn-sm btn-danger-ghost" data-rm-tit="${i}">Quitar</button></td>
        </tr>`
      )
      .join("");

    $("#tab-unidades").innerHTML = `
      <div class="card">
        <div class="card-header"><h2>Datos generales de Registro, Catastro y Urbanismo</h2></div>
        <div class="grid-4">
          <div class="form-group"><label>Registro de la Propiedad</label><input type="text" data-doc="registro_propiedad_nombre" value="${esc(d.registro_propiedad_nombre)}" /></div>
          <div class="form-group"><label>Fecha Nota Simple</label><input type="text" data-doc="fecha_nota_simple" value="${esc(d.fecha_nota_simple)}" placeholder="YYYY-MM-DD" /></div>
          <div class="form-group"><label>Fecha consulta Catastro</label><input type="text" data-doc="fecha_consulta_catastro" value="${esc(d.fecha_consulta_catastro)}" placeholder="YYYY-MM-DD" /></div>
          <div class="form-group"><label>Año construcción</label><input type="number" data-doc="anio_construccion" value="${d.anio_construccion ?? 0}" /></div>
        </div>
        <div class="grid-4">
          <div class="form-group"><label>Uso principal</label><select data-doc="uso_principal">${enumOptionsHtml("UsoPrincipalEdificio", d.uso_principal)}</select></div>
          <div class="form-group"><label>Estado edificación</label><select data-doc="estado_edificacion">${enumOptionsHtml("EstadoEdificacionUso", d.estado_edificacion)}</select></div>
          <div class="form-group"><label>Coordenadas GPS</label><input type="text" data-doc="coordenadas_gps" value="${esc(d.coordenadas_gps)}" placeholder="lat, lon" /></div>
          <div class="form-group"><label>Cédula habitabilidad</label><select data-doc="cedula_habitabilidad">${enumOptionsHtml("CedulaHabitabilidad", d.cedula_habitabilidad)}</select></div>
        </div>
        <div class="grid-4">
          <div class="form-group"><label>Normativa urbanística</label><select data-doc="cumple_normativa_urbanistica">${enumOptionsHtml("CumpleNormativaUrb", d.cumple_normativa_urbanistica)}</select></div>
          <div class="form-group"><label>Fuera de ordenación</label><select data-doc="fuera_ordenacion">${enumOptionsHtml("SituacionFueraOrdenacion", d.fuera_ordenacion)}</select></div>
          <div class="form-group"><label>Licencia / ocupación</label><select data-doc="licencia_ocupacion">${enumOptionsHtml("LicenciaOcupacion", d.licencia_ocupacion)}</select></div>
          <div class="form-group"><label>Régimen VPO / protección</label><select data-doc="regimen_proteccion_publica">${enumOptionsHtml("RegimenProteccionPublica", d.regimen_proteccion_publica)}</select></div>
        </div>
        <div class="grid-3">
          <label class="check-row"><input type="checkbox" data-doc-bool="uso_actual_autorizado" ${d.uso_actual_autorizado ? "checked" : ""} /> Uso actual autorizado</label>
          <label class="check-row"><input type="checkbox" data-doc-bool="fuera_suelo_urbano" ${d.fuera_suelo_urbano ? "checked" : ""} /> Fuera de suelo urbano</label>
          <label class="check-row"><input type="checkbox" data-doc-bool="tiene_cargas" ${d.tiene_cargas ? "checked" : ""} /> Constan cargas / afecciones</label>
        </div>
        <div class="form-group">
          <label>Descripción de cargas y VPO (<code>GDocLeg.OTRASCARDL</code> / <code>dCargas</code>)</label>
          <textarea rows="2" data-doc="descripcion_cargas_y_vpo">${esc(d.descripcion_cargas_y_vpo)}</textarea>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><h2>Situación Urbanística (<code>Concepto.DBF · SITURB</code>)</h2></div>
        <div class="grid-3">
          <div class="form-group"><label>Planeamiento vigente (<code>PLAVI</code>)</label><input type="text" data-siturb="PLAVI" value="${esc(siturbMap.PLAVI || "")}" placeholder="Ej.: PGOU de Vigo / Normas Subsidiarias" /></div>
          <div class="form-group"><label>Fecha aprobación definitiva (<code>FECAP</code>)</label><input type="text" data-siturb="FECAP" value="${esc(siturbMap.FECAP || "")}" placeholder="Ej.: 2025-05-25" /></div>
          <div class="form-group"><label>Fuera de ordenación (<code>FUEOR</code>)</label><input type="text" data-siturb="FUEOR" value="${esc(siturbMap.FUEOR || "")}" placeholder="Ej.: No consta." /></div>
        </div>
        <div class="grid-2">
          <div class="form-group"><label>Clasificación (<code>CLASI</code>)</label><input type="text" data-siturb="CLASI" value="${esc(siturbMap.CLASI || "")}" placeholder="Ej.: Suelo urbano" /></div>
          <div class="form-group"><label>Calificación (<code>CALIF</code>)</label><input type="text" data-siturb="CALIF" value="${esc(siturbMap.CALIF || "")}" placeholder="Ej.: Residencial" /></div>
        </div>
        <div class="form-group">
          <label>Ordenanza aplicable (<code>ORAPL</code>)</label>
          <textarea rows="4" data-siturb="ORAPL" placeholder="Resumen de la ordenanza extraído del PDF...">${esc(siturbMap.ORAPL || "")}</textarea>
        </div>
        <div class="form-group">
          <label>Observaciones generales (<code>OBSGE</code>)</label>
          <textarea rows="2" data-siturb="OBSGE" placeholder="Adecuación a normativa vigente, fuente de consulta...">${esc(siturbMap.OBSGE || "")}</textarea>
        </div>
      </div>

      <div style="display:flex;justify-content:space-between;align-items:center;margin:12px 0 8px;">
        <h2 style="margin:0;font-size:16px;color:var(--navy);">Unidades y Fincas (${units.length})</h2>
        <button id="btn-add-unit" class="btn btn-sm btn-outline">+ Añadir unidad / anejo</button>
      </div>
      ${unitCards}

      <div class="card">
        <div class="card-header">
          <h2>Titulares registrales (<code>gDocLegD</code>)</h2>
          <button id="btn-add-tit" class="btn btn-sm btn-outline">+ Añadir titular</button>
        </div>
        <table class="data-table">
          <thead><tr><th>Nombre / Razón social</th><th>NIF / CIF</th><th>%</th><th>Derecho</th><th>Carácter</th><th></th></tr></thead>
          <tbody>${titRows || `<tr><td colspan="6" class="muted">Sin titulares registrados.</td></tr>`}</tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-header"><h2>Ocupación y Arrendamiento (<code>RentEspe</code> / <code>RentNeta</code>)</h2></div>
        <div class="grid-3">
          <div class="form-group"><label>Tipo de ocupante</label><select data-doc="tipo_ocupante">${enumOptionsHtml("TipoOcupanteDoc", d.tipo_ocupante)}</select></div>
          <div class="form-group"><label>Contrato de arrendamiento</label><select data-doc="contrato_arrendamiento">${enumOptionsHtml("ContratoArrendamiento", d.contrato_arrendamiento)}</select></div>
          <div class="form-group"><label>NIF arrendatario</label><input type="text" data-doc="nif_arrendatario" value="${esc(d.nif_arrendatario)}" /></div>
        </div>
        <div class="grid-3">
          <div class="form-group"><label>Renta mensual (€)</label><input type="number" step="0.01" data-doc="renta_mensual_eur" value="${d.renta_mensual_eur ?? 0}" /></div>
          <div class="form-group"><label>Gastos mensuales propietario (€)</label><input type="number" step="0.01" data-doc="gastos_mensuales_eur" value="${d.gastos_mensuales_eur ?? 0}" /></div>
          <div class="form-group"><label>Periodo contrato</label><input type="text" data-doc="periodo_arrendamiento" value="${esc(d.periodo_arrendamiento)}" placeholder="YYYY-MM-DD a YYYY-MM-DD" /></div>
        </div>
      </div>`;

    // Bind documental top-level fields
    $$("[data-doc]").forEach((el) => {
      const evName = el.tagName === "SELECT" ? "change" : "input";
      el.addEventListener(evName, () => {
        const k = el.dataset.doc;
        d[k] = el.type === "number" ? Number(el.value || 0) : el.value;
      });
    });
    $$("[data-doc-bool]").forEach((el) =>
      el.addEventListener("change", () => {
        d[el.dataset.docBool] = el.checked;
      })
    );
    $$("[data-siturb]").forEach((el) => {
      el.addEventListener("input", () => {
        const code = el.dataset.siturb;
        const val = el.value.trim();
        const idx = d.situacion_urbanistica.findIndex(
          (x) => String(x.codigo || "").split(" - ", 1)[0].trim().toUpperCase() === code
        );
        if (!val) {
          if (idx >= 0) d.situacion_urbanistica.splice(idx, 1);
        } else if (idx >= 0) {
          d.situacion_urbanistica[idx].descripcion = el.value;
        } else {
          d.situacion_urbanistica.push({ codigo: SITURB_LABELS[code], descripcion: el.value });
        }
      });
    });

    // Bind units
    $$("[data-u]").forEach((el) => {
      const evName = el.tagName === "SELECT" ? "change" : "input";
      el.addEventListener(evName, () => {
        const u = d.unidades[Number(el.dataset.u)];
        const f = el.dataset.f;
        u[f] = el.type === "number" ? Number(el.value || 0) : el.value;
      });
    });
    $$("[data-rm-unit]").forEach((btn) =>
      btn.addEventListener("click", () => {
        d.unidades.splice(Number(btn.dataset.rmUnit), 1);
        renderTabUnidades();
        renderReviewHeader();
      })
    );
    $("#btn-add-unit")?.addEventListener("click", () => {
      d.unidades.push({
        rol: "ANEJO_VINCULADO",
        tipo: "TRASTERO",
        nombre_identificativo: `Anejo ${d.unidades.length}`,
        vinculada_a_nombre: d.unidades[0]?.nombre_identificativo || "",
        finca_registral: "",
        datos_inscripcion: "",
        cru_idufir: "",
        planta: "",
        puerta: "",
        referencia_catastral_20: "",
        superficie_util_registral_m2: 0,
        superficie_construida_registral_m2: 0,
        superficie_construida_catastral_m2: 0,
        superficie_construida_ppcc_catastral_m2: 0,
        valor_catastral_eur: 0,
        titulares_propios: [],
      });
      renderTabUnidades();
      renderReviewHeader();
    });

    // Bind titulares
    $$("[data-t]").forEach((el) => {
      const evName = el.tagName === "SELECT" ? "change" : "input";
      el.addEventListener(evName, () => {
        const t = d.titulares[Number(el.dataset.t)];
        t[el.dataset.f] = el.type === "number" ? Number(el.value || 0) : el.value;
      });
    });
    $$("[data-rm-tit]").forEach((btn) =>
      btn.addEventListener("click", () => {
        d.titulares.splice(Number(btn.dataset.rmTit), 1);
        renderTabUnidades();
      })
    );
    $("#btn-add-tit")?.addEventListener("click", () => {
      d.titulares.push({
        nombre: "",
        nif: "",
        porcentaje: 100,
        derecho: "PLEDO - Pleno Dominio",
        caracter: "",
      });
      renderTabUnidades();
    });
  }

  // ---- TAB 3: INSPECCIÓN E INSTALACIONES + GALERÍA LATERAL ----
  function renderTabInspeccion() {
    const ext = state.draftExtraction;
    const insp = ext.inspeccion;
    const isLocal = ext.inspeccion_tipo === "LOCAL_COMERCIAL" || "longitud_fachada_calle_m" in insp;
    const fotos = state.currentJob.fotos || [];
    const jid = state.currentJob.job_id;

    let specificHtml = "";
    if (isLocal) {
      const ratio = insp.fondo_m > 0 ? ((Number(insp.longitud_fachada_calle_m || 0) + Number(insp.longitud_fachada_lateral_m || 0)) / Number(insp.fondo_m)).toFixed(2) : "0.00";
      specificHtml = `
        <div class="card">
          <div class="card-header">
            <h2>Parámetros físicos y comerciales del Local (<code>uSuperfi</code> / <code>uInforme</code>)</h2>
            <span class="badge badge-navy">Rel. Fachada/Fondo: <span id="live-rfach">${ratio}</span></span>
          </div>
          <div class="grid-4">
            <div class="form-group"><label>Sup. útil visita (m²)</label><input type="number" step="0.01" data-insp="superficie_util_visita_m2" value="${insp.superficie_util_visita_m2 ?? 0}" /></div>
            <div class="form-group"><label>Fachada calle (m)</label><input type="number" step="0.01" data-insp="longitud_fachada_calle_m" value="${insp.longitud_fachada_calle_m ?? 0}" /></div>
            <div class="form-group"><label>Fachada lateral (m)</label><input type="number" step="0.01" data-insp="longitud_fachada_lateral_m" value="${insp.longitud_fachada_lateral_m ?? 0}" /></div>
            <div class="form-group"><label>Fondo medio (m)</label><input type="number" step="0.01" data-insp="fondo_m" value="${insp.fondo_m ?? 0}" /></div>
          </div>
          <div class="grid-4">
            <div class="form-group"><label>Altura libre (m)</label><input type="number" step="0.01" data-insp="altura_libre_m" value="${insp.altura_libre_m ?? 0}" /></div>
            <div class="form-group"><label>Luz libre (m)</label><input type="number" step="0.01" data-insp="luz_libre_m" value="${insp.luz_libre_m ?? 0}" /></div>
            <div class="form-group"><label>Sup. planta baja (m²)</label><input type="number" step="0.01" data-insp="superficie_planta_baja_m2" value="${insp.superficie_planta_baja_m2 ?? 0}" /></div>
            <div class="form-group"><label>Código CNAE actividad</label><input type="text" data-insp="codigo_actividad_cnae" value="${esc(insp.codigo_actividad_cnae)}" placeholder="Ej.: 960" /></div>
          </div>
          <div class="grid-4">
            <div class="form-group"><label>Acondicionamiento</label><select data-insp="estado_acondicionamiento">${enumOptionsHtml("EstadoAcondicionamientoLocal", insp.estado_acondicionamiento)}</select></div>
            <div class="form-group"><label>Polivalencia</label><select data-insp="polivalencia">${enumOptionsHtml("NivelPolivalenciaLocal", insp.polivalencia)}</select></div>
            <div class="form-group"><label>Ubicación local</label><select data-insp="ubicacion_local">${enumOptionsHtml("UbicacionLocal", insp.ubicacion_local)}</select></div>
            <div class="form-group"><label>Calidad acabados</label><select data-insp="calidad_acabados">${enumOptionsHtml("CalidadCualitativaMercado", insp.calidad_acabados)}</select></div>
          </div>
          <div class="grid-3">
            <div class="form-group"><label>Visibilidad comercial</label><select data-insp="visibilidad_comercial">${enumOptionsHtml("NivelTresGrados", insp.visibilidad_comercial)}</select></div>
            <div class="form-group"><label>Atractivo comercial</label><select data-insp="atractivo_comercial">${enumOptionsHtml("NivelTresGrados", insp.atractivo_comercial)}</select></div>
            <div class="form-group"><label>Iluminación</label><select data-insp="iluminacion">${enumOptionsHtml("NivelTresGrados", insp.iluminacion)}</select></div>
          </div>
          <div class="grid-3">
            <label class="check-row"><input type="checkbox" data-insp-bool="visita_interior_realizada" ${insp.visita_interior_realizada ? "checked" : ""} /> Visita interior realizada</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="acceso_directo_calle" ${insp.acceso_directo_calle ? "checked" : ""} /> Acceso directo calle</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="salida_humos" ${insp.salida_humos ? "checked" : ""} /> Salida de humos</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="espacio_diafano" ${insp.espacio_diafano ? "checked" : ""} /> Espacio diáfano</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="es_divisible" ${insp.es_divisible ? "checked" : ""} /> Divisible</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="acceso_mercancias" ${insp.acceso_mercancias ? "checked" : ""} /> Acceso mercancías</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="tiene_licencia_actividad" ${insp.tiene_licencia_actividad ? "checked" : ""} /> Licencia de actividad</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="falso_techo" ${insp.falso_techo ? "checked" : ""} /> Falso techo</label>
          </div>
        </div>`;
    } else {
      specificHtml = `
        <div class="card">
          <div class="card-header"><h2>Características de la Vivienda (<code>uInforme</code> / <code>uSuperfi</code> / <code>Mercado</code>)</h2></div>
          <div class="grid-4">
            <div class="form-group"><label>Sup. útil visita (m²)</label><input type="number" step="0.01" data-insp="superficie_util_visita_m2" value="${insp.superficie_util_visita_m2 ?? 0}" /></div>
            <div class="form-group"><label>Dormitorios</label><input type="number" data-insp="num_dormitorios" value="${insp.num_dormitorios ?? 0}" /></div>
            <div class="form-group"><label>Baños / Aseos</label><input type="number" data-insp="num_banos" value="${insp.num_banos ?? 0}" /></div>
            <div class="form-group"><label>Altura planta</label><input type="number" data-insp="altura_planta_num" value="${insp.altura_planta_num ?? 0}" /></div>
          </div>
          <div class="grid-4">
            <div class="form-group"><label>Orientación</label><select data-insp="orientacion">${enumOptionsHtml("OrientacionVivienda", insp.orientacion)}</select></div>
            <div class="form-group"><label>Calidad piso</label><select data-insp="calidad_piso">${enumOptionsHtml("CalidadPiso", insp.calidad_piso)}</select></div>
            <div class="form-group"><label>Interior / Exterior</label><select data-insp="interior_exterior">${enumOptionsHtml("InteriorExterior", insp.interior_exterior)}</select></div>
            <div class="form-group"><label>Habitabilidad</label><select data-insp="habitabilidad">${enumOptionsHtml("NivelHabitabilidad", insp.habitabilidad)}</select></div>
          </div>
          <div class="grid-4">
            <div class="form-group"><label>Luminosidad</label><select data-insp="luminosidad">${enumOptionsHtml("CalidadCualitativaMercado", insp.luminosidad)}</select></div>
            <div class="form-group"><label>Ubicación cualitativa</label><select data-insp="ubicacion_cualitativa">${enumOptionsHtml("CalidadCualitativaMercado", insp.ubicacion_cualitativa)}</select></div>
            <div class="form-group"><label>Armarios empotrados</label><select data-insp="armarios_empotrados">${enumOptionsHtml("ArmariosEmpotrados", insp.armarios_empotrados)}</select></div>
            <div class="form-group"><label>Agua caliente</label><select data-insp="agua_caliente">${enumOptionsHtml("AguaCalienteInforme", insp.agua_caliente)}</select></div>
          </div>
          <div class="grid-4">
            <label class="check-row"><input type="checkbox" data-insp-bool="visita_interior_realizada" ${insp.visita_interior_realizada ? "checked" : ""} /> Visita interior</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="cocina_equipada" ${insp.cocina_equipada ? "checked" : ""} /> Cocina equipada</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="puerta_seguridad" ${insp.puerta_seguridad ? "checked" : ""} /> Puerta seguridad</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="tendedero" ${insp.tendedero ? "checked" : ""} /> Tendedero</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="alarma" ${insp.alarma ? "checked" : ""} /> Alarma</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="tiene_piscina" ${insp.tiene_piscina ? "checked" : ""} /> Piscina</label>
            <label class="check-row"><input type="checkbox" data-insp-bool="tiene_zona_verde" ${insp.tiene_zona_verde ? "checked" : ""} /> Zona verde</label>
          </div>
        </div>`;
    }

    const instRows = (insp.instalaciones_especificas || [])
      .map(
        (it, i) => `<tr>
          <td style="width:230px"><select data-inst-code="${i}">${enumOptionsHtml("ClaveInstalacion", it.codigo)}</select></td>
          <td><input type="text" data-inst-desc="${i}" value="${esc(it.descripcion)}" /></td>
          <td style="width:70px"><button class="btn btn-sm btn-danger-ghost" data-rm-inst="${i}">Quitar</button></td>
        </tr>`
      )
      .join("");

    const galleryHtml = fotos.length
      ? fotos
          .map((fn) => {
            const url = `/api/jobs/${encodeURIComponent(jid)}/files/fotos/${encodeURIComponent(fn)}`;
            return `<div class="gallery-card" data-open-img="${esc(url)}" data-open-title="${esc(fn)}">
              <img src="${url}" alt="${esc(fn)}" loading="lazy" />
              <div class="g-name">${esc(fn)}</div>
            </div>`;
          })
          .join("")
      : `<div class="muted small">Sin fotografías guardadas en este expediente.</div>`;

    $("#tab-inspeccion").innerHTML = `
      <div class="inspeccion-layout">
        <div>
          <div class="card">
            <div class="card-header"><h2>Edificio y Climatización (<code>gEdifici</code> / <code>gClimati</code>)</h2></div>
            <div class="grid-4">
              <div class="form-group"><label>Estado edificio</label><select data-insp="estado_edificio_actual">${enumOptionsHtml("EstadoEdificioActual", insp.estado_edificio_actual)}</select></div>
              <div class="form-group"><label>Tramo antigüedad</label><select data-insp="antiguedad_tramo">${enumOptionsHtml("AntiguedadEdificioTramo", insp.antiguedad_tramo)}</select></div>
              <div class="form-group"><label>Categoría calle</label><select data-insp="categoria_calle">${enumOptionsHtml("CategoriaCalle", insp.categoria_calle)}</select></div>
              <div class="form-group"><label>Tipología edificio</label><select data-insp="tipologia_edificio">${enumOptionsHtml("TipologiaEdificioMercado", insp.tipologia_edificio)}</select></div>
            </div>
            <div class="grid-4">
              <div class="form-group"><label>Plantas s/rasante</label><input type="number" data-insp="plantas_sobre_rasante" value="${insp.plantas_sobre_rasante ?? 0}" /></div>
              ${!isLocal ? `<div class="form-group"><label>Ascensores</label><input type="number" data-insp="num_ascensores" value="${insp.num_ascensores ?? 0}" /></div>` : ""}
              <div class="form-group"><label>Calefacción</label><select data-insp="tipo_calefaccion">${enumOptionsHtml("TipoCalefaccionInforme", insp.tipo_calefaccion)}</select></div>
              <div class="form-group"><label>Aire acondicionado</label><select data-insp="aire_acondicionado">${enumOptionsHtml("AireAcondicionadoInforme", insp.aire_acondicionado)}</select></div>
            </div>
          </div>

          ${specificHtml}

          <div class="card">
            <div class="card-header">
              <h2>Instalaciones específicas (<code>Concepto.DBF</code> · <code>INSTALA</code>)</h2>
              <button id="btn-add-inst" class="btn btn-sm btn-outline">+ Añadir instalación</button>
            </div>
            <table class="data-table">
              <thead><tr><th>Concepto</th><th>Descripción técnica</th><th></th></tr></thead>
              <tbody>${instRows || `<tr><td colspan="3" class="muted">Sin instalaciones específicas.</td></tr>`}</tbody>
            </table>
          </div>
        </div>

        <aside class="card gallery-sticky">
          <div class="card-header">
            <h3>Galería de fotos (${fotos.length})</h3>
            <span class="muted small">Clic para ampliar</span>
          </div>
          <div class="gallery-grid">${galleryHtml}</div>
        </aside>
      </div>`;

    $$("[data-insp]").forEach((el) => {
      const evName = el.tagName === "SELECT" ? "change" : "input";
      el.addEventListener(evName, () => {
        const k = el.dataset.insp;
        insp[k] = el.type === "number" ? Number(el.value || 0) : el.value;
        if (isLocal && $("#live-rfach")) {
          const rf = insp.fondo_m > 0 ? ((Number(insp.longitud_fachada_calle_m || 0) + Number(insp.longitud_fachada_lateral_m || 0)) / Number(insp.fondo_m)).toFixed(2) : "0.00";
          $("#live-rfach").textContent = rf;
        }
      });
    });
    $$("[data-insp-bool]").forEach((el) =>
      el.addEventListener("change", () => {
        insp[el.dataset.inspBool] = el.checked;
      })
    );
    $$("[data-inst-code]").forEach((sel) =>
      sel.addEventListener("change", () => {
        insp.instalaciones_especificas[Number(sel.dataset.instCode)].codigo = sel.value;
      })
    );
    $$("[data-inst-desc]").forEach((inp) =>
      inp.addEventListener("input", () => {
        insp.instalaciones_especificas[Number(inp.dataset.instDesc)].descripcion = inp.value;
      })
    );
    $$("[data-rm-inst]").forEach((btn) =>
      btn.addEventListener("click", () => {
        insp.instalaciones_especificas.splice(Number(btn.dataset.rmInst), 1);
        renderTabInspeccion();
      })
    );
    $("#btn-add-inst")?.addEventListener("click", () => {
      insp.instalaciones_especificas.push({ codigo: "OTRAS - Otras", descripcion: "" });
      renderTabInspeccion();
    });
    $$("[data-open-img]").forEach((card) =>
      card.addEventListener("click", () => {
        openModal(card.dataset.openTitle, `<img src="${card.dataset.openImg}" alt="${esc(card.dataset.openTitle)}" />`);
      })
    );
  }

  // ---- TAB 4: TABULADO TNT (desplegables reales de /api/catalogs) ----
  function renderTabTabulado() {
    const me = state.currentJob.meta_entrada || {};
    const formato = me.formato || "TNT";
    const perfil = me.perfil_principal === "LOCAL_COMERCIAL" ? "LOCAL_COMERCIAL" : "VIVIENDA";
    const container = $("#tab-tabulado");

    if (formato !== "TNT") {
      container.innerHTML = `<div class="card"><p class="muted">Este expediente es de tipo <strong>TN (Texto libre)</strong>. Las descripciones se escriben en la pestaña <b>Redacción y Memos</b> y <code>tmRespu.DBF</code> permanece vacío.</p></div>`;
      return;
    }

    if (!state.draftExtraction.tabulado) {
      state.draftExtraction.tabulado = { respuestas: [], poblacion_resumen: "" };
    }
    const tab = state.draftExtraction.tabulado;
    const respMap = new Map();
    (tab.respuestas || []).forEach((r) => {
      respMap.set(`${String(r.tmindiceid).padStart(4, "0")}|${r.tmseccioid}|${r.tmobjetoid}`, r);
    });

    const tree = state.catalogs?.tm_arbol?.[perfil] || [];
    const sectionsHtml = tree
      .map((idx) => {
        const rows = [];
        idx.secciones.forEach((sec) => {
          rows.push(`<tr style="background:#eef2ff;"><td colspan="3"><strong>Sección ${sec.tmseccioid} — ${esc(sec.etiqueta)}</strong></td></tr>`);
          sec.preguntas.forEach((p) => {
            const key = `${p.tmindiceid}|${p.tmseccioid}|${p.tmobjetoid}`;
            const cur = respMap.get(key) || { tmresrapid: p.respuestas[0]?.id || 1, tmadicion: "" };
            const opts = p.respuestas
              .map((o) => `<option value="${o.id}" ${Number(cur.tmresrapid) === Number(o.id) ? "selected" : ""}>${o.id} — ${esc(o.corta)}</option>`)
              .join("");
            rows.push(`<tr>
              <td style="width:36%"><code>${p.tmindiceid}/${p.tmseccioid}/${p.tmobjetoid}</code> ${esc(p.texto)}</td>
              <td style="width:42%"><select data-tm-key="${key}">${opts}</select></td>
              <td><input type="text" data-tm-adic="${key}" value="${esc(cur.tmadicion || "")}" placeholder="${p.permite_adicion ? "Población aprox." : "Adicional (opcional)"}" /></td>
            </tr>`);
          });
        });
        return `<div class="card">
          <div class="card-header"><h2>[${esc(idx.tmindiceid)}] ${esc(idx.titulo)}</h2></div>
          <table class="data-table">
            <thead><tr><th>Pregunta</th><th>Respuesta tabulada</th><th>Adicional (<code>TMADICION</code>)</th></tr></thead>
            <tbody>${rows.join("")}</tbody>
          </table>
        </div>`;
      })
      .join("");

    container.innerHTML = `
      <div class="card">
        <div class="form-group" style="margin-bottom:0">
          <label>Resumen de población de derecho (<code>LocEnt.NUMHAB</code>)</label>
          <input type="text" id="inp-pob-resumen" value="${esc(tab.poblacion_resumen || "")}" />
        </div>
      </div>
      ${sectionsHtml}`;

    $("#inp-pob-resumen")?.addEventListener("input", (e) => {
      tab.poblacion_resumen = e.target.value;
    });

    function upsertTm(key, patch) {
      const [idxId, secId, objId] = key.split("|");
      let entry = (tab.respuestas || []).find(
        (r) => String(r.tmindiceid).padStart(4, "0") === idxId && Number(r.tmseccioid) === Number(secId) && Number(r.tmobjetoid) === Number(objId)
      );
      if (!entry) {
        entry = { tmindiceid: idxId, tmseccioid: Number(secId), tmobjetoid: Number(objId), tmresrapid: 1, tmadicion: "" };
        tab.respuestas.push(entry);
      }
      Object.assign(entry, patch);
    }

    $$("[data-tm-key]").forEach((sel) =>
      sel.addEventListener("change", () => upsertTm(sel.dataset.tmKey, { tmresrapid: Number(sel.value) }))
    );
    $$("[data-tm-adic]").forEach((inp) =>
      inp.addEventListener("input", () => upsertTm(inp.dataset.tmAdic, { tmadicion: inp.value }))
    );
  }

  // ---- TAB 5: REDACCIÓN Y MEMOS ----
  function renderTabRedaccion() {
    const red = state.draftExtraction.redaccion;
    const insp = state.draftExtraction.inspeccion;
    const isLocal = state.draftExtraction.inspeccion_tipo === "LOCAL_COMERCIAL" || "caracteristicas_comerciales" in insp;

    $("#tab-redaccion").innerHTML = `
      <div class="card">
        <div class="card-header"><h2>Calificaciones cualitativas (<code>Informes</code> / <code>uInforme</code> / <code>Identi1</code>)</h2></div>
        <div class="grid-4">
          <div class="form-group"><label>Barrio actual</label><select data-red="calificacion_barrio_actual">${enumOptionsHtml("CalificacionCualitativaActual", red.calificacion_barrio_actual)}</select></div>
          <div class="form-group"><label>Barrio tendencia</label><select data-red="calificacion_barrio_tendencia">${enumOptionsHtml("TendenciaCualitativa", red.calificacion_barrio_tendencia)}</select></div>
          <div class="form-group"><label>Edificio actual</label><select data-red="calificacion_edificio_actual">${enumOptionsHtml("CalificacionCualitativaActual", red.calificacion_edificio_actual)}</select></div>
          <div class="form-group"><label>Edificio tendencia</label><select data-red="calificacion_edificio_tendencia">${enumOptionsHtml("TendenciaCualitativa", red.calificacion_edificio_tendencia)}</select></div>
          <div class="form-group"><label>Mercado actual</label><select data-red="situacion_mercado_actual">${enumOptionsHtml("CalificacionCualitativaActual", red.situacion_mercado_actual)}</select></div>
          <div class="form-group"><label>Mercado tendencia</label><select data-red="situacion_mercado_tendencia">${enumOptionsHtml("TendenciaCualitativa", red.situacion_mercado_tendencia)}</select></div>
          <div class="form-group"><label>Ubicación relativa</label><select data-red="ubicacion_relativa_entorno">${enumOptionsHtml("UbicacionRelativaEntorno", red.ubicacion_relativa_entorno)}</select></div>
          <div class="form-group"><label>Evolución mercado</label><select data-red="evolucion_mercado">${enumOptionsHtml("EvolucionMercadoIdenti1", red.evolucion_mercado)}</select></div>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><h2>Textos Memo Técnicos ECO/805/2003 (<code>Observ</code>, <code>LocEnt</code>, <code>gEdifici</code>${isLocal ? ", <code>CarViv</code>" : ""})</h2></div>
        <div class="grid-2">
          <div class="form-group"><label>Emplazamiento y linderos (<code>Identif.EMPLAZAMI</code>)</label><textarea rows="3" data-red="emplazamiento_y_linderos">${esc(red.emplazamiento_y_linderos)}</textarea></div>
          <div class="form-group"><label>Ampliación localización (<code>Identif.AMPLIALOCA</code>)</label><textarea rows="3" data-red="ampliacion_localizacion">${esc(red.ampliacion_localizacion)}</textarea></div>
          <div class="form-group"><label>Descripción entorno y localidad (<code>LocEnt.CRECPOB</code> / TN)</label><textarea rows="4" data-red="descripcion_entorno_libre">${esc(red.descripcion_entorno_libre)}</textarea></div>
          <div class="form-group"><label>Análisis de mercado local (<code>Observ</code> / TN)</label><textarea rows="4" data-red="descripcion_mercado_libre">${esc(red.descripcion_mercado_libre)}</textarea></div>
          <div class="form-group"><label>Observaciones de superficies (<code>Observ.OBSERSUPER</code>)</label><textarea rows="4" data-red="observaciones_superficies">${esc(red.observaciones_superficies)}</textarea></div>
          <div class="form-group"><label>Juicio crítico ECO/805/2003 (<code>Observ.JUICRITICO</code>)</label><textarea rows="4" data-red="juicio_critico">${esc(red.juicio_critico)}</textarea></div>
          <div class="form-group"><label>Resumen de advertencias (<code>Observ.OBSALERTA</code>)</label><textarea rows="3" data-red="resumen_advertencias">${esc(red.resumen_advertencias)}</textarea></div>
          <div class="form-group"><label>Mercado de alquiler (<code>Observ.OBSMERALQU</code>)</label><textarea rows="3" data-red="observaciones_mercado_alquiler">${esc(red.observaciones_mercado_alquiler)}</textarea></div>
        </div>
        <div class="grid-2">
          <div class="form-group"><label>Descripción del edificio (<code>gEdifici.EDIDESCRIP</code>)</label><textarea rows="3" data-insp-memo="descripcion_edificio">${esc(insp.descripcion_edificio)}</textarea></div>
          <div class="form-group"><label>Materiales constructivos (<code>gEdifici.EDIESTRUCT</code>)</label><textarea rows="3" data-insp-memo="materiales_constructivos">${esc(insp.materiales_constructivos)}</textarea></div>
          <div class="form-group"><label>Conservación y acabados (<code>gObra.SITACTUAL</code>)</label><textarea rows="3" data-insp-memo="situacion_conservacion_obra">${esc(insp.situacion_conservacion_obra)}</textarea></div>
          ${isLocal ? `<div class="form-group"><label>Características comerciales (<code>CarViv.CARCOMERCI</code>)</label><textarea rows="3" data-insp-memo="caracteristicas_comerciales">${esc(insp.caracteristicas_comerciales || "")}</textarea></div>` : ""}
        </div>
      </div>`;

    $$("[data-red]").forEach((el) => {
      const evName = el.tagName === "SELECT" ? "change" : "input";
      el.addEventListener(evName, () => {
        red[el.dataset.red] = el.value;
      });
    });
    $$("[data-insp-memo]").forEach((el) =>
      el.addEventListener("input", () => {
        insp[el.dataset.inspMemo] = el.value;
      })
    );
  }

  // ---- TAB 6: EVIDENCIAS CON VISOR DIRECTO ----
  function renderTabEvidencias() {
    const evs = state.draftExtraction.evidencias || [];
    const docsSet = new Set((state.currentJob.docs || []).map((f) => f.toLowerCase()));
    const fotosSet = new Set((state.currentJob.fotos || []).map((f) => f.toLowerCase()));
    const docsList = state.currentJob.docs || [];
    const fotosList = state.currentJob.fotos || [];
    const jid = state.currentJob.job_id;

    function resolveLink(fuente) {
      const low = (fuente || "").trim().toLowerCase();
      if (docsSet.has(low)) {
        const real = docsList.find((x) => x.toLowerCase() === low);
        return { kind: "docs", name: real, url: `/api/jobs/${encodeURIComponent(jid)}/files/docs/${encodeURIComponent(real)}` };
      }
      if (fotosSet.has(low)) {
        const real = fotosList.find((x) => x.toLowerCase() === low);
        return { kind: "fotos", name: real, url: `/api/jobs/${encodeURIComponent(jid)}/files/fotos/${encodeURIComponent(real)}` };
      }
      return null;
    }

    $("#tab-evidencias").innerHTML = `
      <div class="card">
        <div class="card-header">
          <h2>Evidencias citadas (${evs.length})</h2>
          <input type="text" id="ev-filter" placeholder="Filtrar por campo, fuente o cita..." style="max-width:300px;" />
        </div>
        <table class="data-table">
          <thead><tr><th>Bloque</th><th>Campo</th><th>Fuente</th><th>Cita literal</th><th>Visor</th></tr></thead>
          <tbody id="ev-tbody"></tbody>
        </table>
      </div>`;

    function draw(q = "") {
      const needle = q.trim().toLowerCase();
      const filtered = evs.filter(
        (e) =>
          !needle ||
          `${e.bloque} ${e.campo} ${e.fuente} ${e.cita}`.toLowerCase().includes(needle)
      );
      $("#ev-tbody").innerHTML =
        filtered
          .map((e) => {
            const lk = resolveLink(e.fuente);
            const action = !lk
              ? `<span class="muted small">—</span>`
              : lk.kind === "docs"
              ? `<a class="btn btn-sm btn-outline" href="${lk.url}" target="_blank" rel="noopener">Abrir PDF</a>`
              : `<button class="btn btn-sm btn-outline" data-ev-img="${esc(lk.url)}" data-ev-title="${esc(lk.name)}">Ver foto</button>`;
            return `<tr>
              <td><span class="badge badge-slate">${esc(e.bloque || "")}</span></td>
              <td><code>${esc(e.campo)}</code></td>
              <td><code>${esc(e.fuente)}</code></td>
              <td>${esc(e.cita)}</td>
              <td>${action}</td>
            </tr>`;
          })
          .join("") || `<tr><td colspan="5" class="muted">Sin evidencias coincidentes.</td></tr>`;

      $$("[data-ev-img]").forEach((btn) =>
        btn.addEventListener("click", () => {
          openModal(btn.dataset.evTitle, `<img src="${btn.dataset.evImg}" alt="${esc(btn.dataset.evTitle)}" />`);
        })
      );
    }

    draw();
    $("#ev-filter")?.addEventListener("input", (e) => draw(e.target.value));
  }

  // ---- TAB 7: ADJUNTOS AL .TAS (FOTOGRAFÍAS + DOCUMENTACIÓN PDF) ----
  function clasImagenOptionsHtml(currentCode, isPhoto) {
    const all = state.catalogs?.clasimagen || [];
    const cur = String(currentCode || "").trim().toUpperCase();
    const preferredOrder = isPhoto
      ? ["FOTPA", "FOTOS", "FOTOE", "FOTOI", "FOTOX", "FOTOP", "FOTVI", "FOTOW", "PLSIT", "PLURB", "CROQU"]
      : ["DOCRE", "CATAS", "CROQU", "ESCRT", "DOALQ", "CEE", "CEREG", "CEETI", "PLAUR", "DOCUR", "AFEAM", "OTROS"];
    const prefSet = new Set(preferredOrder);
    const byCode = new Map(all.map((c) => [c.codigo, c]));
    const ordered = [];
    preferredOrder.forEach((code) => {
      if (byCode.has(code)) ordered.push(byCode.get(code));
    });
    all.forEach((c) => {
      if (!prefSet.has(c.codigo)) ordered.push(c);
    });

    let html = "";
    if (!isPhoto) {
      html += `<option value="" ${cur === "" ? "selected" : ""}>(Sin clasificar — Fichero tipo 0)</option>`;
    }
    html += ordered
      .map((c) => {
        const sel = c.codigo === cur ? "selected" : "";
        return `<option value="${esc(c.codigo)}" ${sel}>${esc(c.descripcion)} (${esc(c.codigo)})</option>`;
      })
      .join("");
    return html;
  }

  function unidadSelectorHtml(currentUnit) {
    const units = state.draftExtraction?.documental?.unidades || [];
    const cur = String(currentUnit || "").trim();
    const curLow = cur.toLowerCase();
    let matched = false;
    const opts = units.map((u, idx) => {
      const name = String(u.nombre_identificativo || `${u.tipo} ${idx + 1}`).trim();
      const sel = cur && name.toLowerCase() === curLow ? "selected" : "";
      if (sel) matched = true;
      return `<option value="${esc(name)}" ${sel}>${esc(name)} (${esc(u.rol)})</option>`;
    });
    if (cur && !matched) {
      opts.unshift(`<option value="${esc(cur)}" selected>${esc(cur)}</option>`);
    }
    return `<option value="" ${!cur ? "selected" : ""}>— General expediente —</option>` + opts.join("");
  }

  function renderTabAdjuntos() {
    const container = $("#tab-adjuntos");
    if (!container || !state.draftExtraction) return;
    if (!Array.isArray(state.draftExtraction.adjuntos)) {
      state.draftExtraction.adjuntos = [];
    }
    const adj = state.draftExtraction.adjuntos;
    const jid = state.currentJob.job_id;
    const br = state.currentJob.build_report || {};
    const empMap = new Map((br.adjuntos_empaquetados || []).map((x) => [String(x.archivo_origen || "").toLowerCase(), x]));

    const mapasIdx = [];
    const fotosIdx = [];
    const docsIdx = [];
    adj.forEach((item, idx) => {
      if (item.categoria === "mapa") {
        mapasIdx.push({ item, idx });
      } else if (item.categoria === "foto" || Number(item.tipo_imagen) === 1) {
        fotosIdx.push({ item, idx });
      } else {
        docsIdx.push({ item, idx });
      }
    });

    const mapasSel = mapasIdx.filter((x) => x.item.incluir).length;
    const fotosSel = fotosIdx.filter((x) => x.item.incluir).length;
    const docsSel = docsIdx.filter((x) => x.item.incluir).length;
    const tabBtn = $("#tab-btn-adjuntos");
    if (tabBtn) {
      tabBtn.textContent = `7. Adjuntos (.tas) (${mapasSel + fotosSel + docsSel}/${adj.length})`;
    }
    const existingPlsit = Number(
      state.currentJob.meta_entrada?.grupos_precreados?.conteos_auxiliares?.existing_plsit_count || 0
    );
    const mapsCacheBust = state._mapsVersion || Date.now();

    const mapaRows = mapasIdx
      .map(({ item, idx }) => {
        const url = `/api/jobs/${encodeURIComponent(jid)}/files/mapas/${encodeURIComponent(item.archivo)}?t=${mapsCacheBust}`;
        const emp = empMap.get(String(item.archivo || "").toLowerCase());
        const empInfo = emp
          ? `<div class="muted small"><code>${esc(emp.basename_zip)}</code> · ${emp.tamano_mb} MB${emp.dimensiones_px ? ` · ${emp.dimensiones_px[0]}×${emp.dimensiones_px[1]}px` : ""}</div>`
          : `<div class="muted small">${esc(item.archivo)}</div>`;
        return `<tr class="${item.incluir ? "" : "adj-row-disabled"}">
          <td style="width:42px;text-align:center;">
            <input type="checkbox" class="adj-check" data-adj-inc="${idx}" ${item.incluir ? "checked" : ""} title="Adjuntar plano al .tas" />
          </td>
          <td style="width:92px;">
            <img class="adjunto-thumb" src="${url}" alt="${esc(item.archivo)}" data-adj-zoom="${esc(url)}" data-adj-title="${esc(item.descri || item.archivo)}" loading="lazy" />
          </td>
          <td style="width:32%;">
            <input type="text" data-adj-desc="${idx}" value="${esc(item.descri)}" placeholder="Fotografía aérea, Plano de entorno..." />
            ${empInfo}
          </td>
          <td style="width:32%;">
            <select data-adj-clas="${idx}">${clasImagenOptionsHtml(item.clasifica || "PLSIT", true)}</select>
          </td>
          <td class="muted small">Orden ${Number(item.orden || 0) || "auto"}</td>
        </tr>`;
      })
      .join("");

    const fotoRows = fotosIdx
      .map(({ item, idx }) => {
        const url = `/api/jobs/${encodeURIComponent(jid)}/files/fotos/${encodeURIComponent(item.archivo)}`;
        const emp = empMap.get(String(item.archivo || "").toLowerCase());
        const empInfo = emp
          ? `<div class="muted small"><code>${esc(emp.basename_zip)}</code> · ${emp.tamano_mb} MB${emp.dimensiones_px ? ` · ${emp.dimensiones_px[0]}×${emp.dimensiones_px[1]}px` : ""}</div>`
          : `<div class="muted small">${esc(item.archivo)}</div>`;
        return `<tr class="${item.incluir ? "" : "adj-row-disabled"}">
          <td style="width:42px;text-align:center;">
            <input type="checkbox" class="adj-check" data-adj-inc="${idx}" ${item.incluir ? "checked" : ""} title="Adjuntar al .tas" />
          </td>
          <td style="width:92px;">
            <img class="adjunto-thumb" src="${url}" alt="${esc(item.archivo)}" data-adj-zoom="${esc(url)}" data-adj-title="${esc(item.archivo)}" loading="lazy" />
          </td>
          <td style="width:24%;">
            <input type="text" data-adj-desc="${idx}" value="${esc(item.descri)}" placeholder="FACHADA, SALÓN..." />
            ${empInfo}
          </td>
          <td style="width:24%;">
            <select data-adj-clas="${idx}">${clasImagenOptionsHtml(item.clasifica, true)}</select>
          </td>
          <td style="width:20%;">
            <select data-adj-unid="${idx}">${unidadSelectorHtml(item.unidad_ref)}</select>
          </td>
          <td style="width:80px;text-align:center;" class="adj-radio-cell">
            <label title="Marcar como foto de portada (FOTPA)">
              <input type="radio" name="adj-portada-radio" data-adj-port="${idx}" ${Number(item.portada) === 1 ? "checked" : ""} />
              <span class="small">${Number(item.portada) === 1 ? "Portada" : ""}</span>
            </label>
          </td>
        </tr>`;
      })
      .join("");

    const docRows = docsIdx
      .map(({ item, idx }) => {
        const url = `/api/jobs/${encodeURIComponent(jid)}/files/docs/${encodeURIComponent(item.archivo)}`;
        const emp = empMap.get(String(item.archivo || "").toLowerCase());
        const empInfo = emp
          ? `<div class="muted small"><code>${esc(emp.basename_zip)}</code> · ${emp.tamano_mb} MB</div>`
          : `<div class="muted small">${esc(item.archivo)}</div>`;
        return `<tr class="${item.incluir ? "" : "adj-row-disabled"}">
          <td style="width:42px;text-align:center;">
            <input type="checkbox" class="adj-check" data-adj-inc="${idx}" ${item.incluir ? "checked" : ""} title="Adjuntar al .tas" />
          </td>
          <td style="width:26%;">
            <input type="text" data-adj-desc="${idx}" value="${esc(item.descri)}" placeholder="Descripción del documento" />
            ${empInfo}
          </td>
          <td style="width:25%;">
            <select data-adj-clas="${idx}">${clasImagenOptionsHtml(item.clasifica, false)}</select>
          </td>
          <td style="width:19%;">
            <select data-adj-unid="${idx}">${unidadSelectorHtml(item.unidad_ref)}</select>
          </td>
          <td style="width:130px;">
            <input type="text" data-adj-fec="${idx}" value="${esc(item.fecnotasim || "")}" placeholder="YYYY-MM-DD" title="Fecha Nota Simple (para DOCRE)" />
          </td>
          <td style="width:92px;">
            <a class="btn btn-sm btn-outline" href="${url}" target="_blank" rel="noopener">Abrir PDF</a>
          </td>
        </tr>`;
      })
      .join("");

    const existingPlsitNote = existingPlsit > 0
      ? ` <br/><strong>Nota:</strong> el archivo <code>entrada.tas</code> ya contenía ${existingPlsit} plano(s) <code>PLSIT</code>, por lo que los planos generados se desmarcaron por defecto para evitar duplicados.`
      : "";

    container.innerHTML = `
      <div class="alert-banner alert-ok">
        <strong>Empaquetado <em>append-only</em> en <code>Imagenes.DBF</code> y raíz del <code>.tas</code>:</strong>
        los planos <code>PLSIT</code> previos y <code>LTESTIGOI.*</code> permanecen intactos. Las fotos seleccionadas se escalan automáticamente según <code>AUXIMAG.DBF</code>.
        Pulsa <b>Aplicar cambios y regenerar .tas</b> para reflejar los cambios al instante sin llamar a Claude.${existingPlsitNote}
      </div>

      <div class="card">
        <div class="card-header">
          <h2>Planos de situación (<code>PLSIT</code> · <code>TIPOIMAGEN=1</code>) (${mapasSel} / ${mapasIdx.length} seleccionados)</h2>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-sm btn-outline" id="btn-adj-mapas-all">Seleccionar todos</button>
            <button class="btn btn-sm btn-outline" id="btn-adj-mapas-none">Ninguno</button>
          </div>
        </div>
        <table class="data-table">
          <thead>
            <tr>
              <th style="text-align:center;">Adj.</th>
              <th>Miniatura</th>
              <th>Descripción (<code>DESCRI</code>)</th>
              <th>Clasificación (<code>CLASIFICA</code>)</th>
              <th>Orden</th>
            </tr>
          </thead>
          <tbody>${mapaRows || `<tr><td colspan="5" class="muted">Aún no hay planos generados. Usa <b>Generar mapas</b> en la pestaña Resumen.</td></tr>`}</tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-header">
          <h2>Fotografías (${fotosSel} / ${fotosIdx.length} seleccionadas para <code>TIPOIMAGEN=1</code>)</h2>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-sm btn-outline" id="btn-adj-fotos-all">Seleccionar todas</button>
            <button class="btn btn-sm btn-outline" id="btn-adj-fotos-none">Ninguna</button>
          </div>
        </div>
        <table class="data-table">
          <thead>
            <tr>
              <th style="text-align:center;">Adj.</th>
              <th>Miniatura</th>
              <th>Descripción (<code>DESCRI</code>)</th>
              <th>Clasificación (<code>CLASIFICA</code>)</th>
              <th>Unidad (<code>UNIDADID</code>)</th>
              <th style="text-align:center;">Portada</th>
            </tr>
          </thead>
          <tbody>${fotoRows || `<tr><td colspan="6" class="muted">No hay fotografías subidas en este expediente.</td></tr>`}</tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-header">
          <h2>Documentación PDF (${docsSel} / ${docsIdx.length} seleccionados para <code>TIPOIMAGEN=7 / 0</code>)</h2>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-sm btn-outline" id="btn-adj-docs-all">Seleccionar todos</button>
            <button class="btn btn-sm btn-outline" id="btn-adj-docs-none">Ninguno</button>
          </div>
        </div>
        <table class="data-table">
          <thead>
            <tr>
              <th style="text-align:center;">Adj.</th>
              <th>Descripción (<code>DESCRI</code>)</th>
              <th>Clasificación (<code>CLASIFICA</code>)</th>
              <th>Unidad (<code>UNIDADID</code>)</th>
              <th>Fecha N. Simple</th>
              <th>Visor</th>
            </tr>
          </thead>
          <tbody>${docRows || `<tr><td colspan="6" class="muted">No hay documentos PDF subidos en este expediente.</td></tr>`}</tbody>
        </table>
      </div>`;

    $$("[data-adj-inc]").forEach((cb) =>
      cb.addEventListener("change", () => {
        const idx = Number(cb.dataset.adjInc);
        adj[idx].incluir = cb.checked;
        renderTabAdjuntos();
      })
    );
    $$("[data-adj-desc]").forEach((inp) =>
      inp.addEventListener("input", () => {
        adj[Number(inp.dataset.adjDesc)].descri = inp.value;
      })
    );
    $$("[data-adj-clas]").forEach((sel) =>
      sel.addEventListener("change", () => {
        const idx = Number(sel.dataset.adjClas);
        const val = sel.value;
        adj[idx].clasifica = val;
        if (adj[idx].categoria !== "foto") {
          adj[idx].tipo_imagen = val ? 7 : 0;
        } else if (val === "FOTPA") {
          adj.forEach((a, j) => {
            if (a.categoria === "foto") {
              a.portada = j === idx ? 1 : 0;
              if (j !== idx && a.clasifica === "FOTPA") a.clasifica = "FOTOS";
            }
          });
          renderTabAdjuntos();
        }
      })
    );
    $$("[data-adj-unid]").forEach((sel) =>
      sel.addEventListener("change", () => {
        adj[Number(sel.dataset.adjUnid)].unidad_ref = sel.value;
      })
    );
    $$("[data-adj-fec]").forEach((inp) =>
      inp.addEventListener("input", () => {
        adj[Number(inp.dataset.adjFec)].fecnotasim = inp.value;
      })
    );
    $$("[data-adj-port]").forEach((rad) =>
      rad.addEventListener("change", () => {
        const idx = Number(rad.dataset.adjPort);
        adj.forEach((a, j) => {
          if (a.categoria === "foto") {
            if (j === idx) {
              a.portada = 1;
              a.incluir = true;
              a.clasifica = "FOTPA";
            } else {
              a.portada = 0;
              if (a.clasifica === "FOTPA") a.clasifica = "FOTOS";
            }
          }
        });
        renderTabAdjuntos();
      })
    );
    $$("[data-adj-zoom]").forEach((img) =>
      img.addEventListener("click", () => {
        openModal(img.dataset.adjTitle, `<img src="${img.dataset.adjZoom}" alt="${esc(img.dataset.adjTitle)}" />`);
      })
    );
    $("#btn-adj-mapas-all")?.addEventListener("click", () => {
      mapasIdx.forEach(({ item }) => (item.incluir = true));
      renderTabAdjuntos();
    });
    $("#btn-adj-mapas-none")?.addEventListener("click", () => {
      mapasIdx.forEach(({ item }) => (item.incluir = false));
      renderTabAdjuntos();
    });
    $("#btn-adj-fotos-all")?.addEventListener("click", () => {
      fotosIdx.forEach(({ item }) => (item.incluir = true));
      renderTabAdjuntos();
    });
    $("#btn-adj-fotos-none")?.addEventListener("click", () => {
      fotosIdx.forEach(({ item }) => (item.incluir = false));
      renderTabAdjuntos();
    });
    $("#btn-adj-docs-all")?.addEventListener("click", () => {
      docsIdx.forEach(({ item }) => (item.incluir = true));
      renderTabAdjuntos();
    });
    $("#btn-adj-docs-none")?.addEventListener("click", () => {
      docsIdx.forEach(({ item }) => (item.incluir = false));
      renderTabAdjuntos();
    });
  }

  // ---- REBUILD SIN LLAMAR A CLAUDE ----
  async function rebuildCurrentJob() {
    if (!state.currentJobId || !state.draftExtraction) return;
    const btn = $("#btn-rebuild");
    const origTxt = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Regenerando .tas...";
    const t0 = performance.now();

    try {
      const res = await fetch(`/api/jobs/${encodeURIComponent(state.currentJobId)}/rebuild`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          extraction: state.draftExtraction,
          nuevo_nnro: ($("#rev-nnro").value || "").trim() || null,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Error al regenerar el .tas.");

      state.currentJob.extraction = data.extraction;
      state.currentJob.build_report = data.build_report;
      state.currentJob.has_resultado = data.has_resultado;
      if (state.currentJob.meta) {
        state.currentJob.meta.nuevo_nnro = data.build_report?.nuevo_nnro || state.currentJob.meta.nuevo_nnro;
      }
      state.draftExtraction = JSON.parse(JSON.stringify(data.extraction));

      renderReviewHeader();
      renderTabResumen();
      renderTabAdjuntos();
      await loadJobsList();

      const secs = ((performance.now() - t0) / 1000).toFixed(2);
      toast(`Archivo .tas regenerado sin llamar a Claude en ${secs}s.`, "ok");
    } catch (err) {
      toast(err.message, "err");
    } finally {
      btn.disabled = false;
      btn.textContent = origTxt;
    }
  }

  // =========================================================================
  // Dictado por voz (Web Speech API, es-ES) en Notas de visita
  // =========================================================================
  let notasRecognition = null;
  let notasDictating = false;
  let notasUserStopped = true;

  function setDictationUI(active) {
    const btn = $("#btn-dictate-notas");
    const interim = $("#dictation-interim");
    if (!btn) return;
    notasDictating = active;
    if (active) {
      btn.classList.add("btn-recording");
      btn.innerHTML = "&#9209; Detener";
    } else {
      btn.classList.remove("btn-recording");
      btn.innerHTML = "&#127908; Dictar";
      if (interim) {
        interim.textContent = "";
        interim.classList.add("hidden");
      }
    }
  }

  function stopNotasDictation() {
    notasUserStopped = true;
    if (notasRecognition && notasDictating) {
      try {
        notasRecognition.stop();
      } catch (_err) {}
    }
    setDictationUI(false);
  }

  function initNotasDictation() {
    const btn = $("#btn-dictate-notas");
    const textarea = $("#input-notas");
    const interimEl = $("#dictation-interim");
    if (!btn || !textarea) return;

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      btn.disabled = true;
      btn.title = "El dictado por voz requiere Chrome o Edge.";
      return;
    }

    const rec = new SpeechRec();
    rec.lang = "es-ES";
    rec.continuous = true;
    rec.interimResults = true;
    notasRecognition = rec;

    rec.onstart = () => {
      setDictationUI(true);
    };

    rec.onresult = (event) => {
      let interimText = "";
      let finalChunk = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const res = event.results[i];
        const transcript = (res[0]?.transcript || "").trim();
        if (!transcript) continue;
        if (res.isFinal) {
          finalChunk += (finalChunk ? " " : "") + transcript;
        } else {
          interimText += (interimText ? " " : "") + transcript;
        }
      }
      if (finalChunk) {
        const cur = textarea.value;
        const needsSep = cur.length > 0 && !/\s$/.test(cur);
        textarea.value = cur + (needsSep ? " " : "") + finalChunk;
        textarea.scrollTop = textarea.scrollHeight;
        updateSubmitButton();
      }
      if (interimEl) {
        if (interimText) {
          interimEl.textContent = interimText;
          interimEl.classList.remove("hidden");
        } else {
          interimEl.textContent = "";
          interimEl.classList.add("hidden");
        }
      }
    };

    rec.onerror = (event) => {
      const code = event?.error || "";
      if (code === "no-speech" || code === "aborted") return;
      if (code === "not-allowed" || code === "service-not-allowed") {
        toast("Permiso de micrófono denegado. Permite el acceso al micrófono en el navegador.", "err");
        stopNotasDictation();
      } else if (code === "audio-capture") {
        toast("No se detectó ningún micrófono disponible.", "err");
        stopNotasDictation();
      } else if (code === "network") {
        toast("Error de red en el reconocimiento de voz del navegador.", "err");
        stopNotasDictation();
      } else {
        toast(`Error de dictado: ${code}`, "err");
      }
    };

    rec.onend = () => {
      if (!notasUserStopped) {
        try {
          rec.start();
          return;
        } catch (_err) {}
      }
      setDictationUI(false);
    };

    btn.addEventListener("click", () => {
      if (notasDictating) {
        stopNotasDictation();
      } else {
        notasUserStopped = false;
        try {
          rec.start();
        } catch (_err) {
          toast("No se pudo iniciar el dictado. Revisa el permiso del micrófono.", "err");
          stopNotasDictation();
        }
      }
    });
  }

  // =========================================================================
  // Inicialización de eventos
  // =========================================================================
  function bindGlobalEvents() {
    initNotasDictation();
    $("#btn-new-job").addEventListener("click", () => {
      state.currentJobId = null;
      renderJobsSidebar();
      showView("new");
    });
    $("#btn-refresh-jobs").addEventListener("click", () => loadJobsList());
    $("#btn-clear-error-jobs").addEventListener("click", () => clearErrorJobs());
    $("#btn-submit-job").addEventListener("click", () => submitNewJob());
    $("#btn-rebuild").addEventListener("click", () => rebuildCurrentJob());

    bindDropzone($("#drop-tas"), $("#input-tas"), handleTasFileSelected);
    bindDropzone($("#drop-docs"), $("#input-docs"), (files) => {
      files.forEach((f) => {
        if (f.name.toLowerCase().endsWith(".pdf")) state.newDocs.push(f);
      });
      renderNewDocs();
      updateSubmitButton();
    });
    bindDropzone($("#drop-fotos"), $("#input-fotos"), (files) => {
      files.forEach((f) => {
        if (f.type.startsWith("image/") || /\.(jpg|jpeg|png|webp|bmp|tif|tiff)$/i.test(f.name)) {
          state.newFotos.push(f);
        }
      });
      renderNewFotos();
      updateSubmitButton();
    });

    $$("#review-tabs .tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        $$("#review-tabs .tab-btn").forEach((b) => b.classList.remove("active"));
        $$(".tab-panel").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        $(`#tab-${btn.dataset.tab}`).classList.add("active");
        if (btn.dataset.tab === "adjuntos") {
          renderTabAdjuntos();
        }
      });
    });

    $("#modal-close").addEventListener("click", closeModal);
    $("#media-modal .modal-backdrop").addEventListener("click", closeModal);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeModal();
    });
  }

  async function init() {
    bindGlobalEvents();
    try {
      await loadCatalogs();
      await loadJobsList();
      if (state.jobs.length > 0 && state.jobs[0].has_resultado) {
        await openJob(state.jobs[0].job_id);
      } else {
        showView("new");
      }
    } catch (err) {
      toast(err.message, "err");
      showView("new");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
