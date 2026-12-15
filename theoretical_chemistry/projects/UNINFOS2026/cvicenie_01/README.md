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

## Conda/Python prostredie – nainštalované balíky

Nasledujúci zoznam je zachytený výpisom `pip list` z aktívneho prostredia `myenv`. Verzie predstavujú konkrétny testovaný snapshot, nie univerzálne odporúčané alebo garantovane kompatibilné verzie. Balíky sú rozdelené podľa ich hlavnej úlohy; niektoré sú priamymi závislosťami cvičenia, iné sa inštalujú automaticky ako závislosti ďalších knižníc.

### Kľúčové balíky pre molekulové modelovanie

| Balík | Verzia | Úloha |
|---|---:|---|
| `ase` | 3.30.0 | Atomic Simulation Environment – tvorba a správa atómových štruktúr, rozhranie ku kalkulátorom, optimalizácie a práca s výsledkami. |
| `mace-torch` | 0.3.17 | MACE – neurónový potenciál pre atomistické simulácie; v cvičení sa používa na výpočet energie a síl/geometrickú optimalizáciu. |
| `torch` | 2.15.0 | PyTorch – výpočtový a tensorový framework, na ktorom je implementovaný MACE. |
| `e3nn` | 0.4.4 | Knižnica pre equivariantné neurónové siete, využívaná modelmi MACE pri práci s geometrickými/vektorovými a tenzorovými vlastnosťami. |
| `numpy` | 2.3.5 | Základné numerické polia a vektorové/maticové operácie v Python-e. |
| `scipy` | 1.18.1 | Numerické algoritmy vrátane optimalizácie, vedeckých výpočtov a pomocných matematických funkcií. |
| `matscipy` | 1.3.1 | Pomocné nástroje pre materiálové a atomistické výpočty, nadväzujúce na ekosystém ASE. |
| `h5py` | 3.16.0 | Čítanie a zápis dát vo formáte HDF5; využiteľné pri práci s uloženými modelmi a dátami. |
| `lmdb` | 3.0.0 | Databázové úložisko typu key-value, používané niektorými ML workflowmi na efektívne ukladanie dát. |
| `gmpy2` | 2.3.2 | Rozšírené presné aritmetické operácie a podpora knižnice GMP/MPFR. |
| `sympy` | 1.14.0 | Symbolická matematika – algebraické výrazy, symbolické výpočty a matematické pomocné funkcie. |
| `mpmath` | 1.4.1 | Matematické funkcie s ľubovoľnou presnosťou; často závislosť ďalších numerických knižníc. |
| `opt_einsum` | 3.4.0 | Optimalizácia kontrakcií tensorov a Einsteinovej sumácie. |
| `opt-einsum-fx` | 0.1.4 | Doplnková integrácia/rozšírenie optimalizácie tensorových operácií v ML výpočtoch. |
| `networkx` | 3.7 | Práca s grafmi a sieťami; môže slúžiť ako pomocná závislosť pri spracovaní modelov. |
| `optree` | 0.20.0 | Manipulácia so štruktúrami typu tree/pytree, používaná v moderných ML knižniciach. |

### Vizualizácia, tabuľky a spracovanie dát

| Balík | Verzia | Úloha |
|---|---:|---|
| `matplotlib` | 3.10.9 | Tvorba grafov a vizualizácia výsledkov. |
| `contourpy` | 1.4.0 | Výpočty vrstevníc; závislosť Matplotlib. |
| `cycler` | 0.12.1 | Správa cyklov štýlov a vlastností grafov; závislosť Matplotlib. |
| `kiwisolver` | 1.5.1 | Constraint-based layout solver používaný pri rozmiestňovaní prvkov grafov. |
| `pillow` | 13.0.0 | Spracovanie rastrových obrázkov a obrazových súborov. |
| `pandas` | 3.1.2 | Tabuľkové dáta, DataFrame a import/export dát. |
| `prettytable` | 3.19.0 | Formátovanie tabuliek do čitateľného textového výstupu v termináli. |
| `pyparsing` | 3.3.3 | Parsovanie textu a gramatík; pomocná závislosť viacerých knižníc. |
| `fonttools` | 4.69.1 | Spracovanie fontov, využívané pri vykresľovaní grafov/textu. |
| `wcwidth` | 0.9.6 | Výpočet šírky Unicode znakov v termináli; pomocná závislosť formátovania výstupu. |
| `unicodedata2` | 18.0.0 | Rozšírená databáza Unicode znakov a ich vlastností. |
| `tzdata` | 2026.6 | Databáza časových pásiem používaná Python knižnicami. |

### PyTorch a tréningové pomocné knižnice

