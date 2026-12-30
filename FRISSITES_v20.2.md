# Frissítés v20.2-re

Egy új adatforrás: a MAVIR, vagyis a magyar rendszerirányító saját közlése. Ezzel végre
benne van az alkalmazásban az, ami eddig hiányzott: a **háztartási napelemek** termelése.
A csomag a korábbiakat is tartalmazza, elég ezt az egyet feltölteni.

## Mi az új

A Termelés fül legfelül egy új szakaszt kapott, „Mi megy most a rendszerben, a háztartási
napelemekkel együtt?” címmel. Ebben:

- **Napelem együtt**: az ipari és a háztartási napelemek termelése egy számban, és hogy ez
  az aktuális igény hány százaléka.
- **Ebből háztartási**: amit a lakossági napelemek adnak, és hogy ez a beépített
  teljesítményük hány százaléka.
- **Szén-dioxid**: a hazai erőművek fajlagos kibocsátása grammban, kilowattóránként.
- Bruttó rendszerterhelés és import-export szaldó.
- Negyedórás ábra az erőművi bontásról, legfelül a háztartási napelemmel.
- A háztartási napelem **előrejelzése és ténye**: mennyire tudta előre a rendszerirányító,
  mennyit fognak adni a háztetők, és mekkora volt az eltérés naponta.

## Miért számít a háztartási napelem

A lakossági napelem a mérőóra mögött termel. A hálózati mérések ezért nem termelésként
látják, hanem kisebb fogyasztásként: a tőzsdei és az ENTSO-E adatokban egyszerűen nincs benne.
Közben a beépített teljesítménye háromezer megawatt fölött van, vagyis déltájban ennyivel
kevesebb áramot kell megvenni a piacról. Enélkül a napenergia szerepéről hiányos kép alakul ki.

A terv-tény összevetés ezen túl üzleti információ is: amikor a háztetők jóval kevesebbet
adnak, mint amire a másnapi piacon számítottak, akkor a napon belüli ár felmegy a másnapihoz
képest. Ez az egyik oka annak, hogy a két ár eltér egymástól.

## Mit kell tenned

Semmit azon túl, hogy a csomagot feltöltöd. Két apróságot érdemes tudni:

1. Ha használod a **háttérgyűjtést** (GitHub Actions), a munkafolyamat fájlja is frissült:
   egy csomaggal többet telepít (`openpyxl`), mert a MAVIR táblázatos formában adja az adatot.
   Töltsd fel a `.github` mappát is, különben a gyűjtés a régi fájl szerint fut tovább, és a
   MAVIR-adatok hibára futnak benne.
2. A tárolóba három új fájl kerül: `data/mavir_termeles.csv`, `data/mavir_szendioxid.csv`,
   `data/mavir_hmke.csv`. Ezek **gördülő ablakot** tartalmaznak, hét napnyi negyedórás adatot,
   együtt nagyjából százezer karakternyit. Nem nőnek korlátlanul.

## Ami nem változott

A Termelés fül régi része a helyén maradt, csak a címe pontosabb lett: „Ugyanez az európai
adatközlésből, hosszú előzménnyel”. Ez továbbra is az ENTSO-E adata, és ebből készül a napi
összesítés, a kihasználtság és a napenergia-ár összefüggés, mert ennek van hónapokra
visszanyúló előzménye. A MAVIR adata frissebb és teljesebb, de rövid múltú.

## A forrásról

A MAVIR az rtdwweb felületén teszi közzé ezeket, belépés és kulcs nélkül. Három adatsort
használunk: az erőművi termelés primer források szerinti bontását, a háztartási napelemes
termelést és a hazai erőművek szén-dioxid-kibocsátását. A lekérés negyedórás felbontású.

Két dolgot érdemes a számok olvasásánál fejben tartani, mindkettőt méréssel ellenőriztük:

- A szén-dioxid-érték **csak a hazai erőművek** kibocsátását tartalmazza, a behozott áramét
  nem. Ezért jóval alacsonyabb, mint a szokásos hálózati kibocsátási mutatók. Az alkalmazás
  ezt oda is írja a szám mellé.
- A részletes erőművi bontás összege átlagosan 90 megawattal kevesebb, mint amennyit a MAVIR
  hazai termelésként közöl. Ezért az ábrán a bontás réteg, a terhelés pedig vonal: ami a kettő
  között marad, az a behozatal és a bontásban nem szereplő kisebb termelés.
