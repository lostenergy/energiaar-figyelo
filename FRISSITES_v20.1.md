# Frissítés v20.1-re

Három dolog: mindig két nap látszik, az oldal sokkal gyorsabban nyílik, és elindult a háttérgyűjtés. A csomag a korábbiakat is tartalmazza, elég ezt az egyet feltölteni.

## 1. Mindig két teljes nap

Eddig a Villamos energia fül a mai és a holnapi napot mutatta, így délelőtt a fél ábra üres volt,
a tegnapi nap pedig eltűnt. Mostantól:

- amíg a holnapi ár nem született meg (jellemzően délután egy óráig), a **tegnapi és a mai** nap látszik,
- amint a holnapi ár megérkezik, a **mai és a holnapi**.

Együtt vált a 48 órás görbe, a számkártyák és az összehasonlító táblázat, a feliratok pedig
megmondják, melyik napról van szó: „Tegnap és ma, számokban”, illetve „Ma és holnap, számokban”.
A váltás nem órához van kötve, hanem ahhoz, hogy a holnapi nap ára teljes egészében megjött-e,
így a tőzsde esetleges csúszása sem hagy üres ábrát.

## 2. Gyorsabb nyitás

Az oldal két körben tölt. Az első körben csak a tőzsdei árak jönnek le, tehát a fejléc, a mai és
holnapi ár, az órás csík és a villamos fül néhány másodperc alatt megjelenik. A lassabb források
(földgáz, termelés, erőművi kiesések, hírek, beépített teljesítmény) a háttérben, **egyszerre**
töltődnek, és maguktól beállnak a helyükre. A fejléc közben nem ürül ki.

Gyorsabb lett a tároló olvasása is (a fájlok egyszerre jönnek le), és a hosszú termelési
előzmény szakaszai is párhuzamosan töltődnek.

Helyi mérésen, azonos próbaadatokkal: az első számok **12,2 másodperc helyett 3,8 másodperc**
alatt jelentek meg.

## 3. Szelídebb viselkedés, ha egy forrás kiesik

Ha egy forrás nem válaszol (december 30-án reggel például az Energy-Charts), eddig a program
harmincmásodperces határidővel, háromszor próbálkozott, vagyis másfél percig várakozott, majd
a kiszolgáló nyers hibaszövegét írta ki egy figyelmeztető dobozban. Mostantól:

- a csatlakozásra hat másodperc a határidő, tehát az elérhetetlen forrás pár másodperc alatt
  kiderül, és csak egyszer próbálkozik újra,
- az üzenet magyar és rövid: „Energy-Charts: a kiszolgáló nem válaszolt, nem lehetett
  csatlakozni”,
- ha az árak a másik forrásból megvannak, ez már nem figyelmeztetés, csak egy összecsukott sor,
- ami egy körben kiesett, azt a program ugyanabban a körben nem próbálja újra.

## 4. Háttérgyűjtés: az első lépés a rendes felépítés felé

Eddig minden adat akkor jött le, amikor megnyitottad az oldalt. Ezért volt lassú, és ezért
hiányoztak napok az előzményből, amikor nem nézted meg. Az új `gyujto.py` ezt leválasztja: a
**GitHub félóránként lefuttatja magától**, és az eredményt a tárolóba írja. Nem kell hozzá
szerver, előfizetés, se új jelszó.

Amit megold:

- **Hézagmentes előzmény.** Az adat akkor is gyűlik, ha hetekig nem nyitod meg az alkalmazást.
- **Gyors oldal.** Ha a gyűjtés friss (negyvenöt percnél nem régebbi), az alkalmazás egyetlen
  élő lekérést sem indít; mindent készen talál, az euró-forint árfolyamot is.
- **A holnapi ár akkor is bekerül,** ha aznap délután senki nem nyitotta meg az oldalt.
- **Kevesebb ütközés.** Amíg a gyűjtő friss, az alkalmazás nem ír a tárolóba, csak olvas.

A fejlécben látszik, melyik eset áll fenn: „gyűjtve 10:35-kor”, vagy a régi „élő, lekérve”.
A Frissítés gomb mindig élőben kérdez rá a forrásokra.

A beüzemelés körülbelül két perc, a lépések a `TELEPITES.md` „Háttérgyűjtés” szakaszában vannak.
Ha nem állítod be, minden a régi módon működik tovább, csak lassabban.

## Teendő

1. Csomagold ki az `energiaar-figyelo-v20.1.zip` fájlt.
2. A tárolóban: **Add file > Upload files**, húzd be a mappa teljes tartalmát, a `.github`
   mappával együtt, majd **Commit changes**.
3. **Manage app**, három pont, **Reboot app**, utána **Ctrl + F5**. Ugyanez a nézegethető
   változatnál is.
4. A háttérgyűjtés bekapcsolása: `TELEPITES.md`, „Háttérgyűjtés” szakasz, három lépés.

Új fájlok: `gyujto.py`, `.github/workflows/gyujtes.yml`, `tests/test_gyujto.py`. Változott:
`app.py`, `forrasok.py`, `szamitas.py`, `lehetosegek.py`, `beallitas.py`, `README.md`,
`TELEPITES.md`, `tests/test_energiaar.py`.

## Ellenőrzés

- Az Előzmények fül alján: **v20.1, 2026-12-30**.
- Megnyitáskor az árak gyorsan megjelennek.
- Délelőtt a Villamos energia fülön a tegnapi és a mai nap látszik, délután a mai és a holnapi.
- A gyűjtés bekapcsolása után az Actions fülön zöld pipák sorakoznak, a tárolóban pedig
  megjelenik a `data/allapot.json`, és félóránként frissül.
