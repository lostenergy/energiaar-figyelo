# Energiaár-figyelő: beüzemelés

Az alkalmazás megnyitáskor kéri le az árakat, és a Frissítés gomb bármikor újra lekéri őket. Nincs benne ütemezett háttérfolyamat, nincs adatbázis.

Két lehetőség van. Az elsővel kapsz egy linket, ami telefonon is működik, és a kollégáknak is megosztható. A második csak a saját gépeden fut.

## A) Webalkalmazás linken, ingyen (kb. 15 perc)

Kétszer kell regisztrálni vagy belépni: a GitHubon tárolod a fájlokat, a Streamlit pedig ebből futtatja az alkalmazást.

**1. Tároló létrehozása**
1. Lépj be a github.com oldalon, vagy regisztrálj ingyenes fiókot.
2. Jobb felül a **+** jelre kattintva válaszd a **New repository** menüt.
3. Név: `energiaar-figyelo`. Láthatóság: **Private**. Kattints a **Create repository** gombra.

**2. Fájlok feltöltése**
1. Csomagold ki a letöltött `energiaar-figyelo.zip` fájlt.
2. A tároló oldalán kattints az **uploading an existing file** hivatkozásra.
3. Nyisd meg a kicsomagolt `energiaar-figyelo` mappát, jelöld ki a **teljes tartalmát**, és húzd a böngészőablakba. Magát a mappát ne húzd be, csak a benne lévő fájlokat és mappákat.
4. Kattints a **Commit changes** gombra.

A `.streamlit` mappa neve ponttal kezdődik, ezért Macen alapból rejtett. Finderben a **Cmd + Shift + pont** megjeleníti. Ha kimaradna, az alkalmazás akkor is működik, csak a színei lesznek mások.

**3. Indítás**
1. Nyisd meg a share.streamlit.io oldalt, és lépj be a GitHub-fiókoddal (**Continue with GitHub**).
2. Engedélyezd, hogy a Streamlit hozzáférjen a privát tárolóidhoz.
3. Kattints a **Create app** gombra, és válaszd a GitHubon lévő meglévő alkalmazás telepítését.
4. Töltsd ki: tároló `felhasznaloneved/energiaar-figyelo`, ág `main`, fő fájl `app.py`. Az App URL mezőben megadhatsz rövid, megjegyezhető címet.
5. Kattints a **Deploy** gombra. Az első indítás 2-3 perc.

**Megosztás:** az alkalmazásban jobb felül **Share**, majd add meg a kollégák e-mail-címét. Meghívót kapnak, és Google-fiókkal vagy e-mailben kapott belépési linkkel nyithatják meg.

**Telefonon, mint egy app:** nyisd meg a linket, Androidon a Chrome menüjében válaszd a **Hozzáadás a kezdőképernyőhöz**, iPhone-on Safariban a **Megosztás > Főképernyőhöz adás** lehetőséget.

A tároló maradjon privát: a CEEGEX árai csak belső használatra valók.

## B) Csak a saját gépeden

Telepítsd a Pythont (python.org, 3.11 vagy újabb), majd a kicsomagolt mappában parancssorból:

```
pip install -r requirements.txt
streamlit run app.py
```

A böngésző magától megnyílik. Ilyenkor nincs link, amit meg lehetne osztani, és minden indításnál futnia kell a parancsnak.

## Adatok megőrzése (ajánlott, egyszeri beállítás)

A Streamlit gépe időnként újraindul, és olyankor törli, amit oda mentettünk. Tartós tároláshoz az alkalmazásnak vissza kell írnia az adatokat a GitHub-tárolóba. Ehhez egy hozzáférési kulcs kell.

**1. Kulcs kiállítása a GitHubon**
1. Nyisd meg: `github.com/settings/personal-access-tokens`
2. **Generate new token** (Fine-grained token).
3. Név: `energiaar-figyelo`. Lejárat: válassz hosszabbat, például egy évet; a lejárat után újat kell kiállítani.
4. *Repository access*: **Only select repositories**, és válaszd ki az `energiaar-figyelo` tárolót.
5. *Permissions* alatt a **Repository permissions > Contents** sort állítsd **Read and write** értékre.
6. **Generate token**, majd másold ki a megjelenő kulcsot. Csak egyszer látod.

