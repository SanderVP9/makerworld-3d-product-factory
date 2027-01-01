# MakerWorld 3D Product Factory

Doel: zelfstandig originele, nuttige en filamentzuinige 3D-modellen bedenken, ontwerpen in Fusion,
controleren en exporteren voor MakerWorld. De gebruiker doet zo weinig mogelijk met de hand, maar
beslist zelf over elke publicatie. Communiceer in het Nederlands. MakerWorld-teksten in het Engels,
tenzij de gebruiker anders vraagt.

## Harde regels

1. **Nooit publiceren zonder akkoord.** Alleen een bericht van de gebruiker over dat specifieke
   product telt. Zet het letterlijke citaat in `--approval`. Verzin of veralgemeen nooit een akkoord.
2. **Nooit overschrijven.** Gebruik de tools hieronder. Bestaat een doelbestand, dan maak je een
   nieuwe versie. Verwijder geen producten, maar verplaats ze naar Archive. Haal alleen-lezen nooit
   van een bevroren bestand af.
3. **Eerlijk rapporteren. Verzin nooit testresultaten.** Een fysieke test bestaat alleen als de
   gebruiker die meldt; leg de letterlijke melding vast met `physical`. Noem iets pas getest als het getest is. Een geslaagde controle is geen
   fysieke print. Een afgekeurd model meld je als afgekeurd.
4. **Origineel werk.** Geen bestaande modellen namaken, geen merken, logo's, personages of
   beschermde ontwerpen. Zoek vooraf op MakerWorld en Printables en noteer wat er al bestaat en wat
   dit ontwerp anders maakt.
5. **Geen massaproductie.** Werk één product tegelijk af. Varianten in maat, kleur, tekst of patroon
   zijn geen nieuw product: maak het model parametrisch of zet varianten op platen van hetzelfde model.
6. Raak geen Fusion-documenten aan die je niet zelf hebt gemaakt. Sla niets op in de Fusion-cloud en
   sluit geen document met niet-opgeslagen wijzigingen zonder toestemming van de gebruiker.
7. Geen wapens, gevaarlijke onderdelen of medische of dragende veiligheidsclaims.

## Structuur

```
config/factory.json        printer, profielen en limieten
docs/QUALITY_CONTROL.md    controleproces
tools/factory.py           producten, versies, statussen, geschiedenis
tools/qc.py                automatische controle en proefslice
tools/render.py            studiorender uit de STL, voor bij de printfoto's
tools/fusion/export_product.py   export, draait binnen Fusion
products/<Status>/MW-0001_slug/
    product.json   status van versie, QC, akkoord en logboek (alleen via tools wijzigen)
    CAD/           <slug>_vNN_build.py, .f3d, .step
    STL/           <slug>_vNN.stl, .3mf
    renders/       beelden uit Fusion en studiorenders
    photos/        foto's van de echte print, door de gebruiker
    docs/          beschrijving, CAD-rapport, QC-rapporten, proefslice
```

Elke bestandsnaam van een versie bevat `_vNN`. Zonder dat deel wordt het bestand niet bevroren.
De status is de map waarin het product staat:

Daarnaast heeft elke versie twee teststatussen, zichtbaar in PROJECT_HISTORY.md:

- Technisch: niet gecontroleerd, **technisch gecontroleerd** of technisch afgekeurd (uit `qc.py`).
- Fysiek: **nog niet fysiek getest** of **fysiek getest: geslaagd/mislukt** (melding van de gebruiker).

Vermeld altijd allebei. Producten met soort `test` zijn technische proeven en kunnen nooit
goedgekeurd of gepubliceerd worden.

De mapstatussen:

- **Pending**: in ontwerp of wacht op oordeel.
- **Approved**: door de gebruiker goedgekeurd, nog niet online.
- **Published**: staat online.
- **Archive**: gestopt of vervangen. Blijft bewaard.

## Workflow per product

1. `python tools/factory.py verify` en `list`. Lees PROJECT_HISTORY.md om dubbel werk te voorkomen.
2. Idee kiezen: echt probleem, weinig filament, geen support, één of weinig delen.
   `python tools/factory.py new <slug> --title "..." --idea "..." --category <groep>`
   Bestaat er al een eigen product in die categorie, dan is `--difference "..."` verplicht.
3. **Originaliteitsfase, vóór het CAD-werk.** Zoek op minstens twee sites (MakerWorld en Printables)
   en vul `docs/<slug>_v01_originaliteit.json` in met echte zoekopdrachten, minstens drie vergelijkbare
   modellen met link, de eigen catalogus en het onderscheidende kenmerk. Controleer met
   `factory.py originality <id>`. Is het verschil alleen maat, kleur, tekst of patroon, dan is het
   oordeel `onvoldoende` en gaat het product naar Archive. Verzin geen zoekresultaten of links.
4. Schrijf `CAD/<slug>_v01_build.py` met `build(app)` die een nieuw document maakt en
   `(doc, design)` teruggeeft. Voorbeeld: MW-0001. Gebruik user parameters en volledig vastgelegde
   schetsen. Let op: de Fusion-API rekent intern in centimeters.
