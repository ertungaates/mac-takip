from datetime import datetime, timedelta, timezone
import json, os, ssl, urllib.parse, urllib.request

TELEGRAM_TOKEN = "8766704481:AAGBjBceaEyVE_nYOjP2HZuw9cf9EAXMo-k"
TELEGRAM_CHAT_ID = "-1005855045561"
TR_TZ = timezone(timedelta(hours=3))
TAKIP_DOSYASI = "mac_takip.json"

def telegram_api(metod, params=None):
    try:
        ctx = ssl._create_unverified_context()
        host = "".join(["ht", "tps://", "api.", "tele", "gram", ".org/bot", TELEGRAM_TOKEN, "/", metod])
        data = urllib.parse.urlencode(params).encode("utf-8") if params else None
        with urllib.request.urlopen(urllib.request.Request(host, data=data), context=ctx, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {}

def telegram_gonder(mesaj):
    res = telegram_api("sendMessage", {"chat_id": TELEGRAM_CHAT_ID, "text": mesaj})
    return bool(res.get("ok"))

def komutlari_isle(veri):
    son_update_id = veri.get("son_update_id", 0)
    res = telegram_api("getUpdates", {})
    updates = res.get("result", [])
    if not updates:
        return False

    degisti = False
    for u in updates:
        uid = u.get("update_id", 0)
        if uid > son_update_id:
            son_update_id = uid
            degisti = True

        msg = u.get("channel_post") or u.get("message") or {}
        chat_id = str(msg.get("chat", {}).get("id", ""))
        if chat_id != str(TELEGRAM_CHAT_ID) and chat_id != "1794275143":
            continue

        metin = (msg.get("text") or "").strip().lower()
        if metin in ("durum", "/durum", "kupon", "/kupon"):
            kupon = veri.get("takipteki_kupon", {})
            son_skorlar = veri.get("son_skorlar", {})
            if not kupon:
                msg_yok = "Su an takipte aktif bir kupon bulunmuyor."; telegram_gonder(msg_yok); telegram_api("sendMessage", {"chat_id": "1794275143", "text": msg_yok})
            else:
                satirlar = ["TAKIPTEKI KUPON DURUMU", "-" * 28]
                for mid, m in kupon.items():
                    sk = son_skorlar.get(mid)
                    skor_txt = f"{sk[0]}-{sk[1]}" if sk else m.get("skor", "v")
                    durum_txt = "BITTI" if (sk and sk[2] == "post") else ("CANLI" if (sk and sk[2] == "in") else m.get("durum", ""))
                    satirlar.append(f"[{m['lig']}] {m['ev']} {skor_txt} {m['dep']} ({durum_txt})")
                    satirlar.append(f"   Tercih: {m['tercih']}")
                yanit = "\n".join(satirlar); telegram_gonder(yanit); telegram_api("sendMessage", {"chat_id": "1794275143", "text": yanit})

        elif metin in ("temizle", "/temizle", "sil", "/sil"):
            veri["takipteki_kupon"] = {}
            veri["son_skorlar"] = {}
            sil_msg = "Takipteki kupon listesi telefon komutunuzla temizlendi."; telegram_gonder(sil_msg); telegram_api("sendMessage", {"chat_id": "1794275143", "text": sil_msg})

    veri["son_update_id"] = son_update_id
    return degisti

def kontrol_et():
    if not os.path.exists(TAKIP_DOSYASI):
        return
    with open(TAKIP_DOSYASI, "r", encoding="utf-8") as f:
        veri = json.load(f)

    degisti = komutlari_isle(veri)
    kupon = veri.get("takipteki_kupon", {})
    son_skorlar = veri.get("son_skorlar", {})

    if kupon:
        ctx = ssl._create_unverified_context()
        basliklar = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
        simdi = datetime.now(TR_TZ)
        tarihler = ["LIVE", (simdi - timedelta(days=1)).strftime("%Y%m%d"), simdi.strftime("%Y%m%d")]
        ligler = ["all", "tur.1", "tur.2", "uefa.champions", "uefa.europa", "eng.1", "esp.1", "ita.1", "ger.1", "fra.1"]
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
        veri["son_skorlar"] = {k: v for k, v in son_skorlar.items() if k in kupon}
        with open(TAKIP_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    kontrol_et()

