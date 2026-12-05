# Sistemi baza podataka: seminarski radovi o MySQL-u

**Petar Brajković** · Elektronski fakultet, Univerzitet u Nišu

Tri seminarska rada iz predmeta Sistemi baza podataka, sa prezentacijama za odbranu, SQL primerima
i lekcijama kroz koje je gradivo savladano pre pisanja.

### 🌐 Sajt: **<https://petarbrajkovic.github.io/mysql-dbms/>**

Najlakše je krenuti od sajta. Sa početne stranice bira se tema, a stranica teme sadrži rad (PDF),
prezentaciju, sadržaj rada i sve lekcije, povezane navigacijom (prethodna / sledeća).

## Radovi

| | Tema | Rad | Prezentacija | Lekcije |
|---|---|---|---|---|
| 1 | Obrada upita (query processing) u MySQL-u | [PDF](<Tema 1. - Obrada upita (query processing) u MySQL/Obrada upita u MySQL.pdf>) | [PPTX](<Tema 1. - Obrada upita (query processing) u MySQL/prezentacija/obrada-upita-odbrana.pptx>) | [sajt](https://petarbrajkovic.github.io/mysql-dbms/Tema%201.%20-%20Obrada%20upita%20(query%20processing)%20u%20MySQL/) |
| 2 | Kontrola pristupa i sigurnosni modeli u MySQL bazi podataka | [PDF](<Tema 2. - Kontrola pristupa i sigurnosni modeli u MySQL bazi podataka/Kontrola pristupa i sigurnosni modeli u MySQL.pdf>) | [PPTX](<Tema 2. - Kontrola pristupa i sigurnosni modeli u MySQL bazi podataka/prezentacija/kontrola-pristupa-odbrana.pptx>) | [sajt](https://petarbrajkovic.github.io/mysql-dbms/Tema%202.%20-%20Kontrola%20pristupa%20i%20sigurnosni%20modeli%20u%20MySQL%20bazi%20podataka/) |
| 3 | Replikacija i distribuirana konzistentnost u MySQL-u | [PDF](<Tema 3. - Replikacija i distribuirana konzistentnost u MySQL/Replikacija i distribuirana konzistentnost u MySQL.pdf>) | [PPTX](<Tema 3. - Replikacija i distribuirana konzistentnost u MySQL/prezentacija/replikacija-odbrana.pptx>) | [sajt](https://petarbrajkovic.github.io/mysql-dbms/Tema%203.%20-%20Replikacija%20i%20distribuirana%20konzistentnost%20u%20MySQL/) |

## Struktura repozitorijuma

```
.
├── index.html                  početna stranica sajta
├── Tema 1. - …/                svaka tema ima istu strukturu:
│   ├── <naziv rada>.pdf        konačna verzija rada
│   ├── prezentacija/           prezentacija za odbranu (.pptx)
│   ├── rad.md, naslovna.md     izvor rada (Markdown) i naslovna strana
│   ├── references.bib          literatura (IEEE stil)
│   ├── rad.docx                Word verzija rada, iz koje je izvezen PDF
│   ├── figures/                slike iz rada
│   ├── examples/               SQL skripte kojima su dobijeni primeri i merenja iz rada
│   ├── tools/                  skripte koje od izlaza primera prave slike
│   ├── nastava/
│   │   ├── lekcije/            interaktivne lekcije (HTML, sa kvizovima)
│   │   ├── lekcije-uzivo/      zapisi sesija sa AI tutorom (Markdown + HTML)
│   │   ├── podsetnici/         sažete kartice za ponavljanje (HTML)
│   │   └── viz/                ilustracije korišćene u lekcijama
│   └── index.html              stranica teme na sajtu
├── Tema 2. - …/
├── Tema 3. - …/
├── assets/                     zajednički stil lekcija i sajta, fontovi, logotipi, Word šablon
├── tools/                      izvoz rada u Word (pandoc) i izgradnja sajta
└── ieee.csl                    stil citiranja
```

## Kako su radovi nastajali

Svako poglavlje nastalo je u istom ciklusu:

1. **Lekcija.** Gradivo poglavlja prvo je savladano kroz interaktivnu lekciju sa objašnjenjima,
   slikama i kvizovima, urađenu sa AI tutorom. Zapisi tih sesija nalaze se u `nastava/lekcije-uzivo/`.
2. **Primeri.** Primeri iz poglavlja pokrenuti su na lokalnom MySQL 8.4 serveru. Skripte su u
   `examples/`, a slike nastale iz njihovih izlaza u `figures/`.
3. **Pisanje.** Poglavlje je zatim napisano u `rad.md`, sa citatima u IEEE stilu iz `references.bib`.

Teme 2 i 3 imaju i zapise sesija uživo. Za temu 1 zapisi sesija nisu sačuvani.

## Ponovna izgradnja

Potrebni su [pandoc](https://pandoc.org) i Python 3.

```powershell
# rad.docx iz naslovna.md + rad.md; pokreće se iz foldera teme
cd "Tema 1. - Obrada upita (query processing) u MySQL"
..\tools\make-docx.ps1

# sajt (stranice tema, HTML verzije lekcija uživo, navigacija); pokreće se iz korena
cd ..
python tools/site/build-site.py
```

PDF je izvezen iz `rad.docx` u Word-u, posle ručne završne obrade (sadržaj, numeracija strana).
