# NWChem – optimalizácia a vibrácie molekuly H₂

## Cieľ

Ukážka výpočtu na molekule vodíka pomocou DFT v programe NWChem, s metódou B3LYP a bázou 6-31G*. Skript optimalizuje vzdialenosť H–H a následne vypočíta harmonickú vibračnú frekvenciu pomocou konečných diferencií.

## Súbory

- `test_nwchem.py` – nastaví počet MPI procesov, spustí optimalizáciu cez ASE/BFGS a výpočet vibrácií.
- `test_nwchem.py_logfile` – príklad výstupu vrátane porovnania s referenčnými hodnotami.

## Požiadavky

Python, NumPy, ASE, funkčný NWChem a MPI (`mpirun`). Skript nastavuje `NWCHEM_COMMAND` na `mpirun -np <počet jadier> nwchem`; tento príkaz treba prispôsobiť konkrétnej inštalácii.

## Spustenie

```bash
python test_nwchem.py
```

Log možno uložiť príkazom:

```bash
python test_nwchem.py > test_nwchem.py_logfile 2>&1
```

## Čo sledovať

Výstup uvádza čas behu, počet optimalizačných krokov, rovnovážnu dĺžku H–H a vypočítanú vibračnú frekvenciu spolu s rozdielom a percentuálnou odchýlkou od referencie.

## Upozornenie

Skript odstráni existujúci adresár `vib_h2` pred výpočtom vibrácií. Spúšťajte ho v pracovnom adresári, kde je možné tieto dočasné dáta bezpečne obnoviť alebo odstrániť.

