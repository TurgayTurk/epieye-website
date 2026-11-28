// Signal-Monitor: zeigt beispielhaft, wie EpiEye Bewegung bewertet (Illustration, keine echten Messwerte).
// Phasen: Ruhe → Gehen (gleichmäßig, Schritte) → Zucken (einzelne harte Stöße, 2 → 1,4 Hz) → Verdacht → Alarm.
// Werte wie gemessen (README): nachgestellter Anfall Ø 4–7, Zuck-Grenze 4.
(function () {
  const c = document.getElementById('signal');
  if (!c) return;
  const ctx = c.getContext('2d');
  const box = c.closest('.monitor');
  const zEl = box.querySelector('.zustand');
  const zText = zEl.querySelector('span');
  const wStaerke = box.querySelector('[data-w="staerke"]');
  const wHz = box.querySelector('[data-w="hz"]');
  const L = JSON.parse(box.dataset.labels);
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const GRENZE = 4, MAXW = 20, ZYKLUS = 26; // Sekunden je Durchlauf

  function phase(t) {            // t in s innerhalb des Zyklus → [Stärke-Ziel, Hz]
    if (t < 6) return [0.6, 0];
    if (t < 12) return [5.5, 1.0];                       // Gehen: über der Linie, aber Schritte → ruhig
    if (t < 13.5) return [1 + (t - 12) * 3, 2.0];
    if (t < 22) return [6 + Math.sin(t) * 0.6, 2.0 - (t - 13.5) * 0.07];
    return [0.4, 0];
  }
  function zustand(t) {
    if (t >= 13.5 && t < 18.5) return 'verdacht';
    if (t >= 18.5 && t < 22) return 'alarm';
    return 'ruhig';
  }
  function wert(tt) {            // Momentanwert für die Kurve
    const t = ((tt % ZYKLUS) + ZYKLUS) % ZYKLUS;
    const [a, hz] = phase(t);
    const rausch = (Math.sin(tt * 37.1) + Math.sin(tt * 53.7) * 0.6) * 0.6;
    if (hz === 0) return Math.abs(a + rausch * 0.5);
    if (t >= 12 && t < 22) {                              // Anfall: einzelne harte Stöße mit Pausen
      const p = Math.max(0, Math.sin(2 * Math.PI * hz * tt));
      return Math.abs(a * (0.25 + 2.4 * Math.pow(p, 8)) + rausch * 0.4);
    }
    return Math.abs(a * (0.65 + 0.35 * Math.sin(2 * Math.PI * hz * tt)) + rausch * 0.5);
  }

  let breite = 0, hoehe = 0, dpr = 1;
  function groesse() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    breite = c.clientWidth; hoehe = c.clientHeight;
    c.width = breite * dpr; c.height = hoehe * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  groesse();
  window.addEventListener('resize', groesse);

  const FENSTER = 10; // Sekunden sichtbar
  function zeichnen(jetzt) {
    ctx.clearRect(0, 0, breite, hoehe);
    const y = v => hoehe - 16 - (Math.min(v, MAXW) / MAXW) * (hoehe - 32);
    // Raster
    ctx.strokeStyle = 'rgba(160,123,255,0.10)'; ctx.lineWidth = 1;
    for (let i = 0; i <= 10; i++) { const x = (i / 10) * breite; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, hoehe); ctx.stroke(); }
    for (let v = 0; v <= MAXW; v += 4) { ctx.beginPath(); ctx.moveTo(0, y(v)); ctx.lineTo(breite, y(v)); ctx.stroke(); }
    // Grenze
    ctx.setLineDash([6, 6]); ctx.strokeStyle = 'rgba(255,176,87,0.8)';
    ctx.beginPath(); ctx.moveTo(0, y(GRENZE)); ctx.lineTo(breite, y(GRENZE)); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = 'rgba(255,176,87,0.9)'; ctx.font = '11px ui-monospace, monospace';
    ctx.fillText(L.grenze + ' ' + GRENZE, 8, y(GRENZE) - 6);
    // Kurve
    const punkte = Math.max(200, Math.floor(breite));
    ctx.lineWidth = 2; ctx.shadowBlur = 12;
    const z = zustand(((jetzt % ZYKLUS) + ZYKLUS) % ZYKLUS);
    const farbe = z === 'alarm' ? '#ff5d6c' : z === 'verdacht' ? '#ffb057' : '#5fe0d6';
    ctx.strokeStyle = farbe; ctx.shadowColor = farbe;
    ctx.beginPath();
    for (let i = 0; i <= punkte; i++) {
      const tt = jetzt - FENSTER + (i / punkte) * FENSTER;
      const px = (i / punkte) * breite, py = y(wert(tt));
      i ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
    }
    ctx.stroke(); ctx.shadowBlur = 0;
    // Anzeige
    const t = ((jetzt % ZYKLUS) + ZYKLUS) % ZYKLUS;
    const [a, hz] = phase(t);
    zEl.className = 'zustand ' + z;
    zText.textContent = L[z];
    wStaerke.textContent = a.toFixed(1).replace('.', L.komma);
    wHz.textContent = hz ? hz.toFixed(1).replace('.', L.komma) : '–';
  }

  zeichnen(still ? 20 : 4);           // sofort ein Bild, auch außerhalb des sichtbaren Bereichs
  if (still) { window.addEventListener('resize', () => zeichnen(20)); return; }
  const start = performance.now();
  let sichtbar = true;
  new IntersectionObserver(e => { sichtbar = e[0].isIntersecting; }).observe(c);
  (function schleife(ms) {
    if (sichtbar) zeichnen((ms - start) / 1000 + 4);
    requestAnimationFrame(schleife);
  })(start);
})();
