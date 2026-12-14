# Simulator QPSK / OQPSK / DPSK – Comunicații de Date

Simulator Python care compară trei modulații de fază: **QPSK**, **OQPSK** și
**DPSK** (DBPSK). Le compară după robustețea la zgomot (BER), forma semnalului
(anvelopă, spectru, comportament printr-un amplificator neliniar) și robustețea
la erori de fază și frecvență ale purtătoarei. Simularea Monte Carlo se
suprapune peste formulele teoretice la toate trei modulațiile.

![BER vs Eb/N0](docs/figuri/ber_vs_ebn0.png)

## Rezultate pe scurt

| | QPSK | OQPSK | DPSK (DBPSK) |
| --- | --- | --- | --- |
| Biți pe simbol | 2 | 2 | 1 |
| BER la Eb/N0 = 6 dB, simulat (teorie) | 2,38·10⁻³ (2,39·10⁻³) | 2,30·10⁻³ (2,39·10⁻³) | 9,45·10⁻³ (9,33·10⁻³) |
| Eb/N0 pentru BER = 10⁻⁵ | 9,59 dB | 9,59 dB | 10,34 dB |
| Salt maxim de fază | 180° | 90° | 180° |
| Anvelopa după filtrare | coboară la 0 | rămâne peste ~0,44·RMS | coboară la 0 |
| Rotație de fază de 90° / 180°, fără zgomot | BER 0,5 / 1 | BER 0,5 / 1 | BER 0 / 0 |

- **QPSK și OQPSK** au același BER și același spectru. OQPSK are anvelopa fără
  treceri prin zero, deci la un amplificator puternic saturat își lărgește mai
  puțin spectrul (`docs/figuri/oqpsk/oqpsk_amplificator.png`).
- **DPSK** nu are nevoie de faza purtătoarei: rezistă la orice rotație constantă
  de fază și tolerează un offset mic de frecvență. Costă 0,75 dB la BER 10⁻⁵ și
  jumătate din eficiența spectrală.

Toate figurile finale sunt în [`docs/figuri/`](docs/figuri), iar tabelul BER complet
în [`docs/figuri/tabel_ber.csv`](docs/figuri/tabel_ber.csv).

## Instalare și rulare

Necesită Python 3.10 sau mai nou.

```bash
git clone https://github.com/Claudiu04/QPSK-OQPSK-DPSK.git
cd QPSK-OQPSK-DPSK
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python main.py      # simularea completă, ~1–2 minute
pytest              # cele 58 de teste
```

`main.py` scrie toate figurile și tabelul BER în `results/` și afișează la final
tabelul BER simulat față de teorie. Opțiuni:

| Comandă | Ce face |
| --- | --- |
| `python main.py --quick` | mai puțini biți simulați, pentru o verificare rapidă |
| `python main.py --only QPSK DPSK` | doar modulațiile date |
| `python main.py --no-analysis` | doar curbele BER și graficele comune |
| `python main.py --out alt_folder` | rezultatele în alt folder |

Fiecare analiză se poate rula și separat, de exemplu `python -m analysis.dpsk_analysis`.

## Ce figuri produce

| Figură | Ce arată |
| --- | --- |
| `ber_vs_ebn0.png` | BER simulat vs teoretic, toate trei modulațiile |
| `constelatii.png` | constelațiile recepționate la 2, 6 și 10 dB |
| `semnale_iq.png` | componentele I și Q ale semnalului emis |
| `psd_comparativ.png` | spectrul celor trei modulații, la același debit binar |
| `qpsk/qpsk_ochi.png` | diagrama ochi: puls dreptunghiular, RRC fără și cu filtru adaptat |
| `qpsk/qpsk_psd.png` | spectrul QPSK: puls dreptunghiular vs RRC cu β = 0,2 / 0,35 / 0,5 |
| `qpsk/qpsk_gray_vs_natural.png` | BER cu mapare Gray vs mapare naturală (raport ~1,5) |
| `oqpsk/oqpsk_iq.png` | traiectoria în planul I–Q: QPSK trece prin origine, OQPSK nu |
| `oqpsk/oqpsk_envelope.png` | anvelopa în timp și histograma ei, QPSK vs OQPSK |
| `oqpsk/oqpsk_amplificator.png` | spectral regrowth după un amplificator neliniar |
| `oqpsk/oqpsk_ber.png` | BER OQPSK = BER QPSK = teorie |
| `dpsk/dpsk_constelatie_offset.png` | de ce rotația de fază nu afectează DPSK |
| `dpsk/dpsk_ber_vs_faza.png` | BER vs offset constant de fază, QPSK vs DPSK |
| `dpsk/dpsk_offset_frecventa.png` | BER cu offset de frecvență, QPSK vs DPSK |
| `dpsk/dpsk_penalizare.png` | penalizarea DPSK față de QPSK coerent |

