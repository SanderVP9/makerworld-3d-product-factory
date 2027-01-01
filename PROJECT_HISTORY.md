# Projectgeschiedenis

Overzicht van alle ontworpen producten. Het deel tussen de AUTO-markeringen wordt door
`tools/factory.py` gemaakt uit de `product.json` van elk product. Wijzig dat deel niet met de hand.

<!-- AUTO:BEGIN -->
| ID | Product | Soort | Versie | Status | Technisch | Fysiek | Filament | Printtijd | Aangemaakt | MakerWorld |
|---|---|---|---|---|---|---|---|---|---|---|
| [MW-0001](products/Pending/MW-0001_cable-comb-3/) | Kabelkam voor 3 kabels | test | v01 | Pending | Technisch gecontroleerd | Nog niet fysiek getest | 1.71 g | 4.4 min | 2027-01-01 | - |

### Logboek

- 2027-01-01 14:40 MW-0001 v01: Aangemaakt
- 2027-01-01 14:42 MW-0001 v01: Kwaliteitscontrole r01: geslaagd
- 2027-01-01 14:43 MW-0001 v01: Versie bevroren (12 bestanden)
- 2027-01-01 14:50 MW-0001 v01: Gemarkeerd als technische test; printer in configuratie gecorrigeerd naar P1S
- 2027-01-01 14:50 MW-0001 v01: Kwaliteitscontrole r02 (Bambu Lab P1S): geslaagd
<!-- AUTO:END -->

## Besluiten en lessen

Handmatig bijhouden, nieuwste onderaan.

- 2027-01-01: Projectmap ingericht. De map was leeg, er zijn geen bestaande bestanden gewijzigd.
- 2027-01-01: Printer gecorrigeerd naar Bambu Lab P1S (opgave gebruiker). MW-0001 opnieuw gesliced als
  run r02; de oude resultaten zijn bewaard.
- 2027-01-01: Originaliteitsfase, teststatussen en publicatiecontrole toegevoegd. Les: het veld
  `support_used` van Bambu Studio zegt alleen dat de optie aanstond; tel supports in de G-code.
