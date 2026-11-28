#!/usr/bin/env python3
"""
EpiEye – Website bauen (statisch, für GitHub Pages unter epieye.app).

Aufruf im Ordner dieses Skripts:  python bauen.py
Erzeugt ../docs/ : je Sprache Start, Funktionen, Installation, Meine Daten, Community, Sicherheit & FAQ (SEITEN), stil.css, Skripte, assets/, CNAME.
Texte stehen unten in TEXTE['en'] und TEXTE['de'] – beide Sprachen immer gemeinsam ändern.
Keine Cookies, kein Tracking, keine externen Schriften (DSGVO).
"""
import html, json, os, re, shutil

HIER = os.path.dirname(os.path.abspath(__file__))
ZIEL = os.path.join(HIER, '..', 'docs')
REPO = 'https://github.com/TurgayTurk/epieye'
RELEASES = REPO + '/releases'
# Feste Dateinamen im Release → direkte Links auf die neueste Version
APK_UHR = RELEASES + '/latest/download/epieye-watch.apk'
APK_HANDY = RELEASES + '/latest/download/epieye-phone.apk'
DOMAIN = 'epieye.app'

# Kleine Linien-Symbole (24er Raster)
SYM = {
    'welle': '<path d="M2 12h4l2-5 3 10 3-14 3 9h5"/>',
    'sturz': '<circle cx="12" cy="4.5" r="2"/><path d="M12 7v6l-4 5M12 13l5 3M8 10h8M4 21h16"/>',
    'sms': '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
    'uhr': '<circle cx="12" cy="13" r="7"/><path d="M12 9v4l2.5 2.5M9 2h6"/>',
    'lernen': '<path d="M12 3a6 6 0 0 0-3.5 10.9V17h7v-3.1A6 6 0 0 0 12 3z"/><path d="M9.5 21h5"/>',
    'pille': '<rect x="3" y="8.5" width="18" height="7" rx="3.5" transform="rotate(-35 12 12)"/><path d="M9.6 8.6l4.6 6.6"/>',
    'pause': '<circle cx="12" cy="12" r="9"/><path d="M10 9v6M14 9v6"/>',
    'herz': '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/><path d="M5 12h3l1.5-2.5 2 5 1.5-2.5H19"/>',
    'blitz': '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    'langsam': '<path d="M2 12c1.5-6 3-6 4.5 0s3 6 4.5 0 3.5-5 6 0 3 4 5 0"/>',
    'kalib': '<path d="M4 20h16M7 20v-8M12 20V5M17 20v-5"/><circle cx="12" cy="5" r="1.6"/>',
    'schild': '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>',
    'sprache': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 2.5 15.4 0 18M12 3c-2.5 2.6-2.5 15.4 0 18"/>',
}

def sym(n):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{SYM[n]}</svg>'

