// Animationen und Interaktion der Website. Ohne dieses Skript ist alles sichtbar und benutzbar.
(function () {
  const ruhig = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.documentElement.classList.add('js');
  const L = JSON.parse(document.body.dataset.texte || '{}');

  // Einblenden beim Scrollen
  const zeigen = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !ruhig) {
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('sichtbar'); io.unobserve(e.target); }
    }), { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    zeigen.forEach(el => io.observe(el));
    // Sicherheitsnetz: nach 3 s alles zeigen (z. B. wenn ein Element nie in den Blick kommt)
    setTimeout(() => zeigen.forEach(el => el.classList.add('sichtbar')), 3000);
  } else zeigen.forEach(el => el.classList.add('sichtbar'));

  // Navigation: aktiven Abschnitt markieren
  // Alte Anker der früheren Einzelseite (#installation …) auf die neuen Seiten weiterleiten
  try {
    const alt = JSON.parse(document.body.dataset.alt || '{}'), h = location.hash.slice(1);
    if (h && alt[h]) { location.replace(alt[h]); return; }
  } catch (_) {}
  const links = [...document.querySelectorAll('.nav a')].filter(a => (a.getAttribute('href') || '').startsWith('#'));
  const abschnitte = links.map(a => document.querySelector(a.getAttribute('href'))).filter(Boolean);
  if ('IntersectionObserver' in window) {
    const io2 = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) links.forEach(a => a.classList.toggle('aktiv', a.getAttribute('href') === '#' + e.target.id));
    }), { rootMargin: '-45% 0px -50% 0px' });
    abschnitte.forEach(s => io2.observe(s));
  }

  // Fortschrittsbalken + Ablauf-Linie
  const balken = document.querySelector('.fortschritt');
  const ablauf = document.querySelector('.ablauf');
  const schritte = ablauf ? [...ablauf.querySelectorAll('.schritt')] : [];
  function scrollen() {
    const h = document.documentElement;
    const p = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight);
    if (balken) balken.style.setProperty('--p', p.toFixed(4));
    if (ablauf) {
      const r = ablauf.getBoundingClientRect();
      const mitte = window.innerHeight * 0.6;
      const f = ruhig ? 1 : Math.min(1, Math.max(0, (mitte - r.top) / r.height));
      ablauf.style.setProperty('--fuell', f.toFixed(3));
      schritte.forEach(s => s.classList.toggle('an', s.getBoundingClientRect().top < mitte));
    }
  }
  window.addEventListener('scroll', scrollen, { passive: true });
  window.addEventListener('resize', scrollen);
  scrollen();

  // Karten: Lichtkegel folgt der Maus
  document.querySelectorAll('.karte').forEach(k => k.addEventListener('pointermove', ev => {
    const r = k.getBoundingClientRect();
    k.style.setProperty('--mx', (ev.clientX - r.left) + 'px');
    k.style.setProperty('--my', (ev.clientY - r.top) + 'px');
  }));

  // Uhr neigt sich zur Maus
  const uhr = document.querySelector('.uhr');
  if (uhr && !ruhig && window.matchMedia('(pointer: fine)').matches) {
    const hero = document.querySelector('.hero');
    hero.addEventListener('pointermove', ev => {
      const r = uhr.getBoundingClientRect();
      const dx = (ev.clientX - (r.left + r.width / 2)) / window.innerWidth;
      const dy = (ev.clientY - (r.top + r.height / 2)) / window.innerHeight;
      uhr.style.setProperty('--ry', (dx * 14).toFixed(2) + 'deg');
      uhr.style.setProperty('--rx', (-dy * 14).toFixed(2) + 'deg');
    });
    hero.addEventListener('pointerleave', () => { uhr.style.setProperty('--ry', '0deg'); uhr.style.setProperty('--rx', '0deg'); });
  }

  // Kopier-Knöpfe neben Befehlen
  document.querySelectorAll('ol.install code').forEach(code => {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'kopieren'; b.textContent = L.kopieren || 'Copy';
    b.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(code.textContent); b.textContent = L.kopiert || 'Copied ✓'; b.classList.add('ok'); }
      catch (_) {
        const r = document.createRange(); r.selectNodeContents(code);
        const s = getSelection(); s.removeAllRanges(); s.addRange(r);
        b.textContent = L.markiert || 'Selected – press Ctrl+C';
      }
      setTimeout(() => { b.textContent = L.kopieren || 'Copy'; b.classList.remove('ok'); }, 2200);
    });
    code.after(b);
  });

  // Monitor-Rahmen glüht im Alarm (Zustand setzt signal.js)
  const mon = document.querySelector('.monitor'), z = mon && mon.querySelector('.zustand');
  if (mon && z) new MutationObserver(() => mon.classList.toggle('alarm', z.classList.contains('alarm')))
    .observe(z, { attributes: true, attributeFilter: ['class'] });
})();
