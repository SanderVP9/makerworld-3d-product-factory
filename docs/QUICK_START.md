# Snel beginnen

Is dit je eerste keer? Doe dan eerst de [installatie](../README.md#installatie).

Met deze stappen kun je binnen enkele minuten een eerste opdracht geven. Het ontwerpen zelf duurt langer.

## 1. Open de programma's

1. Start **Autodesk Fusion**. Wacht tot het geladen is en sluit openstaande opdrachtvensters.
2. Start **Claude Desktop** en klik op **Code**.
3. Klik op **New session** en kies de lokale omgeving (**Local**).
4. Kies **Open folder…** en selecteer de map waarin je dit project hebt gezet, bijvoorbeeld `MakerWorld-AI` in Documenten.

Laat Claude en Fusion open. Bambu Studio hoeft niet open te staan. Knopnamen kunnen per versie iets afwijken.

## 2. Controleer of alles werkt

Typ aan Claude:

> Controleer of de fabriek klaar is voor gebruik: voer verify en list uit, test de verbinding met Fusion en kijk of Bambu Studio op de ingestelde plek staat. Wijzig niets en maak geen nieuw product.

Werkt iets niet? Kijk in [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## 3. Vraag om een product

Vervang het voorbeeld door je eigen probleem en maten:

> Ontwerp één nieuw product volgens CLAUDE.md: een clip die een laadkabel aan de rand van mijn bureau houdt. Het bureaublad is 25 mm dik en de kabel is 4 mm dik. Zonder support en het liefst onder 15 gram. Doe eerst het originaliteitsonderzoek en stop als je mijn oordeel nodig hebt.

Claude zoekt vergelijkbare modellen, ontwerpt, exporteert en controleert. Lijkt het idee te veel op iets bestaands, dan stopt Claude en legt het uit.

## 4. Beoordeel het resultaat

Bekijk de renders, het gewicht, de printtijd en wat nog niet getest is. Gebruik in je antwoord het nummer dat Claude noemt:

- **Goedkeuren:** "Ik keur [productnummer] goed. Zet het op Approved."
- **Aanpassen:** "Maak een nieuwe versie van [productnummer] waarin [wijziging]. Behoud de oude versie."
- **Stoppen:** "Stop met [productnummer] en zet het in Archive."

Voor nette plaatjes bij je publicatie vraag je: "Maak studiorenders van [productnummer] in [kleur]." Dat zijn extra afbeeldingen, geen vervanging voor foto's van de echte print.

## 5. Print en test

1. Open in Bambu Studio het nieuwste `slicetest_...3mf` uit de map `docs` van het product.
2. Controleer of er **Bambu Lab P1S**, nozzle **0,4 mm** en **Textured PEI Plate** staat.
3. Kies je filament, slice opnieuw en start zelf de testprint.
4. Maak minstens drie foto's vanuit verschillende hoeken en zet ze in de map `photos` van het product.
5. Meld het echte resultaat:

   > Mijn testprint van [productnummer] is [geslaagd/mislukt]: [wat ging goed en wat niet]. Leg dit vast.

## 6. Publiceer

Vraag Claude om de publicatiecontrole voor te bereiden. Upload het product daarna zelf en geef Claude je akkoord met de MakerWorld-link. Hoofdstuk 9 van de [handleiding](MakerWorld_3D_Product_Factory_Gebruikershandleiding.pdf) legt dit stap voor stap uit.
