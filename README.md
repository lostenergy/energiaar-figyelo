# Magyar energiaárak (v20.6, 2026-12-31)

Webes árpult a magyar másnapi villamos energia (15 perces, a HUPX tőzsdéről) és a CEEGEX földgáz árairól, a hazai villamosenergia-termelés forrásonkénti bontásával (a MAVIR adataiból a háztartási napelemekkel és a szén-dioxid-kibocsátással együtt), önálló szén-dioxid-lappal, és az árakra ható hírek kitekintőjével.
Az azonnali árakat megnyitáskor és a Frissítés gombra kéri le a forrásokból; adatbázis és háttérfolyamat nincs.
A határidős (heti, havi, negyedéves, féléves, szezonális és éves) jegyzéseket kézzel kell megadni,
mert azokat a tőzsdék csak előfizetéssel adják ki gépi lekérésre.

Ha be van állítva GitHub-tároló (hozzáférési kulcs a Streamlit Secrets-ben), a leszedett adatokat
megőrzi, így az előzmény napról napra gyűlik.

Megosztásra van egy nézegethető változat is (`nezo.py`): ugyanez az alkalmazás szerkesztés,
feltöltés és mentés nélkül, második telepítésként ugyanabból a tárolóból.

A `gyujto.py` a háttérgyűjtő: a GitHub félóránként lefuttatja, és az adatot a tárolóba
írja, így az alkalmazás kész adatot talál.

Beüzemelés: lásd [TELEPITES.md](TELEPITES.md).

Belső használatra. A CEEGEX árai nem tehetők közzé.