| Balík | Verzia | Úloha |
|---|---:|---|
| `torch-ema` | 0.3 | Implementácia exponenciálneho kĺzavého priemeru parametrov modelu (EMA), používaná v tréningových workflowoch. |
| `torchmetrics` | 1.9.0 | Výpočet metrík pre ML modely. |
| `lightning-utilities` | 0.15.3 | Pomocné utility používané ekosystémom PyTorch Lightning a súvisiacimi balíkmi. |
| `tqdm` | 4.70.1 | Zobrazovanie priebehu dlhších úloh pomocou progress barov. |
| `filelock` | 4.5.3 | Synchronizácia prístupu k súborom medzi procesmi; používa sa napr. pri sťahovaní alebo cache. |
| `fsspec` | 2026.9.0 | Abstraktné rozhranie pre prístup k lokálnym a vzdialeným súborovým systémom. |
| `Jinja2` | 3.1.6 | Šablónovací engine pre generovanie textov a konfiguračných výstupov. |
| `MarkupSafe` | 3.0.4 | Bezpečné spracovanie textu/HTML; závislosť Jinja2. |
| `ConfigArgParse` | 1.10.2 | Rozšírené spracovanie argumentov príkazového riadka s podporou konfiguračných súborov. |
| `python_hostlist` | 2.3.0 | Parsovanie zoznamov uzlov v syntaxi hostlist, užitočné v HPC/cluster prostredí. |

### Git, zostavovanie a všeobecné pomocné balíky

| Balík | Verzia | Úloha |
|---|---:|---|
| `GitPython` | 3.2.1 | Prístup ku Git repozitárom cez Python API. |
| `gitdb` | 4.0.12 | Backend pre prácu s Git objektovou databázou; závislosť GitPython. |
| `smmap` | 5.0.3 | Pamäťovo mapované súbory; pomocná závislosť gitdb. |
| `pathspec` | 1.1.1 | Porovnávanie ciest podľa vzorov, napr. pravidiel podobných `.gitignore`. |
| `packaging` | 26.4 | Pomocné nástroje pre verzie a metadáta Python balíkov. |
| `setuptools` | 84.2.1 | Nástroje na zostavovanie a distribúciu Python balíkov. |
| `wheel` | 0.48.0 | Formát a nástroje na tvorbu wheel distribúcií Python balíkov. |
| `scikit_build_core` | 1.1.2 | Backend zostavovania Python balíkov založených na C/C++ a CMake. |
| `pybind11` | 3.1.0 | Prepájanie C++ kódu s Python rozhraniami. |
| `pybind11-global` | 3.1.0 | Globálne dostupná distribúcia/konfigurácia pybind11 pre zostavovacie nástroje. |
| `orjson` | 3.13.0 | Rýchle kódovanie a dekódovanie JSON. |
| `PyYAML` | 6.0.4 | Čítanie a zápis konfigurácií vo formáte YAML. |
| `typing_extensions` | 4.16.0 | Dodatočné typové anotácie pre Python, ktoré nemusia byť dostupné v danej verzii jazyka. |
| `exceptiongroup` | 1.3.2 | Implementácia skupín výnimiek pre kompatibilitu so staršími verziami Pythonu. |
| `tomli` | 2.5.0 | Čítanie konfiguračného formátu TOML. |
| `python-dateutil` | 4.0.0 | Rozšírené parsovanie dátumov a práca s dátumami/časmi. |
| `munkres` | 1.1.4 | Algoritmus priradenia (Hungarian/Munkres), pomocná matematická knižnica. |
| `pip` | 26.3.1 | Inštalátor a správca Python balíkov. |
| `six` | — | V zozname uvedenom v zadaní sa nenachádza; nie je zahrnutý v tomto inventári. |

## Inštalácia všetkých potrebných balíkov naraz

Nasledujúci postup vytvorí nové Conda prostredie s Pythonom 3.12 a nainštaluje ASE, PyTorch (CPU), MOPAC, NWChem a MPI runtime. Následne do toho istého prostredia doinštaluje MACE. Príkazy sú určené pre Linux a Miniforge/Conda.

Celý postup vykonajte v termináli:

```bash
# 1. Vytvorenie prostredia a inštalácia ASE, PyTorch CPU,
#    MOPAC, NWChem a OpenMPI
conda create -y -n uninfos2026 \
  -c pytorch -c conda-forge \
  python=3.12 ase pytorch cpuonly mopac nwchem openmpi pip

# 2. Aktivácia prostredia
conda activate uninfos2026

# 3. Inštalácia MACE (mace-torch) a jeho Python závislostí
python -m pip install mace-torch

# 4. Kontrola verzií a dostupnosti programov
python -c "import ase, torch; import mace; print('ASE:', ase.__version__); print('PyTorch:', torch.__version__); print('MACE: import OK')"
which mopac
which nwchem
mopac
nwchem
```

