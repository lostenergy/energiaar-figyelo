# Frissítés v20-ra

Két kérés szerint: mindig két nap látszik egymás mellett, és az oldal sokkal gyorsabban nyílik meg. A csomag a korábbiakat is tartalmazza, elég ezt az egyet feltölteni.

## 1. Mindig két teljes nap

Eddig a Villamos energia fül a mai és a holnapi napot mutatta, így délelőtt a fél ábra üres volt,
a tegnapi nap pedig eltűnt. Mostantól:

- amíg a holnapi ár nem született meg (jellemzően délután egy óráig), a **tegnapi és a mai** nap látszik,
- amint a holnapi ár megérkezik, a **mai és a holnapi**.

Együtt vált a 48 órás görbe, a számkártyák és az összehasonlító táblázat, a feliratok pedig
megmondják, melyik napról van szó: „Tegnap és ma, számokban”, illetve „Ma és holnap, számokban”.
A váltás nem órához van kötve, hanem ahhoz, hogy a holnapi nap ára teljes egészében megjött-e;
így a tőzsde esetleges csúszása sem hagy üres ábrát.

## 2. Gyorsabb nyitás

Eddig az oldal minden forrást megvárt, mielőtt bármit megmutatott volna. Mostantól két körben tölt:

- **Első kör:** csak a tőzsdei árak. A fejléc, a mai és holnapi ár, az órás csík és a villamos
  fül néhány másodperc alatt ott van.
- **Második kör, a háttérben:** földgáz, termelés, erőművi kiesések, hírek, beépített
  teljesítmény. Ezek **egyszerre** töltődnek le, nem egymás után, és maguktól beállnak a helyükre.

Amíg tart, az állapotsorban ez áll: „a többi adat még tölt”, az érintett füleken pedig egy rövid
üzenet. A fejléc közben nem ürül ki, a korábbi értékek maradnak, amíg az újak megjönnek.

Helyi mérésen, azonos próbaadatokkal: az első számok **12,2 másodperc helyett 3,8 másodperc**
alatt jelentek meg, a teljes betöltés ideje pedig nem nőtt.

Gyorsabb lett a tároló olvasása is (a hat fájl egyszerre jön le), és a hosszú termelési előzmény
szakaszai is egyszerre töltődnek.

## Teendő

1. Csomagold ki az `energiaar-figyelo-v20.zip` fájlt.
2. A tárolóban: **Add file > Upload files**, húzd be a mappa teljes tartalmát, majd **Commit changes**.
3. **Manage app**, három pont, **Reboot app**, utána **Ctrl + F5**. Ugyanez a nézegethető változatnál is.

Változott: `app.py`, `forrasok.py`, `szamitas.py`, `lehetosegek.py`, `beallitas.py`, `README.md`,
`TELEPITES.md`, `tests/test_energiaar.py`.

## Ellenőrzés

- Az Előzmények fül alján: **v20, 2026-12-30**.
- Megnyitáskor az árak gyorsan megjelennek, az állapotsorban rövid ideig ott a „a többi adat még tölt”.
- Délelőtt a Villamos energia fülön a tegnapi és a mai nap látszik, délután a mai és a holnapi.
