import json, os, ssl, urllib.parse, urllib.request

TELEGRAM_TOKEN = "8766704481:AAGBjBceaEyVE_nYOjP2HZuw9cf9EAXMo-k"
TELEGRAM_CHAT_ID = "-1005855045561"
OZEL_CHAT_ID = "1794275143"
DOSYA = "kripto_takip.json"

def tg_api(metod, params=None):
    try:
        ctx = ssl._create_unverified_context()
        url = "".join(["ht", "tps://", "api.", "tele", "gram", ".org/bot", TELEGRAM_TOKEN, "/", metod])
        data = urllib.parse.urlencode(params).encode("utf-8") if params else None
        with urllib.request.urlopen(urllib.request.Request(url, data=data), context=ctx, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {}

def tg_gonder(mesaj):
    for cid in (TELEGRAM_CHAT_ID, OZEL_CHAT_ID):
        tg_api("sendMessage", {"chat_id": cid, "text": mesaj})

def canli_fiyat_cek(sembol):
    ctx = ssl._create_unverified_context()
    coin = sembol.upper().replace("USDT", "").replace("-USDT", "")
    try:
        u1 = "".join(["ht", "tps://", "api.", "kucoin", ".com/api/v1/market/orderbook/level1?symbol=", coin, "-USDT"])
        with urllib.request.urlopen(urllib.request.Request(u1, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8"))
            p = d.get("data", {}).get("price")
            if p:
                return float(p)
    except Exception:
        pass
    try:
        u2 = "".join(["ht", "tps://", "api.", "binance", ".com/api/v3/ticker/price?symbol=", coin, "USDT"])
        with urllib.request.urlopen(urllib.request.Request(u2, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8"))
            if "price" in d:
                return float(d["price"])
    except Exception:
        pass
    return None

def kripto_komutlari_isle(veri):
    son_uid = veri.get("son_update_id", 0)
    res = tg_api("getUpdates", {"offset": son_uid + 1} if son_uid > 0 else {})
    updates = res.get("result", [])
    if not updates:
        return False

    degisti = False
    for u in updates:
        uid = u.get("update_id", 0)
        if uid > son_uid:
            son_uid = uid
            degisti = True

        msg = u.get("channel_post") or u.get("message") or {}
        cid = str(msg.get("chat", {}).get("id", ""))
        if cid not in (str(TELEGRAM_CHAT_ID), str(OZEL_CHAT_ID)):
            continue

        metin = (msg.get("text") or "").strip().lower()
        if metin in ("kripto", "/kripto", "kripto durum", "/kripto durum"):
            coinler = veri.get("takipteki_coinler", {})
            if not coinler:
                tg_gonder("Su an bulut takibinde aktif kripto coin bulunmuyor.")
            else:
                satirlar = ["TAKIPTEKI KRIPTO DURUMU", "-" * 28]
                for sym, b in coinler.items():
                    giris = float(b.get("giris", 0))
                    anlik = canli_fiyat_cek(sym) or float(b.get("son_fiyat", giris))
                    yon = str(b.get("yon", "LONG")).upper()
                    long_mu = "LONG" in yon or "AL" in yon
                    fark_yuzde = (((anlik - giris) / giris * 100) if long_mu else ((giris - anlik) / giris * 100)) if giris > 0 else 0.0
                    durum_str = "TAMAMLANDI" if b.get("tamamlandi") else ("Vurulan: " + ",".join(b.get("vurulanlar", [])) if b.get("vurulanlar") else "Aktif")
                    satirlar.append(f"{sym} ({yon}) -> {durum_str}")
                    satirlar.append(f"   Giris: {giris:.5g} | Anlik: {anlik:.5g} (%{fark_yuzde:+.2f})")
                    satirlar.append(f"   TP1: {b.get('tp1')} | TP2: {b.get('tp2')} | Stop: {b.get('stop')}")
                satirlar.append("\nYATIRIM TAVSİYESİ DEĞİLDİR")
                tg_gonder("\n".join(satirlar))

        elif metin in ("kripto sil", "/kripto sil", "kripto temizle", "/kripto temizle"):
            veri["takipteki_coinler"] = {}
            tg_gonder("Takipteki kripto coin listesi telefon komutunuzla temizlendi.")

    veri["son_update_id"] = son_uid
    return degisti

def kontrol():
    if not os.path.exists(DOSYA):
        return
    with open(DOSYA, "r", encoding="utf-8") as f:
        veri = json.load(f)

    degisti = kripto_komutlari_isle(veri)
    coinler = veri.get("takipteki_coinler", {})

    for sembol, b in list(coinler.items()):
        if b.get("tamamlandi"):
            continue
        fiyat = canli_fiyat_cek(sembol)
        if fiyat is None:
            continue

        yon = str(b.get("yon", "LONG")).upper()
        long_mu = "LONG" in yon or "AL" in yon
        vurulan = set(b.get("vurulanlar", []))
        giris = float(b.get("giris", 0))
        tp1 = float(b.get("tp1", 0))
        tp2 = float(b.get("tp2", 0))
        tp3 = float(b.get("tp3", 0))
        stop = float(b.get("stop", 0))

        if "STOP" not in vurulan and stop > 0 and ((long_mu and fiyat <= stop) or (not long_mu and fiyat >= stop)):
            vurulan.add("STOP")
            b["tamamlandi"] = True
            degisti = True
            tg_gonder(f"BULUT KRIPTO STOP! {sembol} ({yon})\nGiris: {giris} -> Anlik: {fiyat:.5g}\nStop Seviyesi: {stop}\n\nYATIRIM TAVSİYESİ DEĞİLDİR")
            continue

        if "TP3" not in vurulan and tp3 > 0 and ((long_mu and fiyat >= tp3) or (not long_mu and fiyat <= tp3)):
            vurulan.update(["TP1", "TP2", "TP3"])
            b["tamamlandi"] = True
            degisti = True
            tg_gonder(f"BULUT KRIPTO TP3 VURULDU! {sembol} ({yon})\nGiris: {giris} -> Anlik: {fiyat:.5g}\nTP3 Hedef: {tp3}\n\nYATIRIM TAVSİYESİ DEĞİLDİR")
        elif "TP2" not in vurulan and tp2 > 0 and ((long_mu and fiyat >= tp2) or (not long_mu and fiyat <= tp2)):
            vurulan.update(["TP1", "TP2"])
            degisti = True
            tg_gonder(f"BULUT KRIPTO TP2 VURULDU! {sembol} ({yon})\nGiris: {giris} -> Anlik: {fiyat:.5g}\nTP2 Hedef: {tp2}\n\nYATIRIM TAVSİYESİ DEĞİLDİR")
        elif "TP1" not in vurulan and tp1 > 0 and ((long_mu and fiyat >= tp1) or (not long_mu and fiyat <= tp1)):
            vurulan.add("TP1")
            degisti = True
            tg_gonder(f"BULUT KRIPTO TP1 VURULDU! {sembol} ({yon})\nGiris: {giris} -> Anlik: {fiyat:.5g}\nTP1 Hedef: {tp1}\n\nYATIRIM TAVSİYESİ DEĞİLDİR")

        b["vurulanlar"] = list(vurulan)
        b["son_fiyat"] = fiyat

    if degisti:
        with open(DOSYA, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    kontrol()