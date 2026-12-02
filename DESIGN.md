---
name: Poarta
description: Proxy MCP pentru calendar; o grilă orară pe care se aprind semnale de stare.
colors:
  action-ink: "#1d3a6d"
  action-ink-deep: "#162d56"
  action-wash: "#e7eef9"
  signal-go: "#11714c"
  signal-go-wash: "#e1f2e9"
  signal-go-lamp: "#3fcf8e"
  signal-wait: "#c27800"
  signal-wait-ink: "#774500"
  signal-wait-wash: "#fdf0d4"
  signal-stop: "#c0281f"
  signal-stop-ink: "#a1221a"
  signal-stop-wash: "#fdeceb"
  paper: "#fcfdfe"
  canvas: "#f2f4f7"
  rule: "#e7ebf0"
  rule-strong: "#d2d9e3"
  event-fill: "#edf1f7"
  event-line: "#d5dde8"
  ink: "#141c27"
  ink-secondary: "#435061"
  ink-tertiary: "#5a6576"
typography:
  headline:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Helvetica Neue, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Helvetica Neue, sans-serif"
    fontSize: "15px"
    fontWeight: 650
    lineHeight: 1.35
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Helvetica Neue, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
    fontFeature: "\"tnum\" 1"
  label:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Helvetica Neue, sans-serif"
    fontSize: "12.5px"
    fontWeight: 560
    lineHeight: 1.3
  data:
    fontFamily: "ui-monospace, Cascadia Mono, SF Mono, Consolas, monospace"
    fontSize: "12px"
    fontWeight: 400
rounded:
  hair: "3px"
  sm: "6px"
  md: "7px"
  lg: "8px"
  panel: "10px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "14px"
  xl: "16px"
components:
  button-primary:
    backgroundColor: "{colors.action-ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "32px"
  button-primary-hover:
    backgroundColor: "{colors.action-ink-deep}"
  button-secondary:
    backgroundColor: "#ffffff"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "32px"
  button-quiet:
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.md}"
    padding: "0 10px"
    height: "28px"
  input-field:
    backgroundColor: "#ffffff"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0 8px"
    height: "32px"
  chip-go:
    backgroundColor: "{colors.signal-go-wash}"
    textColor: "{colors.signal-go}"
    rounded: "{rounded.pill}"
    padding: "0 7px"
    height: "20px"
  chip-stop:
    backgroundColor: "{colors.signal-stop-wash}"
    textColor: "{colors.signal-stop-ink}"
    rounded: "{rounded.pill}"
    padding: "0 7px"
    height: "20px"
  event-block:
    backgroundColor: "{colors.event-fill}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "4px 7px"
  decision-panel:
    backgroundColor: "#fffbf3"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
    padding: "14px"
---

# Design System: Poarta

## Overview

**Creative North Star: "Orarul cu semnale"**

Un orar tipărit, cu liniatura lui gri-albastră și cerneala grafit, peste care se aprind semnale. Grila orară este fundalul tăcut al întregului sistem; tot ce contează se vede ca o schimbare de stare pe ea: verde când o scriere a trecut liberă, chihlimbar când ceva așteaptă decizia omului, roșu unde două evenimente se ciocnesc. Culoarea nu decorează niciodată; fiecare pată de culoare spune ceva despre o stare.

Este o suprafață de lucru, nu o vitrină. Densitatea este a unui calendar adevărat: blocuri mici, ore cu cifre tabulare, o singură familie de litere. Ambiția se vede în precizie: o propunere apare hașurată exact la intervalul ei, intervalul vechi rămâne conturat punctat, evenimentele lovite primesc o bordură roșie, iar panoul de decizie stă alături, cu termenul care se scurge.

Componentele sunt precise și reținute: familiare, cu stări complete (hover, focus, apăsare, dezactivat), fără ornament. Mișcarea apare doar ca răspuns la o schimbare de stare.

**Key Characteristics:**
- Grilă orară reală, nu o listă de carduri: suprapunerea se vede acolo unde se întâmplă.
- Trei semnale (liber, așteptare, conflict) și o singură cerneală de acțiune.
- O familie de sistem, cifre tabulare, monospace doar pentru id-uri.
- Suprafețe plate; adâncimea doar pentru ce cere atenție acum.
- Modul referință rămâne intenționat gol: doar „Continui? Da sau nu”.

## Colors

Neutre reci de hârtie și liniatură, o cerneală albastră închisă pentru acțiune și trei culori de semnal rezervate stărilor.

