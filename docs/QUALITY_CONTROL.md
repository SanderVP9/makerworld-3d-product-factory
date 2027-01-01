# Kwaliteitscontrole

Een model gaat pas naar de gebruiker als stap 0 tot en met 2 zijn afgerond. Limieten staan in
`config/factory.json`. Verruim nooit een limiet om een model te laten slagen.

Printer: Bambu Lab P1S, PLA, Bambu Studio.

## 0. Originaliteit, vóór het ontwerpen

Vul `docs/<slug>_vNN_originaliteit.json` in. Zonder positief en compleet oordeel keurt `qc.py` het
product af en weigert `freeze`. De tool toetst of het formulier compleet is, niet of het oordeel klopt.

## 1. Technisch: `python tools/qc.py <id>`

| Controle | Eis |
|---|---|
| Parametrisch | Bouwscript en user parameters aanwezig, schetsen volledig vastgelegd |
| Bestanden | F3D, STEP, STL, render en CAD-rapport aanwezig |
| Mesh | Waterdicht, normalen consistent, positief volume |
| Maat | Past op de P1S met 5 mm marge, hoogte maximaal 250 mm volgens het profiel |
| Eigen kopie | Maat en volume niet beide binnen 3% van een ander eigen product |
| Bedcontact | Minstens 50 mm2 vlak contact |
| Overhang | Maximaal 25 mm2 steiler dan 45 graden |
| Wanddikte | Steekproef van 1500 punten, minstens 0,8 mm |
| CAD tegen STL | Zelfde aantal delen, volume binnen 1% |
| Fusion-tijdlijn | Geen fouten of waarschuwingen |
| Slicen | Bambu Studio slicet echt, op één plaat, zonder inhoudelijke meldingen |
| Printprofiel | Het 3MF bevat echt de P1S-, proces- en PLA-profielen uit de config |
| Gewicht en materiaal | Gram en meter uit de slice, onder het maximum |
| Printtijd | Schatting van Bambu Studio, onder het maximum |
| Supports | Tweede slice met automatische supports aan; de G-code mag geen supportdelen bevatten |

Elke run krijgt een eigen rapport (`docs/qc_..._rNN.json`). Goedkeuren kan alleen als de STL nog exact
het gecontroleerde bestand is. Een bevroren versie mag opnieuw gecontroleerd worden; er komen dan
alleen bestanden bij. INFO betekent: niet beoordeeld, dus ook niet geslaagd.

Beperkingen: de wanddikte is een steekproef. Bruggen tellen als overhang. Gewicht en printtijd zijn
schattingen van de slicer en geen metingen.

## 2. Visueel en functioneel, door Claude

- Bekijk alle renders echt. Kloppen vorm, verhoudingen en details met het idee?
- Verander de belangrijkste parameters en controleer dat het model heel blijft.
- Controleer maten tegen het echte voorwerp, met bron. Gok geen maten.
- Speling: 0,2 tot 0,3 mm per zijde voor schuivende delen, als startpunt.
- Zit de belasting niet dwars op de lagen? Geen scherpe punten of losse kleine delen voor kinderen?
- Wat niet getest is, staat in de beschrijving.

## Studiorenders: `python tools/render.py <id>`

Berekent vier beelden uit de STL (hero, andere-kant, laag, boven) in `renders/`, zonder AI-beeldgenerator.
Bekijk ze voor je ze aanbiedt. Handige opties: `--color` (naam of `#rrggbb`), `--view`, `--size`,
`--samples` en `--rotate 90,0,0` om het model anders neer te zetten. Bestaande beelden blijven staan.

Een render toont de vorm van het model, niet hoe de print eruitziet: geen laaglijnen, naden of
kleurverschil van filament. Hij telt niet als printfoto en niet als test.

## 3. Fysiek, door de gebruiker

Testprint, pasvorm en sterkte controleren, en minstens drie foto's van de echte print in `photos/`
zetten. Claude kan dit niet en mag nooit doen alsof het gebeurd is. Het resultaat wordt alleen met de
letterlijke melding van de gebruiker vastgelegd (`factory.py physical`). Tot die tijd is de status
"Nog niet fysiek getest". Een nieuwe versie begint weer op die status.

## 4. Publicatiecontrole: `factory.py pubcheck <id>`

Zes punten, elk met bewijs: actuele regels, echte foto's, AI-vermelding, printprofiel, licentie en
auteursrecht, en de Fusion-licentie. Maximaal 7 dagen geldig.

De status Published vereist dit allemaal: technische controle, geslaagde fysieke test, drie
verschillende foto's, een compleet formulier en het akkoord van de gebruiker.