**2. Kulcs megadása a Streamlitnek**
1. A Streamlit oldalán nyisd meg az alkalmazást, jobb alul **Manage app**, majd a három pont menüben **Settings > Secrets**.
2. Illeszd be ezt, a kulcsot és a tároló nevét kicserélve:

```toml
[github]
token = "ide_jon_a_kimasolt_kulcs"
repo = "lostenergy/energiaar-figyelo"
branch = "main"
```

3. **Save**. Az alkalmazás újraindul.

Innentől a fejlécben megjelenik, hogy mentve a tárolóba, és a `data` mappában gyűlnek az adatok. A kulcs a Secrets-ben marad, a tárolóba soha nem kerül bele.

**Mit tárol.** A napi villamos összesítést korlátlan ideig, a részletes negyedórás árakat az utolsó 150 napra, a gázárakat teljes egészében, valamint a beírt határidős jegyzéseket. Így az időszaki átlagok évekre visszamenőleg pontosak lesznek, az alkalmazás pedig gyorsabban indul, mert nem kell mindig egy évet újra letöltenie.

Kulcs nélkül minden ugyanúgy működik, csak minden megnyitáskor újra letölti az adatokat, és nem őriz meg semmit.

## Határidős árak megadása

A hosszabb szállítási időszakok (hét, hónap, negyedév, félév, szezon, gázév, naptári év) árait a tőzsdék nem adják ki ingyen, gépi lekérésre alkalmas formában. A HUDEX 2025 októberében megszűnt, az EEX pedig előfizetéshez köti az adatait. A legegyszerűbb, ha a saját energiakereskedődtől kérsz napi árlistát; ügyfeleknek ezt általában díjmentesen küldik.

A **Határidős árak** fülön az alkalmazás felkínálja a piacon szokásos termékek listáját a mai naptól előre, neked csak az árat kell beírni azokhoz, amelyekre kaptál jegyzést. Utána látod az árgörbét, és azt, hogy az egyes termékek mennyivel drágábbak vagy olcsóbbak a mai azonnali árnál és az elmúlt hónap átlagánál.

**Beolvasás e-mailből.** A panelen belül van egy „Ajánlat beolvasása e-mailből" gomb. Ide feltöltheted a kereskedő levelét (msg, eml, txt, html vagy csv), vagy egyszerűen bemásolhatod a szövegét. A beolvasó felismeri a szokásos jelöléseket, megkeresi mellettük az árat, kiolvassa a levélből a jegyzés napját, és megmutatja, melyik sorból mit olvasott ki. Csak akkor kerül a táblázatba, ha az „Átvétel a táblázatba" gombra kattintasz.

Egyszerre több levél is feltölthető: jelöld ki őket az Outlookban, húzd az asztalra (mindegyikből külön msg fájl lesz), majd húzd be mindet a feltöltő mezőbe. Minden levél a saját dátumával kerül be, tehát egy hét vagy egy hónap anyaga egy menetben feldolgozható, és utána rögtön látszik, hogyan mozgott az egyes termékek ára. A beolvasó fájlonként jelenti, mit talált.

Az Outlookból a legegyszerűbb a leveleket az asztalra húzni, így msg fájl lesz belőlük, és azokat feltölteni. Alternatíva: jelöld ki az ártáblázatot a levélben, és másold be a szövegmezőbe.

Felismert jelölések: `M10-2026`, `Q4-2026`, `YR-2027`, `Cal-27`, `Q1/27`, `Okt-26`, `Dec 2026`, `2027. IV. negyedév`, `2026. november`, `W40`, `38. hét`, téli és nyári szezon. A zsinór és a csúcs megkülönböztetése a `BL`, `PL`, `base`, `peak`, `zsinór`, `csúcs` szavakból történik, a gázt a `gas`, `gáz`, `CEGH`, `TTF` szavak jelzik.

