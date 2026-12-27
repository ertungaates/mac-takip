import urllib.request, json, ssl, os, hashlib, re
from datetime import datetime, timedelta, timezone

TG_TOKEN = "8766704481:AAGBjBceaEyVE_nYOjP2HZuw9cf9EAXMo-k"
TG_CHAT = "-1005855045561"
ctx = ssl._create_unverified_context()

def tg_gonder(mesaj):
    u = "".join(["ht", "tps://", "api.", "tele", "gram.", "org/bot", TG_TOKEN, "/sendMessage"])
    data = json.dumps({"chat_id": TG_CHAT, "text": mesaj, "parse_mode": "Markdown"}).encode("utf-8")
    urllib.request.urlopen(urllib.request.Request(u, data=data, headers={"Content-Type": "application/json"}), context=ctx, timeout=12).read()

def espn_sonuclar(spor):
    sonuc_map = {}
    bugun = datetime.now(timezone(timedelta(hours=3)))
    ligler = ["all", "tur.1", "tur.2", "eng.1", "eng.2", "esp.1", "ita.1", "ger.1", "fra.1", "ned.1", "por.1", "bel.1", "sco.1"] if spor == "soccer" else ["nba", "mens-college-basketball", "womens-college-basketball"]
    for d_off in (-1, 0):
        t_str = (bugun + timedelta(days=d_off)).strftime("%Y%m%d")
        for lg in ligler:
            try:
                u = "".join(["ht", "tps://", "site.", "api.", "es", "pn.", "com/apis/site/v2/sports/", spor, "/", lg, "/scoreboard?dates=", t_str])
                jd = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=8).read().decode("utf-8"))
                for ev in jd.get("events", []):
                    comp = ev.get("competitions", [{}])[0]
                    state = comp.get("status", {}).get("type", {}).get("state", "")
                    comps = comp.get("competitors", [])
                    if len(comps) >= 2:
                        t0 = comps[0].get("team", {}).get("displayName", "").lower()
                        t1 = comps[1].get("team", {}).get("displayName", "").lower()
                        s0 = int(comps[0].get("score", 0) or 0)
                        s1 = int(comps[1].get("score", 0) or 0)
                        sonuc_map[str(ev.get("id", ""))] = (state, s0, s1)
                        sonuc_map[f"{t0[:6]}_{t1[:6]}"] = (state, s0, s1)
            except Exception:
                continue
    return sonuc_map

def tercih_tuttu_mu(tercih, s0, s1):
    t = tercih.upper()
    top = s0 + s1
    if "MS 1" in t: return s0 > s1
    if "MS 2" in t: return s1 > s0
    if "MS X" in t: return s0 == s1
    if "KG VAR" in t: return s0 > 0 and s1 > 0
    if "2.5 UST" in t: return top >= 3
    if "1.5 UST" in t: return top >= 2
    if "0.5 UST" in t: return top >= 1
    m_b = re.search(r"(\d+(?:\.\d+)?)\s*(UST|ALT)", t)
    if m_b:
        lim = float(m_b.group(1))
        return top > lim if m_b.group(2) == "UST" else top < lim
    return s0 != s1

def kontrol(dosya, ikon, spor, gecmis):
    if not os.path.exists(dosya): return False
    veri = json.load(open(dosya, "r", encoding="utf-8"))
    kupon = veri.get("takipteki_kupon") or veri.get("kupon") or {}
    if not kupon: return False
    imza = hashlib.md5(json.dumps(sorted(kupon.keys())).encode("utf-8")).hexdigest()
    if gecmis.get(dosya) == imza: return False
    veriler = espn_sonuclar(spor)
    biten, tutan = 0, 0
    satirlar = [f"{ikon} *KES\u0130N KUPON SONU\u00c7 RAPORU*", "\u2501" * 22, ""]
    for mid, m in kupon.items():
        ev, dep = m.get("ev", ""), m.get("dep", "")
        tercih = m.get("tercih", "")
        oran = m.get("tercih_orani") or m.get("oran", "")
        bul = veriler.get(str(mid).replace("IDD_", "")) or veriler.get(f"{ev.lower()[:6]}_{dep.lower()[:6]}")
        if not bul or bul[0] != "post":
            return False
        biten += 1
        _, s0, s1 = bul
        ok = tercih_tuttu_mu(tercih, s0, s1)
        if ok: tutan += 1
        satirlar.append(f"{'\u2705 TUTTU' if ok else '\u274c YATTI'} | *{ev} {s0} - {s1} {dep}*")
        satirlar.append(f"   Tercih: {tercih} ({oran})")
        satirlar.append("")
    if biten == len(kupon):
        satirlar.append("\u2501" * 22)
        ozet = "\U0001f3c6 KUPON KAZANDI!" if tutan == len(kupon) else f"\U0001f4ca GENEL SONU\u00c7: {len(kupon)} Ma\u00e7ta {tutan} Tuttu"
        satirlar.append(f"*{ozet}*")
        tg_gonder("\n".join(satirlar))
        gecmis[dosya] = imza
        return True
    return False

gec = json.load(open("rapor_durumu.json", "r", encoding="utf-8")) if os.path.exists("rapor_durumu.json") else {}
degisti = False
if kontrol("mac_takip.json", "\u26bd", "soccer", gec): degisti = True
if kontrol("basket_takip.json", "\U0001f3c0", "basketball", gec): degisti = True
if degisti:
    json.dump(gec, open("rapor_durumu.json", "w", encoding="utf-8"), indent=2)