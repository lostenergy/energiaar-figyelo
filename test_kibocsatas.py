"""A hálózat szén-dioxid-tartalmának számítása. Futtatás: python -m pytest -q"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import beallitas as B  # noqa: E402
import kibocsatas as K  # noqa: E402
import mavir as MV  # noqa: E402

KEZDET = pd.Timestamp("2026-12-30 10:00", tz=B.IDOZONA)


def idok(darab, perc=15):
    return [int((KEZDET + pd.Timedelta(minutes=perc * i)).timestamp()) for i in range(darab)]


def szaldo_tabla(ertekek):
    """A rendszerirányító szaldója időbélyeggel: ehhez igazodik az előjel felismerése."""
    return pd.DataFrame({"unix": idok(len(ertekek)), "szaldo": ertekek})


def aramlas_valasz(darab=4, elojel=1):
    """Olyan alakú válasz, amilyet az Energy-Charts ad: időbélyegek és adatsorok névvel."""
    return {"unix_seconds": idok(darab),
            "countries": [{"name": "Slovakia", "data": [800 * elojel] * darab},
                          {"name": "Serbia", "data": [200 * elojel] * darab},
                          {"name": "Austria", "data": [-100 * elojel] * darab}]}


def mavir_tablak(szaldo=1000.0, terheles=5000.0, co2=0.030, darab=4):
    co2_sorok, term_sorok = [], []
    for i, u in enumerate(idok(darab)):
        mikor = pd.Timestamp(u, unit="s", tz="UTC").tz_convert(B.IDOZONA)
        kozos = {"unix": u, "ido": mikor.strftime("%Y-%m-%d %H:%M"),
                 "nap": mikor.strftime("%Y-%m-%d"), "negyedora": mikor.strftime("%H:%M")}
        co2_sorok.append({**kozos, "becsult": None, "becsult_hmke": co2,
                          "teny": None, "teny_hmke": co2})
        sor = {mezo: None for mezo in MV.TERMELES_MEZOK.values()}
        sor.update({"terheles": terheles, "szaldo": szaldo})
        term_sorok.append({**kozos, **sor})
    return (pd.DataFrame(co2_sorok, columns=MV.SZENDIOXID_OSZLOPOK),
            pd.DataFrame(term_sorok, columns=MV.TERMELES_OSZLOPOK))


def test_feldolgoz_aramlas_felismeri_az_orszagokat():
    t = K.feldolgoz_aramlas(aramlas_valasz())
    assert set(["unix", "sk", "rs", "at"]).issubset(t.columns)
    assert t["sk"].iloc[0] == 800


def test_import_fajlagos_a_behozatalt_sulyozza():
    """Csak a befelé irányuló áramlás számít, a kivitel nem hoz be kibocsátást."""
    t = K.feldolgoz_aramlas(aramlas_valasz())
    fajlagos = K.import_fajlagos(t, szaldo_tabla([1000.0] * 4))
    # 800 MW Szlovákiából (95 g) és 200 MW Szerbiából (693 g), az osztrák kivitel nem számít
    varhato = (800 * 95 + 200 * 693) / 1000
    assert fajlagos.iloc[0] == pytest.approx(varhato, abs=0.1)


def test_import_fajlagos_forditott_elojelnel_is_jo():
    """Az adatközlés előjelszabálya nincs rögzítve, ezért a rendszerirányító szaldójához
    igazítjuk: ugyanaz a behozatal fordított előjelkonvencióval is ugyanazt adja."""
    def valasz(elojel):
        return {"unix_seconds": idok(4),
                "countries": [{"name": "Slovakia", "data": [e * elojel for e in (800, 900, 700, 850)]},
                              {"name": "Serbia", "data": [e * elojel for e in (200, 225, 175, 212)]}]}

    # A szaldó mindkét esetben ugyanaz: Magyarország behoz, egyre többet, majd kevesebbet
    szaldo = szaldo_tabla([1000.0, 1125.0, 875.0, 1062.0])
    rendes = K.import_fajlagos(K.feldolgoz_aramlas(valasz(1)), szaldo)
    forditott = K.import_fajlagos(K.feldolgoz_aramlas(valasz(-1)), szaldo)
    assert rendes.iloc[0] == pytest.approx(forditott.iloc[0], abs=0.5)
    assert rendes.iloc[0] == pytest.approx((800 * 95 + 200 * 693) / 1000, abs=0.5)


def test_halozati_hozzaadja_a_behozatal_kibocsatasat():
    co2, termeles = mavir_tablak(szaldo=1000.0, terheles=5000.0, co2=0.030)
    halo = K.halozati(co2, termeles, K.aramlas_tabla(aramlas_valasz()))
    assert halo["hazai_g"].iloc[0] == pytest.approx(30.0)
    assert halo["import_arany"].iloc[0] == pytest.approx(0.2)
    import_fajlagos = (800 * 95 + 200 * 693) / 1000
    assert halo["teljes_g"].iloc[0] == pytest.approx(30.0 + 0.2 * import_fajlagos, abs=0.2)
    # A teljes érték mindig nagyobb a hazainál, ha van behozatal
    assert halo["teljes_g"].iloc[0] > halo["hazai_g"].iloc[0]


def test_halozati_aramlas_nelkul_nem_talal_ki_szamot():
    """Inkább ne mutassunk semmit, mint kitalált értéket."""
    co2, termeles = mavir_tablak()
    halo = K.halozati(co2, termeles, None)
    assert halo["hazai_g"].notna().all()
    assert halo["teljes_g"].isna().all()


def test_halozati_kivitelnel_nem_korrigal():
    co2, termeles = mavir_tablak(szaldo=-800.0, terheles=5000.0)
    halo = K.halozati(co2, termeles, K.aramlas_tabla(aramlas_valasz()))
    assert halo["import_arany"].iloc[0] == 0
    assert halo["teljes_g"].iloc[0] == pytest.approx(halo["hazai_g"].iloc[0])


def test_ablakok_megtalalja_a_legtisztabb_idoszakot():
    """A terheléseltoláshoz összefüggő órákat keresünk, nem egyetlen negyedórát."""
    ertekek = [200.0] * 12 + [50.0] * 12 + [300.0] * 12   # középen tiszta, a végén piszkos
    sorok = []
    for i, ertek in enumerate(ertekek):
        mikor = KEZDET + pd.Timedelta(minutes=15 * i)
        sorok.append({"ido": mikor.strftime("%Y-%m-%d %H:%M"), "unix": int(mikor.timestamp()),
                      "nap": mikor.strftime("%Y-%m-%d"), "negyedora": mikor.strftime("%H:%M"),
                      "hazai_g": ertek, "import_arany": 0.2, "import_g": 150.0,
                      "teljes_g": ertek})
    abl = K.ablakok(pd.DataFrame(sorok, columns=K.OSZLOPOK), KEZDET.strftime("%Y-%m-%d"))
    assert abl["legjobb"]["atlag"] == pytest.approx(50.0)
    assert abl["legrosszabb"]["atlag"] == pytest.approx(300.0)
    assert abl["kulonbseg"] == pytest.approx(250.0)
    assert abl["hossz_ora"] == 3


def test_oras_aramlas_negyedoras_adat_melle():
    """Az áramlás óránkénti, a rendszerirányító adata negyedórás: időbélyeg szerint
    kell párosítani őket, nem sorrend szerint."""
    co2, termeles = mavir_tablak(darab=12)          # három óra negyedórás bontásban
    oras = {"unix_seconds": idok(3, perc=60),
            "countries": [{"name": "Slovakia", "data": [900, 950, 1000]},
                          {"name": "Serbia", "data": [100, 50, 0]}]}
    halo = K.halozati(co2, termeles, K.aramlas_tabla(oras))
    assert len(halo) == 12
    # Az órás érték kiterjed a köztes negyedórákra, tehát nincs lyuk a sorban
    assert halo["teljes_g"].notna().all()
    assert halo["teljes_g"].iloc[0] == pytest.approx(
        30.0 + 0.2 * (900 * 95 + 100 * 693) / 1000, abs=0.3)


def test_napi_osszegzes():
    co2, termeles = mavir_tablak(darab=8)
    napi = K.napi(K.halozati(co2, termeles, K.aramlas_tabla(aramlas_valasz(darab=8))))
    assert len(napi) == 1
    assert napi["import_atlag"].iloc[0] == pytest.approx(20.0)
    assert napi["atlag_g"].iloc[0] > 30


def test_egyesit_aramlas_vagja_a_regit():
    uj = K.aramlas_tabla(aramlas_valasz())
    regi = uj.copy()
    regi["unix"] = regi["unix"] - 20 * 86400
    egyben = K.egyesit_aramlas(regi, uj, megorzes=7)
    assert len(egyben) == len(uj)


def test_ismeretlen_orszagra_az_unios_atlag_jar():
    valasz = {"unix_seconds": idok(2),
              "countries": [{"name": "Atlantisz", "data": [500, 500]},
                            {"name": "Slovakia", "data": [500, 500]}]}
    t = K.feldolgoz_aramlas(valasz)
    # Az ismeretlen ország ki sem kerül a táblába, tehát nem torzít
    assert "sk" in t.columns and len(t.columns) == 2
