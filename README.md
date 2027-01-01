# MakerWorld 3D Product Factory

Laat Claude originele 3D-modellen ontwerpen in Autodesk Fusion, controleren met Python en proefslicen in Bambu Studio. Jij beslist wat er goedgekeurd, geprint en gepubliceerd wordt.

![Kabelkam, het testmodel uit dit project](products/Pending/MW-0001_cable-comb-3/renders/cable-comb-3_v01_iso.png)

## Wat kan het?

- Nieuwe modellen parametrisch tekenen in Fusion, via de Fusion MCP-koppeling.
- F3D, STEP, STL, 3MF en renders exporteren zonder bestaande bestanden te overschrijven.
- Nette studiorenders maken uit de STL, voor bij je printfoto's op MakerWorld.
- Geometrie, maten, wanddikte, overhang en supports controleren.
- Gewicht en printtijd berekenen met een echte proefslice in Bambu Studio.
- Producten en versies bijhouden in Pending, Approved, Published en Archive.
- Vastleggen of een idee origineel genoeg is en of een publicatie compleet is.

De fabriek uploadt niets naar MakerWorld. Printen, testen, fotograferen en publiceren doe je zelf.

## Stand van het project

Versie 1.0.0 bevat één product: een kabelkam als technische test. Die is **technisch gecontroleerd**, maar **nog niet fysiek getest**. Er is nog geen echt product door de volledige route gegaan. De actuele stand staat in [PROJECT_HISTORY.md](PROJECT_HISTORY.md).

## Renders voor MakerWorld

![Studiorender van de kabelkam](products/Pending/MW-0001_cable-comb-3/renders/cable-comb-3_v01_studio_hero_blauw.png)

Eén commando maakt vier beelden van 1600 x 1200 pixels in de map `renders` van het product:

```powershell
python tools\render.py MW-0001 --color blauw
```

Dit heeft geen Fusion, Claude of AI-beeldgenerator nodig, alleen Python en numpy. Het werkt dus ook als je een andere AI gebruikt, of geen. De render komt rechtstreeks uit de STL. Het is geen foto: gebruik hem als extra afbeelding naast de foto's van je echte print.

## Wat heb je nodig?

| Onderdeel | Toelichting |
|---|---|
| Windows | Gemaakt en getest op Windows 11 |
| [Claude Desktop](https://claude.com/download) | Met toegang tot Claude Code. Daarvoor is een betaald abonnement nodig |
| [Autodesk Fusion](https://www.autodesk.com/products/fusion-360/overview) | Met de Fusion MCP Server aan |
| [Bambu Studio](https://bambulab.com/en/download/studio) | Getest met versie 02.09.02.62 |
| [Python](https://www.python.org/downloads/) | Getest met versie 3.14 |
| Printer | Ingesteld op een Bambu Lab P1S, 0,4 mm nozzle, Textured PEI-plaat en PLA |

Andere printer, nozzle of materiaal? Laat Claude eerst `config/factory.json` aanpassen en de controles testen.

## Installatie

1. Download het project. Dit kan met Git:

   ```powershell
   git clone https://github.com/SanderVP9/makerworld-3d-product-factory.git "$HOME\Documents\MakerWorld-AI"
   ```

   Gebruik je geen Git? Kies dan op GitHub **Code > Download ZIP** en pak de map uit als `MakerWorld-AI` in Documenten.

2. Open PowerShell in de projectmap:

   ```powershell
   cd "$HOME\Documents\MakerWorld-AI"
   ```

3. Installeer de rekenhulp numpy:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Controleer de bestanden. Je hoort een regel te zien die begint met `OK`:

   ```powershell
   python tools\factory.py verify
   ```

5. Zet in Fusion bij **Preferences > General > API** de **Fusion MCP Server** aan.
6. Installeer in Claude Desktop de connector **Autodesk Fusion**.

## Je eerste opdracht

Open Fusion. Open daarna de projectmap in Claude Desktop, bij **Code**, als lokale sessie. Vraag eerst:

> Controleer of de fabriek klaar is voor gebruik. Test Fusion, Python en Bambu Studio. Wijzig niets.

Werkt alles? Volg dan [QUICK_START.md](docs/QUICK_START.md).

## Documentatie

- [Volledige gebruikershandleiding (PDF)](docs/MakerWorld_3D_Product_Factory_Gebruikershandleiding.pdf)
- [Snel beginnen](docs/QUICK_START.md)
- [Alle opdrachten](docs/COMMAND_REFERENCE.md)
- [Problemen oplossen](docs/TROUBLESHOOTING.md)
- [Kwaliteitscontrole](docs/QUALITY_CONTROL.md)
- [Wijzigingen per versie](CHANGELOG.md)

## Mappen

```text
CLAUDE.md             werkafspraken voor Claude
AGENTS.md             verwijzing voor andere AI's
PROJECT_HISTORY.md    overzicht van producten en logboek
config/               printer, profielen en limieten
docs/                 handleidingen
products/             producten per status
tools/                productbeheer, controle, renders en Fusion-export
```

## Bekende beperkingen

- Een geëxporteerde versie die wordt afgekeurd voordat ze bevroren is, kan nu niet met een standaardcommando worden vervangen.
- Gewicht en printtijd zijn schattingen. Sterkte en pasvorm moet je zelf testen.
- De fabriek maakt geen automatische back-ups.

## Meehelpen

Ideeën en verbeteringen zijn welkom. Lees eerst [CONTRIBUTING.md](CONTRIBUTING.md).

## Licentie

Dit project valt onder de [Apache License 2.0](LICENSE). Je mag het gebruiken, aanpassen en delen als je de licentievoorwaarden volgt. De Engelse licentietekst is leidend.

Dit is een onafhankelijk project. Het is niet gemaakt of goedgekeurd door Bambu Lab, MakerWorld, Autodesk of Anthropic. Hun namen en merken zijn van de eigenaren. Voor hun software en diensten gelden eigen voorwaarden.
