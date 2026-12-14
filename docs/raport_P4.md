# Raport – secțiunile Studentului 4

> Ciornă pentru secțiunile 1, 5, comentariile figurilor comune din 6, și 7. Valorile numerice provin dintr-o rulare de verificare cu modemuri prototip (RRC, β = 0.35, SPS = 8, seed 42). Recitiți-le pe graficele finale, după ce intră pe `main` modulele P1–P3.

---

## 1. Introducere și arhitectura sistemului

Proiectul compară trei modulații de fază folosite în practică: QPSK, OQPSK și DPSK (DBPSK). Le compară ca robustețe la zgomot (BER), ca formă a semnalului (anvelopă, spectru) și ca robustețe la erori de sincronizare a purtătoarei. Pentru asta am construit un simulator Python unic, în care cele trei modulații sunt module interschimbabile.

**Ipoteze de lucru.** Semnalul este complex, în banda de bază. Sincronizarea este ideală, adică fără recuperare de purtătoare sau de tact, iar canalul este AWGN. Pentru experimentele de robustețe am adăugat un offset constant de fază sau de frecvență.

**Lanțul de transmisie** (diagrama din plan):

```
biți ─► [mapare] ─► [filtru TX] ─► [ canal: fază · frecvență · AWGN ] ─► [filtru adaptat] ─► [eșantionare + decizie] ─► biți estimați
         └──────── modem ────────┘                                       └──────────────── modem ────────────────┘
                                                        └──────────── numărare erori (BER) ─────────────┘
```

Doar blocurile modemului diferă între modulații: maparea, filtrarea și eșantionarea/decizia. Sursa de biți, canalul, motorul Monte Carlo și graficele sunt comune.

**Contractul.** Toate modemurile moștenesc clasa abstractă `Modem` și implementează aceleași patru metode:

- `map_bits`: biți → simboluri cu energie medie 1
- `modulate`: biți → semnal filtrat, cu `sps` eșantioane pe simbol
- `demodulate`: semnal → exact `n_bits` biți `uint8`
- `rx_samples`: eșantioanele de decizie, pentru constelații

Filtrul de formare (RRC) și filtrul adaptat sunt comune, în `common/dsp.py`. Registrul `MODEMS` din `modems/__init__.py` le face vizibile pentru `main.py`, care le descoperă și le rulează automat. Datorită contractului fix, fiecare membru al echipei a lucrat doar în fișierele lui, fără conflicte la integrare.

| Partea | Responsabil | Conținut |
|---|---|---|
| 1 | Student 1 | QPSK, filtrul RRC |
| 2 | Student 2 | OQPSK |
| 3 | Student 3 | DPSK (DBPSK, bonus DQPSK) |
| 4 | Student 4 | canal, simulare BER, teorie, grafice comune, integrare |

---

## 5. Canalul AWGN și metodologia Monte Carlo

### 5.1 Modelul de canal

Zgomotul este alb, gaussian, complex și circular simetric. Nivelul lui se stabilește din raportul Eb/N0:

$$E_b = \frac{\sum_n |x[n]|^2}{N_{biți}}, \qquad N_0 = \frac{E_b}{10^{(E_b/N_0)_{dB}/10}}, \qquad w[n] \sim \mathcal{CN}(0, N_0)$$

Asta înseamnă varianța N0/2 pe componenta I și N0/2 pe componenta Q.

**De ce aceeași funcție merge pentru toate modulațiile.** Eb se calculează direct din energia semnalului emis, împărțită la numărul de biți transportați. Calculul nu depinde deci de numărul de biți pe simbol (2 la QPSK/OQPSK, 1 la DBPSK), de `sps` sau de forma pulsului. Filtrul de formare are energie unitară (Σh² = 1). Prin urmare, după filtrul adaptat:

- un eșantion de decizie are amplitudinea simbolului transmis;
- zgomotul are tot varianța N0·Σ|h|² = N0.

De exemplu, la QPSK componenta I are amplitudinea 1/√2 = √Eb și zgomotul are deviația standard √(N0/2). Rezultă P_b = Q(√(2Eb/N0)), adică exact formula teoretică.

**Offset-urile** se aplică înainte de zgomot:

- offset de fază: x·e^{jφ};
- offset de frecvență: x[n]·e^{j2π f_norm n}, cu f_norm = Δf/f_s.

Deoarece zgomotul e circular simetric, ordinea operațiilor nu îi schimbă statistica.

### 5.2 Estimarea BER prin Monte Carlo

Pentru fiecare valoare Eb/N0, motorul repetă un ciclu pe blocuri de `N_BITS` = 200 000 de biți:

1. generează biții;
2. îi modulează;
3. îi trece prin canal;
4. îi demodulează;
5. numără erorile.

Simularea se oprește la `MIN_ERRORS` = 100 de erori sau la `MAX_BITS` = 5·10⁶ biți. Estimatorul este BER = erori / biți simulați. Astfel, la SNR mic simularea se termină după un singur bloc, iar la SNR mare continuă până obține suficiente erori sau atinge plafonul de biți.

**Reproductibilitate.** Toți biții și tot zgomotul provin dintr-un singur generator `np.random.default_rng(seed)`, transmis explicit ca parametru. Nu folosim stare globală (`np.random.seed`).

**Puncte nesigure.** Pe grafic, punctele cu mai puțin de 10 erori apar cu marker gol, iar cele cu 0 erori nu apar deloc.

### 5.3 Validare

- Simularea cu un modem BPSK ideal, scris independent în teste, reproduce teoria cu o eroare sub 15 %.
- Varianța zgomotului generat este N0/2 pe fiecare componentă, cu o abatere sub 2 %.
- Pentru toate trei modulațiile, BER-ul simulat la 4 și 6 dB este în ±25 % față de teorie. Acesta este criteriul de acceptare, verificat automat de `tests/test_integration.py`. În rularea de verificare, abaterea a fost de câteva procente.

---

## 6. Rezultate – comentarii la figurile comune

**`ber_vs_ebn0.png`.** Punctele simulate pentru QPSK și OQPSK cad pe aceeași curbă teoretică ½·erfc(√(Eb/N0)). OQPSK schimbă doar momentul în care se eșantionează componenta Q, nu și distanța dintre simboluri, deci are același BER. DBPSK urmează curba ½·e^{−Eb/N0} și este, pe tot domeniul, deasupra QPSK. Penalizarea scade de la circa 1,6 dB la BER 10⁻² la aproximativ 0,75 dB la 10⁻⁵.

**`constelatii.png`.** La 2 dB, norii de puncte ai QPSK/OQPSK se suprapun peste axele de decizie. La 10 dB, cele patru puncte (±1 ± j)/√2 sunt clar separate. Constelația OQPSK, eșantionată la momentele corecte pentru I și pentru Q, este identică cu cea QPSK. La DBPSK apar două puncte, ±1, pe axa reală. Ele s-ar roti în bloc la un offset de fază, iar detecția diferențială nu ar fi afectată.

**`semnale_iq.png`.** La QPSK, I și Q își schimbă valoarea în aceleași momente. La OQPSK, Q este întârziat cu T/2, deci cele două componente nu trec niciodată prin zero simultan. De aici vine anvelopa fără căderi la zero, analizată de P2. Semnalul DBPSK este real, deci Q = 0.

**`psd_comparativ.png`.** Pe axa f/Rb, QPSK și OQPSK au spectre identice, ocupând |f| ≤ (1+β)·Rs/2 = 0,34·Rb. DBPSK transmite un singur bit pe simbol, deci are Rs = Rb și ocupă o bandă de două ori mai largă, |f| ≤ 0,675·Rb. Lobii secundari de sub −35 dB provin din trunchierea filtrului RRC la 8 simboluri.

---

## 7. Tabel comparativ și concluzii

| Proprietate | QPSK | OQPSK | DBPSK |
|---|---|---|---|
| Biți pe simbol | 2 | 2 | 1 |
| Salt maxim de fază | 180° | 90° | 180° |
| Anvelopa după filtrare | trece prin 0 | nu trece prin 0 | trece prin 0 |
| Receptor | coerent | coerent | necoerent (diferențial) |
| Bandă ocupată (RRC, β = 0,35) | 0,675·Rb | 0,675·Rb | 1,35·Rb |
| Eficiență spectrală | ≈ 1,48 b/s/Hz | ≈ 1,48 b/s/Hz | ≈ 0,74 b/s/Hz |
| Eb/N0 pentru BER 10⁻⁵ (teorie) | 9,59 dB | 9,59 dB | 10,34 dB |
| BER simulat la 6 dB (teorie) | 2,38·10⁻³ (2,39·10⁻³) | 2,30·10⁻³ (2,39·10⁻³) | 9,45·10⁻³ (9,33·10⁻³) |
| BER fără zgomot, offset 90° / 180° | 0,5 / 1,0 | 0,5 / 1,0 | 0 / 0 |
| BER la 8 dB, offset de frecvență f_norm = 10⁻⁴ | ≈ 0,5 (cade complet) | ≈ 0,5 | ≈ 9·10⁻⁴ (practic neafectat) |
| Rezistă la rotație de fază | nu | nu | da |

**Concluzii**