TEXTE = {
 'en': dict(
  lang='en', titel='EpiEye – seizure alerts for Wear OS', anderes='DE', anderes_url='de/', basis='',
  beschreibung='EpiEye is a free, open-source app for Wear OS watches that detects the rhythmic jerking of tonic-clonic seizures and falls, and alerts the people you choose with your location.',
  c_nr='Community', c_h2='Share knowledge. Improve detection together.',
  c_p='For people with epilepsy, relatives and EpiEye users: ask questions, report false alarms and seizures, suggest ideas. Every anonymous measurement from a real watch helps to separate everyday movement from seizures better.',
  c_liste=['Read without an account – writing needs a free GitHub account (sign in right here).', 'Share measurements: in the phone app, Settings → About EpiEye → Export → “Anonym teilen” – without names, contacts and medications.', 'Values, studies and own measurements so far: forschung/MESSWERTE.md in the source code.'],
  c_laden='Show discussion', c_teilen='Share measurements on GitHub', c_fehler='The discussion could not be loaded. Please try again or open it on GitHub.',
  c_privat='Clicking loads the discussion from giscus.app and GitHub – they then see your IP address. Before that, nothing is loaded.',
  braue='Open source · Wear OS · Free',
  h1='Seizure alerts <em>on your wrist.</em>',
  lead='EpiEye watches for the rhythmic jerking of tonic-clonic seizures and for falls. If you can\'t cancel the countdown, it texts your location to the people you choose and calls them, one after another.',
  k_uhr='Watch app', k_handy='Phone app', k_apk='APK · Beta', k_alle='All releases', k_quelle='Source code',
  kurzhinweis='Not a medical device. EpiEye can miss seizures and raise false alarms. It does not replace medical care, supervision or the emergency services.',
  uhr_e=['JOLTS · RHYTHM · TIME','SMS + LOCATION','CALLS IN ORDER'],
  mon_nr='Live view', mon_h2='Movement, measured every second.',
  mon_p='EpiEye looks at how your wrist moves: how strong, how fast and how “peaky”. Walking and brushing teeth are even. A real seizure is often weaker than you would think – single hard jolts with pauses, slowing down. When that pattern lasts, a suspicion turns into an alarm.',
  mon_labels=dict(ruhig='CALM', verdacht='SUSPICION', alarm='ALARM · COUNTDOWN', grenze='threshold', komma='.'),
  mon_staerke='strength', mon_rhythmus='rhythm', mon_fuss='Illustration – not real measurements. Thresholds come from a re-enacted seizure (calibration) and from learning.',
  f_nr='Features', f_h2='Built for the moments you can\'t call for help.', f_p='Everything runs on the watch. The phone app is an optional companion with better reception and a big screen for settings.',
  karten=[
   ('welle','Seizure detection','Strength, rhythm, hard single jolts and duration, checked once per second. Tuned on re-enacted real seizures, not on shaking. Separate detectors for focal motor and hyperkinetic seizures.','jolts · 1–3 Hz · per seizure type'),
   ('sturz','Fall detection','Impact, position and stillness afterwards. Calibrated on your own falls onto a bed.','impact · position · stillness'),
   ('sms','Emergency alert','SMS with location and map link, then calls in order until someone answers. Phone first, watch eSIM as fallback.','SMS · map link · calls'),
   ('uhr','Countdown & all clear','A 15-second countdown to cancel false alarms. “I\'m OK” sends an all-clear to everyone who was notified.','cancel · all clear'),
   ('lernen','Learns your false alarms','Name a false alarm – dancing, clapping, sports – and EpiEye recognises it next time. Very strong or long movement always alarms.','on-device learning'),
   ('pille','Medication reminders','Times, weekdays and notes per medication. Missed doses can notify your first contact.','reminders · missed → SMS'),
   ('pause','Knows when it\'s off','Pauses while charging or not worn and reminds you on the phone to put the watch back on.','off-body · skin contact'),
   ('sprache','8 languages','English, German, Turkish, Spanish, Italian, French, Slovak and Arabic – each contact gets the SMS in their own language.','EN DE TR ES IT FR SK AR'),
  ],
  a_nr='How it works', a_h2='From the first jerk to the first call.', a_p='A typical alarm with the default settings.',
  schritte=[
   ('', '0 s','Suspicion','Strong, rhythmic movement above your personal threshold. The screen turns on.'),
   ('', '5 s','Alarm and countdown','The movement lasts. The watch vibrates and sounds, a 15-second countdown starts – one tap cancels it.'),
   ('rot','20 s','Your contacts are notified','SMS with your name, location and a map link. Then calls, one contact after another – the speaker is on, so they can hear the room.'),
   ('gruen','later','“I\'m OK”','Tap “I\'m OK” and everyone who was notified gets an all-clear.'),
  ],
  sg_nr='Early signs', sg_h2='More than movement.',
  sg_p='Strong, rhythmic jerking is the clearest sign of a tonic-clonic seizure, but not the only one. EpiEye also watches signals that often come early or confirm a seizure. They support the movement check – none of them can predict a seizure.',
  sg_karten=[
   ('herz','Heart-rate rise','In many seizures the heart rate jumps by 30 bpm or more, often within the first seconds. A clear rise confirms a suspicion, so learning never holds that alarm back. For focal seizures with impaired awareness, a sudden rise while you lie still can start an alarm on its own (optional, needs continuous measuring).','+30 bpm · confirms · optional alarm'),
   ('blitz','Sudden onset','Seizures usually start suddenly, everyday movements build up. EpiEye records how each suspicion began – for now as information in the history, because dancing can also start suddenly.','sudden vs. gradual'),
   ('langsam','Rhythm slows down','Real clonic jerking gets slower, with longer pauses. Dancing and clapping keep their beat. A slowing rhythm confirms the suspicion.','e.g. 4.2 → 2.9 Hz'),
   ('pause','Stillness afterwards','After a seizure the arm often lies completely still. If a held-back suspicion is followed by 20 s of stillness, the watch asks “Are you OK?” – without an answer, the countdown starts.','20 s still → “Are you OK?”'),
  ],
  kb_nr='Calibration', kb_h2='Tuned to real seizures, not to shaking.',
  kb_p='Shaking your arm on purpose is much stronger and more regular than a real seizure – thresholds based on it would miss real ones. That is why EpiEye calibrates on a re-enacted seizure: lie or sit the way seizures happen and act out the movements as others saw them, or as in a video – rather too weak than too strong.',
  kb_karten=[
   ('kalib','Re-enact a seizure','One step, several runs, a beep at start and end. The picture shows lying (tonic-clonic, hyperkinetic) or sitting (focal seizures) – one tap switches it. The watch position is saved as your seizure posture.','lying ↔ sitting · 3 runs'),
   ('lernen','Everyday movements','Walking or brushing teeth no longer have to be measured each time. They come from standard values, from named false alarms and from “Record everyday movement” – dancing, cleaning … or your own name.','false alarms · own names'),
   ('schild','Safety first','If an everyday movement looks like a seizure, EpiEye still raises the alarm – and shows in the history and on the phone which false alarms resemble a seizure.','close to a seizure → alarm'),
  ],
  d_nr='Your data', d_h2='Your data never leaves your devices.',
  d_p='EpiEye has no accounts and no server. Measurements, the history and what the app has learned stay on your watch and phone.',
  d_liste=['No account, no cloud, no tracking','Export your data as a file whenever you want','View it on this website – the file is read only in your browser and never uploaded','Restore your learning profiles on a new watch'],
  d_datei='Open “My data”', d_datei2='Drop your export or backup · read locally in your browser · nothing is uploaded', d_bald='new',
  s_nr='Safety', s_h2='Please read before you rely on EpiEye.',
  s_liste=['EpiEye is a private, free project and <b>not a medical device</b>. It is not certified and not clinically tested.',
    'It can <b>miss seizures</b> and raise <b>false alarms</b>. Seizures with little movement (e.g. absences) are usually not detected.',
    'It only works when the watch is worn and charged and the phone or mobile network can be reached.',
    'It does <b>not replace</b> medical treatment, supervision by other people or the emergency number (112 in the EU).',
    'Do not change your medication or precautions because of this app.',
    'Talk to your neurologist about professional monitoring and whether EpiEye makes sense for you.'],
  i_nr='Install', i_h2='Watch first, phone optional.',
  i_p='EpiEye is not in Google Play. You install it yourself from the GitHub release – once, with wireless debugging.',
  i_schritte=['Download both APK files from the same <a href="%s">GitHub release</a>.' % RELEASES,
    'On the watch: Settings › About watch › Software › tap <i>Software version</i> until developer options appear.',
    'Turn on <i>ADB debugging</i> and <i>Wireless debugging</i> (watch and PC/phone on the same Wi-Fi).',
    'Install with <code>adb install</code> from a PC, or with a Wear OS installer app on your phone.',
    'Set the deep-sleep exemption: <code>adb shell dumpsys deviceidle whitelist +io.github.turgayturk.epieye</code>',
    'Install the phone app (optional) and open EpiEye on the watch.'],
  i_hinweis_h='Android warns you – that is normal',
  i_hinweis='Apps from outside Google Play trigger a few warnings when you install them on the phone: first you allow your browser to install apps, then Play Protect offers to scan the unknown app, then you confirm “Install”. Afterwards, turn the permission off again: Settings › Apps › your browser › Install unknown apps › off.',
  i_tab=[('Watch','Wear OS 3 or newer (Android 11+). Developed and tested on a Samsung Galaxy Watch Ultra 2.'),
         ('Phone (optional)','Android 11 or newer. Call detection needs Android 13+.'),
         ('Price','Free. No ads, no in-app purchases, no data collection.'),
         ('License','GNU GPL v3 – free software, without any warranty.')],
  faq_nr='FAQ', faq_h2='Questions',
  faq=[('Is EpiEye a medical device?','No. It is a private open-source project without certification or clinical testing. Certified seizure detection products exist – ask your neurologist which one suits you.'),
       ('What does it cost?','Nothing. EpiEye is free software under the GNU GPL v3 and is published only on GitHub.'),
       ('Which watches are supported?','Wear OS 3 or newer. It is developed and tested on a Samsung Galaxy Watch Ultra 2; other Wear OS watches should work but are untested.'),
       ('Where are my data stored?','Only on your watch and phone. During an alarm, your name and location are sent by SMS to your emergency contacts – nothing else leaves your devices. The phone app also asks GitHub once a day whether there is a new version (no personal data, can be switched off).'),
       ('How do I get updates?','The phone app checks GitHub once a day and shows “New version available” with an Update button – Android then asks you to confirm, and your settings are kept. The watch cannot update itself outside Google Play: the phone app shows a short guide (adb install -r, same as the first installation). Without the phone app, follow the GitHub releases or use the free app Obtainium with the address github.com/TurgayTurk/epieye.'),
       ('Which seizures can it detect?','Seizures with strong, rhythmic arm movement on the arm that wears the watch, typically tonic-clonic seizures, plus falls. Focal seizures without strong movement and absences are usually not detected.')],
  fuss_h='EpiEye', fuss_p='Free and open-source seizure alerts for Wear OS. © 2026 Turgay Türk. Licensed under the GNU GPL v3, without any warranty.',
  ds_h='Privacy on this website', ds_p='This website uses no cookies, no analytics and no external fonts. It is hosted on GitHub Pages; GitHub processes your IP address to deliver the pages (see GitHub\'s privacy statement). The community discussion is only loaded from giscus.app and GitHub when you click “Show discussion”.',
  kopie=dict(kopieren='Copy', kopiert='Copied ✓', markiert='Selected – press Ctrl+C'),
  quelle_h='Source', quelle_p='Code, releases and issues on <a href="%s">GitHub</a>.' % REPO,
 ),
 'de': dict(
  lang='de', titel='EpiEye – Anfallsalarm für Wear OS', anderes='EN', anderes_url='../', basis='../',
  beschreibung='EpiEye ist eine kostenlose Open-Source-App für Wear-OS-Uhren. Sie erkennt das rhythmische Zucken tonisch-klonischer Anfälle und Stürze und alarmiert die Menschen deiner Wahl mit deinem Standort.',
  c_nr='Community', c_h2='Wissen teilen. Gemeinsam besser erkennen.',
  c_p='Für Menschen mit Epilepsie, Angehörige und EpiEye-Nutzer: Fragen stellen, Fehlalarme und Anfälle melden, Ideen vorschlagen. Jede anonyme Messung einer echten Uhr hilft, Alltag und Anfall besser zu unterscheiden.',
  c_liste=['Lesen ohne Konto – schreiben mit einem kostenlosen GitHub-Konto (Anmeldung direkt hier).', 'Messwerte teilen: in der Handy-App Einstellungen → Über EpiEye → Messdaten exportieren → „Anonym teilen“ – ohne Namen, Kontakte und Medikamente.', 'Bisherige Werte, Studien und eigene Messungen: forschung/MESSWERTE.md im Quellcode.'],
  c_laden='Diskussion anzeigen', c_teilen='Messwerte auf GitHub teilen', c_fehler='Die Diskussion konnte nicht geladen werden. Bitte noch einmal versuchen oder auf GitHub öffnen.',
  c_privat='Beim Klick wird die Diskussion von giscus.app und GitHub geladen – diese sehen dann deine IP-Adresse. Vorher wird nichts geladen.',
  braue='Open Source · Wear OS · Kostenlos',
  h1='Anfallsalarm <em>am Handgelenk.</em>',
  lead='EpiEye achtet auf das rhythmische Zucken tonisch-klonischer Anfälle und auf Stürze. Kannst du den Countdown nicht abbrechen, schickt EpiEye deinen Standort per SMS an die Menschen deiner Wahl und ruft sie nacheinander an.',
  k_uhr='Uhr-App', k_handy='Handy-App', k_apk='APK · Beta', k_alle='Alle Versionen', k_quelle='Quellcode',
  kurzhinweis='Kein Medizinprodukt. EpiEye kann Anfälle übersehen und Fehlalarme geben. Ersetzt keine ärztliche Behandlung, keine Aufsicht und keinen Notruf.',
  uhr_e=['STÖSSE · RHYTHMUS · ZEIT','SMS + STANDORT','ANRUFE NACHEINANDER'],
  mon_nr='Live-Ansicht', mon_h2='Bewegung, jede Sekunde gemessen.',
  mon_p='EpiEye schaut, wie sich dein Handgelenk bewegt: wie stark, wie schnell und wie „spitz“. Gehen und Zähneputzen sind gleichmäßig. Ein echter Anfall ist oft schwächer, als man denkt – einzelne harte Stöße mit Pausen, die langsamer werden. Hält dieses Muster an, wird aus dem Verdacht ein Alarm.',
  mon_labels=dict(ruhig='RUHIG', verdacht='VERDACHT', alarm='ALARM · COUNTDOWN', grenze='Grenze', komma=','),
  mon_staerke='Stärke', mon_rhythmus='Rhythmus', mon_fuss='Illustration – keine echten Messwerte. Die Grenzen kommen aus einem nachgestellten Anfall (Kalibrierung) und aus dem Lernen.',
  f_nr='Funktionen', f_h2='Für die Momente, in denen du nicht selbst Hilfe rufen kannst.', f_p='Alles läuft auf der Uhr. Die Handy-App ist eine optionale Ergänzung mit besserem Empfang und großem Bildschirm für die Einstellungen.',
  karten=[
   ('welle','Anfallserkennung','Stärke, Rhythmus, harte Einzelstöße und Dauer, jede Sekunde geprüft. Abgestimmt auf nachgestellte echte Anfälle, nicht auf Schütteln. Eigene Erkenner für fokal motorische und hyperkinetische Anfälle.','Stöße · 1–3 Hz · je Anfallsart'),
   ('sturz','Sturzerkennung','Aufprall, Lage und Stille danach. Kalibriert mit deinen eigenen Stürzen aufs Bett.','Aufprall · Lage · Stille'),
   ('sms','Notruf','SMS mit Standort und Karten-Link, danach Anrufe nacheinander, bis jemand abnimmt. Zuerst übers Handy, sonst über die eSIM der Uhr.','SMS · Karte · Anrufe'),
   ('uhr','Countdown & Entwarnung','15 Sekunden Countdown zum Abbrechen von Fehlalarmen. „Mir geht\'s gut“ schickt allen Benachrichtigten eine Entwarnung.','abbrechen · Entwarnung'),
   ('lernen','Lernt deine Fehlalarme','Benenne einen Fehlalarm – Tanzen, Klatschen, Sport – und EpiEye erkennt ihn beim nächsten Mal. Sehr starke oder lange Bewegung löst immer aus.','Lernen auf dem Gerät'),
   ('pille','Medikamenten-Erinnerung','Uhrzeiten, Wochentage und Hinweise je Medikament. Bei verpasster Einnahme kann dein erster Kontakt eine SMS bekommen.','Erinnern · verpasst → SMS'),
   ('pause','Merkt, wenn sie nicht getragen wird','Pausiert beim Laden oder abgelegt und erinnert dich am Handy, die Uhr wieder anzulegen.','Tragen · Hautkontakt'),
   ('sprache','8 Sprachen','Deutsch, Englisch, Türkisch, Spanisch, Italienisch, Französisch, Slowakisch und Arabisch – jeder Kontakt bekommt die SMS in seiner Sprache.','DE EN TR ES IT FR SK AR'),
  ],
  a_nr='So funktioniert\'s', a_h2='Vom ersten Zucken bis zum ersten Anruf.', a_p='Ein typischer Alarm mit den Standard-Einstellungen.',
  schritte=[
   ('', '0 s','Verdacht','Kräftige, rhythmische Bewegung über deiner persönlichen Grenze. Der Bildschirm geht an.'),
   ('', '5 s','Alarm und Countdown','Die Bewegung hält an. Die Uhr vibriert und piept, 15 Sekunden Countdown – ein Tippen bricht ab.'),
   ('rot','20 s','Deine Kontakte werden benachrichtigt','SMS mit Name, Standort und Karten-Link. Dann Anrufe, ein Kontakt nach dem anderen – mit Lautsprecher, damit man den Raum hört.'),
   ('gruen','später','„Mir geht\'s gut“','Ein Tippen auf „Mir geht\'s gut“, und alle Benachrichtigten bekommen eine Entwarnung.'),
  ],
  sg_nr='Frühe Zeichen', sg_h2='Mehr als Bewegung.',
  sg_p='Kräftiges, rhythmisches Zucken ist das deutlichste Zeichen eines tonisch-klonischen Anfalls, aber nicht das einzige. EpiEye achtet auch auf Signale, die oft früh kommen oder einen Anfall bestätigen. Sie ergänzen die Bewegungs-Prüfung – vorhersagen kann keines davon einen Anfall.',
  sg_karten=[
   ('herz','Puls-Anstieg','Bei vielen Anfällen steigt der Puls um 30 Schläge oder mehr, oft schon in den ersten Sekunden. Ein deutlicher Anstieg bestätigt einen Verdacht – das Lernen hält diesen Alarm dann nie zurück. Bei fokalen Anfällen mit Bewusstseinsstörung kann ein plötzlicher Anstieg in Ruhe selbst einen Alarm auslösen (optional, braucht dauerhafte Pulsmessung).','+30 bpm · bestätigt · optionaler Alarm'),
   ('blitz','Plötzlicher Beginn','Anfälle beginnen meist plötzlich, Alltagsbewegungen steigern sich. EpiEye hält fest, wie ein Verdacht begann – vorerst als Information im Verlauf, weil auch Tanzen plötzlich beginnen kann.','plötzlich vs. langsam'),
   ('langsam','Rhythmus wird langsamer','Echtes Zucken wird langsamer, die Pausen werden länger. Tanzen und Klatschen behalten ihren Takt. Ein langsamer werdender Rhythmus bestätigt den Verdacht.','z. B. 4,2 → 2,9 Hz'),
   ('pause','Stille danach','Nach einem Anfall liegt der Arm oft völlig still. Folgen auf einen zurückgehaltenen Verdacht 20 s Stille, fragt die Uhr „Alles ok?“ – ohne Antwort startet der Countdown.','20 s still → „Alles ok?“'),
  ],
  kb_nr='Kalibrierung', kb_h2='Abgestimmt auf echte Anfälle, nicht auf Schütteln.',
  kb_p='Absichtliches Schütteln ist viel stärker und gleichmäßiger als ein echter Anfall – Grenzwerte daraus würden echte Anfälle übersehen. Deshalb kalibriert EpiEye mit einem nachgestellten Anfall: so liegen oder sitzen, wie Anfälle passieren, und die Bewegungen nachstellen, wie andere sie gesehen haben oder wie im Video – lieber zu schwach als zu stark.',
  kb_karten=[
   ('kalib','Anfall nachstellen','Ein Schritt, mehrere Durchläufe, Piepton bei Start und Ende. Das Bild zeigt liegend (tonisch-klonisch, hyperkinetisch) oder sitzend (fokale Anfälle) – ein Tipp wechselt die Haltung. Die Lage der Uhr wird als deine Anfall-Haltung gespeichert.','liegend ↔ sitzend · 3 Durchläufe'),
   ('lernen','Alltagsbewegungen','Gehen oder Zähneputzen muss nicht jedes Mal gemessen werden. Die Werte kommen aus Standardwerten, aus benannten Fehlalarmen und aus „Alltag aufnehmen“ – Tanzen, Putzen … oder ein eigener Name.','Fehlalarme · eigene Namen'),
   ('schild','Sicherheit zuerst','Sieht eine Alltagsbewegung wie ein Anfall aus, gibt EpiEye trotzdem Alarm – und zeigt im Verlauf und am Handy, welche Fehlalarme einem Anfall ähneln.','nah am Anfall → Alarm'),
  ],
  d_nr='Deine Daten', d_h2='Deine Daten verlassen nie deine Geräte.',
  d_p='EpiEye hat keine Konten und keinen Server. Messwerte, Verlauf und das, was die App gelernt hat, bleiben auf deiner Uhr und deinem Handy.',
  d_liste=['Kein Konto, keine Cloud, kein Tracking','Exportiere deine Daten jederzeit als Datei','Sieh sie dir auf dieser Website an – die Datei wird nur in deinem Browser gelesen und nie hochgeladen','Stelle deine Lernprofile auf einer neuen Uhr wieder her'],
  d_datei='„Meine Daten“ öffnen', d_datei2='Export oder Sicherung ablegen · wird nur im Browser gelesen · nichts wird hochgeladen', d_bald='neu',
  s_nr='Sicherheit', s_h2='Bitte lies das, bevor du dich auf EpiEye verlässt.',
  s_liste=['EpiEye ist ein privates, kostenloses Projekt und <b>kein Medizinprodukt</b>. Es ist nicht zertifiziert und nicht klinisch geprüft.',
    'Die App kann <b>Anfälle übersehen</b> und <b>Fehlalarme</b> auslösen. Anfälle mit wenig Bewegung (z. B. Absencen) erkennt sie meist nicht.',
    'Sie funktioniert nur, wenn die Uhr getragen wird, geladen ist und Handy oder Mobilfunk erreichbar sind.',
    'Sie <b>ersetzt nicht</b> ärztliche Behandlung, Aufsicht durch andere Menschen oder den Notruf (in der EU 112).',
    'Ändere deine Medikamente oder Vorsichtsmaßnahmen nicht wegen dieser App.',
    'Sprich mit deiner Neurologin oder deinem Neurologen über professionelle Überwachung und darüber, ob EpiEye für dich sinnvoll ist.'],
  i_nr='Installation', i_h2='Zuerst die Uhr, das Handy ist optional.',
  i_p='EpiEye ist nicht in Google Play. Du installierst es selbst aus dem GitHub-Release – einmalig, per kabellosem Debugging.',
  i_schritte=['Beide APK-Dateien aus demselben <a href="%s">GitHub-Release</a> herunterladen.' % RELEASES,
    'Auf der Uhr: Einstellungen › Uhr-Info › Software › <i>Softwareversion</i> mehrmals antippen, bis die Entwickleroptionen erscheinen.',
    '<i>ADB-Debugging</i> und <i>Kabelloses Debugging</i> einschalten (Uhr und PC/Handy im selben WLAN).',
    'Mit <code>adb install</code> vom PC installieren oder mit einer Installer-App für Wear OS am Handy.',
    'Tiefschlaf-Ausnahme setzen: <code>adb shell dumpsys deviceidle whitelist +io.github.turgayturk.epieye</code>',
    'Handy-App installieren (optional) und EpiEye auf der Uhr öffnen.'],
  i_hinweis_h='Android warnt – das ist normal',
  i_hinweis='Apps außerhalb von Google Play lösen beim Installieren am Handy ein paar Hinweise aus: Zuerst erlaubst du deinem Browser, Apps zu installieren, dann bietet Play Protect an, die unbekannte App zu scannen, dann bestätigst du „Installieren“. Danach die Erlaubnis wieder ausschalten: Einstellungen › Apps › dein Browser › Unbekannte Apps installieren › aus.',
  i_tab=[('Uhr','Wear OS 3 oder neuer (Android 11+). Entwickelt und getestet auf der Samsung Galaxy Watch Ultra 2.'),
         ('Handy (optional)','Android 11 oder neuer. Die Anruf-Erkennung braucht Android 13+.'),
         ('Preis','Kostenlos. Keine Werbung, keine In-App-Käufe, keine Datensammlung.'),
         ('Lizenz','GNU GPL v3 – freie Software, ohne jede Gewährleistung.')],
  faq_nr='FAQ', faq_h2='Fragen',
  faq=[('Ist EpiEye ein Medizinprodukt?','Nein. Es ist ein privates Open-Source-Projekt ohne Zertifizierung und ohne klinische Prüfung. Es gibt zertifizierte Produkte zur Anfallserkennung – frag deine Neurologin oder deinen Neurologen, welches zu dir passt.'),
       ('Was kostet EpiEye?','Nichts. EpiEye ist freie Software unter der GNU GPL v3 und wird nur auf GitHub veröffentlicht.'),
       ('Welche Uhren werden unterstützt?','Wear OS 3 oder neuer. Entwickelt und getestet auf der Samsung Galaxy Watch Ultra 2; andere Wear-OS-Uhren sollten funktionieren, sind aber ungetestet.'),
       ('Wo werden meine Daten gespeichert?','Nur auf deiner Uhr und deinem Handy. Bei einem Alarm gehen dein Name und dein Standort per SMS an deine Notfallkontakte – sonst verlässt nichts deine Geräte. Die Handy-App fragt außerdem einmal am Tag bei GitHub nach einer neuen Version (ohne persönliche Daten, abschaltbar).'),
       ('Wie bekomme ich Updates?','Die Handy-App prüft einmal am Tag bei GitHub und zeigt „Neue Version verfügbar“ mit dem Knopf „Aktualisieren“ – Android fragt dann zur Bestätigung, deine Einstellungen bleiben erhalten. Die Uhr kann sich außerhalb von Google Play nicht selbst aktualisieren: Die Handy-App zeigt dafür eine kurze Anleitung (adb install -r, wie bei der ersten Installation). Ohne Handy-App: den GitHub-Releases folgen oder die kostenlose App Obtainium mit der Adresse github.com/TurgayTurk/epieye nutzen.'),
       ('Welche Anfälle erkennt EpiEye?','Anfälle mit kräftiger, rhythmischer Bewegung des Arms, an dem die Uhr sitzt – typischerweise tonisch-klonische Anfälle –, dazu Stürze. Fokale Anfälle ohne starke Bewegung und Absencen erkennt die App meist nicht.')],
  fuss_h='EpiEye', fuss_p='Freier, quelloffener Anfallsalarm für Wear OS. © 2026 Turgay Türk. Lizenz GNU GPL v3, ohne jede Gewährleistung.',
  ds_h='Datenschutz auf dieser Website', ds_p='Diese Website verwendet keine Cookies, keine Statistik und keine externen Schriften. Sie liegt auf GitHub Pages; GitHub verarbeitet deine IP-Adresse, um die Seiten auszuliefern (siehe Datenschutzerklärung von GitHub). Die Community-Diskussion wird erst beim Klick auf „Diskussion anzeigen“ von giscus.app und GitHub geladen.',
  kopie=dict(kopieren='Kopieren', kopiert='Kopiert ✓', markiert='Markiert – Strg+C drücken'),
  quelle_h='Quellcode', quelle_p='Code, Releases und Fehlermeldungen auf <a href="%s">GitHub</a>.' % REPO,
 ),
}

