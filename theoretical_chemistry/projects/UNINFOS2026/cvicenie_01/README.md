# Cvičenie 01 – inštalácia a overenie výpočtového prostredia

Cvičenie obsahuje tri samostatné testy molekulového modelovania cez ASE:

| Podadresár | Nástroj/metóda | Molekula | Čo skript overuje |
|---|---|---|---|
| [`mace/`](mace/README.md) | MACE-MP | H₂O | Optimalizáciu geometrie a porovnanie s experimentálnou geometriou |
| [`nwchem/`](nwchem/README.md) | NWChem, DFT B3LYP/6-31G* | H₂ | Optimalizáciu väzby H–H a výpočet vibračnej frekvencie |
| [`mopac/`](mopac/README.md) | MOPAC PM7 | etanol | Optimalizáciu geometrie a porovnanie interných súradníc |

## Prostredie

Pôvodné poznámky uvádzajú Linux, Miniforge/Conda, Python 3.12 a testovanie na AMD Phenom II X6. Inštalačné príkazy sú v tejto dokumentácii zachované ako orientačný základ; kombinácia verzií balíkov a externých programov sa môže časom meniť.

Základné balíky a nástroje:
- Python, NumPy a ASE
- PyTorch CPU a `mace-torch`
- MOPAC
- NWChem a MPI runtime pre paralelné spustenie NWChem

## Spustenie

Prejdite do adresára konkrétneho testu a spustite príslušný skript, napríklad:

```bash
cd mace
python test_mace.py
```

Analogicky použite `python test_nwchem.py` alebo `python test_mopac.py` v príslušnom adresári. Logy v archíve vznikli presmerovaním výstupu skriptov; odporúčané presmerovanie:

```bash
python test_mace.py > test_mace.py_logfile 2>&1
```

## Očakávaný výsledok

Skripty vypisujú vypočítanú energiu alebo geometriu, rozdiely oproti referenčným hodnotám a/alebo čas výpočtu. Konkrétne hodnoty a časy závisia od hardvéru, verzií programov a nastavenia.

## Odporúčané vylepšenia

- Zaznamenať presné verzie Pythonu, ASE, MACE, PyTorch, MOPAC a NWChem.
- Uviesť zdroje a presnú definíciu experimentálnych referenčných hodnôt.
- Logy pomenovať jednotne a doplniť dátum, systém a konfiguráciu.
- Pridať kontrolu návratového kódu a zrozumiteľné hlásenie pri chýbajúcej závislosti.

