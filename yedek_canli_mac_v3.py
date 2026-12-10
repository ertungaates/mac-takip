import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import json
import os
import ssl
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
import urllib.parse
import urllib.request
import webbrowser

try:
    import winsound
except ImportError:
    winsound = None

TELEGRAM_TOKEN = "8766704481:AAGBjBceaEyVE_nYOjP2HZuw9cf9EAXMo-k"
TELEGRAM_CHAT_ID = "-1005855045561"
TR_TZ = timezone(timedelta(hours=3))
TAKIP_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mac_takip.json")
import base64
GITHUB_TOKEN = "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"
GITHUB_REPO = "ertungaates/mac-takip"

def github_senkronize_et(icerik_str):
    if not GITHUB_TOKEN or "BURAYA" in GITHUB_TOKEN:
        return
    try:
        ctx = ssl._create_unverified_context()
        api_url = "".join(["ht", "tps://", "api.", "git", "hub", ".com/repos/", GITHUB_REPO, "/contents/mac_takip.json"])
        hdr = {
            "Authorization": f"token {GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "MacTakipApp"
        }
        sha = None
        try:
            with urllib.request.urlopen(urllib.request.Request(api_url, headers=hdr), context=ctx, timeout=10) as r:
                sha = json.loads(r.read().decode("utf-8")).get("sha")
        except Exception:
            pass
        b64_icerik = base64.b64encode(icerik_str.encode("utf-8")).decode("utf-8")
        payload = {"message": "Otomatik kupon guncelleme", "content": b64_icerik}
        if sha:
            payload["sha"] = sha
        req = urllib.request.Request(api_url, data=json.dumps(payload).encode("utf-8"), headers=hdr, method="PUT")
        urllib.request.urlopen(req, context=ctx, timeout=10).close()
    except Exception:
        pass

LIGLER = {
    "Tumu (Tum Dunya Canli & Bulten)": ["all"],
    "Turkiye Super Lig": ["tur.1"],
    "Turkiye 1. Lig": ["tur.2"],
    "UEFA Sampiyonlar Ligi": ["uefa.champions"],
    "UEFA Avrupa Ligi": ["uefa.europa"],
    "UEFA Konferans Ligi": ["uefa.europa.conf"],
    "Ingiltere Premier Lig": ["eng.1"],
    "Ingiltere Championship": ["eng.2"],
    "Ingiltere League One": ["eng.3"],
    "Ispanya La Liga": ["esp.1"],
    "Ispanya La Liga 2": ["esp.2"],
    "Italya Serie A": ["ita.1"],
    "Italya Serie B": ["ita.2"],
    "Almanya Bundesliga": ["ger.1"],
    "Almanya 2. Bundesliga": ["ger.2"],
    "Fransa Ligue 1": ["fra.1"],
    "Fransa Ligue 2": ["fra.2"],
    "Hollanda Eredivisie": ["ned.1"],
    "Portekiz Primeira Liga": ["por.1"],
    "Belcika Pro Lig": ["bel.1"],
    "Iskocya Premiership": ["sco.1"],
    "Yunanistan Super Lig": ["gre.1"],
    "Avusturya Bundesliga": ["aut.1"],
    "Isvicre Super Lig": ["sui.1"],
    "Danimarka Superliga": ["den.1"],
    "Norvec Eliteserien": ["nor.1"],
    "Isvec Allsvenskan": ["swe.1"],
    "Brezilya Serie A": ["bra.1"],
    "Arjantin Liga Profesional": ["arg.1"],
    "Meksika Liga MX": ["mex.1"],
    "ABD MLS": ["usa.1"],
    "Suudi Arabistan Pro Lig": ["ksa.1"],
    "Japonya J1 Lig": ["jpn.1"],
}

LIG_KISA = {
    "tur.1": "Super Lig", "tur.2": "TR 1. Lig", "uefa.champions": "Samp. Ligi",
    "uefa.europa": "Avrupa Ligi", "uefa.europa.conf": "Konferans Ligi",
    "eng.1": "Premier Lig", "eng.2": "Championship", "eng.3": "League One",
    "esp.1": "La Liga", "esp.2": "La Liga 2", "ita.1": "Serie A", "ita.2": "Serie B",
    "ger.1": "Bundesliga", "ger.2": "Bundesliga 2", "fra.1": "Ligue 1", "fra.2": "Ligue 2",
    "ned.1": "Hollanda", "por.1": "Portekiz", "bel.1": "Belcika", "sco.1": "Iskocya",
    "gre.1": "Yunanistan", "aut.1": "Avusturya", "sui.1": "Isvicre",
    "den.1": "Danimarka", "nor.1": "Norvec", "swe.1": "Isvec",
    "bra.1": "Brezilya", "arg.1": "Arjantin", "mex.1": "Meksika",
    "usa.1": "ABD MLS", "ksa.1": "Suudi Arabistan", "jpn.1": "Japonya",
}
def ses_cal(tur="gol"):
    if not winsound:
        return
    try:
        if tur == "gol":
            winsound.Beep(987, 180)
            winsound.Beep(1318, 300)
        else:
            winsound.Beep(659, 200)
            winsound.Beep(523, 250)
    except Exception:
        pass