# ---------- Seiten ----------
# (Schlüssel, Ordner, Menü-Name) – „start“ ist die Startseite, das Logo führt dorthin
SEITEN = {
 'en': [('start', '', 'Home'), ('funktionen', 'features/', 'Features'), ('installation', 'install/', 'Install'),
        ('daten', 'daten/', 'My data'), ('community', 'community/', 'Community'), ('sicherheit', 'safety/', 'Safety & FAQ')],
 'de': [('start', '', 'Start'), ('funktionen', 'funktionen/', 'Funktionen'), ('installation', 'installation/', 'Installation'),
        ('daten', 'daten/', 'Meine Daten'), ('community', 'community/', 'Community'), ('sicherheit', 'sicherheit/', 'Sicherheit & FAQ')],
}
SPRACH_ORDNER = {'en': '', 'de': 'de/'}
META = {
 'en': dict(
  funktionen=('Features – EpiEye', 'What EpiEye detects and how: jerking, falls, early signs, heart rate, learning from false alarms, calibration.'),
  installation=('Install – EpiEye', 'Install EpiEye on a Wear OS watch and an Android phone, step by step.'),
  community=('Community – EpiEye', 'Discuss EpiEye, share anonymous measurements and see the values and studies behind the detection.'),
  sicherheit=('Safety & FAQ – EpiEye', 'Read before you rely on EpiEye: limits, privacy and frequently asked questions.'),
  u_nr='Overview', u_h2='Everything in one place.', u_p='Pick what you need.',
  kacheln=[('funktionen', 'welle', 'Features', 'Jerking, falls, early signs, heart rate, learning and calibration – how EpiEye decides.'),
           ('installation', 'uhr', 'Install', 'Watch first, phone optional. Step by step, without a PC for updates.'),
           ('daten', 'kalib', 'My data', 'Open your export in the browser: alarms, curves, learning library – nothing is uploaded.'),
           ('community', 'sprache', 'Community', 'Ask, discuss, share anonymous measurements – and see the values behind the detection.'),
           ('sicherheit', 'schild', 'Safety & FAQ', 'Limits of EpiEye, privacy and answers to common questions.')],
  fo_nr='Research', fo_h2='Values, studies and own measurements.',
  fo_p='Every number EpiEye uses, where it comes from: [M] measured, [S] study, [G] estimated. Kept in the source code and updated before each change. (Currently in German.)',
  fo_quelle='Source: forschung/MESSWERTE.md',
 ),
 'de': dict(
  funktionen=('Funktionen – EpiEye', 'Was EpiEye erkennt und wie: Zucken, Stürze, frühe Zeichen, Puls, Lernen aus Fehlalarmen, Kalibrierung.'),
  installation=('Installation – EpiEye', 'EpiEye auf einer Wear-OS-Uhr und einem Android-Handy installieren, Schritt für Schritt.'),
  community=('Community – EpiEye', 'Über EpiEye diskutieren, anonyme Messwerte teilen und die Werte und Studien hinter der Erkennung sehen.'),
  sicherheit=('Sicherheit & FAQ – EpiEye', 'Bitte lesen, bevor du dich auf EpiEye verlässt: Grenzen, Datenschutz und häufige Fragen.'),
  u_nr='Überblick', u_h2='Alles an einem Ort.', u_p='Wähle, was du brauchst.',
  kacheln=[('funktionen', 'welle', 'Funktionen', 'Zucken, Stürze, frühe Zeichen, Puls, Lernen und Kalibrierung – wie EpiEye entscheidet.'),
           ('installation', 'uhr', 'Installation', 'Zuerst die Uhr, das Handy ist optional. Schritt für Schritt, Updates ohne PC.'),
           ('daten', 'kalib', 'Meine Daten', 'Deinen Export im Browser ansehen: Alarme, Kurven, Lern-Bibliothek – nichts wird hochgeladen.'),
           ('community', 'sprache', 'Community', 'Fragen, diskutieren, Messwerte anonym teilen – und die Werte hinter der Erkennung sehen.'),
           ('sicherheit', 'schild', 'Sicherheit & FAQ', 'Grenzen von EpiEye, Datenschutz und Antworten auf häufige Fragen.')],
  fo_nr='Forschung', fo_h2='Werte, Studien und eigene Messungen.',
  fo_p='Jede Zahl, die EpiEye verwendet, mit ihrer Herkunft: [M] gemessen, [S] Studie, [G] geschätzt. Liegt im Quellcode und wird vor jeder Änderung nachgetragen.',
  fo_quelle='Quelle: forschung/MESSWERTE.md',
 ),
}
MESSWERTE = os.path.join(HIER, '..', '..', 'AndroidStudioProjects', 'EpiWatch', 'forschung', 'MESSWERTE.md')

