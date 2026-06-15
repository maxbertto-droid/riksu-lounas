from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import TIMEZONE

MOTIVATIONS = [
    "Tänään mennään hyvällä energialla ja ilman turhaa säätöä.",
    "Hyvä päivä tehdä fiksu päätös.",
    "Tänään ei stressata, tänään syödään ja voitetaan.",
    "Hyvä lounas, parempi mieli.",
    "Tänään tehdään fiksuja päätöksiä, ainakin ruuan suhteen.",
    "Päivän paras päätös voi olla haarukassa.",
    "Syö kuin mestari, jatka kuin ammattilainen.",
    "Ota lounas, ota vauhti takaisin.",
    "Selkeys löytyy tekemällä.",
    "Tänään otetaan voitto kotiin, vaikka se olisi vain hyvä lounas.",
    "Tänään on hyvä päivä olla iloinen ihan vain siksi, että voi.",
    "Älä mene nälkäisenä taisteluun, edes Teams-palaveriin.",
    "Kova meno!",
    "Kun kroppa saa ruokaa, ajatukset liikkuvat.",
    "Elämä on lyhyt, älä syö tylsästi joka päivä.",
    "Päätös syntyy joskus vasta haarukan kohdalla.",
    "Voitto kotiin!",
    "Nälkä pois, fokus päälle.",
    "Päivän tärkein palaveri on sinun ja ruokasi välillä.",
    "Lounas ensin, sankariteot sen jälkeen.",
    "Syö ensin, mieti suuret päätökset sitten.",
    "Tänään mennään eteenpäin hyvällä asenteella.",
    "Hymy mukaan ja hommat liikkeelle.",
    "Tänään on hyvä päivä olla vähän ylpeä itsestään.",
    "Vähemmän arpomista, enemmän elämistä.",
]


def daily_motivation() -> dict[str, str]:
    today = datetime.now(ZoneInfo(TIMEZONE)).date()
    # Stable daily index for everyone using Helsinki date.
    index = today.toordinal() % len(MOTIVATIONS)
    return {"date": today.isoformat(), "text": MOTIVATIONS[index]}
