import json, os, ssl, urllib.parse, urllib.request

TELEGRAM_TOKEN = "8766704481:AAGBjBceaEyVE_nYOjP2HZuw9cf9EAXMo-k"
TELEGRAM_CHAT_ID = "-1005855045561"
OZEL_CHAT_ID = "1794275143"
DOSYA = "kripto_takip.json"

def tg_gonder(mesaj):
    ctx = ssl._create_unverified_context()
    url = "".join(["ht", "tps://", "api.", "tele", "gram", ".org/bot", TELEGRAM_TOKEN, "/sendMessage"])
    for cid in (TELEGRAM_CHAT_ID, OZEL_CHAT_ID):
        try:
            data = urllib.parse.urlencode({"chat_id": cid, "text": mesaj}).encode("utf-8")
            urllib.request.urlopen(urllib.request.Request(url, data=data), context=ctx, timeout=10)
        except Exception:
            pass

def canli_fiyat_cek(sembol):
    ctx = ssl._create_unverified_context()
    coin = sembol.upper().replace("USDT", "").replace("-USDT", "")
    # 1. KuCoin canli fiyat
    try:
        u1 = "".join(["ht", "tps://", "api.", "kucoin", ".com/api/v1/market/orderbook/level1?symbol=", coin, "-USDT"])
        with urllib.request.urlopen(urllib.request.Request(u1, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8"))
            p = d.get("data", {}).get("price")
            if p:
                return float(p)
    except Exception:
        pass
    # 2. Binance canli fiyat
    try:
        u2 = "".join(["ht", "tps://", "api.", "binance", ".com/api/v3/ticker/price?symbol=", coin, "USDT"])
        with urllib.request.urlopen(urllib.request.Request(u2, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8"))
            if "price" in d:
                return float(d["price"])
    except Exception:
        pass
    return None

def kontrol():
    if not os.path.exists(DOSYA):
        return
    with open(DOSYA, "r", encoding="utf-8") as f:
        veri = json.load(f)

    coinler = veri.get("takipteki_coinler", {})
    if not coinler:
        return

    degisti = False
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