def ordner(sprache, schluessel):
    return SPRACH_ORDNER[sprache] + dict((k, o) for k, o, _ in SEITEN[sprache])[schluessel]

def zur_wurzel(sprache, schluessel):
    """Relativer Weg von dieser Seite zur Website-Wurzel."""
    return '../' * ordner(sprache, schluessel).count('/')

def link(sprache, von, nach):
    return zur_wurzel(sprache, von) + ordner(sprache, nach)

def md_html(text):
    """Kleines Markdown → HTML für MESSWERTE.md (Überschriften, Tabellen, Listen, Zitate, fett, Code, Links)."""
    def inline(x):
        x = html.escape(x, quote=False)
        x = re.sub(r'`([^`]+)`', r'<code>\1</code>', x)
        x = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', x)
        x = re.sub(r'(https?://[^\s)<]+)', r'<a href="\1">\1</a>', x)
        return x
    aus, zeilen, i = [], text.splitlines(), 0
    while i < len(zeilen):
        z = zeilen[i]
        if not z.strip() or z.strip() == '---': i += 1; continue
        m = re.match(r'(#{1,4}) (.*)', z)
        if m:
            n = min(len(m.group(1)) + 1, 5)
            if len(m.group(1)) > 1: aus.append(f'<h{n}>{inline(m.group(2))}</h{n}>')
            i += 1; continue
        if z.startswith('|'):
            rows = []
            while i < len(zeilen) and zeilen[i].startswith('|'):
                zellen = [c.strip() for c in zeilen[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in zellen): rows.append(zellen)
                i += 1
            kopf = ''.join(f'<th>{inline(c)}</th>' for c in rows[0])
            koerper = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r_) + '</tr>' for r_ in rows[1:])
            aus.append(f'<div class="tabelle-wrap"><table class="tabelle"><thead><tr>{kopf}</tr></thead><tbody>{koerper}</tbody></table></div>')
            continue
        if z.startswith('- '):
            punkte = []
            while i < len(zeilen) and (zeilen[i].startswith('- ') or (zeilen[i].startswith('  ') and punkte)):
                if zeilen[i].startswith('- '): punkte.append(zeilen[i][2:])
                else: punkte[-1] += ' ' + zeilen[i].strip()
                i += 1
            aus.append('<ul>' + ''.join(f'<li>{inline(p)}</li>' for p in punkte) + '</ul>')
            continue
        if z.startswith('>'):
            teile = []
            while i < len(zeilen) and zeilen[i].startswith('>'):
                teile.append(zeilen[i].lstrip('> ').strip()); i += 1
            aus.append(f'<blockquote>{inline(" ".join(teile))}</blockquote>')
            continue
        teile = []
        while i < len(zeilen) and zeilen[i].strip() and not re.match(r'(#|\||- |>|---)', zeilen[i]):
            teile.append(zeilen[i].strip()); i += 1
        aus.append(f'<p>{inline(" ".join(teile))}</p>')
    return '\n'.join(aus)

