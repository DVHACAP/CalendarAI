---
name: Poarta
description: Proxy MCP pentru calendar; o grilă orară retro-futuristă, pe hârtie crem, pe care se aprind semnale de stare.
colors:
  action-ink: "#1d5a62"
  action-ink-deep: "#154850"
  action-wash: "#d9e9e6"
  signal-go: "#3e6b1f"
  signal-go-wash: "#e2ead0"
  signal-go-lamp: "#8fd16a"
  signal-wait: "#c27d0c"
  signal-wait-ink: "#734503"
  signal-wait-wash: "#f7e6bf"
  signal-wait-paper: "#fcf3df"
  signal-stop: "#bf3f26"
  signal-stop-ink: "#a0311d"
  signal-stop-wash: "#f8ded5"
  paper: "#f6f0e3"
  canvas: "#ece3d0"
  surface: "#fdfaf2"
  rule: "#e4d8c2"
  rule-strong: "#d3c3a6"
  event-fill: "#fffbf3"
  event-line: "#d9c6a2"
  ink: "#2b241d"
  ink-secondary: "#584a3c"
  ink-tertiary: "#6b5c4c"
  retro-band: ["#d9542b", "#e99a2c", "#2e7f7a"]
typography:
  display:
    fontFamily: "Unbounded Variable, Space Grotesk Variable, system-ui, sans-serif"
    fontSize: "16.5px"
    fontWeight: 650
    lineHeight: 1.3
  title:
    fontFamily: "Unbounded Variable, Space Grotesk Variable, system-ui, sans-serif"
    fontSize: "14.5–17px"
    fontWeight: 560
    lineHeight: 1.35
  body:
    fontFamily: "Space Grotesk Variable, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "14px"
    fontWeight: 450
    lineHeight: 1.45
    fontFeature: "\"tnum\" 1"
  label:
    fontFamily: "Space Grotesk Variable, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "12.5px"
    fontWeight: 600
    lineHeight: 1.3
  data:
    fontFamily: "Space Mono, ui-monospace, Cascadia Mono, Consolas, monospace"
    fontSize: "10.5–12px"
    fontWeight: 400
rounded:
  block: "8px"
  field: "10px"
  card: "12px"
  panel: "18px"
  control: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "14px"
  xl: "16px"
components:
  button-primary:
    backgroundColor: "{colors.action-ink}"
    textColor: "{colors.surface}"
    rounded: "{rounded.control}"
    padding: "0 14px"
    height: "32px"
  button-primary-hover:
    backgroundColor: "{colors.action-ink-deep}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0 14px"
    height: "32px"
  button-quiet:
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.control}"
    padding: "0 10px"
    height: "28px"
  input-field:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
    padding: "0 10px"
    height: "34px"
  chip-go:
    backgroundColor: "{colors.signal-go-wash}"
    textColor: "{colors.signal-go}"
    rounded: "{rounded.control}"
    padding: "0 7px"
    height: "20px"
  chip-stop:
    backgroundColor: "{colors.signal-stop-wash}"
    textColor: "{colors.signal-stop-ink}"
    rounded: "{rounded.control}"
    padding: "0 7px"
    height: "20px"
  event-block:
    backgroundColor: "{colors.event-fill}"
    textColor: "{colors.ink}"
    rounded: "{rounded.block}"
    padding: "4px 7px"
  decision-panel:
    backgroundColor: "{colors.signal-wait-paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
    padding: "14px"
---

# Design System: Poarta

## Overview

**Creative North Star: "Orarul cu semnale, din era spațială"**

Un orar retro-futurist tipărit pe hârtie crem, cu liniatură de nisip și cerneală espresso, peste care se aprind semnale. Identitatea vine din marcă (o planetă cu apus în trei dungi și o orbită), din banda în aceleași trei culori de sub bara de sus, din titlurile rotunjite și late (Unbounded) și din cifrele monospațiate ale orelor (Space Mono); totul rămâne prietenos: colțuri mari, butoane-pastilă, blocuri ca niște cartonașe crem. Grila orară este fundalul tăcut al întregului sistem; tot ce contează se vede ca o schimbare de stare pe ea: verde când o scriere a trecut liberă, chihlimbar când ceva așteaptă decizia omului, roșu unde două evenimente se ciocnesc. Culoarea nu decorează niciodată; fiecare pată de culoare spune ceva despre o stare.

