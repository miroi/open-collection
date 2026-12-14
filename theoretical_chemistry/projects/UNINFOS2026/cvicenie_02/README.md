vičenie 02 – benchmark optimalizácie molekuly vody

## Cieľ

Porovnať optimalizáciu rovnakej počiatočnej geometrie H₂O tromi metódami:
- MACE-MP (`small`, CPU, `float64`)
- MOPAC (PM7)
- NWChem (DFT B3LYP/6-31G*)

Skript porovnáva výslednú dĺžku O–H, uhol H–O–H, RMSD voči referenčnej geometrii a čas výpočtu.

## Súbory

- `benchmark_h2o.py` – vykoná tri výpočty po sebe a vytlačí súhrnnú tabuľku.
- `benchmark_h2o.py_logfileSAVED` – uložený príklad výsledkov vrátane časov na konkrétnom stroji.

## Požiadavky

Python, NumPy, PyTorch, ASE, `mace-torch`, MOPAC, NWChem a MPI runtime. NWChem musí byť spustiteľný príkazom nastaveným v premennej `NWCHEM_COMMAND`.

## Spustenie

```bash
python benchmark_h2o.py
```

Uloženie výstupu:

```bash
python benchmark_h2o.py > benchmark_h2o.log 2>&1
```

## Interpretácia

Nižšia geometrická odchýlka neznamená automaticky vyššiu všeobecnú presnosť metódy. Výsledok závisí od zvolenej molekuly, referenčných dát, teórie, bázy/modelu, konvergenčných kritérií a hardvéru. Časové porovnanie je platné predovšetkým pre uvedenú konfiguráciu a konkrétny beh.

## Reprodukovateľnosť

Skript meria čas jednotlivých optimalizácií, ale nezaznamenáva všetky verzie softvéru ani systémové parametre. Odporúča sa doplniť výpis verzií, presný model MACE, konvergenčné nastavenia a export výsledkov do CSV/JSON. Pred benchmarkom overte, že všetky metódy dostávajú identickú počiatočnú geometriu.

