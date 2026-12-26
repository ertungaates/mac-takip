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
        with urllib.request.urlopen(urllib.request.Request(host, data=data), context=ctx, timeout=12) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {}

def telegram_gonder(mesaj):
    if not mesaj:
        return False
    res = telegram_api("sendMessage", {"chat_id": TELEGRAM_CHAT_ID, "text": mesaj, "parse_mode": "Markdown"})
    if not res.get("ok"):
        res = telegram_api("sendMessage", {"chat_id": TELEGRAM_CHAT_ID, "text": mesaj})
    return bool(res.get("ok"))

def komutlari_isle(veri):
    son_update_id = veri.get("son_update_id", 0)
    res = telegram_api("getUpdates", {"offset": son_update_id + 1, "timeout": 2})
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
        if chat_id != str(TELEGRAM_CHAT_ID) and msg.get("chat", {}).get("type") != "private":
            continue

        metin = (msg.get("text") or "").strip().lower()
        if metin in ("durum", "/durum", "kupon", "/kupon"):
            kupon = veri.get("takipteki_kupon", {})
            son_skorlar = veri.get("son_skorlar", {})
            if not kupon:
                telegram_gonder("Su an takipte aktif bir kupon bulunmuyor.")
            else:
                satirlar = ["📋 *TAKPTEK KUPON DURUMU (BULUT)*", "━" * 24]
                for mid, m in kupon.items():
                    sk = son_skorlar.get(mid)
                    skor_txt = f"{sk[0]} - {sk[1]}" if sk else m.get("skor", "v")
                    durum_txt = "BITTI" if (sk and sk[2] == "post") else ("CANLI" if (sk and sk[2] == "in") else m.get("durum", ""))
                    satirlar.append(f"⚽ [{m.get('lig','')}] {m.get('ev','')} *{skor_txt}* {m.get('dep','')} ({durum_txt})")
                    satirlar.append(f"   🎯 Tercih: *{m.get('tercih','')}*")
                telegram_gonder("\n".join(satirlar))

        elif metin in ("temizle", "/temizle", "sil", "/sil"):
            veri["takipteki_kupon"] = {}
            veri["son_skorlar"] = {}
            veri["bildirilen_kupon_imza"] = ""
            telegram_gonder("Takipteki kupon listesi telefon komutunuzla temizlendi.")

    veri["son_update_id"] = son_update_id
    return degisti

def iddaa_skorlari_cek(ctx):
    sonuc = {}
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    for tip in (1, 0):
        try:
            u = "".join(["ht", "tps://", "sportsbookv2.", "idd", "aa.", "com/sportsbook/events?st=1&type=", str(tip), "&version=0"])
            with urllib.request.urlopen(urllib.request.Request(u, headers=headers), context=ctx, timeout=10) as r:
                jd = json.loads(r.read().decode("utf-8"))
            for e in (jd.get("data", {}).get("events", []) if isinstance(jd.get("data"), dict) else []):
                eid = "IDD_" + str(e.get("i", ""))
                st = e.get("s", 0)
                sc = e.get("sc") or {}
                ht = sc.get("ht") or sc.get("ft") or {}
                ev_g = int(ht.get("h", 0) or 0)
                dep_g = int(ht.get("a", 0) or 0)
                state = "in" if st == 1 else ("post" if st in (2, 3, 4) else "pre")
                sonuc[eid] = [ev_g, dep_g, state]
        except Exception:
            continue
    return sonuc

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

        if any(k.startswith("IDD_") for k in kupon):
            iddaa_map = iddaa_skorlari_cek(ctx)
            for mid, yeni in iddaa_map.items():
                if mid in kupon and son_skorlar.get(mid) != yeni:
                    son_skorlar[mid] = yeni
                    degisti = True

        tarihler = ["LIVE", (simdi - timedelta(days=1)).strftime("%Y%m%d"), simdi.strftime("%Y%m%d")]
        ligler = ["tur.1", "tur.2", "eng.1", "eng.2", "esp.1", "ita.1", "ita.2", "ger.1", "fra.1", "ned.1", "por.1", "bel.1", "sco.1", "aus.1", "all"]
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
                        takimlar = comp.get("competitors", [])
                        ev_gol = int(takimlar[0].get("score", 0) or 0)
                        dep_gol = int(takimlar[1].get("score", 0) or 0)
                        yeni = [ev_gol, dep_gol, state]
                        if son_skorlar.get(mid) != yeni:
                            son_skorlar[mid] = yeni
                            degisti = True
                except Exception:
                    continue

        imza = "|".join(sorted(kupon.keys()))
        if imza and imza != veri.get("bildirilen_kupon_imza", ""):
            bitti_sayisi = 0
            tum_tuttu = True
            top_o = 1.0
            satirlar = [
                "🏁 *KUPON SONUÇLANDI (BULUT OTOMATK ÖZET)*",
                f"📅 {simdi.strftime('%d.%m.%Y | %H:%M')}",
                "━" * 22,
                ""
            ]
            for idx, (mid, m) in enumerate(kupon.items(), 1):
                sk = son_skorlar.get(mid)
                durum_str = str(m.get("durum", "")).upper()
                bitti_mi = (sk and sk[2] == "post") or ("BITTI" in durum_str)
                if not bitti_mi:
                    break
                bitti_sayisi += 1
                if sk:
                    eg, dg = sk[0], sk[1]
                    skor_s = f"{eg} - {dg}"
                else:
                    skor_s = str(m.get("skor", "0 - 0"))
                    eg, dg = [int(x.strip()) for x in skor_s.split("-")[:2]] if "-" in skor_s else (0, 0)

                tercih = str(m.get("tercih", "")).upper()
                oran = float(m.get("tercih_orani") or m.get("oran") or 1.0)
                top_o *= oran
                tot = eg + dg
                tuttu = None
                if tercih == "MS 1": tuttu = (eg > dg)
                elif tercih == "MS 2": tuttu = (dg > eg)
                elif tercih in ("MS X", "MS 0"): tuttu = (eg == dg)
                elif "1.5 UST" in tercih: tuttu = (tot >= 2)
                elif "2.5 UST" in tercih: tuttu = (tot >= 3)
                elif "3.5 UST" in tercih: tuttu = (tot >= 4)
                elif "2.5 ALT" in tercih: tuttu = (tot <= 2)
                elif "KG VAR" in tercih: tuttu = (eg > 0 and dg > 0)
                elif "KG YOK" in tercih: tuttu = (eg == 0 or dg == 0)

                if tuttu is True:
                    ikon = "✅ KAZANDI"
                elif tuttu is False:
                    ikon = "❌ KAYBETT"
                    tum_tuttu = False
                else:
                    ikon = "ℹ️ SONUÇLANDI"

                mac_ad = m.get("mac") or f"{m.get('ev','')} - {m.get('dep','')}"
                satirlar.append(f"*{idx}.* {mac_ad} (*{skor_s}*)")
                satirlar.append(f"   🎯 Tercih: *{tercih}* ({oran:.2f}) -> {ikon}")

            if bitti_sayisi == len(kupon):
                genel = "🎉 *TEBRKLER! KUPON KAZANDI!* 🎉" if tum_tuttu else "📉 *KUPON KAYBETT*"
                satirlar.append("")
                satirlar.append(genel)
                satirlar.append(f"💰 Toplam Oran: *{top_o:.2f}*")
                if telegram_gonder("\n".join(satirlar)):
                    veri["bildirilen_kupon_imza"] = imza
                    degisti = True

    if degisti:
        veri["son_skorlar"] = son_skorlar
        with open(TAKIP_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    kontrol_et()