def kopf_html(sprache, seite_key, b):
    """Kopfzeile für alle Seiten: Logo → Start, Menü, Sprachwechsel auf dieselbe Seite."""
    aktiv = ' class="aktiv" aria-current="page"'
    nav = ''.join(f'<a href="{link(sprache, seite_key, k)}"{aktiv if k == seite_key else ""}>{e(n)}</a>'
                  for k, _, n in SEITEN[sprache] if k != 'start')
    andere = 'de' if sprache == 'en' else 'en'
    anders_url = zur_wurzel(sprache, seite_key) + ordner(andere, seite_key)
    return f"""<header class="kopf"><div class="wrap">
  <a class="marke" href="{link(sprache, seite_key, 'start')}"><img src="{b}assets/icon-192.png" alt=""><span>Epi<b>Eye</b></span></a>
  <nav class="nav" aria-label="Main">{nav}</nav>
  <a class="sprache" href="{anders_url or './'}" lang="{andere}">{andere.upper()}</a>
</div></header>"""

def e(s):
    return html.escape(s, quote=True)

def extern_neues_fenster(h):
    """Links zu fremden Seiten (GitHub …) in neuem Tab öffnen – Downloads (.apk) nicht, die laden direkt."""
    return re.sub(r'<a ([^>]*?)href="(https?://[^"]+)"',
                  lambda m: m.group(0) if m.group(2).endswith('.apk') or 'target=' in m.group(1)
                  else f'<a {m.group(1)}href="{m.group(2)}" target="_blank" rel="noopener"', h)