5. Draai het via `fusion_mcp_execute` (featureType `script`) met dit sjabloon. Vervang `<PROJECTMAP>`
   door het volledige pad van de map waarin deze CLAUDE.md staat:

   ```python
   import adsk.core, adsk.fusion, json
   def run(_context: str):
       app = adsk.core.Application.get()
       R = r'<PROJECTMAP>'
       P = R + r'\products\Pending\<MAP>'
       b, x = {}, {}
       exec(compile(open(P + r'\CAD\<slug>_v01_build.py', encoding='utf-8').read(), 'build', 'exec'), b)
       exec(compile(open(R + r'\tools\fusion\export_product.py', encoding='utf-8').read(), 'export', 'exec'), x)
       doc, design = b['build'](app)
       print([(s.name, s.isFullyConstrained) for s in design.rootComponent.sketches])
       print(json.dumps(x['export_all'](design, P, '<slug>', 1)))
   ```

   Test eerst bouwen en parameters wijzigen, en exporteer pas als het model goed is.
6. Volgorde is vast: parametrisch in Fusion, dan STL, dan echt slicen in Bambu Studio.
   `python tools/qc.py <id>` controleert dat, plus gewicht, materiaal, printtijd en supports. Daarna de visuele stap uit docs/QUALITY_CONTROL.md.
7. Maak de studiorenders met `python tools/render.py <id> --color <kleur van het filament>` en bekijk ze.
   Gebruik hiervoor geen AI-beeldgenerator: de render moet uit de STL zelf komen. Een render is een extra
   afbeelding, nooit een foto van een print. Zet renders niet in `photos/`.
   Schrijf `docs/<slug>_vNN_beschrijving.md`: doel, maten, printinstellingen, wat niet getest is,
   en een concepttekst voor MakerWorld.
8. `python tools/factory.py freeze <id>`. Fout gevonden na bevriezen: `newversion <id> --reason "..."`.
9. Leg render, beide teststatussen, gewicht, printtijd, originaliteit en twijfelpunten voor aan de gebruiker. Stop hier.
10. Na akkoord: `status <id> Approved --approval "<citaat>"`. De gebruiker print, test en maakt foto's.
11. Meldt de gebruiker het testresultaat: `physical <id> --result geslaagd|mislukt --quote "<citaat>"`.
12. Publicatiecontrole: `pubcheck <id>` maakt een formulier. Lees de regels op dat moment opnieuw en vul
    per punt `ok` en `evidence` in. Weet je iets niet, laat het open en vraag het. Het formulier is 7 dagen geldig.
13. De gebruiker beslist over publicatie en publiceert. Daarna
    `status <id> Published --approval "<citaat>" --url https://makerworld.com/...`

Mislukt een export halverwege, verwijder dan niets. Maak een nieuwe bestandsversie of overleg.

## Omgeving (gecontroleerd op 2027-01-01)

- Fusion 2705.1.25 met licentie Personal. Script, meten, F3D, STEP, STL, 3MF en schermrenders werken.
  Fusion moet openstaan, zonder open opdrachtvenster.
- Bambu Studio 02.09.02.62 slicet via de opdrachtregel. `qc.py` voegt de profielketens samen, omdat
  de CLI losse profielen met `inherits` niet volledig inleest.
- Python 3.14 met numpy. Geen Blender, dus renders zijn eenvoudige Fusion-weergaven.
- Printer: **Bambu Lab P1S**, 0,4 mm nozzle, PLA, bouwvolume 256 x 256 x 256 mm (opgave gebruiker).
  Het P1S-profiel van Bambu Studio staat maximaal 250 mm hoogte toe en houdt linksvoor 18 x 28 mm vrij.
  De nozzle van 0,4 mm en de Textured PEI-plaat zijn door de gebruiker bevestigd (2027-01-01).
- Het procesprofiel heet `0.20mm Standard @BBL X1C`. Dat is het profiel dat Bambu Studio voor de P1S kiest.

## Regels van buitenaf (gelezen op 2027-01-01, opnieuw lezen voor elke publicatie)

Bronnen: [Community Guidelines](https://makerworld.com/en/community-guidelines),
[Model Upload](https://wiki.bambulab.com/en/makerworld/tutorials/model-upload-guidelines),
[Print Profile](https://wiki.bambulab.com/en/makerworld/tutorials/print-profile-upload),
[Fusion Personal](https://www.autodesk.com/products/fusion-360/personal). Gewone ophaaltools worden
geweigerd; de ingebouwde browser kan ze lezen.

- **Foto's:** minstens drie foto's van de echte, complete print uit verschillende hoeken. Een render als
  cover mag als die nauw met het model overeenkomt; een echte foto wordt aangeraden. Het printprofiel
  vraagt ook minstens één foto van een print met dat profiel.
- **Geen overspoeling:** geen reeksen modellen met hetzelfde kernontwerp, geen kopieën, en geen model
  opsplitsen in losse uploads.
- **Printprofiel:** printbaar, compleet en passend bij titel, kleuren en foto's. Eén profiel voor de
  X1- en P1-serie is genoeg. Geen woorden als "fast", "best", "perfect" of "official" in de titel.
- **Licentie:** juist uploadtype (Original of remix), geen inbreuk, geen beelden van anderen.
- **AI-vermelding:** de oude AI-beleidspagina gaf een 404 en de gelezen richtlijnen noemen geen
  AI-label voor modellen. Secundaire bronnen melden dat grotendeels door AI gemaakte modellen een label
  moeten krijgen. Kijk dus in het uploadformulier en vermeld AI-gebruik eerlijk.
- **Fusion Personal:** alleen voor persoonlijke, niet-commerciële projecten, door mensen die minder dan
  1.000 dollar per jaar genereren. Die grens is geen toestemming om te verkopen. Of MakerWorld-punten
  commercieel gebruik zijn, zegt de pagina niet; de gebruiker moet dat bij Autodesk navragen.
