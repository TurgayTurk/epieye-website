// EpiEye – „Meine Daten“: liest eine Export-ZIP oder Sicherungs-JSON der App NUR im Browser (nichts wird hochgeladen)
// und zeigt Alarme, Kurven, Lern-Bibliothek und Einstellungen. Keine externen Bibliotheken.
(function () {
  'use strict';
  const L = JSON.parse(document.body.dataset.daten);
  const $ = s => document.querySelector(s);
  const ablage = $('#ablage'), eingabe = $('#datei'), ausgabe = $('#ausgabe'), meldung = $('#meldung');

  // ---------- ZIP lesen (zentrales Verzeichnis + DecompressionStream) ----------
  async function zipLesen(buf) {
    const dv = new DataView(buf);
    let eocd = -1;
    for (let i = buf.byteLength - 22; i >= Math.max(0, buf.byteLength - 70000); i--) {
      if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error(L.keinZip);
    const anzahl = dv.getUint16(eocd + 10, true);
    let p = dv.getUint32(eocd + 16, true);
    const eintraege = {};
    for (let k = 0; k < anzahl; k++) {
      if (dv.getUint32(p, true) !== 0x02014b50) throw new Error(L.keinZip);
      const methode = dv.getUint16(p + 10, true), groesse = dv.getUint32(p + 20, true);
      const nl = dv.getUint16(p + 28, true), el = dv.getUint16(p + 30, true), kl = dv.getUint16(p + 32, true);
      const lokal = dv.getUint32(p + 42, true);
      const name = new TextDecoder().decode(new Uint8Array(buf, p + 46, nl));
      eintraege[name] = { methode, groesse, lokal };
      p += 46 + nl + el + kl;
    }
    return {
      namen: Object.keys(eintraege),
      async text(name) {
        const e = eintraege[name];
        if (!e) return null;
        const nl = dv.getUint16(e.lokal + 26, true), el = dv.getUint16(e.lokal + 28, true);
        const roh = new Uint8Array(buf, e.lokal + 30 + nl + el, e.groesse);
        if (e.methode === 0) return new TextDecoder().decode(roh);
        if (e.methode !== 8 || typeof DecompressionStream === 'undefined') throw new Error(L.browserAlt);
        const strom = new Blob([roh]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
        return new TextDecoder().decode(await new Response(strom).arrayBuffer());
      }
    };
  }

  // ---------- Daten einlesen ----------
  async function laden(datei) {
    meldung.textContent = L.liest; meldung.className = 'meldung';
    ausgabe.innerHTML = '';
    try {
      const buf = await datei.arrayBuffer();
      const d = { verlauf: [], aufzeichnung: [], beispiele: [], einst: null, info: null };
      const kopf = new Uint8Array(buf, 0, Math.min(4, buf.byteLength));
      if (kopf[0] === 0x50 && kopf[1] === 0x4b) {
        const z = await zipLesen(buf);
        const json = async n => { const t = await z.text(n); return t ? JSON.parse(t) : null; };
        d.verlauf = (await json('uhr/verlauf.json')) || [];
        const akt = await json('uhr/aktivitaeten.json');
        const sich = await json('sicherung.json');
        d.einst = (sich && sich.einstellungen) || (await json('uhr/einstellungen.json'));
        d.beispiele = ((akt && akt.beispiele) || (sich && sich.aktivitaeten && sich.aktivitaeten.beispiele) || []);
        d.info = await json('uhr/info.json');
        for (const n of z.namen.filter(n => n.startsWith('uhr/aufzeichnung/') && n.endsWith('.csv')).sort()) {
          for (const zeile of (await z.text(n)).split('\n')) {
            const t = zeile.split(';');
            if (t.length < 11) continue;
            d.aufzeichnung.push({ t: +t[0], m: +t[1], mx: +t[2], fen: +t[3], hz: +t[4], schr: +t[5], z: t[10].trim() });
          }
        }
        d.aufzeichnung.sort((a, b) => a.t - b.t);
      } else {
        const o = JSON.parse(new TextDecoder().decode(buf));
        if (o.typ !== 'epieye-sicherung') throw new Error(L.keineDatei);
        d.einst = o.einstellungen;
        d.beispiele = (o.aktivitaeten && o.aktivitaeten.beispiele) || [];
      }
      meldung.textContent = L.gelesen.replace('{0}', datei.name);
      zeigen(d);
    } catch (e) {
      meldung.textContent = L.fehler.replace('{0}', e.message || e);
      meldung.className = 'meldung fehler';
    }
  }

  // ---------- Hilfen ----------
  const tn = x => (L.namen && L.namen[x]) || x;   // App-Namen (deutsch gespeichert) übersetzen
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const zahl = (x, n = 1) => (x == null || isNaN(x)) ? '–' : Number(x).toFixed(n).replace('.', L.komma);
  const datum = ms => new Date(ms).toLocaleDateString(L.locale, { day: '2-digit', month: '2-digit', year: 'numeric' });
  const zeit = ms => new Date(ms).toLocaleTimeString(L.locale, { hour: '2-digit', minute: '2-digit' });
  const tagKey = ms => { const x = new Date(ms); return x.getFullYear() + '-' + String(x.getMonth() + 1).padStart(2, '0') + '-' + String(x.getDate()).padStart(2, '0'); };
  function abschnitt(titel, inhalt, hinweis, kurz) {
    return `<section class="d-abschnitt" data-kurz="${esc(kurz || titel)}"><h2>${esc(titel)}</h2>${hinweis ? `<p class="d-hinweis">${esc(hinweis)}</p>` : ''}${inhalt}</section>`;
  }

  // Lern-Abstand wie in der App (Aktivitaeten.kt)
  const MASS = [5, 10, 1.5, 1, 1, 20, 40, 20, 0.7, 40, 40, 0.25];
  function abstand(a, b) {
    let s = 0, n = 0;
    for (let i = 0; i < MASS.length; i++) {
      if (a[i] == null || b[i] == null || isNaN(a[i]) || isNaN(b[i])) continue;
      const d = (a[i] - b[i]) / MASS[i]; s += d * d; n++;
    }
    return n < 3 ? 99 : Math.sqrt(s / n);
  }

  // ---------- Ereignisse aus dem Verlauf ----------
  function ereignisse(d) {
    const gruppen = new Map();
    for (const e of d.verlauf) if (e.g) { if (!gruppen.has(e.g)) gruppen.set(e.g, []); gruppen.get(e.g).push(e); }
    const fehlalarme = d.beispiele.filter(b => b.quelle === 'F');
    return [...gruppen.values()].map(l => {
      l.sort((a, b) => a.t - b.t);
      const hat = c => l.some(e => e.c === c);
      const alarm = l.some(e => e.a === 'ALARM');
      const typ = hat('STURZ') ? 'sturz' : alarm ? 'alarm' : 'verdacht';
      let werte = null;
      for (const e of l.slice().reverse()) if (e.w) { try { werte = JSON.parse(e.w); break; } catch (_) { } }
      const ende = l[l.length - 1].t;
      const benannt = fehlalarme.find(b => Math.abs(b.zeit - ende) < 10 * 60000);
      return {
        start: l[0].t, ende, typ, werte, eintraege: l,
        notruf: hat('NOTRUF'), abgebrochen: hat('ABGEBROCHEN'), entwarnung: hat('ENTWARNUNG'),
        angenommen: hat('ANGENOMMEN'), sms: l.filter(e => e.c === 'SMS_OK').length,
        benannt: benannt ? (benannt.art !== 'ALLTAG' ? L.dochAnfall : benannt.name === 'Unbenannt' ? L.unbenannt : benannt.name) : null
      };
    }).sort((a, b) => b.start - a.start);
  }

  // ---------- SVG-Kurven ----------
  function kurve(punkte, opt) {
    const B = 640, H = 150, R = 34, O = 10, U = 22;
    if (!punkte.length) return '';
    const x0 = punkte[0].x, x1 = punkte[punkte.length - 1].x || x0 + 1;
    const ymax = Math.max(opt.ymin || 1, ...punkte.map(p => p.y), ...(opt.linien || []).map(l => l.y)) * 1.1;
    const X = x => R + (x - x0) / Math.max(1, x1 - x0) * (B - R - O), Y = y => O + (1 - y / ymax) * (H - O - U);
    let s = `<svg viewBox="0 0 ${B} ${H}" class="kurve" role="img" aria-label="${esc(opt.titel)}">`;
    for (const b of (opt.baender || [])) s += `<rect x="${X(b.von)}" y="${O}" width="${Math.max(1, X(b.bis) - X(b.von))}" height="${H - O - U}" class="band ${b.k}"/>`;
    for (let i = 0; i <= 4; i++) { const y = ymax / 1.1 * i / 4; s += `<line x1="${R}" x2="${B - O}" y1="${Y(y)}" y2="${Y(y)}" class="gitter"/><text x="${R - 5}" y="${Y(y) + 4}" class="achse" text-anchor="end">${zahl(y, y < 10 ? 1 : 0)}</text>`; }
    for (const l of (opt.linien || [])) s += `<line x1="${R}" x2="${B - O}" y1="${Y(l.y)}" y2="${Y(l.y)}" class="grenze ${l.k}"/><text x="${B - O}" y="${Y(l.y) - 4}" class="achse ${l.k}" text-anchor="end">${esc(l.text)}</text>`;
    const pfad = pts => pts.map((p, i) => (i ? 'L' : 'M') + X(p.x).toFixed(1) + ',' + Y(p.y).toFixed(1)).join('');
    if (opt.zweit) s += `<path d="${pfad(opt.zweit)}" class="linie zweit"/>`;
    s += `<path d="${pfad(punkte)}" class="linie ${opt.k || ''}"/>`;
    s += `<text x="${R}" y="${H - 5}" class="achse">${esc(opt.xa)}</text><text x="${B - O}" y="${H - 5}" class="achse" text-anchor="end">${esc(opt.xe)}</text>`;
    return s + '</svg>';
  }

  function ereignisKurve(ev, d, einst) {
    const w = ev.werte || {};
    const grenze = w.schwelle || (einst && einst.staerke) || 10;
    const zuck = einst && einst.zucken !== false ? (einst.zuckStaerke || 4) : null;
    const linien = [{ y: grenze, text: L.grenze + ' ' + zahl(grenze, 0), k: 'warn' }];
    if (zuck) linien.push({ y: zuck, text: L.zuckGrenze + ' ' + zahl(zuck), k: 'cyan' });
    const von = ev.start - 30000, bis = ev.ende + 60000;
    const sek = d.aufzeichnung.filter(s => s.t >= von && s.t <= bis);
    let staerke, hz, spitzen, baender = [];
    if (sek.length > 5) {
      staerke = sek.map(s => ({ x: (s.t - ev.start) / 1000, y: s.fen }));
      spitzen = sek.map(s => ({ x: (s.t - ev.start) / 1000, y: s.mx }));
      hz = sek.map(s => ({ x: (s.t - ev.start) / 1000, y: s.hz }));
      let b = null;
      for (const s of sek) {
        const k = s.z === 'A' || s.z === 'H' ? 'alarm' : s.z === 'V' ? 'verdacht' : null;
        const x = (s.t - ev.start) / 1000;
        if (k && (!b || b.k !== k)) { b = { von: x, bis: x + 1, k }; baender.push(b); } else if (k) b.bis = x + 1; else b = null;
      }
    } else if (w.verlauf && w.verlauf.length) {
      staerke = w.verlauf.map(v => ({ x: v[0], y: v[1] }));
      hz = w.verlauf.map(v => ({ x: v[0], y: v[2] }));
    } else return `<p class="d-hinweis">${esc(L.keineKurve)}</p>`;
    const xa = staerke[0].x < 0 ? '−' + Math.round(-staerke[0].x) + ' s' : '0 s';
    const xe = '+' + Math.round(staerke[staerke.length - 1].x) + ' s';
    let s = `<div class="kurven"><h4>${esc(L.staerke)}</h4>` +
      kurve(staerke, { titel: L.staerke, linien, baender, zweit: spitzen && spitzen.map(p => ({ x: p.x, y: Math.min(p.y, grenze * 3) })), xa, xe, ymin: grenze }) +
      `<h4>${esc(L.rhythmus)}</h4>` +
      kurve(hz, { titel: L.rhythmus, k: 'violett', baender, linien: [{ y: w.hzMin || (einst && einst.hzMin) || 2, text: L.hzAb + ' ' + zahl(w.hzMin || (einst && einst.hzMin) || 2) + ' Hz', k: 'leise' }], xa, xe, ymin: 4 }) +
      `<p class="legende"><span class="l-st"></span>${esc(L.legStaerke)} ${spitzen ? `<span class="l-sp"></span>${esc(L.legSpitzen)}` : ''} <span class="l-v"></span>${esc(L.verdacht)} <span class="l-a"></span>${esc(L.alarm)}</p>`;
    if (ev.werte && ev.werte.aufprall != null) s += `<p class="d-hinweis">${esc(L.aufprall.replace('{0}', zahl(ev.werte.aufprall)).replace('{1}', zahl(ev.werte.grenzeG)))}</p>`;
    return s + '</div>';
  }

  // ---------- Anzeige ----------
  function zeigen(d) {
    const einst = d.einst;
    let html = '';
    const ev = ereignisse(d);

    if (d.verlauf.length) {
      const zeiten = d.verlauf.map(e => e.t);
      const t0 = Math.min(...zeiten), t1 = Math.max(...zeiten);
      const n = k => ev.filter(e => e.typ === k).length;
      const fehl = ev.filter(e => e.abgebrochen || (e.benannt && e.benannt !== L.dochAnfall)).length;
      const notrufe = ev.filter(e => e.notruf).length;
      let kach = `<div class="kacheln">
        <div><b>${datum(t0)} – ${datum(t1)}</b><span>${esc(L.zeitraum)}</span></div>
        <div class="rot"><b>${n('alarm')}</b><span>${esc(L.alarme)}</span></div>
        <div class="orange"><b>${n('verdacht')}</b><span>${esc(L.verdachtOhne)}</span></div>
        <div class="rot"><b>${n('sturz')}</b><span>${esc(L.stuerze)}</span></div>
        <div><b>${notrufe}</b><span>${esc(L.notrufe)}</span></div>
        <div><b>${fehl}</b><span>${esc(L.fehlalarme)}</span></div></div>`;
      // Balken je Tag
      const tage = new Map();
      for (let t = new Date(t0).setHours(12, 0, 0, 0); t <= t1 + 864e5; t += 864e5) tage.set(tagKey(t), { a: 0, v: 0, s: 0, t });
      for (const e of ev) { const k = tage.get(tagKey(e.start)); if (k) k[e.typ === 'alarm' ? 'a' : e.typ === 'sturz' ? 's' : 'v']++; }
      const liste = [...tage.values()].slice(-60);
      const max = Math.max(1, ...liste.map(k => k.a + k.v + k.s));
      const bw = Math.max(6, Math.min(40, 600 / liste.length));
      let svg = `<svg viewBox="0 0 640 130" class="balken" role="img" aria-label="${esc(L.jeTag)}">`;
      liste.forEach((k, i) => {
        let y = 110; const x = 30 + i * bw;
        for (const [wert, kl] of [[k.a, 'alarm'], [k.s, 'sturz'], [k.v, 'verdacht']]) {
          if (!wert) continue; const h = wert / max * 95; y -= h;
          svg += `<rect x="${x}" y="${y}" width="${bw - 2}" height="${h}" class="${kl}"><title>${datum(k.t)}: ${wert}</title></rect>`;
        }
        if (i % Math.ceil(liste.length / 8) === 0) svg += `<text x="${x}" y="125" class="achse">${new Date(k.t).toLocaleDateString(L.locale, { day: '2-digit', month: '2-digit' })}</text>`;
      });
      svg += `<text x="2" y="18" class="achse">${max}</text><line x1="28" x2="635" y1="110" y2="110" class="gitter"/></svg>`;
      html += abschnitt(L.uebersicht, kach + `<h4>${esc(L.jeTag)}</h4>` + svg +
        `<p class="legende"><span class="l-a"></span>${esc(L.alarm)} <span class="l-s"></span>${esc(L.sturz)} <span class="l-v"></span>${esc(L.verdacht)}</p>`);

      // Ereignisliste
      let liste2 = '';
      ev.slice(0, 200).forEach((e, i) => {
        const teile = [];
        if (e.notruf) teile.push(L.notruf);
        if (e.abgebrochen) teile.push(L.abgebrochen);
        if (e.sms) teile.push(L.sms.replace('{0}', e.sms));
        if (e.angenommen) teile.push(L.angenommen);
        if (e.entwarnung) teile.push(L.entwarnung);
        if (e.benannt) teile.push(L.benannt.replace('{0}', tn(e.benannt)));
        const w = e.werte || {};
        const mess = w.aufprall != null ? L.aufprallKurz.replace('{0}', zahl(w.aufprall)) :
          (w.staerke != null ? L.messKurz.replace('{0}', zahl(w.staerke)).replace('{1}', zahl(w.hz)).replace('{2}', w.sekunden || '–') : '');
        liste2 += `<details class="ereignis ${e.typ}" data-i="${i}"><summary><time>${datum(e.start)} ${zeit(e.start)}</time>
          <b>${esc(L[e.typ])}</b><span>${esc(teile.join(' · '))}</span><small>${esc(mess)}</small></summary><div class="ereignis-inhalt"></div></details>`;
      });
      html += abschnitt(L.ereignisse, liste2 || `<p>${esc(L.keineEreignisse)}</p>`, d.aufzeichnung.length ? L.ereignisseHinweis : L.ereignisseHinweisOhne);
    }

    // Lern-Bibliothek
    if (d.beispiele.length) {
      const anfaelle = d.beispiele.filter(b => b.art !== 'ALLTAG');
      const gruppen = new Map();
      for (const b of d.beispiele) { const k = b.art === 'ALLTAG' ? (b.name === 'Unbenannt' ? L.unbenannt : tn(b.name)) : (b.art === 'STURZ' ? L.sturz : L.anfall); if (!gruppen.has(k)) gruppen.set(k, []); gruppen.get(k).push(b); }
      let zeilen = '';
      const mitt = (l, i) => { const w = l.map(b => b.m && b.m[i]).filter(x => x != null && !isNaN(x)); return w.length ? w.reduce((a, b) => a + b, 0) / w.length : null; };
      for (const [name, l] of [...gruppen.entries()].sort((a, b) => b[1].length - a[1].length)) {
        const quellen = {}; for (const b of l) quellen[b.quelle] = (quellen[b.quelle] || 0) + 1;
        const istAlltag = l[0].art === 'ALLTAG';
        let aehnlich = null, nah = 0;
        if (istAlltag && anfaelle.length) {
          const ab = l.map(b => Math.min(...anfaelle.map(a => abstand(b.m, a.m))));
          aehnlich = Math.round(100 * (1 - Math.min(Math.min(...ab), 2) / 2));
          nah = ab.filter(a => a < 1).length;
        }
        const q = Object.entries(quellen).map(([k, v]) => `${v} ${esc(L['q' + k] || k)}`).join(', ');
        zeilen += `<tr class="${nah ? 'warnzeile' : ''}"><td>${esc(name)}</td><td>${l.length}<small>${q}</small></td>
          <td>${zahl(mitt(l, 0))}</td><td>${zahl(mitt(l, 2))} Hz</td><td>${zahl(mitt(l, 8))}</td><td>${zahl(mitt(l, 11), 2)}</td><td>${[9, 10, 6].map(i => zahl(mitt(l, i), 0)).join(' / ')}</td><td>${(() => { const pw = mitt(l, 7); const n = l.filter(b => b.m && b.m[7] != null && !isNaN(b.m[7])).length; return pw == null ? '–' : (pw >= 0 ? '+' : '') + zahl(pw, 0) + ' bpm<small>' + esc(L.mitPuls.replace('{0}', n)) + '</small>'; })()}</td>
          <td>${aehnlich == null ? (istAlltag ? '–' : esc(L.istAnfall)) : (aehnlich + ' %' + (nah ? ` <span class="warn">⚠ ${esc(L.nahAnfall.replace('{0}', nah))}</span>` : ''))}</td></tr>`;
      }
      html += abschnitt(L.bibliothek, `<div class="tabelle-wrap"><table class="tabelle d-tab"><thead><tr><th>${esc(L.aktivitaet)}</th><th>${esc(L.beispiele)}</th><th>${esc(L.staerkeKurz)}</th><th>${esc(L.rhythmus)}</th><th>${esc(L.spitzigkeit)}</th><th>${esc(L.unregel)}</th><th>${esc(L.uhrlage)}</th><th>${esc(L.puls)}</th><th>${esc(L.anfallAehnlich)}</th></tr></thead><tbody>${zeilen}</tbody></table></div>`, L.bibliothekHinweis);
    }

    // Muster: Was trennt jede Alltags-Aktivität vom Anfall? (je Wert: wie viele Beispiele außerhalb des anderen Bereichs liegen)
    if (d.beispiele.length) {
      const anf = d.beispiele.filter(b => b.art === 'ANFALL' && b.m);
      const gr = new Map();
      for (const b of d.beispiele) if (b.art === 'ALLTAG' && b.m && b.name !== 'Unbenannt') { const n = tn(b.name); if (!gr.has(n)) gr.set(n, []); gr.get(n).push(b); }
      const STELLEN = [1, 0, 1, 2, 1, 0, 0, 0, 1, 0, 0, 2];
      // Puls nur aus echten Messungen (vorinstallierte Beispiele tragen Studien-/Schätzwerte)
      const werte = (l, i) => l.filter(b => i !== 7 || b.quelle !== 'S').map(b => b.m[i]).filter(x => x != null && !isNaN(x));
      let zeilen = '', fehlGesamt = 0;
      for (const [name, l] of [...gr.entries()].sort((a, b) => b[1].length - a[1].length)) {
        const fehl = l.filter(b => b.quelle === 'F').length; fehlGesamt += fehl;
        let best = [];
        if (l.length >= 3 && anf.length >= 3) {
          for (let i = 0; i < 12; i++) {
            const wa = werte(l, i), ws = werte(anf, i);
            if (wa.length < 3 || ws.length < 3) continue;
            const amin = Math.min(...wa), amax = Math.max(...wa), smin = Math.min(...ws), smax = Math.max(...ws);
            const aus = wa.filter(x => x < smin || x > smax).length / wa.length;
            const ein = ws.filter(x => x < amin || x > amax).length / ws.length;
            best.push({ i, tr: Math.round(50 * (aus + ein)), a: [amin, amax], s: [smin, smax] });
          }
          best.sort((x, y) => y.tr - x.tr);
        }
        const top = best.filter(x => x.tr >= 50).slice(0, 3);
        const bereich = (b, i) => zahl(b[0], STELLEN[i]) + '–' + zahl(b[1], STELLEN[i]);
        const urteil = !best.length ? L.mZuWenig : best[0].tr >= 100 ? L.mKlar : best[0].tr >= 75 ? L.mMeist : L.mKaum;
        zeilen += `<tr class="${best.length && best[0].tr < 75 ? 'warnzeile' : ''}"><td>${esc(name)}</td><td>${l.length}<small>${esc(L.mFehl.replace('{0}', fehl))}</small></td>
          <td>${top.length ? top.map(x => `<div><b>${esc(L.wertNamen[x.i])}</b> ${x.tr} %<small>${esc(bereich(x.a, x.i))} ↔ ${esc(L.anfall)} ${esc(bereich(x.s, x.i))}</small></div>`).join('') : '–'}</td>
          <td>${esc(urteil)}</td></tr>`;
      }
      if (zeilen) html += abschnitt(L.muster, `<p class="d-hinweis">${esc(L.mGesamt.replace('{0}', fehlGesamt).replace('{1}', anf.length))}</p><div class="tabelle-wrap"><table class="tabelle d-tab"><thead><tr><th>${esc(L.aktivitaet)}</th><th>${esc(L.beispiele)}</th><th>${esc(L.mTrennt)}</th><th>${esc(L.mErgebnis)}</th></tr></thead><tbody>${zeilen}</tbody></table></div>`, L.musterHinweis, L.musterKurz);
    }

    // Einstellungen
    if (einst) {
      const kontakte = (einst.kontakte || []).map((k, i) => `<tr><td>${i + 1}</td><td>${esc(k.name)}</td><td>${esc(k.nummer)}</td><td>${esc(k.sprache || '')}</td></tr>`).join('');
      const tageText = m => m === 127 ? L.taeglich : L.tageKurz.filter((_, i) => m & (1 << i)).join(' ');
      const hhmm = min => String(Math.floor(min / 60)).padStart(2, '0') + ':' + String(min % 60).padStart(2, '0');
      const med = (einst.medikamente || []).map(m => `<tr class="${m.aktiv === false ? 'aus' : ''}"><td>${esc(m.name)}</td><td>${(m.zeiten || []).map(hhmm).join(', ')}</td><td>${esc(tageText(m.tage ?? 127))}</td><td>${esc(L.hinweise[m.hinweis || 0] || '')}${m.notiz ? ' · ' + esc(m.notiz) : ''}</td></tr>`).join('');
      const arten = (einst.anfallsarten || []).map(a => L.arten[a] || a).join(', ') || '–';
      const ja = b => b ? L.an : L.aus;
      const werte = [
        [L.wName, einst.name || '–'], [L.wArten, arten],
        [L.wErkennung, L.wErkennungText.replace('{0}', zahl(einst.staerke, 0)).replace('{1}', zahl(einst.hzMin)).replace('{2}', zahl(einst.hzMax)).replace('{3}', einst.alarmNach)],
        [L.wZucken, einst.zucken === false ? L.aus : L.wZuckenText.replace('{0}', zahl(einst.zuckStaerke)).replace('{1}', zahl(einst.zuckHzMin)).replace('{2}', zahl(einst.zuckHzMax)).replace('{3}', zahl(einst.zuckSpitz))],
        [L.wCountdown, (einst.countdown ?? '–') + ' s'], [L.wKlingeln, (einst.klingeln ?? '–') + ' s'],
        [L.wAlle, einst.alle ? L.wAlleJa : L.wAlleNein], [L.wUeberHandy, ja(einst.ueberHandy)],
        [L.wSchritte, ja(einst.schritte)], [L.wLernen, ja(einst.lernen)],
        [L.wSturz, einst.sturz ? L.wSturzText.replace('{0}', zahl(einst.sturzGrenze)).replace('{1}', einst.sturzFall > 0 ? L.kalibriert : L.standard) : L.aus],
        [L.wPuls, ja(einst.pulsDauerhaft)],
      ].map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('');
      const kalib = (einst.kalibAnfall || []).map(k => `<tr><td>${esc(tn(k.name))}</td><td>${zahl(k.mittel)} ± ${zahl(k.streuung)}</td><td>${zahl(k.hz)} ± ${zahl(k.hzStreuung)} Hz</td></tr>`).join('');
      let s = `<h4>${esc(L.kontakte)}</h4>` + (kontakte ? `<div class="tabelle-wrap"><table class="tabelle d-tab"><tbody>${kontakte}</tbody></table></div>` : `<p>${esc(L.keine)}</p>`) +
        `<h4>${esc(L.medikamente)}</h4>` + (med ? `<div class="tabelle-wrap"><table class="tabelle d-tab"><tbody>${med}</tbody></table></div>` : `<p>${esc(L.keine)}</p>`) +
        `<h4>${esc(L.werte)}</h4><div class="tabelle-wrap"><table class="tabelle d-tab"><tbody>${werte}</tbody></table></div>`;
      if (kalib) s += `<h4>${esc(L.kalibrierung)}${einst.kalibAnfallZeit ? ' · ' + datum(einst.kalibAnfallZeit) : ''}</h4><div class="tabelle-wrap"><table class="tabelle d-tab"><tbody>${kalib}</tbody></table></div>`;
      html += abschnitt(L.einstellungen, s, L.einstHinweis);
    }

    if (!html) html = `<p class="meldung fehler">${esc(L.leer)}</p>`;
    ausgabe.innerHTML = html;
    // Abschnitte als Reiter (kein langes Scrollen); zuletzt gewählter Reiter bleibt gemerkt
    const secs = [...ausgabe.querySelectorAll('section.d-abschnitt')];
    if (secs.length > 1) {
      const leiste = document.createElement('div');
      leiste.className = 'd-tabs'; leiste.setAttribute('role', 'tablist');
      const knoepfe = secs.map((s, i) => {
        const b = document.createElement('button');
        b.type = 'button'; b.setAttribute('role', 'tab'); b.textContent = s.dataset.kurz;
        b.addEventListener('click', () => wahl(i, true));
        leiste.appendChild(b); return b;
      });
      ausgabe.prepend(leiste);
      const wahl = (i, merken) => {
        secs.forEach((s, j) => { s.hidden = j !== i; });
        knoepfe.forEach((b, j) => { b.setAttribute('aria-selected', j === i ? 'true' : 'false'); b.classList.toggle('aktiv', j === i); });
        if (merken) { try { localStorage.setItem('epieye-daten-reiter', secs[i].dataset.kurz); } catch (_) {} }
      };
      let start = 0;
      try { const g = localStorage.getItem('epieye-daten-reiter'); const k = secs.findIndex(s => s.dataset.kurz === g); if (k >= 0) start = k; } catch (_) {}
      wahl(start, false);
      // Ablage verkleinern, Reiter nach oben holen – Inhalt ohne Scrollen sichtbar
      ablage.classList.add('klein');
      if (window.innerWidth < 820) leiste.scrollIntoView({ block: 'start' });
    }
    // Kurven erst beim Aufklappen zeichnen
    ausgabe.querySelectorAll('details.ereignis').forEach(el => el.addEventListener('toggle', () => {
      const ziel = el.querySelector('.ereignis-inhalt');
      if (el.open && !ziel.innerHTML) ziel.innerHTML = ereignisKurve(ev[+el.dataset.i], d, einst);
    }));
  }

  // ---------- Bedienung ----------
  eingabe.addEventListener('change', () => eingabe.files[0] && laden(eingabe.files[0]));
  ['dragenter', 'dragover'].forEach(n => ablage.addEventListener(n, e => { e.preventDefault(); ablage.classList.add('drueber'); }));
  ['dragleave', 'drop'].forEach(n => ablage.addEventListener(n, e => { e.preventDefault(); ablage.classList.remove('drueber'); }));
  ablage.addEventListener('drop', e => { const f = e.dataTransfer.files[0]; if (f) laden(f); });
})();