### Primary
- **Cerneală de acțiune** (#1d3a6d): butonul primar, selecția, focusul, fila activă și mesajele utilizatorului în conversație. Se adâncește la apăsare și hover (#162d56); spălătura ei (#e7eef9) marchează evenimentul selectat și sugestiile la hover.

### Secondary
- **Semnal liber** (#11714c, spălătură #e1f2e9): „executat automat”, „confirmat și executat”. Varianta aprinsă (#3fcf8e) apare doar în marcă, ca lampă.
- **Semnal de așteptare** (#c27800, text #774500, spălătură #fdf0d4): panoul de decizie, fantoma unei propuneri, eticheta „toată seria” și bara de expirare.
- **Semnal de conflict** (#c0281f, text #a1221a, spălătură #fdeceb): evenimentele lovite de o suprapunere, „respins”, „expirat”, erorile și o ștergere în previzualizare.

### Neutral
- **Hârtie** (#fcfdfe): fundalul paginii și al grilei.
- **Pânză** (#f2f4f7): al doilea strat, pentru file, controale segmentate și citatele de descriere.
- **Liniatură** (#e7ebf0) și **liniatură apăsată** (#d2d9e3): liniile orelor, bordurile câmpurilor și ale panourilor.
- **Bloc de eveniment** (#edf1f7, contur #d5dde8): orice eveniment obișnuit.
- **Cerneală** (#141c27), **secundară** (#435061), **terțiară** (#5a6576): text principal, metadate, ore; terțiara păstrează cel puțin 4.97:1 pe toate fundalurile folosite.

### Named Rules
**The Signal Rule.** Verde, chihlimbar și roșu apar doar ca stare. Un eveniment care nu este implicat într-o propunere este întotdeauna gri-albastru.

**The Empty Control Rule.** În modul referință nu apar fantome, suprapuneri sau legenda lor; panoul spune doar „Continui? Da sau nu”.

## Typography

**Body Font:** Segoe UI Variable Text (cu Segoe UI, system-ui, -apple-system)
**Label/Mono Font:** ui-monospace (cu Cascadia Mono, SF Mono, Consolas), doar pentru date

**Character:** o singură familie de sistem pentru tot, ca într-o aplicație pe care o deschizi zilnic; ierarhia vine din greutate și din pași mici de mărime, nu din fețe expresive.

### Hierarchy
- **Headline** (700, 18px, 1.3): titlul panoului de decizie, cel mai important moment al paginii.
- **Title** (650, 15–17px, 1.35): săptămâna, numerele zilelor, titlul evenimentului selectat.
- **Body** (400, 13.5–14px, 1.45–1.5): conversația, descrierile, textul panourilor.
- **Label** (560–600, 11.5–12.5px): butoane, file, ore, metadate, etichete de stare.
- **Data** (monospace, 12px): id-urile evenimentelor (`dentist@demo`), care sunt date, nu ton.

### Named Rules
**The Tabular Rule.** Toate cifrele sunt tabulare (`tnum`), ca orele și termenul de expirare să nu tremure.

**The Mono-Is-Data Rule.** Monospace apare doar pentru id-uri și valori tehnice, niciodată ca decor „tehnic”.

## Layout

Bara de sus de 56px rămâne lipită și conține marca, navigarea săptămânii, comutatorul de mod și resetarea. Dedesubt, spațiul de lucru are două coloane: grila săptămânii (restul lățimii) și o coloană de 384px (340px sub 1180px), lipită sub bară, cu decizia deasupra și filele Asistent / Jurnal / Manual dedesubt.

Grila are o coloană de ore de 52px și șapte zile egale. O oră are 46px, cu o linie slabă la jumătate. Intervalul afișat pleacă de la 07:00 și se lărgește după evenimentele săptămânii. Evenimentele care se suprapun stau în coloane alăturate; la trei sau mai multe, blocul păstrează doar titlul.

Sub 960px coloana se desface: decizia trece deasupra calendarului, grila se derulează orizontal (minim 720px) cu orele fixate, iar filele vin după grilă. Ritmul de spațiere urmează pașii de 4, 8, 12, 14 și 16px.

## Elevation & Depth

Sistemul este plat. Adâncimea apare doar pentru ce cere atenție acum: panoul de decizie, fantoma propunerii și evenimentele lovite au umbre moi, colorate în semnalul lor; restul suprafețelor sunt separate prin liniatură și prin stratul de pânză.

### Shadow Vocabulary
- **Decizie** (`box-shadow: 0 8px 24px -12px rgb(194 120 0 / 0.45)`): panoul care așteaptă confirmarea.
- **Fantomă** (`box-shadow: 0 4px 14px -4px rgb(194 120 0 / 0.4)`): blocul hașurat al unei propuneri.
- **Lovit** (`box-shadow: 0 2px 8px -2px rgb(192 40 31 / 0.28)`): evenimentul cu care se ciocnește o propunere.
- **Segment activ** (`box-shadow: 0 1px 2px rgb(20 28 39 / 0.12), 0 0 0 1px rgb(20 28 39 / 0.04)`): opțiunea aleasă într-un control segmentat.

### Named Rules
**The Flat-Until-Asked Rule.** O suprafață primește umbră doar când așteaptă ceva de la om sau arată un conflict.

## Shapes

Colțuri ușor rotunjite, fără siluete speciale: 6px pentru blocuri și segmente, 7px pentru butoane și câmpuri, 8px pentru liste și citate, 10px pentru panouri, pastile complete pentru etichetele de stare. Starea se arată printr-o bordură completă, o spălătură sau un marcaj mic, niciodată printr-o bară pe o singură latură. O propunere este hașurată în diagonală; un interval vechi este conturat punctat; o ștergere este tăiată.

## Components

### Buttons
Precise și reținute, cu apăsare scurtă.
- **Shape:** colțuri de 7px, înălțime 32px (28px mici, 36px în decizie).
- **Primary:** cerneala de acțiune cu text alb; pentru o singură acțiune principală pe zonă („Confirmă suprapunerea”, „Trimite la poartă”).
- **Hover / Focus:** fundal adâncit în 140ms; inel de focus de 2px în cerneala de acțiune, la 2px distanță; apăsare `scale(0.97)`.
- **Secondary:** alb cu contur de liniatură apăsată („Respinge”). **Quiet:** fără contur, pentru navigare și resetare. **Danger:** spălătură roșie, folosit doar la a doua apăsare a resetării.

### Chips
- **Style:** pastile de 20px cu spălătura semnalului și textul lui închis: „executat automat”, „respins”, „în așteptare”.
- **State:** nu sunt interactive; poartă rezultatul unei cereri.

### Cards / Containers
- **Corner Style:** 10px pentru panouri.
- **Background:** alb pe hârtie; panoul de decizie pe o hârtie caldă (#fffbf3) cu contur chihlimbar de 1.5px.
- **Shadow Strategy:** plate, în afară de decizie (vezi Elevation & Depth).
- **Border:** liniatură de 1px.
- **Internal Padding:** 14px.

### Inputs / Fields
- **Style:** 32px, contur de liniatură apăsată, colțuri de 7px, etichetă de 12px deasupra.
- **Focus:** contur în cerneala de acțiune și un halou de 3px la 12% opacitate.
- **Disabled:** opacitate 0.45; butonul de trimitere rămâne dezactivat, cu o explicație dedesubt, când nimic nu s-ar schimba.

### Navigation
- **Style:** file cu text de 13px; fila activă are o linie de 2px în cerneala de acțiune dedesubt și un contor alb pentru Jurnal. Comutatorul de mod este un control segmentat pe pânză.

### Event Block (signature)
Butonul care reprezintă un eveniment pe grilă: gri-albastru, 12px, titlu 620 și interval dedesubt. Variante: **selectat** (spălătură și contur de acțiune), **lovit** (bordură roșie de 1.5px, spălătură roșie), **se mută** (contur punctat, text terțiar), **se șterge** (contur roșu punctat, titlu tăiat). Un clic îl deschide în fila Manual, cu descrierea afișată ca citat.

### Proposal Ghost (signature)
Blocul hașurat în chihlimbar la intervalul nou al unei propuneri, cu „nou” sau „mutat” și intervalul; pentru o serie poartă „toată seria”. Apare în 220ms, fără să blocheze clicurile.

### Decision Panel (signature)
Panoul care așteaptă omul: titlul la 18px, țintele (verb, titlu, „o apariție” / „toată seria”, interval vechi tăiat → interval nou), lista suprapunerilor cu zi, oră și id, butoanele și o bară de 3px care se golește liniar până la expirare.

### Suggestion Panel (signature)
Aceeași cutie chihlimbar ca decizia, pentru o alternativă propusă de asistent: „Ai cerut” (cererea tăiată și cu ce se suprapunea, în roșu), „Asistentul propune” (ținta, „interval liber” în verde și motivul ca citat), variantele refuzate sub un `details` închis, contorul „N din 10” ca pastilă, „Acceptă sugestia” / „Respinge, cere alta” și „Renunță la cerere” ca link. Pe grilă, cererea originală apare punctată cu roșu („cerut · se suprapune”), iar sugestia ca fantomă.

## Do's and Don'ts

### Do:
- **Do** folosește verdele, chihlimbarul și roșul numai pentru stări (#11714c, #c27800, #c0281f).
- **Do** arată fiecare propunere pe grilă, la intervalul ei exact, și lista suprapunerilor în panou.
- **Do** păstrează cifrele tabulare și contrastul de cel puțin 4.5:1, inclusiv pe fundalul blocurilor (#edf1f7).
- **Do** ține mișcările între 140 și 240ms, cu `cubic-bezier(0.23, 1, 0.32, 1)`, și oprește-le la `prefers-reduced-motion`.
- **Do** pune decizia deasupra calendarului pe ecrane înguste.

### Don't:
- **Don't** pune detalii, fantome sau suprapuneri în modul referință.
- **Don't** folosi o bară pe o singură latură a unui bloc sau panou pentru stare.
- **Don't** pune carduri în carduri; listele din panouri folosesc separatoare.
- **Don't** folosi un modal pentru decizie; ea stă alături de grilă.
- **Don't** afișa descrierea unui eveniment ca acțiune; e doar text citat.