# ---------- Seite „Meine Daten“ (/daten/, /de/daten/) – liest Export/Sicherung nur im Browser ----------
DATEN = {
 'en': dict(
  titel='My data – EpiEye', h1='My data', beschreibung='View your EpiEye export or backup – read only in your browser, never uploaded.',
  lead='Open the file from the phone app (Settings › About EpiEye): <b>“Export measurement data”</b> (ZIP – alarms, curves, learning, settings) or <b>“Save as file”</b> (backup – settings and learning).',
  privat='The file is read only in this browser. Nothing is uploaded, nothing is stored – close the tab and it is gone.',
  ablage='Drop your file here', ablage2='or tap to choose · .zip or .json', zurueck='‹ Back to EpiEye',
  js=dict(locale='en-GB', komma='.', liest='Reading …', gelesen='Read: {0}', fehler='Could not read the file: {0}',
    keinZip='not a ZIP file', keineDatei='not an EpiEye export or backup', browserAlt='this browser cannot unpack ZIP files – please use a current Chrome, Edge, Firefox or Safari',
    leer='The file contains no data to show.', uebersicht='Overview', zeitraum='period', alarme='alarms', verdachtOhne='suspicions without alarm',
    stuerze='falls', notrufe='emergency calls', fehlalarme='false alarms (cancelled or named)', jeTag='Per day',
    alarm='Alarm', sturz='Fall', verdacht='Suspicion', ereignisse='Events', keineEreignisse='No events in the history.',
    ereignisseHinweis='Tap an event to see strength and rhythm from 30 s before to 60 s after.',
    ereignisseHinweisOhne='Tap an event to see its measurements.',
    notruf='emergency call', abgebrochen='cancelled', sms='{0} SMS ✓', angenommen='answered ✓', entwarnung='all clear', benannt='named: {0}',
    dochAnfall='It was a seizure', unbenannt='not named yet', messKurz='strength {0} · {1} Hz · {2} s', aufprallKurz='impact {0} g', aufprall='Impact {0} g (threshold {1} g)',
    staerke='Strength (average of 5 s)', staerkeKurz='Strength', rhythmus='Rhythm', grenze='threshold', zuckGrenze='jerks from', hzAb='rhythm from',
    legStaerke='strength', legSpitzen='strongest jolt per second', keineKurve='No measurements stored for this event.',
    bibliothek='Learning library', bibliothekHinweis='Examples the watch compares a suspicion with. Everyday movements close to a seizure (⚠) never hold an alarm back. Heart rate is only known for examples measured with a known resting heart rate (continuous measuring or during a suspicion) – recordings and re-enactments have none; pre-installed examples carry study-based or estimated values. Irregularity: how much the strongest jolt varies from second to second (re-enacted seizures 0.43–1.04, clapping/walking/brushing below 0.40); from 0.42 learning never holds an alarm back. Watch position: direction of gravity in the watch (−100…100).',
    aktivitaet='Activity', beispiele='Examples', spitzigkeit='Peakiness', unregel='Irregularity', uhrlage='Watch position x / y / z', muster='What separates everyday movement from a seizure?', musterHinweis='For every everyday activity with at least 3 examples, and for each of the 12 values: how many examples lie outside the range of the other side (100 % = no overlap at all). The values that separate best are listed. Seizure examples are re-enactments until real seizures are reported; heart rate only counts from real measurements. Activities that hardly separate keep raising an alarm – that is intended.', mGesamt='{0} named false alarms · {1} seizure examples', mFehl='{0} false alarms', mTrennt='Separates best (activity ↔ seizure)', mErgebnis='Result', mKlar='clearly separable', mMeist='mostly separable', mKaum='hardly separable – stays an alarm', mZuWenig='too few examples (from 3)', wertNamen=['Strength', 'Peak', 'Rhythm', 'Rhythm spread', 'Steps/s', 'Orientation change', 'Position z', 'Heart rate above rest', 'Peakiness', 'Position x', 'Position y', 'Irregularity'], puls='Heart rate above rest', mitPuls='{0} with heart rate', anfallAehnlich='Similarity to seizure', istAnfall='seizure example',
    nahAnfall='{0} close to a seizure', anfall='Seizure', qF='false alarm', qK='recorded', qN='added later', qS='pre-installed',
    einstellungen='Settings', einstHinweis='Read-only view. Change settings in the app.', kontakte='Emergency contacts', medikamente='Medication',
    werte='Detection and alarm', kalibrierung='Last seizure calibration', keine='none', taeglich='daily',
    tageKurz=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], hinweise=['','fasting','with food','after food'],
    arten={'tk':'tonic-clonic','fm':'focal motor','fb':'focal impaired awareness','hk':'hyperkinetic','at':'atonic/tonic','ab':'absence','my':'myoclonic'},
    an='on', aus='off', kalibriert='calibrated', standard='default',
    wName='Name in SMS', wArten='Seizure types', wErkennung='Main rule', wErkennungText='strength from {0} · {1}–{2} Hz · alarm after {3} s',
    wZucken='Jerk detection', wZuckenText='from {0} · {1}–{2} Hz · peakiness from {3}', wCountdown='Countdown', wKlingeln='Ring time',
    wAlle='Notify', wAlleJa='all contacts', wAlleNein='until someone answers', wUeberHandy='Emergency call via phone', wSchritte='Steps as filter',
    wLernen='Learn from examples', wSturz='Fall detection', wSturzText='from {0} g · {1}', wPuls='Measure heart rate continuously'),
 ),
 'de': dict(
  titel='Meine Daten – EpiEye', h1='Meine Daten', beschreibung='Deinen EpiEye-Export oder deine Sicherung ansehen – wird nur im Browser gelesen, nie hochgeladen.',
  lead='Öffne die Datei aus der Handy-App (Einstellungen › Über EpiEye): <b>„Messdaten exportieren“</b> (ZIP – Alarme, Kurven, Lernen, Einstellungen) oder <b>„Als Datei sichern“</b> (Sicherung – Einstellungen und Lernen).',
  privat='Die Datei wird nur in diesem Browser gelesen. Nichts wird hochgeladen, nichts gespeichert – Tab schließen, und sie ist weg.',
  ablage='Datei hier ablegen', ablage2='oder antippen und auswählen · .zip oder .json', zurueck='‹ Zurück zu EpiEye',
  js=dict(locale='de-DE', komma=',', liest='Lese …', gelesen='Gelesen: {0}', fehler='Datei nicht lesbar: {0}',
    keinZip='keine ZIP-Datei', keineDatei='kein EpiEye-Export und keine Sicherung', browserAlt='dieser Browser kann keine ZIP-Dateien entpacken – bitte einen aktuellen Chrome, Edge, Firefox oder Safari nutzen',
    leer='Die Datei enthält nichts zum Anzeigen.', uebersicht='Übersicht', zeitraum='Zeitraum', alarme='Alarme', verdachtOhne='Verdacht ohne Alarm',
    stuerze='Stürze', notrufe='Notrufe', fehlalarme='Fehlalarme (abgebrochen oder benannt)', jeTag='Je Tag',
    alarm='Alarm', sturz='Sturz', verdacht='Verdacht', ereignisse='Ereignisse', keineEreignisse='Keine Ereignisse im Verlauf.',
    ereignisseHinweis='Antippen zeigt Stärke und Rhythmus von 30 s davor bis 60 s danach.',
    ereignisseHinweisOhne='Antippen zeigt die Messwerte.',
    notruf='Notruf', abgebrochen='abgebrochen', sms='{0} SMS ✓', angenommen='angenommen ✓', entwarnung='Entwarnung', benannt='benannt: {0}',
    dochAnfall='Doch ein Anfall', unbenannt='noch nicht benannt', messKurz='Stärke {0} · {1} Hz · {2} s', aufprallKurz='Aufprall {0} g', aufprall='Aufprall {0} g (Grenze {1} g)',
    staerke='Stärke (Ø 5 s)', staerkeKurz='Stärke', rhythmus='Rhythmus', grenze='Grenze', zuckGrenze='Zucken ab', hzAb='Rhythmus ab',
    legStaerke='Stärke', legSpitzen='stärkster Stoß je Sekunde', keineKurve='Für dieses Ereignis sind keine Messwerte gespeichert.',
    bibliothek='Lern-Bibliothek', bibliothekHinweis='Beispiele, mit denen die Uhr einen Verdacht vergleicht. Alltagsbewegungen nah an einem Anfall (⚠) halten einen Alarm nie zurück. Einen Puls haben nur Beispiele, die mit bekanntem Ruhepuls gemessen wurden (dauerhafte Pulsmessung oder während eines Verdachts) – Aufnahmen und Nachstellungen haben keinen; vorinstallierte Beispiele tragen Studien- bzw. Schätzwerte. Unregelmäßigkeit: wie stark der stärkste Stoß von Sekunde zu Sekunde schwankt (nachgestellte Anfälle 0,43–1,04, Klatschen/Gehen/Putzen unter 0,40); ab 0,42 hält Lernen nie zurück. Uhrlage: Richtung der Schwerkraft in der Uhr (−100…100).',
    aktivitaet='Aktivität', beispiele='Beispiele', spitzigkeit='Spitzigkeit', unregel='Unregelmäßigkeit', uhrlage='Uhrlage x / y / z', muster='Was trennt Alltag vom Anfall?', musterHinweis='Für jede Alltags-Aktivität mit mindestens 3 Beispielen und jeden der 12 Werte: wie viele Beispiele außerhalb des Bereichs der anderen Seite liegen (100 % = überhaupt keine Überschneidung). Gezeigt werden die Werte, die am besten trennen. Anfall-Beispiele sind Nachstellungen, bis echte Anfälle gemeldet werden; Puls zählt nur aus echten Messungen. Aktivitäten, die sich kaum trennen lassen, lösen weiter Alarm aus – das ist gewollt.', mGesamt='{0} benannte Fehlalarme · {1} Anfall-Beispiele', mFehl='{0} Fehlalarme', mTrennt='Trennt am besten (Aktivität ↔ Anfall)', mErgebnis='Ergebnis', mKlar='klar trennbar', mMeist='meist trennbar', mKaum='kaum trennbar – bleibt Alarm', mZuWenig='zu wenige Beispiele (ab 3)', wertNamen=['Stärke', 'Max', 'Rhythmus', 'Rhythmus-Streuung', 'Schritte/s', 'Lage-Streuung', 'Lage z', 'Puls über Ruhe', 'Spitzigkeit', 'Lage x', 'Lage y', 'Unregelmäßigkeit'], puls='Puls über Ruhe', mitPuls='{0} mit Puls', anfallAehnlich='Anfall-Ähnlichkeit', istAnfall='Anfall-Beispiel',
    nahAnfall='{0} nah am Anfall', anfall='Anfall', qF='Fehlalarm', qK='aufgenommen', qN='nachgetragen', qS='vorinstalliert',
    einstellungen='Einstellungen', einstHinweis='Nur zum Ansehen. Ändern geht in der App.', kontakte='Notfallkontakte', medikamente='Medikamente',
    werte='Erkennung und Alarm', kalibrierung='Letzte Anfall-Kalibrierung', keine='keine', taeglich='täglich',
    tageKurz=['Mo','Di','Mi','Do','Fr','Sa','So'], hinweise=['','nüchtern','zum Essen','nach dem Essen'],
    arten={'tk':'tonisch-klonisch','fm':'fokal motorisch','fb':'fokal mit Bewusstseinsstörung','hk':'hyperkinetisch','at':'atonisch/tonisch','ab':'Absence','my':'myoklonisch'},
    an='an', aus='aus', kalibriert='kalibriert', standard='Standard',
    wName='Name in der SMS', wArten='Anfallsarten', wErkennung='Hauptregel', wErkennungText='Stärke ab {0} · {1}–{2} Hz · Alarm nach {3} s',
    wZucken='Zuck-Erkennung', wZuckenText='ab {0} · {1}–{2} Hz · Spitzigkeit ab {3}', wCountdown='Countdown', wKlingeln='Klingeldauer',
    wAlle='Benachrichtigen', wAlleJa='alle Kontakte', wAlleNein='bis jemand abnimmt', wUeberHandy='Notruf über das Handy', wSchritte='Schritte als Filter',
    wLernen='Aus Beispielen lernen', wSturz='Sturzerkennung', wSturzText='ab {0} g · {1}', wPuls='Puls dauerhaft messen'),
 ),
}

