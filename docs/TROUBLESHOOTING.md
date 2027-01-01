# Problemen oplossen

Verwijder niets en haal geen bestand van alleen-lezen af. Kopieer de foutmelding naar Claude en typ:

> Leg uit wat er mis is en wijzig nog niets.

Ga voor de commando's hieronder eerst naar de projectmap:

```powershell
cd "$HOME\Documents\MakerWorld-AI"
```

## Fusion MCP is niet verbonden

1. Open Fusion en wacht tot alles geladen is.
2. Ga in Fusion naar **Preferences > General > API**. Het vakje **Fusion MCP Server** moet aan staan.
3. Controleer in Claude Desktop of de connector **Autodesk Fusion** aan staat en poort 27182 gebruikt.
4. Sluit Claude Desktop helemaal af, open het opnieuw en begin een nieuwe sessie.

Zo test je of Fusion luistert:

```powershell
Test-NetConnection 127.0.0.1 -Port 27182
```

`TcpTestSucceeded : True` betekent dat Fusion bereikbaar is. Kijk dan vooral naar Claude. Bij `False` begin je in Fusion.

## Fusion 360 reageert niet

1. Kijk of er een melding of opdrachtvenster open staat. Druk op Esc of sluit het.
2. Wacht even als Fusion nog rekent.
3. Sla je eigen werk op als dat kan.
4. Blijft Fusion vastzitten, start het dan opnieuw. Niet-opgeslagen werk kan verloren gaan.
5. Laat Claude eerst kijken welke bestanden al gemaakt zijn.

## Claude kan geen model maken

1. Controleer de verbinding met Fusion.
2. Controleer of de sessie lokaal is en de hoofdmap `MakerWorld-AI` open staat.
3. Geef ontbrekende maten.
4. Vraag Claude de exacte fout uit te leggen en het ontwerp eenvoudiger te maken.

## De STL-export mislukt

- **"Bestaat al, niets overschreven":** de beveiliging werkt. Verwijder het bestaande bestand niet.
- **Geen STL:** controleer of Fusion open is, het juiste model actief is en de schijf niet vol is.
- Vraag Claude welke bestanden wel gelukt zijn en wat er in het CAD-rapport staat.

## Bambu Studio kan een bestand niet slicen

1. Lees de tekst achter `FOUT slicet in Bambu Studio`.
2. Open de STL zelf in Bambu Studio en kijk of het model heel is en past.
3. Controleer of het programma op de ingestelde plek staat:

   ```powershell
   Test-Path "C:\Program Files\Bambu Studio\bambu-studio.exe"
   ```

4. Is het antwoord `False`, of is Bambu Studio pas bijgewerkt? Laat Claude het pad en de profielnamen in `config\factory.json` controleren.

## Een Python-script geeft een foutmelding

| Melding | Oorzaak | Oplossing |
|---|---|---|
| `GEWEIGERD: ...` | Een voorwaarde klopt niet | Lees de reden. Dit is een beveiliging |
| `can't open file` | Je staat in de verkeerde map | Voer eerst het `cd`-commando bovenaan uit |
| Python wordt niet herkend | Python is niet gevonden | Test met `python --version` en vraag Claude om hulp |
| `No module named 'numpy'` | Een rekenhulp ontbreekt | Voer `python -m pip install numpy` uit |
| `IndexError` bij `qc.py` | Het productnummer ontbreekt | Gebruik bijvoorbeeld `python tools\qc.py MW-0001` |
| `0 producten gevonden` | Het nummer bestaat niet | Bekijk de nummers met `python tools\factory.py list` |
| `PermissionError` | Een bestand of map is in gebruik of beveiligd | Sluit programma's die het gebruiken. Haal alleen-lezen niet weg |

## Een model wordt afgekeurd

1. Zoek in het resultaat de regels met `FOUT`.
2. Vraag Claude welk deel van het ontwerp de oorzaak is.
3. Laat het ontwerp verbeteren. Verhoog niet zomaar een grens.

**Bekende beperking:** is een afgekeurde versie al geëxporteerd, maar nog niet bevroren, dan bestaat er geen commando om die poging te vervangen. Laat Claude stoppen en een oplossing voorstellen. Verwijder zelf niets.

## Een bestand ontbreekt of is gewijzigd

Controleer alle bevroren bestanden:

```powershell
python tools\factory.py verify
```

1. Bij `ONTBREEKT` kijk je eerst in de Prullenbak.
2. Zet anders precies dat bestand terug uit je back-up, op dezelfde plek.
3. Bij `GEWIJZIGD` heb je het oorspronkelijke bestand uit je back-up nodig. Bewaar het gewijzigde bestand eerst ergens anders.
4. Voer `verify` opnieuw uit.

Een opnieuw geëxporteerd bestand met dezelfde naam is vrijwel nooit exact gelijk en wordt dan nog steeds afgekeurd.

## Een product staat in de verkeerde map

De map bepaalt de status. `verify` ziet het niet als je een map met de hand hebt verplaatst.

1. Zoek in `PROJECT_HISTORY.md` de laatste officiële stap, zoals `Pending -> Approved`.
2. Is de map zonder het script verplaatst? Zet hem terug in de map van die laatste stap. Is er nog geen stap gelogd, dan is dat `Pending`.
3. Werk het overzicht bij en controleer de bestanden:

   ```powershell
   python tools\factory.py history
   ```

   ```powershell
   python tools\factory.py verify
   ```

4. Laat Claude daarna de echte statuswijziging doen.
