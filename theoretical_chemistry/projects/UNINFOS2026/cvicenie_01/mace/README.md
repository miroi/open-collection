# MACE – optimalizácia geometrie vody

## Cieľ

Overiť spustenie modelu MACE-MP cez ASE a optimalizovať mierne narušenú geometriu molekuly vody (H₂O). Výsledná geometria sa porovná s uvedenými experimentálnymi hodnotami.

## Súbory

- `test_mace.py` – vytvorí molekulu, náhodne naruší jej geometriu, nastaví MACE-MP (`small`, CPU, `float64`), vykoná optimalizáciu BFGS a vypíše porovnanie.
- `test_mace.py_logfile` – uložený príklad výstupu z behu.

## Požiadavky

Python, NumPy, PyTorch, ASE a `mace-torch`; potrebný je aj prístup k príslušnému MACE modelu, ktorý môže byť pri prvom spustení stiahnutý alebo pripravený podľa konfigurácie MACE.

## Spustenie

```bash
python test_mace.py
```

Uloženie výstupu do logu:

```bash
python test_mace.py > test_mace.py_logfile 2>&1
```

## Výstup

Skript vypíše celkovú energiu, dĺžku O–H väzby, uhol H–O–H, odchýlky od referenčných hodnôt a RMSD po zarovnaní geometrie.

## Poznámky

Skript používa CPU a `float64`, čo môže byť pomalšie, ale je zvolené pre výpočty geometrie. Upozornenia knižníc sú v programe globálne potlačené; pri diagnostike problémov odporúčame ich dočasne povoliť.