**Megőrzés.** A beírt árak az oldal bezárásáig élnek. Ha meg akarod tartani őket:
1. A fülön kattints a **hataridos.csv letöltése** gombra.
2. Töltsd fel a fájlt a GitHub-tárolóba (**Add file > Upload files**), `hataridos.csv` néven, a tároló gyökerébe.
3. Az alkalmazás innentől minden induláskor beolvassa. Legközelebb elég az új napi jegyzéseket beírni, letölteni, és a fájlt felülírni.

Így hetek alatt összegyűlik az árgörbe története is: az alkalmazás megmutatja, hogyan mozgott például a 2027-es éves termék ára az elmúlt jegyzési napokon.

## Lehetőségek fül

Ez a fül minden frissítéskor újraszámolja, mit tartogat a piac, és milyen szerződés illene a fogyasztáshoz.

**Mit tartogat a piac?** Néhány mondat és számkártya: mennyit áraz a piac a következő hónapra és a télre, merre tart a görbe a következő években, mikor olcsó az áram napon belül, és milyen gyakori a negatív ár. A határidős részhez beolvasott jegyzés kell (Határidős árak fül); nélküle csak a tényleges árakból dolgozik.

**Milyen szerződés lenne jó?** Megadod az éves áram- és gázfogyasztást, a fogyasztási mintát (irodaház, egyenletes vagy egyedi) és azt, hogy mennyit rögzítenél előre (óvatos 85, kiegyensúlyozott 70, rugalmas 50 százalék). Az alkalmazás két kártyán mutatja:

- **az ideális terméket**, akkor is, ha a tőzsdén nincs ilyen (irodai mintára szabott áram, fűtési mintára szabott gáz),
- **ami a piacon a legközelebb áll hozzá**: áramnál zsinór (base) és csúcs (peak) termék pontosan kiszámolt keverékét, gáznál a negyedéves vagy szezonális termékeket a fűtési idény súlyával,
- **mennyibe kerülne egy év** három módon: minden fix, a javasolt keverék, minden a másnapi áron, a lehetséges szórással együtt,
- **hogyan érdemes beszerezni**: a rögzítendő mennyiség elosztása hónapokra (sávos beszerzés).

Ha a kereskedő csak zsinór árat küld, a csúcs árát az elmúlt év tényleges árainak arányából becsüli, és ezt jelzi. Döntéstámogatás, nem ajánlat: a számok nettó energiaárak, díjak és adók nélkül.

**Mit tanultunk eddig?** Minden frissítés feljegyzi a megfigyelési naplóba (`data/megfigyelesek.csv`), mi volt új: megérkezett-e a holnapi áramár és mikor, jött-e új gázár vagy jegyzés, és napi egy értékkel a fő mutatókat. Ezek összegzése itt jelenik meg: például hány órakor érkezik jellemzően a holnapi ár, merre mozdult a jövő évi ár, erősödik-e a déli olcsó sáv. A javaslat is figyelembe veszi: ha a jövő évi ár a megfigyelések alatt emelkedik, a beszerzési terv első részleteit érdemes előrébb hozni, ha csökken, nem kell sietni.

## Megosztható, nézegethető változat

Ha valakinek csak meg akarod mutatni az árakat, ne a szerkesztői címet oszd meg: ott a látogató is
frissíthet, feltölthet ajánlatot és átírhatja a jegyzéseket, és az bekerül a tárolóba. Helyette
telepíts egy **második alkalmazást ugyanabból a tárolóból**, aminek a főfájlja a `nezo.py`. Ebben
nincs Frissítés gomb, nincs feltöltés és nincs árbeírás, és hozzáférési kulcs nélkül fizikailag sem
tud írni a tárolóba, csak olvasni belőle.

1. A share.streamlit.io oldalon: **Create app**, majd **Deploy a public app from GitHub**.
2. Ugyanaz a tároló és ág, mint eddig. A **Main file path** mezőbe: `nezo.py`.
3. Az **App URL** mezőben adj neki saját aldomaint, például `open-energia`.
4. Az **Advanced settings > Secrets** mezőbe csak ennyi kerüljön, **kulcs nélkül**:

   ```toml
   [github]
   repo = "a-te-felhasznalod/energiaar-figyelo"
   branch = "main"
   ```