Ak už prostredie `uninfos2026` existuje, vynechajte `conda create` a použite `conda activate uninfos2026`; balíky možno doplniť príkazom `conda install -y -c pytorch -c conda-forge ase pytorch cpuonly mopac nwchem openmpi` a potom `python -m pip install mace-torch`.

**Poznámky:**
- `mace-torch` je názov Python distribúcie pre MACE; inštaluje sa cez `pip`, zatiaľ čo ASE, MOPAC a NWChem sa v tomto postupe inštalujú cez Conda.
- Tento príklad nastavuje PyTorch pre CPU, takže nevyžaduje CUDA. Pre GPU treba zvoliť inštaláciu PyTorch zodpovedajúcu verzii CUDA a ovládačom daného systému.
- Inštalácia nie je pevne uzamknutá na konkrétne verzie. Resolver vyberie dostupné kompatibilné balíky; výsledok môže závisieť od platformy a aktuálneho stavu kanálov.
- Po inštalácii odporúčame overiť všetky tri testy podľa časti **Spustenie** nižšie.

## Externé kvantovo-chemické programy: MOPAC a NWChem

Na rozdiel od Python knižníc ide o samostatné spustiteľné výpočtové programy, ktoré sú v tomto prostredí nainštalované cez Conda a volané z ASE kalkulátorov alebo skriptov.

### MOPAC

| Položka | Hodnota |
|---|---|
| Conda balík | `mopac` |
| Verzia | **23.2.6** |
| Build / kanál | `he2a6e96_0` / `conda-forge` |
| Spustiteľný súbor | `$CONDA_PREFIX/bin/mopac` |
| Zistená cesta v prostredí `myenv` | `/home/miroi/miniforge3/envs/myenv/bin/mopac` |
| Použitie v cvičení | Semiempirická metóda PM7 a optimalizácia geometrie etanolu |

MOPAC je samostatný semiempirický kvantovo-chemický program. V tomto cvičení sa používa na výpočet a optimalizáciu molekulovej štruktúry pomocou PM7. Príkaz `which mopac` v aktivovanom Conda prostredí potvrdil, že spustiteľný program je dostupný priamo z adresára daného prostredia.

### NWChem

| Položka | Hodnota |
|---|---|
| Conda balík | `nwchem` |
| Verzia | **7.3.1** |
| Build | `py312_mpi_ts_h23c3b41b_1002` |
| Kanál | `conda-forge` |
| Spustiteľný súbor | `$CONDA_PREFIX/bin/nwchem` |
| Zistená cesta v prostredí `myenv` | `/home/miroi/miniforge3/envs/myenv/bin/nwchem` |
| Použitie v cvičení | DFT výpočet H₂ metódou B3LYP s bázou 6-31G*; optimalizácia a vibračný výpočet |

NWChem je program na výpočty elektronickej štruktúry a molekulové modelovanie. Balík z Conda je zostavený pre Python 3.12 a MPI. V prostredí sú zároveň nainštalované tieto relevantné komponenty:

| Balík | Verzia | Úloha |
|---|---:|---|
| `mpi` | 1.0 (`openmpi`) | Conda metabalík vyberajúci MPI implementáciu OpenMPI. |
| `openmpi` | 5.0.8 | MPI runtime a knižnice pre paralelné výpočty NWChem. |
| `libfabric` | 2.7.0 | Komunikačná vrstva používaná HPC/MPI stackom. |
| `libpmix` | 5.0.8 | Podpora správy procesov a runtime v MPI prostredí. |
| `ucx` | 1.18.1 | Komunikačné komponenty používané v HPC/MPI stacku. |
| `scalapack` | 2.2.0 | Paralelné lineárno-algebraické operácie, ktoré môžu byť využité pri vedeckých výpočtoch. |
| `libxc` / `libxc-c` | 7.2.1 | Knižnica výmenných a korelačných funkcionálov pre DFT; dostupná v Conda prostredí. |

### Overenie dostupnosti programov

Po aktivácii prostredia možno skontrolovať, že shell používa binárne súbory z daného Conda env:

```bash
conda activate myenv
which mopac
which nwchem
mopac
nwchem
```

Posledné dva príkazy spúšťajú programy bez vstupného súboru a môžu vypísať informácie o použití alebo upozornenie na chýbajúci vstup; na reálny výpočet treba použiť pripravený vstupný súbor a príslušný skript. Záznam `conda list` dokumentuje presný Conda build a kanál, zatiaľ čo `pip list` zachytáva iba Python distribúcie a neuvádza úplné údaje o externých binárkach a ich systémových knižniciach.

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
