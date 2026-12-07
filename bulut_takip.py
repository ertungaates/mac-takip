from datetime import datetime, timedelta, timezone
import json, os, ssl, urllib.parse, urllib.request

TELEGRAM_TOKEN = "8766704481:AAGBjBceaEyVE_nYOjP2HZuw9cf9EAXMo-k"
TELEGRAM_CHAT_ID = "-1005855045561"
TR_TZ = timezone(timedelta(hours=3))
TAKIP_DOSYASI = "mac_takip.json"

def telegram_gonder(mesaj):
    try:
        ctx = ssl._create_unverified_context()
        host = "".join(["ht", "tps://", "api.", "tele", "gram", ".org/bot", TELEGRAM_TOKEN, "/sendMessage"])
        data = urllib.parse.urlencode({"chat_id": TELEGRAM_CHAT_ID, "text": mesaj}).encode("utf-8")
        with urllib.request.urlopen(urllib.request.Request(host, data=data), context=ctx, timeout=10) as r:
            return r.status == 200
    except Exception:
        return False

def kontrol_et():
    if not os.path.exists(TAKIP_DOSYASI):
        return
    with open(TAKIP_DOSYASI, "r", encoding="utf-8") as f:
        veri = json.load(f)
    kupon = veri.get("takipteki_kupon", {})
    son_skorlar = veri.get("son_skorlar", {})
    if not kupon:
        return
    ctx = ssl._create_unverified_context()
    basliklar = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    simdi = datetime.now(TR_TZ)
    tarihler = ["LIVE", (simdi - timedelta(days=1)).strftime("%Y%m%d"), simdi.strftime("%Y%m%d")]
    ligler = ["all", "tur.1", "tur.2", "uefa.champions", "uefa.europa", "eng.1", "esp.1", "ita.1", "ger.1", "fra.1"]
    degisti = False
    for kod in ligler:
        for t in tarihler:
            url = "".join(["ht", "tps://", "site.", "api.", "espn", ".com/apis/site/v2/sports/soccer/", kod, "/scoreboard" + ("" if t == "LIVE" else "?dates=" + t)])
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=basliklar), context=ctx, timeout=10) as r:
                    data = json.loads(r.read().decode("utf-8"))
                for ev in data.get("events", []):
                    mid = str(ev.get("id", ""))
                    if mid not in kupon:
                        continue
                    comp = ev.get("competitions", [{}])[0]
                    durum_obj = comp.get("status", {}).get("type", {})
                    state = durum_obj.get("state", "")
                    detay = durum_obj.get("shortDetail", "")
                    takimlar = comp.get("competitors", [])
                    ev_gol = int(takimlar[0].get("score", 0) or 0)
                    dep_gol = int(takimlar[1].get("score", 0) or 0)
                    eski = son_skorlar.get(mid)
                    yeni = [ev_gol, dep_gol, state]
                    if eski != yeni:
                        degisti = True
                        m = kupon[mid]
                        if eski and (ev_gol > eski[0] or dep_gol > eski[1]):
                            telegram_gonder(f"BULUT GOL! [{m['lig']}] {m['ev']} {ev_gol}-{dep_gol} {m['dep']} ({detay}) | Tercih: {m['tercih']}")
                        if (not eski or eski[2] != "post") and state == "post":
                            telegram_gonder(f"BULUT MAC SONU! [{m['lig']}] {m['ev']} {ev_gol}-{dep_gol} {m['dep']} | Tercih: {m['tercih']}")
                        son_skorlar[mid] = yeni
            except Exception:
                continue
    if degisti:
        veri["son_skorlar"] = son_skorlar
        with open(TAKIP_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    kontrol_et()
