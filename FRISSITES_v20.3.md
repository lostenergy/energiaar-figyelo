# Frissítés v20.3-ra

A hálózat szén-dioxid-tartalma került be, üzemeltetési jelzésként: mikor éri meg terhelést
oda tenni. A csomag a korábbiakat is tartalmazza, elég ezt az egyet feltölteni.

## A három szám, amit nem szabad összekeverni

Ugyanarra a kérdésre három érvényes válasz van, és mindegyik mást jelent.

| Szám | Mit tartalmaz | Mire való |
|---|---|---|
| 30 és 70 g/kWh között | A MAVIR valós idejű adata: csak a hazai erőművek közvetlen kibocsátása, import nélkül | Nyers adat, a következő sor alapja |
| 80 és 150 g/kWh között | Az alkalmazás becslése: az előző, kiegészítve a behozott áram kibocsátásával | Üzemeltetési döntés: mikor járjon a hőszivattyú, a hűtés, a töltés |
| **455 g/kWh** | A 9/2023. (V. 25.) ÉKM rendelet tényezője, életciklusos: a tüzelőanyag teljes lánca is benne van | **Épületenergetikai számítás és tanúsítvány. Oda kizárólag ez való.** |
| 250 és 350 g/kWh között | Fogyasztás alapú, közvetlen kibocsátási tényezők (JRC, IEA, nemzeti leltár) | ESG jelentés, vállalati szén-dioxid-mérleg. Az SZTFH kalkulátora a JRC 2021-es adatain alapuló tényezőket használja |

Az alkalmazás ezt a felületen is kiírja, hogy senki ne vigye át a valós idejű számot egy
jelentésbe.

Miért tér el ennyire a 455 és a gyakorlatban megszokott 250 és 350 közötti érték? Két
különböző dolgot mérnek. A 455 **életciklusos**: a tüzelőanyag kitermelését, szállítását és
az infrastruktúrát is tartalmazza. A 250 és 350 közötti értékek **fogyasztás alapúak és
közvetlenek**: csak az erőműben elégetett tüzelőanyag kibocsátását nézik. Mindkettő helyes a
maga keretében, csak nem cserélhetők fel.

Érdemes tudni azt is, hogy a 455 egy 2023-ban rögzített érték, miközben a magyar termelés
életciklusos fajlagos kibocsátása 2025-ben 162 g/kWh volt (Ember). A jogszabályi tényező
tehát jóval a mai tényleges összetétel fölött van, aminek az a következménye, hogy a
tanúsításban minden villamos energiával működő megoldás, a hőszivattyú is, rosszabbnak
számít, mint amilyen a valóságban.

## Mi az új a Termelés fülön

Egy „Mikor tiszta a hálózat?” nevű szakasz:

- a pillanatnyi érték, és külön az, hogy ebből mennyi a hazai rész,
- a behozatal aránya a fogyasztásból, negyedóránként,
- **a nap legtisztább és legpiszkosabb három órája**, a kettő közötti különbséggel; ez a
  tényleges üzenet, mert egy hőtárolót vagy egy hőszivattyút nem negyedórára, hanem néhány
  órára lehet időzíteni,
- a napi lefutás ábrája, a hazai és a behozatallal együtt számolt értékkel.

## Hogyan számol

```
teljes = hazai + (behozatal / terhelés) × a behozott áram fajlagos kibocsátása
```

A hazai tag a MAVIR-é, és már a teljes rendszerterhelésre van vetítve; ezt méréssel
ellenőriztük az adatain. A behozatal aránya szintén a MAVIR-ból jön. A behozott áram
fajlagos kibocsátását a tényleges határkeresztező áramlásból súlyozzuk, ami az
Energy-Charts új lekérésével érkezik, országonként.

A szomszédos országok éves fajlagos értéke (Ember, 2025, g/kWh): Szlovákia 95, Ausztria 117,
Szlovénia 155, Horvátország 159, Ukrajna 251, Románia 259, Szerbia 693.

## A becslés korlátai, amelyeket a felület is kiír

- A szomszédok fajlagos értéke éves átlag, nem valós idejű.
- Termelés alapú érték. A valóságban az áram átfolyik az országokon: Szlovákia például cseh
  és lengyel áramot is továbbad, ezért a tőle érkező áram piszkosabb a saját termelésénél.
  A becslésünk emiatt inkább alábecsül.
- Kivitel esetén nem korrigálunk, olyankor a hazai érték áll meg önmagában.
- Ha a határkeresztező adat nem érhető el, az alkalmazás **nem talál ki számot**: csak a
  hazai értéket mutatja, és kiírja, hogy a tényleges ennél magasabb.

## Mit kell tenned

Semmit azon túl, hogy a csomagot feltöltöd. A tárolóba egy új fájl kerül,
`data/hatarkeresztezo.csv`, hét napnyi gördülő ablakkal.

Egy dolog, amit nem tudtam innen kipróbálni: a határkeresztező lekérés élesben. Az
Energy-Charts a fejlesztői környezetemből nem érhető el, a feldolgozást ezért próbaadaton
teszteltem. Az első gyűjtési körök után nézd meg a naplót: ha a „Gyűjtés” lépésben
`figyelem: Határkeresztező áramlás:` kezdetű sor van, küldd be, és javítom. Addig is a
hazai érték látszik, tehát az alkalmazás működik.