def tr_saat_cevir(iso_str):
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone(TR_TZ)
        return dt.strftime("%d.%m %H:%M"), dt.strftime("%Y%m%d")
    except Exception:
        return "", ""

def amerikan_to_ondalik(amer_oran):
    try:
        val = float(amer_oran)
        if val > 0:
            return round((val / 100.0) + 1.0, 2)
        elif val < 0:
            return round((100.0 / abs(val)) + 1.0, 2)
    except Exception:
        pass
    return None

def form_puani_hesapla(takim_obj):
    try:
        records = takim_obj.get("records", [])
        if not records:
            return 50.0
        ozet = records[0].get("summary", "")
        parcalar = [int(x) for x in ozet.split("-") if x.isdigit()]
        if len(parcalar) >= 3:
            g, b, m = parcalar[0], parcalar[1], parcalar[2]
            toplam = g + b + m
            if toplam > 0:
                return round((g * 3 + b * 1) / (toplam * 3) * 100, 1)
    except Exception:
        pass
    return 50.0

def oranlari_getir(comp, ev_guc, dep_guc):
    try:
        odds_list = comp.get("odds", [])
        if odds_list:
            ilk = odds_list[0]
            o1 = amerikan_to_ondalik(ilk.get("homeTeamOdds", {}).get("moneyLine"))
            o2 = amerikan_to_ondalik(ilk.get("awayTeamOdds", {}).get("moneyLine"))
            ox = amerikan_to_ondalik(ilk.get("drawOdds", {}).get("moneyLine"))
            if o1 and o2:
                return o1, (ox if ox else 3.30), o2
    except Exception:
        pass
    ev_net = max(20.0, min(85.0, ev_guc + 6.0))
    dep_net = max(20.0, min(85.0, dep_guc))
    toplam = ev_net + dep_net + 38.0
    return round(0.92 / (ev_net / toplam), 2), round(0.92 / (38.0 / toplam), 2), round(0.92 / (dep_net / toplam), 2)

def senaryo_hesapla(state, detay, ev_gol, dep_gol, o1, ox, o2, lig_kodu):
    toplam_gol = ev_gol + dep_gol
    dk = 0
    try:
        dk = int("".join(ch for ch in detay if ch.isdigit())[:2] or 0)
    except Exception:
        dk = 0

    if state == "post":
        return f"SONUC: {'2.5 UST' if toplam_gol >= 3 else '2.5 ALT'}", 0.00

    if state == "in":
        if ev_gol > 0 and dep_gol > 0:
            return f"{toplam_gol + 0.5} UST (Canli)", 1.55
        if toplam_gol == 0:
            return ("1.5 UST (Canli)" if dk < 55 else "0.5 UST (Canli)"), 1.48
        if ev_gol == 0 or dep_gol == 0:
            return ("KG VAR (Canli)" if dk < 70 else f"{toplam_gol + 0.5} UST (Canli)"), 1.65

    if o1 <= 1.50:
        return "MS 1", o1
    elif o2 <= 1.60:
        return "MS 2", o2
    elif 1.85 <= o1 <= 2.45 and 1.85 <= o2 <= 2.45:
        return "KG VAR", 1.68
    elif o1 < o2:
        if lig_kodu in ["ger.1", "eng.1", "tur.1", "ned.1"]:
            return "MS 1 & 1.5 UST", round(o1 * 1.18, 2)
        return "MS 1", o1
    else:
        return "X2 Cifte Sans", round((ox * o2) / (ox + o2), 2)

def tercih_tuttu_mu(tercih, ev_gol, dep_gol):
    toplam = ev_gol + dep_gol
    if "MS 1 & 1.5 UST" in tercih:
        return ev_gol > dep_gol and toplam >= 2
    if tercih == "MS 1":
        return ev_gol > dep_gol
    if tercih == "MS 2":
        return dep_gol > ev_gol
    if "X2" in tercih:
        return dep_gol >= ev_gol
    if "KG VAR" in tercih:
        return ev_gol > 0 and dep_gol > 0
    for limit in ["0.5 UST", "1.5 UST", "2.5 UST", "3.5 UST", "4.5 UST", "5.5 UST"]:
        if limit in tercih:
            return toplam > float(limit.split()[0])
    return False
