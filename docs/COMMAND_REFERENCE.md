# Opdrachten

Vervang `[productnummer]` door het nummer dat Claude noemt, zoals `MW-0001`. Tekst tussen haakjes vul je zelf in.

## Opdrachten voor Claude

### Product genereren

| Zeg tegen Claude | Wat er gebeurt |
|---|---|
| Ontwerp één nieuw product volgens CLAUDE.md voor dit probleem: [probleem en maten]. Stop voor mijn oordeel. | De route van onderzoek tot en met voorstel |
| Bedenk drie ideeën voor [onderwerp] en zoek wat er al bestaat. Maak nog niets aan. | Alleen onderzoek en advies |
| Maak een technische test voor [wat je wilt meten]. | Een testproduct dat niet gepubliceerd kan worden |

### Product analyseren

| Zeg tegen Claude | Wat er gebeurt |
|---|---|
| Leg de laatste controle van MW-0001 uit in gewone taal. Wijzig niets. | Claude leest het laatste rapport |
| Welke risico's of ongeteste punten heeft MW-0001? | Claude vergelijkt beschrijving, model en rapport |
| Controleer of de originaliteitsbeoordeling van [productnummer] compleet is. | Claude controleert het formulier. Voor de kabelkam bestaat er geen |

### Product verbeteren

| Zeg tegen Claude | Wat er gebeurt |
|---|---|
| Maak een nieuwe versie van [productnummer] waarin [wijziging]. Behoud de oude versie. | Nieuwe versie met nieuwe bestanden. De huidige versie moet bevroren zijn en in Pending staan |
| Stel drie verbeteringen voor waarmee [productnummer] minder filament gebruikt. Voer nog niets uit. | Alleen advies |

### Renders maken

| Zeg tegen Claude (of een andere AI) | Wat er gebeurt |
|---|---|
| Maak studiorenders van MW-0001 in [kleur]. | Vier beelden uit de STL in de map `renders`, als extra bij je printfoto's |

### Product controleren

| Zeg tegen Claude | Wat er gebeurt |
|---|---|
| Voer de volledige controle opnieuw uit voor MW-0001. | Nieuw rapport en nieuwe proefslice |
| Mijn testprint van [productnummer] is [geslaagd/mislukt]: [wat zag je?]. Leg dit vast. | Je melding wordt letterlijk bewaard |
| Bereid de publicatiecontrole voor [productnummer] voor. Publiceer niets. | Een formulier met zes punten |

### Productinformatie opvragen

| Zeg tegen Claude | Wat er gebeurt |
|---|---|
| Geef gewicht, printtijd, maten en teststatus van MW-0001. | Gegevens uit het laatste rapport |
| Waar staan de STL en het 3MF met P1S-instellingen van MW-0001? | De bestandslocaties |
| Schrijf een Engelse titel, beschrijving en tags voor [productnummer]. Noem niets dat niet getest is. | Een tekstvoorstel |

### Projectstatus controleren

| Zeg tegen Claude | Wat er gebeurt |
|---|---|
| Toon alle producten met hun status en beide teststatussen. | Claude gebruikt `list` |
| Controleer of alle bevroren bestanden ongewijzigd zijn. | Claude gebruikt `verify` |
| Controleer of Fusion, Python en Bambu Studio klaar zijn. Wijzig niets. | Controle voordat je begint |

### Status wijzigen

| Zeg tegen Claude | Voorwaarde |
|---|---|
| Ik keur [productnummer] goed. Zet het op Approved. | Technisch gecontroleerd en bevroren, geen technische test |
| Zet [productnummer] terug naar Pending. | Het staat in Approved of Archive |
| Stop met [productnummer] en zet het in Archive. | Kan vanuit elke andere status |
| Ik geef akkoord voor publicatie van [productnummer] en heb het online gezet. Dit is de link: [link]. | Staat in Approved, geslaagde testprint, drie foto's en complete publicatiecontrole |

Claude kan niet zelf naar MakerWorld uploaden.

## Commando's voor PowerShell

Je hebt deze meestal niet nodig, want Claude voert ze uit. Begin altijd in de projectmap:

```powershell
cd "$HOME\Documents\MakerWorld-AI"
```

### Alleen kijken

Alle producten tonen:

```powershell
python tools\factory.py list
```

Bevroren bestanden controleren:

```powershell
python tools\factory.py verify
```

Alle opdrachten van het productbeheer bekijken:

```powershell
python tools\factory.py --help
```

### Veilig, maar er worden bestanden bijgewerkt

De kabelkam opnieuw controleren. Dit voegt een rapport en proefslice toe:

```powershell
python tools\qc.py MW-0001
```

Studiorenders maken (kleuren: blauw, oranje, rood, groen, geel, wit, grijs, zwart of `#rrggbb`):

```powershell
python tools\render.py MW-0001 --color oranje
```

Eén beeld van een los STL-bestand:

```powershell
python tools\render.py --stl pad\naar\model.stl --out beeld.png
```

Het overzicht in `PROJECT_HISTORY.md` opnieuw maken:

```powershell
python tools\factory.py history
```

### Een back-up maken

Dit maakt een kopie met datum en tijd naast de projectmap:

```powershell
Copy-Item -Recurse "$HOME\Documents\MakerWorld-AI" "$HOME\Documents\MakerWorld-AI_backup_$(Get-Date -Format 'yyyy-MM-dd_HHmm')"
```

Kopieer de back-up daarna ook naar een usb-schijf of andere computer.

### Liever via Claude

De opdrachten `new`, `originality`, `freeze`, `newversion`, `physical`, `pubcheck` en `status` bestaan ook in `factory.py`. Ze leggen besluiten vast of veranderen producten. Laat Claude ze uitvoeren, zodat de volgorde klopt.

De scripts `export_product.py` en `cable-comb-3_v01_build.py` werken alleen binnen Fusion. Start ze niet in PowerShell.