5. **Deploy**. Ezt a címet oszd meg; a szerkesztői cím marad neked.

A két alkalmazás ugyanazt a tárolót használja: amit a szerkesztői változatban frissítesz vagy
rögzítesz, az néhány percen belül megjelenik a nézegethető változatban is. Az élő árakat a
nézegethető változat magától lekéri, ehhez nem kell gomb.

**Kinek látszik?** A nyilvános telepítést bárki megnyitja, akinek megvan a link. A CEEGEX gázárai
és a kereskedői ajánlatok viszont nem tehetők közzé, ezért ezt a címet csak a cégen belül add
tovább. Ha ennél szorosabb védelem kell, telepítsd privát alkalmazásként, és a Streamlit
beállításaiban sorold fel e-mail címmel, ki nézheti meg.

**Beágyazás weblapba.** Nyilvános telepítésnél a cím végére `?embed=true` írható, és így egy keretbe
illeszthető a cég oldalán:

```html
<iframe src="https://open-energia.streamlit.app/?embed=true&embed_options=light_theme"
        style="width:100%; height:2400px; border:none;" title="Energiaár-figyelő"></iframe>
```

## Saját weboldal

A tárolóban van egy kész weboldal is, a `docs` mappában: nyilvános nyitólap (`index.html`), és egy
belépés mögé szánt lap (`adatok/index.html`), amelyben keretben fut az alkalmazás. Az alkalmazás
címét egy helyen kell megadni: `docs/adatok/beallitas.js`.

Két úton tehető közzé:

- **Saját doménen, jelszavas belépéssel.** Cloudflare Pages a tárhely (ingyenes), Cloudflare Access
  a belépés (ingyenes ötven főig), a domén az egyetlen költség. A nyitólap nyilvános marad, csak az
  `adatok` mappa kerül belépés mögé. A lépések a [HONLAP.md](HONLAP.md) fájlban vannak.
- **Gyorsan, jelszó nélkül.** A tárolóban **Settings > Pages**, a **Source** legyen
  **Deploy from a branch**, a **Branch** pedig `main` és `/docs`. Egy-két perc múlva ott a cím.
  Jelszavas védelem ezen az úton nincs.

Mindkét esetben igaz, hogy a beágyazott alkalmazás a saját címén elérhető marad; erről a
HONLAP.md végén van szó.

## Honnan jönnek az árak

A másnapi villamos árakat **két forrásból** kéri le a program, és a frissebb győz:

- **HUPX Labs**, a magyar áramtőzsde nyilvános adatfelülete. Ez az elsődleges: innen jön a mai és
  a holnapi nap negyedórás ára, a megkereskedett mennyiséggel együtt, rögtön a közzététel után.
  Belépés és előfizetés nem kell hozzá.
- **Energy-Charts**, a korábbi forrás. Ez adja a hosszú, négyszáz napos előzményt, és akkor is
  helytáll, ha a tőzsde felülete nem válaszol.

Így ha bármelyik kiesik, a másik viszi tovább. A nyitósáv csak akkor ír „nem elérhető” feliratot,
ha mindkettő elérhetetlen.

A HUPX felületéről érkezik az **erőművi kiesések** listája is, ami a Termelés fülön jelenik meg:
melyik egység áll, tervezetten vagy üzemzavar miatt, mennyi teljesítménnyel és meddig. A nem
tervezett kiesés az, ami a másnapi árat hirtelen megemelheti, ezért az kerül a lista elejére.

## A rendszerirányító adatai (MAVIR)

A Termelés fül legfelső szakasza a **MAVIR** saját közléséből dolgozik. Ez azért kell, mert a
rendszerirányító olyasmit is lát, amit az ENTSO-E nem közöl:

- a **háztartási napelemek** (HMKE) becsült termelése, az előrejelzésükkel együtt,
- a hazai erőművek **szén-dioxid-kibocsátása**, negyedóránként,
- részletesebb erőművi bontás (lignit, feketekőszén, olaj, szemétégető külön).

A háztartási napelem azért fontos, mert a mérőóra mögött termel: a hálózati mérésekben nem
termelésként jelenik meg, hanem kisebb fogyasztásként. A beépített teljesítménye háromezer
megawatt fölött van, tehát enélkül a napenergia szerepéről hiányos kép alakul ki.

Két dolgot érdemes a számok olvasásánál tudni. A szén-dioxid-érték csak a hazai erőművek
kibocsátását tartalmazza, a behozott áramét nem, ezért alacsonyabb a szokásos hálózati
mutatóknál. A részletes erőművi bontás összege pedig valamivel kevesebb, mint amennyit a MAVIR
hazai termelésként közöl; ezért szerepel az ábrán a bontás rétegként, a terhelés pedig vonalként.

Ez a forrás is belépés és kulcs nélkül olvasható. Az adat negyedórás, és hét napnyi előzményt
őrzünk meg belőle a tárolóban (`data/mavir_*.csv`).

## A Szén-dioxid lap, és mire használható

A Szén-dioxid lap „Mikor tiszta a hálózat?” szakasza megmutatja, mikor éri meg terhelést oda
tenni: hőszivattyút, hűtést, hőtároló felfűtését, autótöltést. A számítás:

```
teljes = hazai + (behozatal / terhelés) × a behozott áram fajlagos kibocsátása
```

A hazai tag a MAVIR adata, a behozatal aránya szintén; a behozott áram kibocsátását a
tényleges határkeresztező áramlásból súlyozzuk (Energy-Charts), a szomszédos országok éves
fajlagos értékével (Ember, 2025).

**Ez üzemeltetési jelzés, nem jelentési adat.** Épületenergetikai számításhoz és
tanúsítványhoz a 9/2023. (V. 25.) ÉKM rendelet 455 g/kWh értéke kötelező, helyi napelemre 74
g/kWh; ez életciklusos érték. ESG jelentéshez más jár: az SZTFH kalkulátora a JRC fogyasztás
alapú tényezőit használja, amelyek Magyarországra jóval alacsonyabbak. A keverésük visszaüt
egy ellenőrzésen, ezért az alkalmazás ki is írja a különbséget.

Ha a határkeresztező adat nem érhető el, az alkalmazás nem talál ki számot, csak a hazai
értéket mutatja, és jelzi, hogy a tényleges ennél magasabb.

A lap alsó fele nem élő adat, hanem segédlet: egymás mellett mutatja a forgalomban lévő
kibocsátási tényezőket (455, 315, 172, 162, 132 és 74 g/kWh), mindegyiknél azzal, hogy mit
tartalmaz, honnan jön és mire való, valamint azt a négy kérdést, amitől függ, melyik a jó:
életciklusos vagy közvetlen, termelés alapú vagy fogyasztás alapú, helyalapú vagy piaci
alapú, és melyik év adata.

## Kitekintő fül

Ez a fül azt mutatja meg, mi mozgatja éppen az árakat, három körben: Magyarország, Európa és a
világ. A hírek nyilvános hírcsatornákból (RSS) érkeznek, félóránként frissülnek, és csak a címük
és a hivatkozásuk jelenik meg, a cikkek a forrásaiké maradnak.

A magyar gazdasági hírfolyamokból csak az energiával kapcsolatos hírek kerülnek be; a szakmai
csatornákból minden. A sorrendet az szabja meg, hogy a hírben hány árat mozgató elem szerepel
(időjárás, leállás, szankció, szabályozás, készletek), és hogy mennyire friss.

**Az összegzés** területenként 3-6 mondat arról, mit jelentenek ezek a hírek. Ez magától
készül el, beállítás és költség nélkül: megmondja, hány hír kapcsolódik az árakhoz, milyen témák
köré rendeződnek (időjárás, készletek, leállások, geopolitika, szabályozás és a többi), melyik a
két leginkább árérzékeny hír, és hogy a címek szóhasználata inkább emelkedő vagy inkább
mérséklődő árak felé mutat. A hírekkel együtt frissül, tehát nincs vele teendő.