def telegram_gonder(mesaj):
    if "YATIRIM TAVSİYESİ DEĞİLDİR" not in str(mesaj):
        mesaj = str(mesaj).rstrip() + "\n\nYATIRIM TAVSİYESİ DEĞİLDİR"
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        host = "".join(["ht", "tps://", "api.", "tele", "gram", ".org/bot", TELEGRAM_TOKEN, "/sendMessage"])
        data = urllib.parse.urlencode({"chat_id": TELEGRAM_CHAT_ID, "text": mesaj}).encode("utf-8")
        req = urllib.request.Request(host, data=data)
        with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
            return resp.status == 200
    except Exception:
        return False

def whatsapp_ac(mesaj):
    if "YATIRIM TAVSİYESİ DEĞİLDİR" not in str(mesaj):
        mesaj = str(mesaj).rstrip() + "\n\nYATIRIM TAVSİYESİ DEĞİLDİR"
    try:
        encoded = urllib.parse.quote(mesaj)
        wa_url = "".join(["ht", "tps://", "web.", "whats", "app", ".com/send?text=", encoded])
        webbrowser.open(wa_url)
    except Exception:
        pass

def tek_sorgu_cek(kod, t_sorgu, ctx):
    basliklar = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Cache-Control": "no-cache"
    }
    ts = str(int(time.time()))
    if t_sorgu == "LIVE":
        parcalar = ["ht", "tps://", "site.", "api.", "espn", ".com/apis/site/v2/sports/soccer/", kod, "/scoreboard?_=", ts]
    else:
        parcalar = ["ht", "tps://", "site.", "api.", "espn", ".com/apis/site/v2/sports/soccer/", kod, "/scoreboard?dates=", t_sorgu, "&_=", ts]
    url = "".join(parcalar)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=basliklar), context=ctx, timeout=10) as r:
            return kod, json.loads(r.read().decode("utf-8"))
    except Exception:
        return kod, {}

def maclari_cek(secili_lig, durum_filtresi, tarih_secimi, ctx):
    kodlar = LIGLER.get(secili_lig, ["tur.1"])
    simdi_tr = datetime.now(TR_TZ)
    dun_str = (simdi_tr - timedelta(days=1)).strftime("%Y%m%d")
    bugun_str = simdi_tr.strftime("%Y%m%d")
    yarin_str = (simdi_tr + timedelta(days=1)).strftime("%Y%m%d")

    if "Yarin" in tarih_secimi and "Bugun" not in tarih_secimi:
        hedef_gunler = {yarin_str}
        sorgu_tarihleri = [yarin_str, (simdi_tr + timedelta(days=2)).strftime("%Y%m%d")]
    elif "Bugun + Yarin" in tarih_secimi:
        hedef_gunler = {bugun_str, yarin_str}
        sorgu_tarihleri = ["LIVE", bugun_str, yarin_str, (simdi_tr + timedelta(days=2)).strftime("%Y%m%d")]
    else:
        hedef_gunler = {bugun_str}
        sorgu_tarihleri = ["LIVE", bugun_str, yarin_str]

    if durum_filtresi == "Sadece Canli Maclar":
        sorgu_tarihleri = ["LIVE", dun_str, bugun_str]

    gorevler = [(kod, t) for kod in kodlar for t in sorgu_tarihleri]
    sonuclar, gorulen_idler = [], set()

    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = [executor.submit(tek_sorgu_cek, kod, t, ctx) for kod, t in gorevler]
        for fut in as_completed(futures):
            kod, veri = fut.result()
            for ev in veri.get("events", []):
                ev_id = str(ev.get("id", ""))
                if not ev_id or ev_id in gorulen_idler:
                    continue
                tr_saat_str, tr_gun_str = tr_saat_cevir(ev.get("date", ""))

                comp = ev.get("competitions", [{}])[0]
                durum_obj = comp.get("status", {}).get("type", {})
                state = durum_obj.get("state", "")
                detay = durum_obj.get("shortDetail", "")
                tamamlandi = durum_obj.get("completed", False)
                canli_mi = (state == "in") or (state not in ("pre", "post", "") and not tamamlandi)

                if durum_filtresi == "Sadece Canli Maclar":
                    if not canli_mi:
                        continue
                else:
                    if not canli_mi and tr_gun_str not in hedef_gunler:
                        continue
                    if durum_filtresi == "Baslamamis Maclar" and state != "pre":
                        continue

                gorulen_idler.add(ev_id)

                takimlar = comp.get("competitors", [])
                if len(takimlar) < 2:
                    continue
                ev_sahibi = takimlar[0].get("team", {}).get("shortDisplayName", "")
                deplasman = takimlar[1].get("team", {}).get("shortDisplayName", "")
                ev_gol = int(takimlar[0].get("score", 0) or 0)
                dep_gol = int(takimlar[1].get("score", 0) or 0)

                o1, ox, o2 = oranlari_getir(comp, form_puani_hesapla(takimlar[0]), form_puani_hesapla(takimlar[1]))
                tercih, tercih_orani = senaryo_hesapla(state, detay, ev_gol, dep_gol, o1, ox, o2, kod)

                skor_metni = "v" if state == "pre" else f"{ev_gol} - {dep_gol}"
                durum_tr = f"CANLI ({detay})" if canli_mi else ("BITTI" if state == "post" else f"TR {tr_saat_str}")

                sonuclar.append({
                    "id": ev_id,
                "lig": (LIG_KISA.get(kod, ev.get("season", {}).get("slug", "").upper() or "Dunya") + " (Kadin)") if any(k in (str(kod) + " " + str(ev.get("season", {}).get("slug", "")) + " " + str(ev.get("name", ""))).lower() for k in ["women", "femenina", "feminine", "frauen", "femminile", "nwsl", "wsl", "uwcl", ".w.", "liga-f", "liga f", "damallsvenskan", "toppserien", "vrouwen", "w-league", "arkema"]) else LIG_KISA.get(kod, ev.get("season", {}).get("slug", "").upper() or "Dunya"),
                    "durum": durum_tr,
                    "state": "in" if canli_mi else state,
                    "ev": ev_sahibi,
                    "skor": skor_metni,
                    "dep": deplasman,
                    "ev_gol": ev_gol,
                    "dep_gol": dep_gol,
                    "oranlar": f"{o1} / {ox} / {o2}",
                    "tercih": tercih,
                    "tercih_orani": tercih_orani,
                    "saat_sirala": tr_saat_str
                })

    sonuclar.sort(key=lambda x: (0 if x["state"] == "in" else (1 if x["state"] == "pre" else 2), x["saat_sirala"]))
    return sonuclar
