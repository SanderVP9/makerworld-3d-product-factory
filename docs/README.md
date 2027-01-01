# Documentatie

| Bestand | Waarvoor |
|---|---|
| [Gebruikershandleiding (PDF)](MakerWorld_3D_Product_Factory_Gebruikershandleiding.pdf) | Volledige uitleg met schema's en afbeeldingen |
| [QUICK_START.md](QUICK_START.md) | Je eerste opdracht geven |
| [COMMAND_REFERENCE.md](COMMAND_REFERENCE.md) | Opdrachten voor Claude en PowerShell |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | Problemen oplossen |
| [QUALITY_CONTROL.md](QUALITY_CONTROL.md) | Het controleproces dat Claude volgt |

De installatie staat in de [README van het project](../README.md#installatie).

## De PDF aanpassen

De tekst van de PDF staat in `bron/inhoud.py`, de vormgeving en schema's staan in `bron/build.py`. Je hebt Google Chrome nodig en twee extra Python-onderdelen:

```powershell
python -m pip install playwright pypdf
```

Maak de PDF daarna opnieuw vanuit de projectmap:

```powershell
python docs\bron\build.py
```
