// Community: GitHub Discussions über giscus – lädt erst nach Klick (vorher keine fremden Skripte)
(function () {
  const knopf = document.getElementById('community-laden');
  const ziel = document.getElementById('community-giscus');
  if (!knopf || !ziel) return;
  knopf.addEventListener('click', () => {
    knopf.disabled = true;
    const s = document.createElement('script');
    s.src = 'https://giscus.app/client.js';
    const d = {
      repo: 'TurgayTurk/epieye', repoId: 'R_kgDOV-bOYA',
      category: 'Website', categoryId: 'DIC_kwDOV-bOYM4DMLrj',
      mapping: 'specific', term: 'EpiEye Community', strict: '0',
      reactionsEnabled: '1', emitMetadata: '0', inputPosition: 'top',
      theme: 'transparent_dark', lang: document.documentElement.lang || 'en', loading: 'lazy',
    };
    for (const [k, v] of Object.entries(d)) s.dataset[k] = v;
    s.crossOrigin = 'anonymous'; s.async = true;
    s.onerror = () => { ziel.textContent = knopf.dataset.fehler || 'Error'; knopf.disabled = false; knopf.hidden = false; };
    ziel.appendChild(s);
    knopf.hidden = true;
  });
})();