Este o suprafață de lucru, nu o vitrină. Densitatea este a unui calendar adevărat: blocuri mici, ore cu cifre tabulare, trei fețe de literă cu roluri fixe. Ambiția se vede în precizie: o propunere apare hașurată exact la intervalul ei, intervalul vechi rămâne conturat punctat, evenimentele lovite primesc o bordură roșie, iar panoul de decizie stă alături, cu termenul care se scurge.

Componentele sunt precise și reținute: familiare, cu stări complete (hover, focus, apăsare, dezactivat), fără ornament. Mișcarea apare doar ca răspuns la o schimbare de stare.

**Key Characteristics:**
- Grilă orară reală, nu o listă de carduri: suprapunerea se vede acolo unde se întâmplă.
- Trei semnale (liber, așteptare, conflict) și o singură cerneală de acțiune.
- Unbounded pentru titluri, Space Grotesk pentru text, Space Mono pentru ore și id-uri; fonturile sunt incluse în aplicație (@fontsource), nu depind de sistem.
- Suprafețe plate; adâncimea doar pentru ce cere atenție acum.
- Modul referință rămâne intenționat gol: doar „Continui? Da sau nu”.

## Colors

Neutre calde de hârtie crem și nisip, o cerneală petrol pentru acțiune, trei culori de semnal rezervate stărilor și o bandă retro (portocaliu, galben-muștar, petrol) doar în marcă.