1. **Simulatorul este validat.** Pentru toate trei modulațiile, BER-ul Monte Carlo se suprapune peste curbele teoretice, cu abateri de câteva procente la punctele cu cel puțin 100 de erori. Acest lucru confirmă corectitudinea modelului de canal, a filtrării RRC + filtru adaptat și a momentelor de eșantionare.
2. **QPSK vs OQPSK.** Cele două au același BER și același spectru. Diferența dintre ele este anvelopa: decalajul de T/2 limitează salturile de fază la 90°, deci semnalul filtrat nu mai trece prin zero. Acest câștig contează când semnalul trece printr-un amplificator neliniar (spectral regrowth mai mic). De aceea OQPSK este folosit în IEEE 802.15.4 / ZigBee.
3. **QPSK vs DBPSK.** DBPSK nu are nevoie de faza absolută a purtătoarei. Rezistă la orice rotație constantă de fază și tolerează un offset mic de frecvență care face complet inutilizabil un receptor QPSK coerent fără recuperare de purtătoare. Prețul are două componente:
   - aproximativ 0,75 dB la BER 10⁻⁵;
   - jumătate din eficiența spectrală, deoarece transmite 1 bit pe simbol în loc de 2.
4. **Alegerea în practică.** QPSK coerent este preferat când receptorul își permite recuperarea purtătoarei. OQPSK este preferat când contează eficiența amplificatorului, iar DPSK când contează simplitatea receptorului sau canalul are faza instabilă.

---

## Întrebările Părții 4 – răspunsuri

**De ce ne trebuie în jur de 100 de erori pentru un punct BER credibil? Câți biți trebuie simulați pentru BER = 10⁻⁶?**

Numărul de erori dintr-o simulare este o variabilă aproape Poisson. Abaterea standard relativă a estimatorului BER este deci ≈ 1/√N_erori.

- Cu 100 de erori, incertitudinea este de circa 10 %, iar intervalul de încredere de 95 % este de aproximativ ±20 %. Pe un grafic logaritmic, acest lucru e suficient de precis.
- Cu 10 erori, incertitudinea ar fi de ±60 %, de aceea marcăm acele puncte ca nesigure.

Numărul de biți necesar este N ≈ 100 / BER. Pentru BER = 10⁻⁶ sunt necesari circa 10⁸ biți. Cu plafonul nostru de 5·10⁶ biți, punctele de sub aproximativ 2·10⁻⁵ au mai puțin de 100 de erori. Exemplu: la 10 dB, QPSK are doar 18 erori.

**Care e diferența dintre Eb/N0, Es/N0 și SNR? Cum treci de la una la alta pentru QPSK?**

- **Eb/N0** este energia pe bit raportată la densitatea spectrală a zgomotului. Este măsura corectă pentru a compara modulații cu un număr diferit de biți pe simbol.
- **Es/N0** este energia pe simbol raportată la aceeași densitate: Es = k·Eb, cu k = log₂M. Pentru QPSK, k = 2, deci Es/N0 = 2·Eb/N0, adică Es/N0 [dB] = Eb/N0 [dB] + 3,01 dB.
- **SNR** este raportul dintre puterea semnalului și puterea zgomotului dintr-o bandă B: SNR = (Es/N0)·(Rs/B). Pentru filtrul adaptat RRC, banda echivalentă de zgomot este B = Rs, deci SNR = Es/N0 = 2·Eb/N0.

În simulator, puterea semnalului se măsoară pe eșantion, cu f_s = sps·Rs. Rezultă SNR_eșantion = Es/(N0·sps). Pentru QPSK cu SPS = 8: SNR_eșantion [dB] = Eb/N0 [dB] + 3,01 − 9,03 = Eb/N0 [dB] − 6,02 dB.

**De ce rezultatele sunt reproductibile dacă folosești `default_rng(seed)`?**

`default_rng(seed)` creează un generator PCG64. Acesta produce o secvență complet deterministă, fixată de seed. Generatorul este transmis explicit fiecărei funcții care are nevoie de numere aleatoare, nu este o stare globală. Prin urmare, aceeași ordine de apeluri produce mereu aceiași biți și același zgomot. De asemenea, rezultatul nu depinde de ce alt cod rulează înainte, de exemplu de analiza altui student.

Testul `test_reproductibilitate_seed` verifică automat două lucruri:

- același seed dă o curbă identică bit cu bit;
- un seed diferit dă o realizare diferită. Acest lucru e util pentru a estima variabilitatea rezultatelor.

Precizare: reproductibilitatea exactă este garantată pe aceeași versiune de NumPy.

**De ce funcția `awgn` merge pentru toate modulațiile?** Explicația este în secțiunea 5.1.