def seite_daten(sprache):
    t = DATEN[sprache]
    b = zur_wurzel(sprache, 'daten')
    js = e(json.dumps(t['js'], ensure_ascii=False))
    return f"""<!doctype html>
<html lang="{sprache}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(t['titel'])}</title>
<meta name="description" content="{e(t['beschreibung'])}">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#0a0816">
<link rel="icon" href="{b}assets/favicon.png">
<link rel="stylesheet" href="{b}stil.css">
</head>
<body data-daten="{js}">
{kopf_html(sprache, 'daten', b)}
<main class="daten-seite"><div class="wrap">
  <div class="abschnitt-kopf"><div class="nr">EpiEye</div><h1>{e(t['h1'])}</h1><p>{t['lead']}</p></div>
  <p class="privat">🔒 {e(t['privat'])}</p>
  <label id="ablage" class="datei ablage"><input id="datei" type="file" accept=".zip,.json,application/zip,application/json" hidden>
    <b>{e(t['ablage'])}</b>{e(t['ablage2'])}</label>
  <p id="meldung" class="meldung" role="status"></p>
  <div id="ausgabe"></div>
</div></main>
<script src="{b}daten.js" defer></script>
<script src="{b}effekte.js" defer></script>
</body>
</html>
"""

def seite(t, sprache, seite_key):
    """Eine Seite der Website. Texte aus TEXTE[sprache], Seiten-Texte aus META[sprache]."""
    b = zur_wurzel(sprache, seite_key)
    m = META[sprache]
    karten = ''.join(
        f'<article class="karte reveal"><div class="symbol">{sym(s)}</div><h3>{e(h)}</h3><p>{e(p)}</p><div class="daten">{e(d)}</div></article>'
        for s, h, p, d in t['karten'])
    def kartenHtml(liste):
        return ''.join(
            f'<article class="karte reveal"><div class="symbol">{sym(s)}</div><h3>{e(h)}</h3><p>{e(p)}</p><div class="daten">{e(d)}</div></article>'
            for s, h, p, d in liste)
    sg_karten = kartenHtml(t['sg_karten'])
    kb_karten = kartenHtml(t['kb_karten'])
    schritte = ''.join(
        f'<div class="schritt {k} reveal"><time>{e(z)}</time><h3>{e(h)}</h3><p>{e(p)}</p></div>' for k, z, h, p in t['schritte'])
    dliste = ''.join(f'<li>{e(x)}</li>' for x in t['d_liste'])
    sliste = ''.join(f'<li>{x}</li>' for x in t['s_liste'])
    inst = ''.join(f'<li>{x}</li>' for x in t['i_schritte'])
    tab = ''.join(f'<tr><td>{e(a)}</td><td>{e(b_)}</td></tr>' for a, b_ in t['i_tab'])
    faq = ''.join(f'<details class="reveal"><summary>{e(f)}</summary><p>{e(a)}</p></details>' for f, a in t['faq'])
    labels = e(__import__('json').dumps(t['mon_labels'], ensure_ascii=False))
    kopie = e(__import__('json').dumps(t['kopie'], ensure_ascii=False))
    ue = t['uhr_e']
    teile = {}
    teile['hero'] = f'''<section class="hero"><div class="wrap">
  <div>
    <div class="augenbraue">{e(t['braue'])}</div>
    <h1>{t['h1']}</h1>
    <p class="lead">{e(t['lead'])}</p>
    <div class="knoepfe">
      <a class="knopf haupt" href="{APK_UHR}">{e(t['k_uhr'])} <small>· {e(t['k_apk'])}</small></a>
      <a class="knopf haupt" href="{APK_HANDY}">{e(t['k_handy'])} <small>· {e(t['k_apk'])}</small></a>
      <a class="knopf" href="{REPO}">{e(t['k_quelle'])}</a>
      <a class="knopf" href="{RELEASES}">{e(t['k_alle'])}</a>
    </div>
    <p class="hinweis-kurz">⚠ {e(t['kurzhinweis'])}</p>
  </div>
  <div class="uhr" aria-hidden="true">
    <div class="puls"></div><div class="puls b"></div>
    <div class="ring"></div>
    <div class="glas"><img src="{b}assets/auge.png" alt=""></div>
    <span class="etikett e1">{e(ue[0])}</span><span class="etikett e2">{e(ue[1])}</span><span class="etikett e3">{e(ue[2])}</span>
  </div>
</div></section>
'''
    teile['monitor'] = f'''<section id="monitor"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(t['mon_nr'])}</div><h2>{e(t['mon_h2'])}</h2><p>{e(t['mon_p'])}</p></div>
  <div class="monitor reveal" data-labels="{labels}">
    <div class="monitor-kopf">
      <span class="zustand"><i></i><span>{e(t['mon_labels']['ruhig'])}</span></span>
      <span class="werte"><span>{e(t['mon_staerke'])} <b data-w="staerke">1{t['mon_labels']['komma']}5</b></span><span>{e(t['mon_rhythmus'])} <b data-w="hz">–</b> Hz</span></span>
    </div>
    <canvas id="signal" role="img" aria-label="{e(t['mon_fuss'])}"></canvas>
    <div class="monitor-fuss">{e(t['mon_fuss'])}</div>
  </div>
</div></section>
'''
    teile['funktionen'] = f'''<section id="funktionen"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(t['f_nr'])}</div><h2>{e(t['f_h2'])}</h2><p>{e(t['f_p'])}</p></div>
  <div class="raster">{karten}</div>
</div></section>
'''
    teile['ablauf'] = f'''<section id="ablauf"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(t['a_nr'])}</div><h2>{e(t['a_h2'])}</h2><p>{e(t['a_p'])}</p></div>
  <div class="ablauf">{schritte}</div>
</div></section>
'''
    teile['signale'] = f'''<section id="signale"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(t['sg_nr'])}</div><h2>{e(t['sg_h2'])}</h2><p>{e(t['sg_p'])}</p></div>
  <div class="raster">{sg_karten}</div>
</div></section>
'''
    teile['kalibrierung'] = f'''<section id="kalibrierung"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(t['kb_nr'])}</div><h2>{e(t['kb_h2'])}</h2><p>{e(t['kb_p'])}</p></div>
  <div class="raster">{kb_karten}</div>
</div></section>
'''
    teile['daten'] = f'''<section id="daten"><div class="wrap">
  <div class="band reveal">
    <div><div class="abschnitt-kopf" style="margin:0"><div class="nr">{e(t['d_nr'])}</div><h2>{e(t['d_h2'])}</h2><p>{e(t['d_p'])}</p></div><ul>{dliste}</ul></div>
    <a class="datei" href="{link(sprache, seite_key, 'daten')}"><span class="etikett-bald">{e(t['d_bald'])}</span><b>{e(t['d_datei'])}</b>{e(t['d_datei2'])}</a>
  </div>
</div></section>
'''
    teile['community'] = f'''<section id="community"><div class="wrap">
  <div class="band reveal">
    <div><div class="abschnitt-kopf" style="margin:0"><div class="nr">{e(t['c_nr'])}</div><h2>{e(t['c_h2'])}</h2><p>{e(t['c_p'])}</p></div>
      <ul>{''.join(f'<li>{e(x)}</li>' for x in t['c_liste'])}</ul></div>
    <div class="community-knoepfe">
      <button class="knopf haupt" id="community-laden" type="button" data-fehler="{e(t['c_fehler'])}">{e(t['c_laden'])}</button>
      <a class="knopf" href="{REPO}/discussions">{e(t['c_teilen'])}</a>
      <p class="hinweis-kurz">🔒 {e(t['c_privat'])}</p>
    </div>
  </div>
  <div id="community-giscus" class="community-giscus"></div>
</div></section>
'''
    teile['sicherheit'] = f'''<section id="sicherheit"><div class="wrap">
  <div class="sicher reveal">
    <div class="abschnitt-kopf"><div class="nr" style="color:var(--warn)">{e(t['s_nr'])}</div><h2>{e(t['s_h2'])}</h2></div>
    <ul>{sliste}</ul>
  </div>
</div></section>
'''
    teile['installation'] = f'''<section id="installation"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(t['i_nr'])}</div><h2>{e(t['i_h2'])}</h2><p>{e(t['i_p'])}</p></div>
  <div class="zwei reveal">
    <div><ol class="install">{inst}</ol>
      <div class="install-hinweis"><b>{e(t['i_hinweis_h'])}</b><p>{e(t['i_hinweis'])}</p></div></div>
    <div><table class="tabelle">{tab}</table></div>
  </div>
</div></section>
'''
    teile['faq'] = f'''<section id="faq"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(t['faq_nr'])}</div><h2>{e(t['faq_h2'])}</h2></div>
  {faq}
</div></section>
'''
    kacheln = ''.join(
        f'<a class="karte kachel reveal" href="{link(sprache, seite_key, k)}"><div class="symbol">{sym(sy)}</div><h3>{e(h)}</h3><p>{e(p)}</p><div class="daten">→</div></a>'
        for k, sy, h, p in m['kacheln'])
    teile['ueberblick'] = f'''<section id="ueberblick"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(m['u_nr'])}</div><h2>{e(m['u_h2'])}</h2><p>{e(m['u_p'])}</p></div>
  <div class="raster">{kacheln}</div>
</div></section>
'''
    forschung = ''
    if seite_key == 'community':
        try:
            text = open(MESSWERTE, encoding='utf-8').read()
            forschung = md_html(text.split('\n', 1)[1] if text.startswith('# ') else text)
        except OSError:
            forschung = ''
    teile['forschung'] = f'''<section id="forschung"><div class="wrap">
  <div class="abschnitt-kopf reveal"><div class="nr">{e(m['fo_nr'])}</div><h2>{e(m['fo_h2'])}</h2><p>{e(m['fo_p'])}</p></div>
  <div class="forschung">{forschung}<p class="quelle"><a href="{REPO}/blob/main/forschung/MESSWERTE.md">{e(m['fo_quelle'])}</a></p></div>
</div></section>
'''
    aufbau = dict(
        start=['hero', 'monitor', 'ueberblick'],
        funktionen=['funktionen', 'ablauf', 'signale', 'kalibrierung'],
        installation=['installation'],
        community=['community', 'forschung'],
        sicherheit=['sicherheit', 'daten', 'faq'],
    )[seite_key]
    inhalt = ''.join(teile[x] for x in aufbau)
    titel, beschreibung = (t['titel'], t['beschreibung']) if seite_key == 'start' else m[seite_key]
    skripte = (f'<script src="{b}signal.js" defer></script>\n' if seite_key == 'start' else '') + \
        f'<script src="{b}effekte.js" defer></script>\n' + \
        (f'<script src="{b}community.js" defer></script>\n' if seite_key == 'community' else '')
    # Alte Anker (#installation …) der früheren Einzelseite → neue Seiten
    alt_anker = {a: link(sprache, 'start', z) for a, z in [('funktionen', 'funktionen'), ('ablauf', 'funktionen'), ('signale', 'funktionen'),
        ('kalibrierung', 'funktionen'), ('installation', 'installation'), ('sicherheit', 'sicherheit'), ('faq', 'sicherheit'),
        ('daten', 'sicherheit'), ('community', 'community')]} if seite_key == 'start' else {}
    alt_json = e(json.dumps(alt_anker))
    return f'''<!doctype html>
<html lang="{t['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(titel)}</title>
<meta name="description" content="{e(beschreibung)}">
<meta name="theme-color" content="#0a0816">
<meta property="og:title" content="{e(titel)}">
<meta property="og:description" content="{e(beschreibung)}">
<meta property="og:image" content="https://{DOMAIN}/assets/logo.png">
<link rel="icon" href="{b}assets/favicon.png">
<link rel="apple-touch-icon" href="{b}assets/icon-192.png">
<link rel="alternate" hreflang="en" href="https://{DOMAIN}/{ordner('en', seite_key)}">
<link rel="alternate" hreflang="de" href="https://{DOMAIN}/{ordner('de', seite_key)}">
<link rel="stylesheet" href="{b}stil.css">
</head>
<body data-texte="{kopie}" data-alt="{alt_json}">
<div class="fortschritt" aria-hidden="true"></div>
{kopf_html(sprache, seite_key, b)}

<main id="top" class="seite-{seite_key}">
{inhalt}</main>

<footer><div class="wrap">
  <div><h4>{e(t['fuss_h'])}</h4><p>{e(t['fuss_p'])}</p><p>{t['quelle_p']}</p></div>
  <div><h4>{e(t['ds_h'])}</h4><p>{e(t['ds_p'])}</p></div>
</div></footer>
{skripte}</body>
</html>
'''

