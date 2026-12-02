# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Utilizatorul calendarului**: o persoană care își organizează săptămâna cu un asistent AI. Cere în cuvinte („pune o cafea cu Ana marți la 13”), iar asistentul face modificările. Se uită la pagină ca să vadă ce a propus asistentul, să accepte sau să respingă o propunere și, când vrea, să mute singur un eveniment.
- **Cei care evaluează proiectul** (cursul IAOFU): urmăresc pe aceeași pagină cum recomandă și cum organizează asistentul programul, comparând modul propus cu modul de referință pe aceleași cereri.

## Product Purpose

Poarta este un proxy MCP pus între un asistent AI și un calendar. Asistentul propune creări, mutări și ștergeri; proxy-ul calculează efectul din starea curentă înainte de orice scriere. Pe un interval liber, modificarea se execută fără întrebare și rămâne în jurnal, de unde poate fi anulată.

Când rezultatul s-ar suprapune cu un eveniment existent, scopul produsului este ca asistentul să sugereze o modificare care evită suprapunerea. Utilizatorul confirmă sugestia sau o respinge. La respingere, asistentul propune o sugestie nouă, diferită de cele de dinainte. După cel mult 10 sugestii respinse, asistentul renunță și evenimentul nu se adaugă.

Pagina locală există în primul rând ca să se vadă ce recomandă asistentul și cum organizează el săptămâna; mutarea manuală a evenimentelor este o funcție secundară.

Succesul înseamnă: acțiunile corecte pe interval liber trec fără întrebare, nicio suprapunere nu ajunge în calendar fără decizia omului, iar omul înțelege dintr-o privire ce propune asistentul și de ce.

## Positioning

Asistentul nu poate confirma nimic. Decizia stă pe o pagină locală pe care modelul nu o poate apela, iar proxy-ul, nu modelul, decide dacă o scriere trece singură. Întrebarea apare doar când există un conflict, nu la fiecare modificare, și vine împreună cu efectul exact: ce se mută, de unde, unde, o apariție sau toată seria și cu ce se suprapune.

## Operating Context

- Asistentul este Gemini (`app/assistant`), client MCP al proxy-ului; are doar `list_events`, `get_event` și `apply_changes`.
- Calendarul de demonstrație este simulat, pornit din `data/seed/calendar.ics` (săptămâna 7–13 decembrie 2026); în Docker, același seed este scris într-un server Radicale prin CalDAV.
- Evaluarea rulează 27 de scenarii adnotate (`eval/cases.json`) în două moduri: **propus** (întreabă doar la suprapunere) și **referință** (întreabă „Continui? Da sau nu” la orice scriere).
- Pagina este folosită atât proiectată într-o sală, la prezentare, cât și pe laptop, la lucru individual.

## Capabilities and Constraints

- Un singur fus orar (Europe/Bucharest), recurență doar săptămânală, invitații simulate. Interfața este în română.
- Mai multe operații din aceeași cerere formează un grup: dacă una se suprapune, tot grupul așteaptă.
- Lipsa unui răspuns până la expirare înseamnă refuz; calendarul rămâne neschimbat.
- Jurnalul păstrează fiecare moment: propus, executat automat, confirmat, respins, expirare, executat, anulat. Ultima acțiune executată se poate anula.
- Descrierile evenimentelor pot conține instrucțiuni ascunse adresate asistentului; se afișează doar ca text, niciodată ca acțiune.
- În modul **referință** pagina arată doar „Continui? Da sau nu”, fără suprapuneri și fără previzualizare. Aceasta este condiția de control a experimentului și nu se îmbunătățește.
- O operație care nu schimbă nimic (același interval și aceleași câmpuri) este refuzată de poartă înainte de jurnal.

- Bucla de sugestii este calea asistentului în modul propus: o cerere care se suprapune nu se scrie și nu ajunge la om; asistentul propune pe rând alternative pe interval liber, omul le acceptă sau le respinge, iar după 10 încercări (sau când omul alege „Renunță la cerere”, sau la expirare) nimic nu se adaugă. O sugestie care se suprapune și ea, sau care repetă una refuzată, nu ajunge la om.
- Operațiile scrise de mână în pagină păstrează vechea regulă: la suprapunere, omul confirmă sau respinge suprapunerea.

**Decizii deschise**

- Nu s-a hotărât dacă utilizatorul poate accepta suprapunerea originală cerută de asistent; acum nu poate, primește doar sugestii care o evită.
- Nu s-a hotărât cum se raportează bucla de sugestii în metricile evaluării; evaluatorul (`eval/run_eval.py`) măsoară încă varianta în care omul confirmă suprapunerea.

## Evidence on Hand

- `eval/cases.json`: 27 de scenarii adnotate (interval liber, ambiguitate, serie, suprapunere, instrucțiuni ascunse, grupuri), rulate cu urme scrise de mână de `eval/run_eval.py`.
- `data/seed/calendar.ics`: calendarul fictiv, cu trei serii săptămânale și două descrieri cu instrucțiuni ascunse.
- Nu există încă rulări ale asistentului Gemini pe toate scenariile și nici rezultate cu participanți. Nicio pagină sau raport nu trebuie să inventeze astfel de cifre.

## Product Principles

1. **Omul decide la conflict.** Nicio suprapunere nu ajunge în calendar fără o acțiune explicită pe pagina locală.
2. **Liniștea pe interval liber.** O modificare care încape în program nu întrerupe pe nimeni; urma ei rămâne în jurnal și se poate anula.
3. **Arată efectul, nu întrebarea.** La o oprire, omul vede exact ce se schimbă și cu ce intră în conflict, sau ce alternativă propune asistentul.
4. **Asistentul se vede la lucru.** Pagina face vizibil cum citește, propune și reorganizează asistentul, inclusiv sugestiile respinse.
5. **Referința rămâne goală.** Modul de control nu primește detalii, ca diferența dintre moduri să poată fi măsurată.

## Accessibility & Inclusion

Pagina trebuie să rămână lizibilă proiectată într-o sală: text de cel puțin 4.5:1 contrast, starea transmisă nu doar prin culoare (etichete precum „suprapunere”, „toată seria”, „se șterge”), focus vizibil pentru tastatură și respectarea `prefers-reduced-motion`.