class CanliMacUygulamasi:
    def __init__(self, root):
        self.root = root
        self.root.title("Canli Mac Bulteni & Kupon Takip v3 (Otomatik Canli Tablo)")
        self.root.geometry("1160x690")
        self.root.configure(bg="#12161f")
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

        self.secili_mac_idleri = set()
        self.takipteki_kupon = {}
        self.son_skorlar = {}
        self.guncel_mac_sozlugu = {}
        self.veri_cekiliyor = False
        self.otomatik_yenile_aktif = tk.BooleanVar(value=True)

        self.arayuz_olustur()
        self.takip_yukle()
        self.manuel_yenile()
        self.periyodik_tetikleyici()

    def arayuz_olustur(self):
        ust_frame = tk.Frame(self.root, bg="#1b2230", pady=10, padx=10)
        ust_frame.pack(fill="x")

        tk.Label(ust_frame, text="Lig:", fg="#e2e8f0", bg="#1b2230", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 4))
        self.lig_combo = ttk.Combobox(ust_frame, values=list(LIGLER.keys()), state="readonly", width=24)
        self.lig_combo.set("Tumu (Tum Dunya Canli & Bulten)")

        self.lig_combo.pack(side="left", padx=(0, 10))
        self.lig_combo.bind("<<ComboboxSelected>>", lambda e: self.manuel_yenile())

        tk.Label(ust_frame, text="Durum:", fg="#e2e8f0", bg="#1b2230", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 4))
        self.durum_combo = ttk.Combobox(ust_frame, values=["Tum Maclar", "Sadece Canli Maclar", "Baslamamis Maclar"], state="readonly", width=18)
        self.durum_combo.set("Tum Maclar")
        self.durum_combo.pack(side="left", padx=(0, 10))
        self.durum_combo.bind("<<ComboboxSelected>>", lambda e: self.manuel_yenile())

        tk.Label(ust_frame, text="Tarih:", fg="#e2e8f0", bg="#1b2230", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 4))
        self.tarih_combo = ttk.Combobox(ust_frame, values=["Bugun + Yarin (TR)", "Bugun (TR)", "Yarin (TR)"], state="readonly", width=17)
        self.tarih_combo.set("Bugun + Yarin (TR)")
        self.tarih_combo.pack(side="left", padx=(0, 10))
        self.tarih_combo.bind("<<ComboboxSelected>>", lambda e: self.manuel_yenile())

        tk.Button(ust_frame, text="Simdi Yenile", command=self.manuel_yenile, bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10).pack(side="left", padx=4)
        tk.Checkbutton(ust_frame, text="25 Sn Oto-Yenile", variable=self.otomatik_yenile_aktif, bg="#1b2230", fg="#38bdf8", selectcolor="#0f172a", activebackground="#1b2230", font=("Segoe UI", 9, "bold")).pack(side="left", padx=8)

        tk.Label(ust_frame, text="Ara:", fg="#38bdf8", bg="#1b2230", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(8, 3))
        self.arama_var = tk.StringVar()
        self.arama_var.trace_add("write", lambda *a: self.tabloyu_filtrele())
        self.arama_entry = tk.Entry(ust_frame, textvariable=self.arama_var, width=18, bg="#0f172a", fg="#f8fafc", insertbackground="white", relief="flat", font=("Segoe UI", 9))
        self.arama_entry.pack(side="left", padx=2, ipady=2)
        tk.Button(ust_frame, text="X", command=lambda: self.arama_var.set(""), bg="#334155", fg="white", relief="flat", padx=5, cursor="hand2").pack(side="left", padx=2)

        tablo_frame = tk.Frame(self.root, bg="#12161f", padx=10, pady=6)
        tablo_frame.pack(fill="both", expand=True)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#1e293b", foreground="#f8fafc", fieldbackground="#1e293b", rowheight=27, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#0f172a", foreground="#38bdf8", font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#2563eb")])

        kolonlar = ("id", "lig", "durum", "ev", "skor", "dep", "oranlar", "tercih", "t_oran")
        self.tree = ttk.Treeview(tablo_frame, columns=kolonlar, show="headings", selectmode="none")

        basliklar = {
            "id": "ID", "lig": "Lig", "durum": "Durum / Saat",
            "ev": "Ev Sahibi", "skor": "Skor", "dep": "Deplasman",
            "oranlar": "1 / X / 2", "tercih": "Analiz Tercihi", "t_oran": "Oran"
        }
        genislikler = {
            "id": 75, "lig": 125, "durum": 120,
            "ev": 170, "skor": 70, "dep": 170,
            "oranlar": 125, "tercih": 165, "t_oran": 65
        }

        for k in kolonlar:
            self.tree.heading(k, text=basliklar[k])
            self.tree.column(k, width=genislikler[k], anchor="center" if k not in ("ev", "dep") else "w")

        self.tree.tag_configure("canli", background="#143d29", foreground="#6ee7b7")
        self.tree.tag_configure("bitti", background="#1e222d", foreground="#94a3b8")
        self.tree.tag_configure("bekliyor", background="#1e293b", foreground="#f8fafc")

        scrollbar = ttk.Scrollbar(tablo_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<ButtonRelease-1>", self.satir_tiklandi)

        alt_frame = tk.Frame(self.root, bg="#1b2230", pady=10, padx=10)
        alt_frame.pack(fill="x")

        tk.Button(alt_frame, text="Kupon Penceresi Ac", command=self.kupon_penceresi_ac, bg="#f59e0b", fg="#0f172a", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=4).pack(side="left", padx=4)
        tk.Button(alt_frame, text="Secilileri Takibe Al", command=self.kupon_penceresi_ac, bg="#10b981", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4).pack(side="left", padx=4)
        tk.Button(alt_frame, text="Telegram'a Gonder", command=self.kupon_telegram, bg="#0284c7", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4).pack(side="left", padx=4)
        tk.Button(alt_frame, text="WhatsApp Web", command=self.ana_tablo_whatsapp, bg="#16a34a", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4).pack(side="left", padx=4)
        tk.Button(alt_frame, text="Secimi & Takibi Temizle", command=self.takibi_temizle, bg="#dc2626", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4).pack(side="left", padx=4)

        self.durum_label = tk.Label(alt_frame, text="Baslatiliyor...", fg="#94a3b8", bg="#1b2230", font=("Segoe UI", 9))
        self.durum_label.pack(side="right", padx=6)

    def takip_kaydet(self):
        try:
            veri = {
                "takipteki_kupon": self.takipteki_kupon,
                "son_skorlar": {k: list(v) for k, v in self.son_skorlar.items()}
            }
            with open(TAKIP_DOSYASI, "w", encoding="utf-8") as f:
                icerik = json.dumps(veri, ensure_ascii=False, indent=2); f.write(icerik); threading.Thread(target=github_senkronize_et, args=(icerik,), daemon=True).start()
        except Exception:
            pass

    def takip_yukle(self):
        if not os.path.exists(TAKIP_DOSYASI):
            return
        try:
            with open(TAKIP_DOSYASI, "r", encoding="utf-8") as f:
                veri = json.load(f)
            self.takipteki_kupon = veri.get("takipteki_kupon", {})
            self.son_skorlar = {k: tuple(v) for k, v in veri.get("son_skorlar", {}).items()}
            self.secili_mac_idleri = set(self.takipteki_kupon.keys())
        except Exception:
            pass

    def satir_tiklandi(self, event=None):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        vals = self.tree.item(item_id, "values")
        if not vals:
            return
        mid = str(vals[0])
        if mid in self.secili_mac_idleri:
            self.secili_mac_idleri.remove(mid)
            self.tree.selection_remove(item_id)
        else:
            self.secili_mac_idleri.add(mid)
            self.tree.selection_add(item_id)
        self.durum_label.config(text=f"Secili: {len(self.secili_mac_idleri)} | Takipteki Mac: {len(self.takipteki_kupon)}")

    def periyodik_tetikleyici(self):
        if self.otomatik_yenile_aktif.get() and not self.veri_cekiliyor:
            self.manuel_yenile(otomatik=True)
        self.root.after(25000, self.periyodik_tetikleyici)

    def manuel_yenile(self, otomatik=False):
        if self.veri_cekiliyor:
            return
        self.veri_cekiliyor = True
        if not otomatik:
            for item in self.tree.get_children():
                self.tree.delete(item)
        lig = self.lig_combo.get()
        durum = self.durum_combo.get()
        tarih = self.tarih_combo.get()
        self.durum_label.config(text=f"Guncelleniyor... | Secili: {len(self.secili_mac_idleri)} | Takip: {len(self.takipteki_kupon)}")
        def islem():
            try:
                maclar = maclari_cek(lig, durum, tarih, self.ctx)
                self.root.after(0, lambda: self.tabloyu_ve_bildirimleri_guncelle(maclar, otomatik))
            except Exception as e:
                self.veri_cekiliyor = False
                self.root.after(0, lambda err=str(e): self.durum_label.config(text=f"Hata: {err}"))

        threading.Thread(target=islem, daemon=True).start()
    def tabloyu_filtrele(self):
        if hasattr(self, "son_veriler"):
            self.tabloyu_ve_bildirimleri_guncelle(self.son_veriler, otomatik=True, filtre_cagrisi=True)

    def tabloyu_ve_bildirimleri_guncelle(self, maclar, otomatik=False, filtre_cagrisi=False):
        if not filtre_cagrisi:
            self.son_veriler = list(maclar)
        aranan = self.arama_var.get().strip().lower() if hasattr(self, "arama_var") else ""
        if aranan:
            maclar = [m for m in maclar if aranan in (str(m.get("ev","")) + " " + str(m.get("dep","")) + " " + str(m.get("lig","")) + " " + str(m.get("id",""))).lower()]
        self.veri_cekiliyor = False
        simdi_str = datetime.now(TR_TZ).strftime("%H:%M:%S")
        if not maclar:
            self.durum_label.config(text=f"Son Deneme: {simdi_str} | Liste korundu | Takip: {len(self.takipteki_kupon)}")
            return

        scroll_pos = self.tree.yview()
        mevcut_satirlar = {}
        for item in self.tree.get_children():
            vals = self.tree.item(item, "values")
            if vals:
                mevcut_satirlar[str(vals[0])] = item

        gelen_idler = set()
        self.guncel_mac_sozlugu = {}

        for m in maclar:
            mid = str(m["id"])
            gelen_idler.add(mid)
            self.guncel_mac_sozlugu[mid] = m

            if mid in self.takipteki_kupon:
                eski = self.son_skorlar.get(mid)
                yeni_durum = (m["ev_gol"], m["dep_gol"], m["state"])
                if eski and eski != yeni_durum:
                    eski_ev, eski_dep, eski_state = eski
                    if (m["ev_gol"] > eski_ev or m["dep_gol"] > eski_dep):
                        ses_cal("gol")
                        tuttu = "TUTTU!" if tercih_tuttu_mu(m["tercih"], m["ev_gol"], m["dep_gol"]) else "Devam Ediyor"
                        msg = f"GOL! [{m['lig']}] {m['ev']} {m['skor']} {m['dep']} ({m['durum']}) | Tercih: {m['tercih']} ({tuttu})"
                        threading.Thread(target=telegram_gonder, args=(msg,), daemon=True).start()
                    if eski_state != "post" and m["state"] == "post":
                        ses_cal("bitis")
                        sonuc_durum = "KAZANDI" if tercih_tuttu_mu(m["tercih"], m["ev_gol"], m["dep_gol"]) else "KAYBETTI"
                        msg = f"MAC SONU [{m['lig']}] {m['ev']} {m['skor']} {m['dep']} | Tercih: {m['tercih']} -> {sonuc_durum}"
                        threading.Thread(target=telegram_gonder, args=(msg,), daemon=True).start()

            self.son_skorlar[mid] = (m["ev_gol"], m["dep_gol"], m["state"])

            tag = "canli" if m["state"] == "in" else ("bitti" if m["state"] == "post" else "bekliyor")
            satir_degerleri = (
                mid, m["lig"], m["durum"], m["ev"], m["skor"],
                m["dep"], m["oranlar"], m["tercih"], m["tercih_orani"]
            )

            if mid in mevcut_satirlar:
                item_id = mevcut_satirlar[mid]
                self.tree.item(item_id, values=satir_degerleri, tags=(tag,))
            else:
                item_id = self.tree.insert("", "end", values=satir_degerleri, tags=(tag,))

            if mid in self.secili_mac_idleri:
                self.tree.selection_add(item_id)

        for eski_id, item_id in mevcut_satirlar.items():
            if eski_id not in gelen_idler:
                self.tree.delete(item_id)

        self.tree.yview_moveto(scroll_pos[0])
        self.takip_kaydet()
        self.durum_label.config(text=f"Guncel: {simdi_str} (25 sn oto) | Mac: {len(maclar)} | Secili: {len(self.secili_mac_idleri)} | Takip: {len(self.takipteki_kupon)}")

    def kupon_metni_olustur(self):
        hedef_maclar = []
        eklenen_idler = set()
        for mid in self.secili_mac_idleri:
            if mid in self.guncel_mac_sozlugu:
                hedef_maclar.append(self.guncel_mac_sozlugu[mid])
                eklenen_idler.add(mid)
        for mid, m in self.takipteki_kupon.items():
            if mid not in eklenen_idler:
                hedef_maclar.append(m)
        if not hedef_maclar:
            return None

        toplam_oran = 1.0
        satirlar = ["CANLI MAC & ANALIZ KUPONU (TR SAATI)", "-" * 34]
        for m in hedef_maclar:
            oran = float(m["tercih_orani"] or 1.0)
            if oran > 1.0:
                toplam_oran *= oran
            satirlar.append(f"[{m['lig']}] {m['ev']} - {m['dep']} ({m['durum']})")
            satirlar.append(f"   Skor: {m['skor']} | Tercih: {m['tercih']} ({oran})")
        satirlar.append("-" * 34)
        satirlar.append(f"Toplam Tahmini Oran: {round(toplam_oran, 2)}")
        return "\n".join(satirlar) + "\n\nYATIRIM TAVSİYESİ DEĞİLDİR"

    def kupon_telegram(self):
        metin = self.kupon_metni_olustur()
        if not metin:
            messagebox.showwarning("Uyari", "Gondermek icin once tablodan mac secin.")
            return
        threading.Thread(target=telegram_gonder, args=(metin,), daemon=True).start()
        messagebox.showinfo("Telegram", "Kupon ve mac listesi Telegram kanalina gonderildi.")

    def kupon_whatsapp(self):
        metin = self.kupon_metni_olustur()
        if not metin:
            messagebox.showwarning("Uyari", "Paylasmak icin once tablodan mac secin.")
            return
        whatsapp_ac(metin)

    def takibi_temizle(self):
        self.takipteki_kupon.clear()
        self.secili_mac_idleri.clear()
        self.tree.selection_remove(self.tree.selection())
        self.takip_kaydet()
        self.durum_label.config(text="Secim ve takip temizlendi | Takip: 0")
    def ana_tablo_whatsapp(self):
        for mid in self.secili_mac_idleri:
            m = next((x for x in getattr(self, "son_veriler", []) if str(x.get("id")) == str(mid)), None)
            if m:
                self.takipteki_kupon[mid] = m
        self.takip_kaydet()
        if not self.secili_mac_idleri:
            messagebox.showinfo("Uyari", "WhatsApp'ta paylasmak icin tablodan en az 1 mac secin.")
            return
        metin = self.kupon_metni_olustur()
        m_oran = re.search(r"Toplam Tahmini Oran:\s*([0-9.,]+)", metin)
        toplam_oran = float(m_oran.group(1).replace(",", ".")) if m_oran else 1.0
        kazanc = round(100.0 * toplam_oran, 2)
        mesaj = f"{metin}\nMisli: 100 TL | Toplam Oran: {toplam_oran:.2f} | Tahmini Kazanç: {kazanc:.2f} TL"
        whatsapp_ac(mesaj)
    def kupon_penceresi_ac(self):
        if not self.secili_mac_idleri:
            messagebox.showinfo("Uyari", "Kupon olusturmak icin tablodan en az 1 mac secin.")
            return
        win = tk.Toplevel(self.root)
        win.title("Kupon Penceresi & Bildirim")
        win.geometry("620x480")
        win.configure(bg="#0f172a")
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="SECILI KUPON MACLARI", bg="#0f172a", fg="#38bdf8", font=("Segoe UI", 12, "bold")).pack(pady=(12, 6))

        txt_kutu = tk.Text(win, height=13, bg="#1e293b", fg="#f8fafc", font=("Consolas", 10), relief="flat", padx=10, pady=10)
        txt_kutu.pack(fill="both", expand=True, padx=14, pady=6)
        txt_kutu.insert("1.0", self.kupon_metni_olustur())
        txt_kutu.config(state="disabled")

        alt_ayar = tk.Frame(win, bg="#0f172a")
        alt_ayar.pack(fill="x", padx=14, pady=6)

        tk.Label(alt_ayar, text="Misli (TL):", bg="#0f172a", fg="#e2e8f0", font=("Segoe UI", 10, "bold")).pack(side="left")
        misli_var = tk.StringVar(value="100")
        misli_ent = tk.Entry(alt_ayar, textvariable=misli_var, width=10, bg="#1e293b", fg="#38bdf8", insertbackground="white", font=("Segoe UI", 10, "bold"))
        misli_ent.pack(side="left", padx=8)

        ozet_lbl = tk.Label(alt_ayar, text="", bg="#0f172a", fg="#22c55e", font=("Segoe UI", 10, "bold"))
        ozet_lbl.pack(side="right")

        def oran_hesapla(*args):
            try:
                metin = self.kupon_metni_olustur()
                m_oran = re.search(r"Toplam Tahmini Oran:\s*([0-9.,]+)", metin)
                if m_oran:
                    toplam_oran = float(m_oran.group(1).replace(",", "."))
                else:
                    toplam_oran = 1.0
                    for item in self.tree.get_children():
                        vals = self.tree.item(item, "values")
                        if vals and str(vals[0]) in [str(x) for x in self.secili_mac_idleri]:
                            toplam_oran *= float(str(vals[8]).replace(",", "."))
                tutar = float(str(misli_var.get() or 0).replace(",", "."))
                kazanc = round(tutar * toplam_oran, 2)
                ozet_lbl.config(text=f"Misli: {tutar:.0f} TL | Toplam Oran: {toplam_oran:.2f} | Tahmini Kazanç: {kazanc:.2f} TL")
            except Exception:
                ozet_lbl.config(text="Toplam Oran: -")

        misli_var.trace_add("write", oran_hesapla)
        oran_hesapla()

        btn_frame = tk.Frame(win, bg="#0f172a")
        btn_frame.pack(fill="x", padx=14, pady=(6, 14))

        def onayla_ve_tg():
            mesaj = self.kupon_metni_olustur() + "\n" + ozet_lbl.cget("text")
            for mid in self.secili_mac_idleri:
                if any(str(x.get("id")) == str(mid) for x in getattr(self, "son_veriler", [])):
                    self.takipteki_kupon[mid] = next(x for x in getattr(self, "son_veriler", []) if str(x.get("id")) == str(mid))
            self.takip_kaydet()
            if telegram_gonder(mesaj):
                messagebox.showinfo("Basarili", "Kupon takibe alindi, GitHub'a ve Telegram'a gonderildi!", parent=win)
                win.destroy()
            else:
                messagebox.showerror("Hata", "Telegram gonderimi basarisiz oldu.", parent=win)

        def wa_paylas():
            for mid in self.secili_mac_idleri:
                m = next((x for x in getattr(self, "son_veriler", []) if str(x.get("id")) == str(mid)), None)
                if m:
                    self.takipteki_kupon[mid] = m
            self.takip_kaydet()
            mesaj = self.kupon_metni_olustur() + "\n" + ozet_lbl.cget("text")
            whatsapp_ac(mesaj)

        tk.Button(btn_frame, text="Kuponu Onayla, Takibe Al & Telegram'a At", command=onayla_ve_tg, bg="#16a34a", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=6).pack(side="left", padx=4)
        tk.Button(btn_frame, text="WhatsApp Web'de Paylas", command=wa_paylas, bg="#0284c7", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=6).pack(side="right", padx=4)
if __name__ == "__main__":
    root = tk.Tk()
    app = CanliMacUygulamasi(root)
    root.mainloop()




