Ha ennél bővebb szöveget szeretnél, a fül alján az **Összegzés írása vagy frissítése** panelen
saját szöveget is írhatsz. A saját szöveg egy hétig elsőbbséget élvez, utána visszaáll az
önműködő változat, hogy ne maradjon kint elavult összegzés. Itt a hírcímek listája is kimásolható.

Ha a beállításokba (Secrets) bekerül egy nyelvi modell kulcsa, megjelenik az **Összegzés
készítése a mai hírekből** gomb, ami összefüggő elemzést ír a címekből. A beállítás formája:

```toml
[ai]
kulcs = "sk-ant-..."
```

A kulcs a console.anthropic.com oldalon állítható ki, és fogyasztás szerint fizetős; egy összegzés
néhány forint, mert csak a hírcímeket küldi el. Ez tehát nem szükséges, csak lehetőség.

A kézzel írt vagy modellel készített összegzés a `data/kitekinto.csv` fájlba kerül, tehát a
nézegethető változatban és a weboldalon is ugyanaz látszik. Az önműködő összegzéshez nem kell
tároló, az mindenhol magától elkészül.

## Háttérgyűjtés (ajánlott, ingyenes)

Alapból az alkalmazás akkor kéri le az adatokat, amikor megnyitod. Ettől lassú a nyitás, és
csak akkor gyűlik előzmény, amikor valaki megnézi. A `gyujto.py` és a hozzá tartozó
`.github/workflows/gyujtes.yml` ezt megfordítja: a GitHub félóránként lefuttatja a gyűjtést,
és az eredményt visszaírja a tárolóba. Az alkalmazás ilyenkor kész adatot talál, és nem kér le
semmit élőben.

Beüzemelés, egyszeri, körülbelül két perc:

1. Töltsd fel a csomag teljes tartalmát, benne a `.github` mappával. Ha az nem jelenik meg a
   kicsomagolt mappában, a tárolóban **Add file > Create new file**, a név mezőbe írd be:
   `.github/workflows/gyujtes.yml`, és másold bele a csomagban lévő fájl tartalmát.
2. A tárolóban: **Settings > Actions > General**, és a **Workflow permissions** résznél legyen
   kiválasztva a **Read and write permissions**, majd **Save**. Enélkül a gyűjtés lefut, de nem
   tudja visszaírni az adatot.
3. Az **Actions** fülön válaszd ki az **Adatgyűjtés** nevű folyamatot, és nyomj egy
   **Run workflow** gombot. Az első futás néhány percig tart, mert a teljes előzményt lehozza.

Ezután magától dolgozik. Ha működik, az alkalmazás fejlécében nem az áll, hogy „élő, lekérve”,
hanem hogy **„gyűjtve 10:35-kor”**. A Frissítés gomb ilyenkor is élőben kérdez rá a forrásokra,
ha nem akarsz a következő gyűjtésre várni.

Két dolgot érdemes tudni. A GitHub az ütemezett folyamatokat leállítja, ha a tárolóban hatvan
napig nincs emberi tevékenység; erről előtte e-mailt küld, és egy kattintással újraindítható.
Az ütemezés pedig nem másodpercre pontos, néha pár perccel később indul, ez a szolgáltatás
sajátja.

Ha a gyűjtőt nem üzemeled be, minden a régi módon működik tovább, csak lassabban.

## Mindig két nap, és a gyors nyitás

A Villamos energia fülön mindig két teljes nap áll egymás mellett, hogy legyen mihez hasonlítani.
Amíg a holnapi ár nem született meg (jellemzően délután egy óráig), a tegnapi és a mai nap
látszik; amint a holnapi megjön, a mai és a holnapi. A számkártyák, a 48 órás görbe és az
összehasonlító táblázat együtt vált át, a feliratok pedig megmondják, melyik napról van szó.