## Structura codului

```text
main.py                 rulează tot: BER, grafice comune, analize, tabel
config.py               parametrii comuni (SPS, puls, β, Eb/N0, număr de biți, seed)
common/interfaces.py    clasa abstractă Modem: map_bits, modulate, demodulate, rx_samples
common/dsp.py           filtrul RRC, filtrarea la emisie, filtrul adaptat, întârzierea totală
modems/                 QPSKModem, OQPSKModem, DPSKModem + registrul MODEMS
channel/channel.py      zgomot AWGN pentru un Eb/N0 dat, offset de fază și de frecvență
sim/ber.py              simularea Monte Carlo a BER (până la 100 de erori sau 5·10⁶ biți)
sim/theory.py           formulele BER teoretice
plots/common_plots.py   graficele comune tuturor modulațiilor
analysis/               analizele specifice fiecărei modulații
tests/                  58 de teste (pytest)
docs/figuri/            figurile și tabelul BER din rularea finală
```

Lanțul de transmisie, pentru fiecare modulație:

```text
biți → map_bits → filtru RRC (emisie) → canal (fază · frecvență · AWGN)
     → filtru adaptat (RRC) → eșantionare la total_delay() + k·SPS → decizie → biți
```

## Parametri principali (`config.py`)

| Parametru | Valoare | Semnificație |
| --- | --- | --- |
| `SPS` | 8 | eșantioane pe simbol (trebuie să fie par, pentru OQPSK) |
| `PULSE` | `"rrc"` | filtrul de formare: `"rrc"` sau `"rect"` |
| `ROLLOFF` | 0,35 | factorul β al filtrului RRC |
| `SPAN` | 8 | lungimea filtrului RRC, în simboluri |
| `EBN0_DB` | 0…10 dB | punctele curbelor BER |
| `N_BITS`, `MIN_ERRORS`, `MAX_BITS` | 200 000, 100, 5·10⁶ | blocul de simulare și criteriile de oprire |
| `SEED` | 42 | sămânța generatorului, pentru rezultate reproductibile |

## Teste

`pytest` rulează 58 de teste:

- **`test_contract.py`**: pentru fiecare modem din registru verifică loopback-ul fără
  zgomot, tipurile și lungimile, energia simbolurilor și BER-ul la 4 și 6 dB (±25 % față de teorie);
- **`test_qpsk.py`**: filtrul RRC (energie, simetrie, ISI) și maparea Gray;
- **`test_oqpsk.py`**: decalajul de T/2, saltul maxim de fază de 90°, anvelopa fără treceri prin zero;
- **`test_dpsk.py`**: codarea diferențială, invarianța la rotații de fază, erorile în perechi;
- **`test_integration.py`**: canalul, formulele teoretice, motorul BER, reproductibilitatea și
  rularea cap-coadă a lui `main.py`.

## Adăugarea unei modulații noi

1. Se scrie o clasă care moștenește `Modem` din `common/interfaces.py` și implementează
   cele patru metode.
2. Se adaugă în `MODEMS`, în `modems/__init__.py`.

Modemul nou intră automat în testele din `test_contract.py`, în curbele BER și în
graficele comune. `sim/theory.py` conține deja formula teoretică pentru DQPSK.

## Ipoteze

Semnal complex în banda de bază, sincronizare ideală de tact și de purtătoare
(fără bucle de recuperare), canal AWGN. Offset-urile de fază și de frecvență se
adaugă doar în experimentele de robustețe.

## Capcane întâlnite

- `1 - 2*bits` pe un vector `uint8` dă 255 în loc de −1: biții se convertesc întâi cu `astype(int)`.
- După filtrul adaptat, simbolul k e la indicele `dsp.total_delay() + k*SPS`; un BER ≈ 0,5 fără
  zgomot înseamnă aproape sigur un index de eșantionare greșit.
- Generatorul aleator se transmite explicit ca parametru (`rng`), nu se folosește `np.random.seed`.