### Primary
- **Cerneală de acțiune, petrol** (#1d5a62): butonul primar, selecția, focusul, fila activă și mesajele utilizatorului în conversație. Se adâncește la apăsare și hover (#154850); spălătura ei (#d9e9e6) marchează evenimentul selectat și sugestiile la hover.

### Secondary
- **Semnal liber** (#3e6b1f, spălătură #e2ead0): „executat automat”, „confirmat și executat”. Varianta aprinsă (#8fd16a) apare doar în marcă, ca lampă.
- **Semnal de așteptare** (#c27d0c, text #734503, spălătură #f7e6bf, hârtie #fcf3df): panoul de decizie, fantoma unei propuneri, eticheta „toată seria” și bara de expirare.
- **Semnal de conflict** (#bf3f26, text #a0311d, spălătură #f8ded5): evenimentele lovite de o suprapunere, „respins”, „expirat”, erorile și o ștergere în previzualizare.

### Neutral
- **Hârtie crem** (#f6f0e3): fundalul paginii, al grilei, al câmpurilor și al filelor.
- **Pânză de nisip** (#ece3d0): controalele segmentate; weekendul are o nuanță între ele (#f1e9d8).
- **Suprafață** (#fdfaf2): panourile din dreapta și butoanele secundare.
- **Liniatură** (#e4d8c2) și **liniatură apăsată** (#d3c3a6): liniile orelor, bordurile câmpurilor și ale panourilor.
- **Bloc de eveniment** (#fffbf3, contur #d9c6a2): orice eveniment obișnuit, un cartonaș mai deschis decât hârtia.
- **Cerneală espresso** (#2b241d), **secundară** (#584a3c), **terțiară** (#6b5c4c): text principal, metadate, ore; terțiara păstrează cel puțin 5:1 pe toate fundalurile folosite.

### Named Rules
**The Signal Rule.** Verde, chihlimbar și roșu apar doar ca stare. Un eveniment care nu este implicat într-o propunere este întotdeauna crem. Banda retro și marca sunt singurul decor colorat și nu apar niciodată pe grilă.

**The Empty Control Rule.** În modul referință nu apar fantome, suprapuneri sau legenda lor; panoul spune doar „Continui? Da sau nu”.

## Typography

**Display Font:** Unbounded (variabil): marca, săptămâna, numerele zilelor, titlul deciziei și al evenimentului selectat
**Body Font:** Space Grotesk (variabil): tot textul și etichetele
**Data Font:** Space Mono: orele din coloana grilei, ora din jurnal, termenul de expirare și id-urile

**Character:** un grotesc geometric cu accent retro pentru text, o față lată și rotunjită de era spațială doar pentru titluri și un monospace de terminal pentru cifre. Toate trei acoperă diacriticele românești (latin-ext) și sunt servite din aplicație.

### Hierarchy
- **Display** (Unbounded 650, 16.5px, 1.3): titlul panoului de decizie, cel mai important moment al paginii.
- **Title** (Unbounded 560–700, 14.5–17px): marca, săptămâna, numerele zilelor, titlul evenimentului selectat. Numele zilelor sunt majuscule mici, cu spațiere de 0.08em.
- **Body** (400, 13.5–14px, 1.45–1.5): conversația, descrierile, textul panourilor.
- **Label** (560–600, 11.5–12.5px): butoane, file, ore, metadate, etichete de stare.
- **Data** (Space Mono, 10.5–12px): orele grilei, ora din jurnal, termenul și id-urile (`dentist@demo`).

### Named Rules
**The Tabular Rule.** Toate cifrele sunt tabulare (`tnum`), ca orele și termenul de expirare să nu tremure.

**The Mono-Is-Data Rule.** Monospace apare doar pentru ore, termene, id-uri și valori tehnice, niciodată pentru proză.

## Layout

Bara de sus de 56px, cu banda retro de 3px dedesubt, rămâne lipită și conține marca, navigarea săptămânii, comutatorul de mod și resetarea. Dedesubt, spațiul de lucru are două coloane: grila săptămânii (restul lățimii) și o coloană de 384px (340px sub 1180px), lipită sub bară, cu decizia deasupra și filele Asistent / Jurnal / Manual dedesubt.

Grila are o coloană de ore de 52px și șapte zile egale. O oră are 46px, cu o linie slabă la jumătate. Intervalul afișat pleacă de la 07:00 și se lărgește după evenimentele săptămânii. Evenimentele care se suprapun stau în coloane alăturate; la trei sau mai multe, blocul păstrează doar titlul.

Sub 960px coloana se desface: decizia trece deasupra calendarului, grila se derulează orizontal (minim 720px) cu orele fixate, iar filele vin după grilă. Ritmul de spațiere urmează pașii de 4, 8, 12, 14 și 16px.

## Elevation & Depth

Sistemul este plat. Adâncimea apare doar pentru ce cere atenție acum: panoul de decizie, fantoma propunerii și evenimentele lovite au umbre moi, colorate în semnalul lor; restul suprafețelor sunt separate prin liniatură și prin stratul de pânză.

### Shadow Vocabulary
- **Decizie** (`box-shadow: 0 8px 24px -12px rgb(194 125 12 / 0.5)`): panoul care așteaptă confirmarea.
- **Fantomă** (`box-shadow: 0 4px 14px -4px rgb(194 125 12 / 0.42)`): blocul hașurat al unei propuneri.
- **Lovit** (`box-shadow: 0 2px 8px -2px rgb(191 63 38 / 0.3)`): evenimentul cu care se ciocnește o propunere.
- **Bloc de eveniment** (`box-shadow: 0 1px 0 rgb(43 36 29 / 0.06)`): un singur pixel, ca un cartonaș pus pe hârtie.
- **Segment activ** (`box-shadow: 0 1px 2px rgb(43 36 29 / 0.14), 0 0 0 1px rgb(43 36 29 / 0.05)`): opțiunea aleasă într-un control segmentat.

### Named Rules
**The Flat-Until-Asked Rule.** O suprafață primește umbră doar când așteaptă ceva de la om sau arată un conflict.

## Shapes

Colțuri generoase, de era spațială: pastile complete pentru butoane, controale segmentate și etichete; 8px pentru blocurile din grilă; 10px pentru câmpuri; 12px pentru citate, notițe și sugestii; 18px pentru panouri și decizie. Butoanele lungi din decizie trec pe două rânduri (colțuri de 17px) în loc să fie tăiate. Marcajele din listele de suprapuneri sunt cercuri. Starea se arată printr-o bordură completă, o spălătură sau un marcaj mic, niciodată printr-o bară pe o singură latură. O propunere este hașurată în diagonală; un interval vechi este conturat punctat; o ștergere este tăiată.

## Components

### Buttons
Precise și reținute, cu apăsare scurtă.
- **Shape:** pastile, înălțime 32px (28px mici, minim 34px în decizie, unde textul se poate rupe pe două rânduri).
- **Primary:** cerneala de acțiune cu text alb; pentru o singură acțiune principală pe zonă („Confirmă suprapunerea”, „Trimite la poartă”).
- **Hover / Focus:** fundal adâncit în 140ms; inel de focus de 2px în cerneala de acțiune, la 2px distanță; apăsare `scale(0.97)`.
- **Secondary:** suprafață crem cu contur de liniatură apăsată („Respinge”). **Quiet:** fără contur, pentru navigare și resetare. **Danger:** spălătură roșie, folosit doar la a doua apăsare a resetării.

### Chips
- **Style:** pastile de 20px cu spălătura semnalului și textul lui închis: „executat automat”, „respins”, „în așteptare”.
- **State:** nu sunt interactive; poartă rezultatul unei cereri.

### Cards / Containers
- **Corner Style:** 18px pentru panouri.
- **Background:** suprafață crem (#fdfaf2) pe hârtie; panoul de decizie pe hârtia de așteptare (#fcf3df) cu contur chihlimbar de 1.5px.
- **Shadow Strategy:** plate, în afară de decizie (vezi Elevation & Depth).
- **Border:** liniatură de 1px.
- **Internal Padding:** 14px.

### Inputs / Fields
- **Style:** 34px, fundal de hârtie, contur de liniatură apăsată, colțuri de 10px, etichetă de 12px deasupra.
- **Focus:** contur în cerneala de acțiune și un halou de 3px la 12% opacitate.
- **Disabled:** opacitate 0.45; butonul de trimitere rămâne dezactivat, cu o explicație dedesubt, când nimic nu s-ar schimba.

### Navigation
- **Style:** file cu text de 13px; fila activă are o linie de 2px în cerneala de acțiune dedesubt și un contor alb pentru Jurnal. Comutatorul de mod este un control segmentat pe pânză.

### Event Block (signature)
Butonul care reprezintă un eveniment pe grilă: cartonaș crem cu contur de nisip, 12px, titlu 600 și interval dedesubt. Variante: **selectat** (spălătură și contur de acțiune), **lovit** (bordură roșie de 1.5px, spălătură roșie), **se mută** (contur punctat, text terțiar), **se șterge** (contur roșu punctat, titlu tăiat). Un clic îl deschide în fila Manual, cu descrierea afișată ca citat.

### Proposal Ghost (signature)
Blocul hașurat în chihlimbar la intervalul nou al unei propuneri, cu „nou” sau „mutat” și intervalul; pentru o serie poartă „toată seria”. Apare în 220ms, fără să blocheze clicurile.

### Decision Panel (signature)
Panoul care așteaptă omul: titlul la 18px, țintele (verb, titlu, „o apariție” / „toată seria”, interval vechi tăiat → interval nou), lista suprapunerilor cu zi, oră și id, butoanele și o bară de 3px care se golește liniar până la expirare.

### Suggestion Panel (signature)
Aceeași cutie chihlimbar ca decizia, pentru o alternativă propusă de asistent: „Ai cerut” (cererea tăiată și cu ce se suprapunea, în roșu), „Asistentul propune” (ținta, „interval liber” în verde și motivul ca citat), variantele refuzate sub un `details` închis, contorul „N din 10” ca pastilă, „Acceptă sugestia” / „Respinge, cere alta” și „Renunță la cerere” ca link. Pe grilă, cererea originală apare punctată cu roșu („cerut · se suprapune”), iar sugestia ca fantomă.

## Do's and Don'ts

### Do:
- **Do** folosește verdele, chihlimbarul și roșul numai pentru stări (#3e6b1f, #c27d0c, #bf3f26).
- **Do** arată fiecare propunere pe grilă, la intervalul ei exact, și lista suprapunerilor în panou.
- **Do** păstrează cifrele tabulare și contrastul de cel puțin 4.5:1, inclusiv pe spălăturile de semnal.
- **Do** ține mișcările între 140 și 240ms, cu `cubic-bezier(0.23, 1, 0.32, 1)`, și oprește-le la `prefers-reduced-motion`.
- **Do** pune decizia deasupra calendarului pe ecrane înguste.

### Don't:
- **Don't** pune detalii, fantome sau suprapuneri în modul referință.
- **Don't** folosi o bară pe o singură latură a unui bloc sau panou pentru stare.
- **Don't** pune carduri în carduri; listele din panouri folosesc separatoare.
- **Don't** folosi un modal pentru decizie; ea stă alături de grilă.
- **Don't** afișa descrierea unui eveniment ca acțiune; e doar text citat.