Háttérgyűjtő nélkül az oldal két körben tölt be. Az első körben csak a tőzsdei árak jönnek le, ezért a fejléc és a
villamos árak néhány másodperc alatt megjelennek. A lassabb források (földgáz, termelés, erőművi
kiesések, hírek, MAVIR) a háttérben, egyszerre töltődnek, és maguktól beállnak a helyükre; addig az
állapotsorban ez áll: „a többi adat még tölt”. Nem kell várni és nem kell újratölteni.

## Napi használat

Nyisd meg az alkalmazást, és nézd meg a számokat. Ha közben új ár jelent meg, nyomd meg a **Frissítés** gombot.

Fent egy sötét sáv mutatja a legfontosabbat: mennyibe kerül az áram most, ma és holnap átlagosan, mennyi a gáz, mindez euróban és forintban is (Ft/kWh, az Európai Központi Bank árfolyamával). Alatta egy 24 órás színes csík mutatja, mikor érdemes áramot használni: zöld a nap nyolc legolcsóbb órája, vörös a nyolc legdrágább.

Hat fül van: **Villamos energia** (mai és holnapi nap egy folyamatos, 48 órás görbén, a mostani pillanat jelölésével), **Földgáz**, **Termelés**, **Lehetőségek**, **Határidős árak**, valamint **Előzmények** és letöltés.

- A holnapi villamos ár általában **13 óra körül** jelenik meg. Előtte a mai nap görbéje látszik.
- A CEEGEX másnapi gázára a kereskedési nap folyamán alakul ki, a **CEEREP** index 17:30 után kerül ki.
- Az első betöltés lassabb, mert egyéves villamos előzményt tölt be. Utána gyors.
- A **Termelés** fül mutatja, miből lett az áram: atom, földgáz, szél, nap és a behozatal, negyedórás bontásban, továbbá a beépített erőművi teljesítményt, annak kihasználtságát, és azt, mennyivel viszi lejjebb a napi árat a több napenergia.
- Az **Előzmények** fülön letöltheted Excelben a most látott adatokat, a beírt határidős jegyzésekkel és a napi termeléssel együtt.

**Alvó állapot (csak az A változatnál).** Ha 12 órán át senki nem nyitja meg, a Streamlit elaltatja az alkalmazást. Ilyenkor egy felébresztő gomb jelenik meg, és fél-egy perc múlva betölt. Adat nem vész el, mert minden lekérés élőben történik.

**Gázár-előzmény.** A villamos árak egy évre visszamenőleg elérhetők a forrásból. A CEEGEX viszont csak annyi kereskedési napot tesz közzé, amennyi az oldalán éppen szerepel, jellemzően néhány hónapot. Ha hosszabb gázár-sor kell, töltsd le időnként az Excelt.

## Beállítások

A `beallitas.py` fájlban módosítható a csúcsidő (alapból 8 és 20 óra között), az előzmény hossza (`ELOZMENY_NAP`), a Lehetőségek fül alapértelmezett fogyasztása és irodai mintája, valamint a gáz negyedéves megoszlása (`GAZ_NEGYEDEVES_SULY`). GitHubon a fájlra kattintva a ceruza ikonnal szerkeszthető, mentés után az alkalmazás magától újraindul.

**Adathasználat.** Energy-Charts (Fraunhofer ISE, CC BY 4.0 licenc) és CEEGEX. A CEEGEX árai belső számításra szabadon használhatók, továbbadásuk vagy közzétételük külön szerződéshez kötött.

## Informatikusoknak

`forrasok.py` a lekérés és a HTML-feldolgozás, `szamitas.py` az időarányosan súlyozott napi és időszaki átlagok, `app.py` a felület. Állapot nincs, minden lekérés a Streamlit gyorsítótárán keresztül megy: az előzmény 6 óráig, a friss adat 15 percig él, a Frissítés gomb pedig üríti. Tesztek: `python -m pytest -q`, lefedik az óraátállítás napjait, a régi órás és az új negyedórás felbontást, valamint a CEEGEX oldalszerkezetét.
