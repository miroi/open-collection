# MOPAC – optimalizácia geometrie etanolu metódou PM7

## Cieľ

Optimalizovať geometriu molekuly etanolu pomocou semiempirickej metódy PM7 v MOPAC a porovnať vybrané väzbové dĺžky a uhly s referenčnými experimentálnymi hodnotami.

## Súbory

- `test_mopac.py` – vytvorí etanol, naruší počiatočnú geometriu, spustí MOPAC cez ASE a optimalizuje geometriu algoritmom BFGS.
- `test_mopac.py_logfile` – príklad výstupu s počtom krokov, RMSD a tabuľkou odchýlok.

## Požiadavky

Python, NumPy, ASE a nainštalovaný MOPAC dostupný cez konfiguráciu ASE. Skript používa premennú `OMP_NUM_THREADS` a požaduje podporu nastavenia počtu vlákien v MOPAC.

## Spustenie

```bash
python test_mopac.py
```

Na uloženie výstupu:

```bash
python test_mopac.py > test_mopac.py_logfile 2>&1
```

## Výstup

Porovnávajú sa dĺžky C–C, C–O, O–H a uhly C–C–O a C–O–H. Skript vypisuje rozdiely a percentuálne odchýlky od referenčných hodnôt.

## Odporúčanie

Referenčné hodnoty a označenie konformácie etanolu by mali byť doložené presným zdrojom. Pri porovnaní RMSD treba overiť, že referenčná a optimalizovaná štruktúra majú rovnaké poradie atómov a zodpovedajúcu konformáciu.