def main():
    os.makedirs(os.path.join(ZIEL, 'de'), exist_ok=True)
    shutil.copytree(os.path.join(HIER, 'assets'), os.path.join(ZIEL, 'assets'), dirs_exist_ok=True)
    for f in ('stil.css', 'signal.js', 'effekte.js', 'daten.js', 'community.js'):
        shutil.copy(os.path.join(HIER, f), ZIEL)
    for sprache in ('en', 'de'):
        for k, o, _ in SEITEN[sprache]:
            pfad = os.path.join(ZIEL, ordner(sprache, k))
            os.makedirs(pfad, exist_ok=True)
            inhalt = seite_daten(sprache) if k == 'daten' else extern_neues_fenster(seite(TEXTE[sprache], sprache, k))
            open(os.path.join(pfad, 'index.html'), 'w', encoding='utf-8').write(inhalt)
    open(os.path.join(ZIEL, 'CNAME'), 'w').write(DOMAIN + '\n')
    # Suchmaschinen: alles erlaubt, Sitemap mit beiden Sprachen
    open(os.path.join(ZIEL, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: https://{DOMAIN}/sitemap.xml\n')
    open(os.path.join(ZIEL, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>https://{DOMAIN}/{ordner(sp, k)}</loc></url>\n' for sp in ('en', 'de') for k, _, _ in SEITEN[sp]) +
        '</urlset>\n')
    print('Website gebaut in', os.path.abspath(ZIEL))

if __name__ == '__main__':
    main()
