from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import os
import ssl
import threading
import time
import tkinter as tk
from tkinter import ttk
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

try:
    import winsound
except ImportError:
    winsound = None

TELEGRAM_TOKEN = "8766704481:AAGBjBceaEyVE_nYOjP2HZuw9cf9EAXMo-k"
TELEGRAM_CHAT_ID = "-1005855045561"

YEDEK_COINLER = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT",
    "AVAXUSDT", "DOGEUSDT", "ADAUSDT", "LINKUSDT", "DOTUSDT",
    "NEARUSDT", "APTUSDT", "SUIUSDT", "ARBUSDT", "OPUSDT",
    "INJUSDT", "FETUSDT", "RENDERUSDT", "PEPEUSDT", "TRXUSDT",
]

ZAMAN_SECENEKLERI = ["1dk", "3dk", "5dk", "15dk", "30dk", "45dk", "1saat", "4saat", "1gün", "1hafta"]
KALDIRAC_SECENEKLERI = ["1x", "2x", "3x", "5x", "10x", "15x", "20x", "25x", "50x", "75x", "100x"]

def sesli_uyari_cal(tur="tp"):
    if not winsound:
        return
    try:
        if tur == "tp":
            winsound.Beep(880, 180)
            winsound.Beep(1175, 250)
        else:
            winsound.Beep(440, 300)
            winsound.Beep(330, 400)
    except Exception:
        pass

def rsi_hesapla(kapanislar, periyot=14):
    if len(kapanislar) < periyot + 1:
        return 50.0
    kazanclar = [max(kapanislar[i] - kapanislar[i - 1], 0) for i in range(1, len(kapanislar))]
    kayiplar = [max(kapanislar[i - 1] - kapanislar[i], 0) for i in range(1, len(kapanislar))]
    ort_kazanc = sum(kazanclar[-periyot:]) / periyot
    ort_kayip = sum(kayiplar[-periyot:]) / periyot
    if ort_kayip == 0:
        return 100.0
    return 100 - (100 / (1 + (ort_kazanc / ort_kayip)))

def atr_hesapla(mumlar, periyot=14):
    if len(mumlar) < 2:
        return 0.0
    tr_list = []
    for i in range(1, len(mumlar)):
        h, l, _ = mumlar[i]
        prev_c = mumlar[i - 1][2]
        tr_list.append(max(h - l, abs(h - prev_c), abs(l - prev_c)))
    son_tr = tr_list[-periyot:] if len(tr_list) >= periyot else tr_list
    return sum(son_tr) / len(son_tr) if son_tr else 0.0

def dinamik_hedefler_hesapla(fiyat, atr_val, yon, kaldirac):
    if fiyat <= 0:
        return 0, 0, 0, 0, 0, 0, 0, 0
    atr_yuzde = (atr_val / fiyat) if atr_val > 0 else 0.012
    kaldirac_carpani = 1.0 if kaldirac <= 10 else max(0.22, (10.0 / kaldirac) ** 0.55)
    baz_adim = max(0.0025, min(0.05, atr_yuzde * kaldirac_carpani))

    tp1_oran = baz_adim * 1.0
    tp2_oran = baz_adim * 2.0
    tp3_oran = baz_adim * 3.2
    stop_oran = baz_adim * 0.65

    if yon.startswith("LONG"):
        tp1, tp2, tp3, stop = fiyat * (1 + tp1_oran), fiyat * (1 + tp2_oran), fiyat * (1 + tp3_oran), fiyat * (1 - stop_oran)
    else:
        tp1, tp2, tp3, stop = fiyat * (1 - tp1_oran), fiyat * (1 - tp2_oran), fiyat * (1 - tp3_oran), fiyat * (1 + stop_oran)

    return (
        tp1, tp2, tp3, stop,
        round(tp1_oran * 100 * kaldirac, 1),
        round(tp2_oran * 100 * kaldirac, 1),
        round(tp3_oran * 100 * kaldirac, 1),
        round(stop_oran * 100 * kaldirac, 1),
    )
def canli_fiyatlari_getir(ctx):
    basliklar = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    fiyat_haritasi = {}
    try:
        u1 = "https://" + "api.gateio.ws/api/v4/spot/tickers"
        with urllib.request.urlopen(urllib.request.Request(u1, headers=basliklar), context=ctx, timeout=6) as r:
            for x in json.loads(r.read().decode("utf-8")):
                parite = x.get("currency_pair", "")
                if parite.endswith("_USDT"):
                    fiyat_haritasi[parite.replace("_USDT", "USDT")] = float(x.get("last", 0) or 0)
            if fiyat_haritasi:
                return fiyat_haritasi
    except Exception:
        pass
    try:
        u2 = "https://" + "https://mexc.com"
        with urllib.request.urlopen(urllib.request.Request(u2, headers=basliklar), context=ctx, timeout=6) as r:
            for x in json.loads(r.read().decode("utf-8")):
                sem = x.get("symbol", "")
                if sem.endswith("USDT"):
                    fiyat_haritasi[sem] = float(x.get("price", 0) or 0)
    except Exception:
        pass
    return fiyat_haritasi

def top_150_coin_listesi_getir(ctx):
    basliklar = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    try:
        u1 = "https://" + "api.gateio.ws/api/v4/spot/tickers"
        with urllib.request.urlopen(urllib.request.Request(u1, headers=basliklar), context=ctx, timeout=6) as r:
            veriler = json.loads(r.read().decode("utf-8"))
            usdt_ciftleri = [
                x for x in veriler
                if x.get("currency_pair", "").endswith("_USDT")
                and not any(k in x.get("currency_pair", "") for k in ["3L_", "3S_", "5L_", "5S_", "UP_", "DOWN_", "USDC_", "FDUSD_", "TUSD_"])
            ]
            usdt_ciftleri.sort(key=lambda x: float(x.get("quote_volume", 0) or 0), reverse=True)
            liste = [x["currency_pair"].replace("_USDT", "USDT") for x in usdt_ciftleri[:150]]
            if len(liste) >= 50:
                return liste
    except Exception:
        pass
    return YEDEK_COINLER

def tekil_mum_cek(sembol, api_tf, limit, ctx):
    basliklar = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    gate_sembol = sembol.replace("USDT", "_USDT")
    gate_map = {"1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m", "1h": "1h", "4h": "4h", "1d": "1d", "1w": "7d"}
    mexc_map = {"1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m", "1h": "60m", "4h": "4h", "1d": "1d", "1w": "1W"}
    try:
        u1 = "https://" + "api.gateio.ws/api/v4/spot/candlesticks?currency_pair=" + gate_sembol + "&interval=" + gate_map[api_tf] + "&limit=" + str(limit)
        with urllib.request.urlopen(urllib.request.Request(u1, headers=basliklar), context=ctx, timeout=5) as r:
            v = json.loads(r.read().decode("utf-8"))
            if isinstance(v, list) and len(v) > 15:
                return [(float(m[3]), float(m[4]), float(m[2])) for m in v], "Gate.io"
    except Exception:
        pass
    try:
        u2 = "https://" + "https://mexc.com" + sembol + "&interval=" + mexc_map[api_tf] + "&limit=" + str(limit)
        with urllib.request.urlopen(urllib.request.Request(u2, headers=basliklar), context=ctx, timeout=5) as r:
            v = json.loads(r.read().decode("utf-8"))
            if isinstance(v, list) and len(v) > 15:
                return [(float(m[2]), float(m[3]), float(m[4])) for m in v], "MEXC"
    except Exception:
        pass
    return None, None

def ohlc_verisi_cek(sembol, secilen_tf, ctx):
    if secilen_tf == "3dk":
        ham, kaynak = tekil_mum_cek(sembol, "1m", 90, ctx)
        if ham:
            return [(max(x[0] for x in ham[i:i+3]), min(x[1] for x in ham[i:i+3]), ham[i+2][2]) for i in range(0, len(ham) - 2, 3)], kaynak
        return None, None
    elif secilen_tf == "45dk":
        ham, kaynak = tekil_mum_cek(sembol, "15m", 90, ctx)
        if ham:
            return [(max(x[0] for x in ham[i:i+3]), min(x[1] for x in ham[i:i+3]), ham[i+2][2]) for i in range(0, len(ham) - 2, 3)], kaynak
        return None, None
    api_map = {"1dk": "1m", "5dk": "5m", "15dk": "15m", "30dk": "30m", "1saat": "1h", "4saat": "4h", "1gün": "1d", "1hafta": "1w"}
    return tekil_mum_cek(sembol, api_map[secilen_tf], 30, ctx)
class TaramaMatrisiApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Kripto Tarama Matrisi (TOP 150 + ATR & 1x-100x Kaldirac)")
        self.root.geometry("1180x690")
        self.root.configure(bg="#1e1e2e")
        self.son_gonderilen = ""
        self.sinyal_listesi = []
        self.ozel_coinler = []
        self.takip_edilenler = {}
        self.oto_kalan_sn = 0

        tk.Label(root, text="KRIPTO TARAMA MATRISI (TOP 150 + ATR DINAMIK HEDEF & 1x-100x KALDIRAC)", font=("Segoe UI", 13, "bold"), bg="#1e1e2e", fg="#cdd6f4").pack(pady=10)

        f = tk.Frame(root, bg="#313244", padx=15, pady=10)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Zaman:", bg="#313244", fg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w")
        self.periyot = ttk.Combobox(f, values=ZAMAN_SECENEKLERI, state="readonly", width=8)
        self.periyot.set("1saat")
        self.periyot.grid(row=0, column=1, padx=5)
        self.periyot.bind("<<ComboboxSelected>>", lambda e: self.tarama_baslat())

        tk.Label(f, text="Kaldirac:", bg="#313244", fg="#f9e2af", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", padx=(6, 0))
        self.kaldirac_combo = ttk.Combobox(f, values=KALDIRAC_SECENEKLERI, state="readonly", width=6)
        self.kaldirac_combo.set("10x")
        self.kaldirac_combo.bind("<<ComboboxSelected>>", lambda e: self.kaldirac_degisti())
        self.kaldirac_combo.grid(row=0, column=3, padx=5)

        tk.Label(f, text="Mod:", bg="#313244", fg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=4, sticky="w", padx=(6, 0))
        self.mod_filtre = ttk.Combobox(f, values=["Tum Coinleri Goster", "Guclu Sinyaller (RSI <42 / >58)"], state="readonly", width=25)
        self.mod_filtre.current(0)
        self.mod_filtre.grid(row=0, column=5, padx=5)

        tk.Label(f, text="Yon:", bg="#313244", fg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=6, sticky="w", padx=(6, 0))
        self.yon_filtre = ttk.Combobox(f, values=["Tumu", "LONG", "SHORT"], state="readonly", width=7)
        self.yon_filtre.current(0)
        self.yon_filtre.grid(row=0, column=7, padx=5)

        tk.Label(f, text="Ozel Coin:", bg="#313244", fg="#a6e3a1", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.ozel_entry = tk.Entry(f, width=12, bg="#181825", fg="white", insertbackground="white", font=("Consolas", 10))
        self.ozel_entry.grid(row=1, column=1, padx=5, pady=(8, 0), sticky="w")
        self.ozel_entry.bind("<Return>", lambda e: self.ozel_coin_tara())

        tk.Button(f, text="+ Ekle & Tara", command=self.ozel_coin_tara, bg="#f9e2af", fg="#11111b", font=("Segoe UI", 8, "bold"), padx=8, pady=2).grid(row=1, column=2, columnspan=2, sticky="w", pady=(8, 0), padx=(4, 0))

        oto_frame = tk.Frame(f, bg="#313244")
        oto_frame.grid(row=1, column=4, columnspan=4, sticky="w", padx=(6, 0), pady=(8, 0))

        self.oto_tarama_var = tk.BooleanVar(value=False)
        tk.Checkbutton(oto_frame, text="Oto-Tarama:", variable=self.oto_tarama_var, command=self.oto_tarama_degisti, bg="#313244", fg="#89dceb", selectcolor="#1e1e2e", font=("Segoe UI", 9, "bold")).pack(side="left")

        self.oto_sure_combo = ttk.Combobox(oto_frame, values=["10 sn", "15 sn", "30 sn", "45 sn", "1 dk", "3 dk", "5 dk", "15 dk", "30 dk", "60 dk"], state="readonly", width=7)
        self.oto_sure_combo.set("5 dk")
        self.oto_sure_combo.bind("<<ComboboxSelected>>", lambda e: self.oto_tarama_degisti())
        self.oto_sure_combo.pack(side="left", padx=4)

        self.otomatik_tg = tk.BooleanVar(value=False)
        tk.Checkbutton(oto_frame, text="Otomatik TG", variable=self.otomatik_tg, bg="#313244", fg="#f5c2e7", selectcolor="#1e1e2e").pack(side="left", padx=(8, 0))

        bf = tk.Frame(root, bg="#1e1e2e")
        bf.pack(pady=10)
        self.btn_tara = tk.Button(bf, text="TOP 150 PIYASAYI TARA", command=self.tarama_baslat, bg="#a6e3a1", font=("Segoe UI", 9, "bold"), padx=10, pady=5)
        self.btn_tara.pack(side="left", padx=3)
        tk.Button(bf, text="Tabloda Takip Et", command=self.tabloda_takip_et, bg="#fab387", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=10, pady=5).pack(side="left", padx=3)
        tk.Button(bf, text="Grafigi Ac", command=self.grafik_ac, bg="#cba6f7", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=10, pady=5).pack(side="left", padx=3)
        tk.Button(bf, text="Kopyala", command=self.kopyala, bg="#89b4fa", font=("Segoe UI", 9, "bold"), padx=9, pady=5).pack(side="left", padx=3)
        self.btn_tg = tk.Button(bf, text="Telegram'a Gonder", command=self.tg_gonder, bg="#f5c2e7", font=("Segoe UI", 9, "bold"), padx=10, pady=5)
        self.btn_tg.pack(side="left", padx=3)
        tk.Button(bf, text="WhatsApp", command=self.wp_gonder, bg="#25D366", fg="white", font=("Segoe UI", 9, "bold"), padx=9, pady=5).pack(side="left", padx=3)
        tk.Button(bf, text="Takibi Temizle", command=self.takibi_temizle, bg="#f38ba8", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=9, pady=5).pack(side="left", padx=3)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#181825", foreground="#cdd6f4", fieldbackground="#181825", rowheight=24, font=("Consolas", 9))
        style.configure("Treeview.Heading", background="#313244", foreground="#cdd6f4", font=("Segoe UI", 9, "bold"))

        kolonlar = ("coin", "yon", "fiyat", "rsi", "tp1", "tp2", "tp3", "stop", "durum")
        self.tablo = ttk.Treeview(root, columns=kolonlar, show="headings", height=15, selectmode="extended")
        self.tablo.tag_configure("ozel", background="#3b332b", foreground="#f9e2af")
        self.tablo.tag_configure("tp_hit", background="#1e3a2f", foreground="#a6e3a1")
        self.tablo.tag_configure("stop_hit", background="#3b1e26", foreground="#f38ba8")
        self.tablo.tag_configure("takipte", background="#1e293b", foreground="#89b4fa")
        self.tablo.bind("<Double-1>", lambda e: self.grafik_ac())

        for c, b, w in [("coin", "COIN", 90), ("yon", "EGILIM", 100), ("fiyat", "GIRIS", 85), ("rsi", "RSI", 50), ("tp1", "TP1 (ATR)", 130), ("tp2", "TP2 (ATR)", 130), ("tp3", "TP3 (ATR)", 130), ("stop", "STOP (ATR)", 130), ("durum", "CANLI DURUM", 155)]:
            self.tablo.heading(c, text=b)
            self.tablo.column(c, width=w, anchor="center")
        self.tablo.pack(padx=20, fill="both", expand=True)

        self.takip_lbl = tk.Label(root, text="Canli Takip: Beklemede | Hedefler: ATR Oynaklik & Secili Kaldiraca Gore Dinamik", bg="#1e1e2e", fg="#fab387", font=("Segoe UI", 9, "bold"))
        self.takip_lbl.pack(pady=(6, 0))

        self.durum = tk.Label(root, text="Hazir. Kaldiraci (1x-100x) degistirdiginizde tablodaki tum TP ve Stop hedefleri aninda yeniden hesaplanir.", bg="#1e1e2e", fg="#f9e2af", wraplength=1120)
        self.durum.pack(pady=(2, 8))

        threading.Thread(target=self.hedef_takip_dongusu, daemon=True).start()
        self.oto_tarama_sayaci()

    def aktif_kaldirac_al(self):
        try:
            return int(self.kaldirac_combo.get().replace("x", ""))
        except Exception:
            return 10

    def satir_paketle(self, sembol, yon, fiyat, rsi, atr_val, durum_str):
        kald = self.aktif_kaldirac_al()
        tp1, tp2, tp3, stop, p1, p2, p3, ps = dinamik_hedefler_hesapla(fiyat, atr_val, yon, kald)
        return (sembol, yon, f"{fiyat:.5g}", f"{rsi:.1f}", f"{tp1:.5g} (+%{p1})", f"{tp2:.5g} (+%{p2})", f"{tp3:.5g} (+%{p3})", f"{stop:.5g} (-%{ps})", durum_str, fiyat, atr_val)

    def kaldirac_degisti(self):
        kald = self.aktif_kaldirac_al()
        if not self.sinyal_listesi:
            self.durum.config(text=f"Kaldirac {kald}x secildi.")
            return
        self.sinyal_listesi = [self.satir_paketle(s[0], s[1], s[9], float(s[3]), s[10], s[8]) for s in self.sinyal_listesi]
        self.tablo.delete(*self.tablo.get_children())
        for s in self.sinyal_listesi:
            etiket = self.takip_edilenler.get(s[0], {}).get("etiket") or ("ozel" if s[0] in self.ozel_coinler else "")
            self.tablo.insert("", tk.END, values=s[:9], tags=(etiket,) if etiket else ())
        self.durum.config(text=f"Kaldirac {kald}x olarak guncellendi! Tum hedefler yeniden hesaplandi.")

    def oto_tarama_degisti(self):
        if self.oto_tarama_var.get():
            parcalar = self.oto_sure_combo.get().split()
            sayi = int(parcalar[0])
            self.oto_kalan_sn = sayi if parcalar[1] == "sn" else sayi * 60
            if str(self.btn_tara["state"]) == "normal":
                self.tarama_baslat()
        else:
            self.oto_kalan_sn = 0

    def oto_tarama_sayaci(self):
        if self.oto_tarama_var.get():
            if self.oto_kalan_sn <= 0:
                parcalar = self.oto_sure_combo.get().split()
                sayi = int(parcalar[0])
                self.oto_kalan_sn = sayi if parcalar[1] == "sn" else sayi * 60
                if str(self.btn_tara["state"]) == "normal":
                    self.tarama_baslat()
            else:
                self.oto_kalan_sn -= 1
                dk, sn = divmod(self.oto_kalan_sn, 60)
                aktif_sayi = len([x for x in self.takip_edilenler.values() if not x["tamamlandi"]])
                self.takip_lbl.config(text=f"Canli Takip: {aktif_sayi} coin izleniyor | Oto-Tarama: {dk:02d}:{sn:02d}")
        self.root.after(1000, self.oto_tarama_sayaci)
    def grafik_ac(self):
        secilenler = self.tablo.selection()
        if not secilenler:
            self.durum.config(text="Grafigini acmak icin tablodan bir coine tiklayin!")
            return
        sembol = self.tablo.item(secilenler[0], "values")[0]
        tv_map = {"1dk": "1", "3dk": "3", "5dk": "5", "15dk": "15", "30dk": "30", "45dk": "45", "1saat": "60", "4saat": "240", "1gün": "D", "1hafta": "W"}
        webbrowser.open("https://" + "www.tradingview" + ".com/chart/?symbol=BINANCE:" + sembol + "&interval=" + tv_map.get(self.periyot.get(), "60"))

    def tablo_satir_durum_guncelle(self, sembol, yeni_durum, etiket):
        for item_id in self.tablo.get_children():
            degerler = list(self.tablo.item(item_id, "values"))
            if degerler and degerler[0] == sembol:
                degerler[8] = yeni_durum
                self.tablo.item(item_id, values=degerler, tags=(etiket,))
                break
        for idx, s in enumerate(self.sinyal_listesi):
            if s[0] == sembol:
                lst = list(s)
                lst[8] = yeni_durum
                self.sinyal_listesi[idx] = tuple(lst)
                break

    def takibi_temizle(self):
        self.takip_edilenler.clear()
        self.son_gonderilen = ""
        self.takip_lbl.config(text="Canli Takip: Liste temizlendi (0 coin izleniyor).")

    def telegram_mesaj_at(self, metin):
        token, chat_id = TELEGRAM_TOKEN, TELEGRAM_CHAT_ID
        for yol in [r"C:\Users\MONSTER\Desktop\yeni son\telegram_ayar.json", r"C:\Users\USER\Desktop\yeni son\telegram_ayar.json"]:
            if os.path.exists(yol):
                try:
                    with open(yol, "r", encoding="utf-8") as af:
                        ayar = json.load(af)
                        if ayar.get("token"):
                            token = str(ayar["token"]).strip()
                        if ayar.get("chat_id"):
                            chat_id = str(ayar["chat_id"]).strip()
                        break
                except Exception:
                    pass
        url = "https://" + "api.telegram.org/bot" + token + "/sendMessage"
        veri = urllib.parse.urlencode({"chat_id": chat_id, "text": (str(metin).rstrip() + "\n\nYATIRIM TAVSIYESI DEGILDIR" if "YATIRIM TAVSIYESI DEGILDIR" not in str(metin) else metin)}).encode("utf-8")
        with urllib.request.urlopen(urllib.request.Request(url, data=veri), context=ssl._create_unverified_context(), timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))

    def hedef_takip_dongusu(self):
        ctx = ssl._create_unverified_context()
        while True:
            time.sleep(20)
            aktif_semboller = [s for s, b in self.takip_edilenler.items() if not b["tamamlandi"]]
            if not aktif_semboller:
                continue
            fiyatlar = canli_fiyatlari_getir(ctx)
            if not fiyatlar:
                continue
            for sembol in aktif_semboller:
                anlik = fiyatlar.get(sembol, 0)
                if anlik <= 0:
                    continue
                bilgi = self.takip_edilenler[sembol]
                long_mu = bilgi["yon"].startswith("LONG")
                vurulan = bilgi["vurulanlar"]
                tg_aktif = bilgi.get("tg_bildirim", False)
                if "STOP" not in vurulan and ((long_mu and anlik <= bilgi["stop"]) or (not long_mu and anlik >= bilgi["stop"])):
                    vurulan.add("STOP")
                    bilgi["tamamlandi"] = True
                    bilgi["son_durum"] = "STOP OLDU"
                    bilgi["etiket"] = "stop_hit"
                    self.root.after(0, lambda s=sembol: self.tablo_satir_durum_guncelle(s, "STOP OLDU", "stop_hit"))
                    self.bildirim_tetikle(f"STOP OLDU | {sembol} ({bilgi['yon']})\nGiris: {bilgi['giris']} -> Anlik: {anlik:.5g}", "stop", tg_aktif)
                    continue
                if "TP3" not in vurulan and ((long_mu and anlik >= bilgi["tp3"]) or (not long_mu and anlik <= bilgi["tp3"])):
                    vurulan.update(["TP1", "TP2", "TP3"])
                    bilgi["tamamlandi"] = True
                    bilgi["son_durum"] = "TP3 GELDI"
                    bilgi["etiket"] = "tp_hit"
                    self.root.after(0, lambda s=sembol: self.tablo_satir_durum_guncelle(s, "TP3 GELDI", "tp_hit"))
                    self.bildirim_tetikle(f"TP3 HEDEFI VURULDU | {sembol} ({bilgi['yon']})\nGiris: {bilgi['giris']} -> Anlik: {anlik:.5g}", "tp", tg_aktif)
                    continue
                if "TP2" not in vurulan and ((long_mu and anlik >= bilgi["tp2"]) or (not long_mu and anlik <= bilgi["tp2"])):
                    vurulan.update(["TP1", "TP2"])
                    bilgi["son_durum"] = "TP2 GELDI"
                    bilgi["etiket"] = "tp_hit"
                    self.root.after(0, lambda s=sembol: self.tablo_satir_durum_guncelle(s, "TP2 GELDI", "tp_hit"))
                    self.bildirim_tetikle(f"TP2 HEDEFI VURULDU | {sembol} ({bilgi['yon']})\nGiris: {bilgi['giris']} -> Anlik: {anlik:.5g}", "tp", tg_aktif)
                    continue
                if "TP1" not in vurulan and ((long_mu and anlik >= bilgi["tp1"]) or (not long_mu and anlik <= bilgi["tp1"])):
                    vurulan.add("TP1")
                    bilgi["son_durum"] = "TP1 GELDI"
                    bilgi["etiket"] = "tp_hit"
                    self.root.after(0, lambda s=sembol: self.tablo_satir_durum_guncelle(s, "TP1 GELDI", "tp_hit"))
                    self.bildirim_tetikle(f"TP1 HEDEFI VURULDU | {sembol} ({bilgi['yon']})\nGiris: {bilgi['giris']} -> Anlik: {anlik:.5g}", "tp", tg_aktif)

    def bildirim_tetikle(self, mesaj, tur, tg_gonderilsin=False):
        threading.Thread(target=sesli_uyari_cal, args=(tur,), daemon=True).start()
        if tg_gonderilsin:
            try:
                self.telegram_mesaj_at(mesaj)
            except Exception:
                pass
        self.root.after(0, lambda: self.durum.config(text=f"ALARM: {mesaj.splitlines()[0]}"))

    def ozel_coin_tara(self):
        ham = self.ozel_entry.get().strip().upper()
        if not ham:
            return
        sembol = ham if ham.endswith("USDT") else ham + "USDT"
        self.ozel_entry.delete(0, tk.END)
        if sembol not in self.ozel_coinler:
            self.ozel_coinler.insert(0, sembol)
        threading.Thread(target=self.tek_coin_islem, args=(sembol,), daemon=True).start()

    def tek_coin_islem(self, sembol):
        ctx = ssl._create_unverified_context()
        mumlar, kaynak = ohlc_verisi_cek(sembol, self.periyot.get(), ctx)
        if not mumlar:
            self.root.after(0, lambda: self.durum.config(text=f"Hata: {sembol} bulunamadi."))
            return
        kapanislar = [m[2] for m in mumlar]
        fiyat, rsi, atr_val = kapanislar[-1], rsi_hesapla(kapanislar), atr_hesapla(mumlar)
        yon = "LONG (GUCLU)" if rsi <= 42 else ("SHORT (GUCLU)" if rsi >= 58 else ("LONG" if rsi < 50 else "SHORT"))
        satir = self.satir_paketle(sembol, yon, fiyat, rsi, atr_val, self.takip_edilenler.get(sembol, {}).get("son_durum", "Hazir"))
        self.root.after(0, lambda: self.ozel_satir_ekle(satir, kaynak))

    def ozel_satir_ekle(self, satir, kaynak):
        self.sinyal_listesi = [s for s in self.sinyal_listesi if s[0] != satir[0]]
        self.sinyal_listesi.insert(0, satir)
        self.tablo.delete(*self.tablo.get_children())
        for s in self.sinyal_listesi:
            etiket = self.takip_edilenler.get(s[0], {}).get("etiket") or ("ozel" if s[0] in self.ozel_coinler else "")
            self.tablo.insert("", tk.END, values=s[:9], tags=(etiket,) if etiket else ())
        ilk = self.tablo.get_children()[0]
        self.tablo.selection_set(ilk)
        self.tablo.see(ilk)

    def tarama_baslat(self):
        if str(self.btn_tara["state"]) == "disabled": return
        self.btn_tara.config(state="disabled", text="TARANIYOR...")
        self.tablo.delete(*self.tablo.get_children())
        self.sinyal_listesi = []
        self.durum.config(text=f"Top 150 coin ({self.periyot.get()} | {self.kaldirac_combo.get()} ATR) yeniden taraniyor, bekleyin...")
        self.root.update_idletasks()
        threading.Thread(target=self.verileri_cek, daemon=True).start()

    def verileri_cek(self):
        try:
            tf, mod, yon_f = self.periyot.get(), self.mod_filtre.get(), self.yon_filtre.get()
            ctx = ssl._create_unverified_context()
            hedef_liste = list(dict.fromkeys(list(self.takip_edilenler.keys()) + self.ozel_coinler + top_150_coin_listesi_getir(ctx)))
            bulunanlar, basarili, aktif_kaynak = [], 0, ""
            with ThreadPoolExecutor(max_workers=15) as executor:
                for sembol, (mumlar, kaynak) in executor.map(lambda s: (s, ohlc_verisi_cek(s, tf, ctx)), hedef_liste):
                    if not mumlar: continue
                    basarili += 1; aktif_kaynak = kaynak
                    kapanislar = [m[2] for m in mumlar]
                    fiyat, rsi, atr_val = kapanislar[-1], rsi_hesapla(kapanislar), atr_hesapla(mumlar)
                    yon = "LONG (GUCLU)" if rsi <= 42 else ("SHORT (GUCLU)" if rsi >= 58 else ("LONG" if rsi < 50 else "SHORT"))
                    if sembol not in self.ozel_coinler and sembol not in self.takip_edilenler:
                        if ("Guclu" in mod and "GUCLU" not in yon) or (yon_f != "Tumu" and not yon.startswith(yon_f)): continue
                    bulunanlar.append(self.satir_paketle(sembol, yon, fiyat, rsi, atr_val, self.takip_edilenler.get(sembol, {}).get("son_durum", "Hazir")))
            bulunanlar.sort(key=lambda x: (0 if (x[0] in self.takip_edilenler or x[0] in self.ozel_coinler) else 1, x[0]))
            self.root.after(0, lambda: self.tabloyu_guncelle(bulunanlar, basarili, len(hedef_liste), aktif_kaynak))
        except Exception as e:
            self.root.after(0, lambda err=str(e): self.durum.config(text=f"Tarama Hatasi: {err[:70]}"))
        finally:
            self.root.after(0, lambda: self.btn_tara.config(state="normal", text="TOP 150 PIYASAYI TARA"))

    def tabloyu_guncelle(self, bulunanlar, basarili, toplam_hedef, kaynak):
        self.sinyal_listesi = bulunanlar
        for satir in bulunanlar:
            etiket = self.takip_edilenler.get(satir[0], {}).get("etiket") or ("ozel" if satir[0] in self.ozel_coinler else "")
            self.tablo.insert("", tk.END, values=satir[:9], tags=(etiket,) if etiket else ())
        self.durum.config(text=f"{basarili}/{toplam_hedef} coin tarandi ({kaynak} | {self.kaldirac_combo.get()} ATR) | {len(bulunanlar)} sonuc.")
        if bulunanlar and self.otomatik_tg.get(): self.tg_gonder()
        self.btn_tara.config(state="normal", text="TOP 150 PIYASAYI TARA")

    def hedef_verileri_sec(self):
        secilenler = self.tablo.selection()
        return [self.tablo.item(i, "values") for i in secilenler] if secilenler else [s[:9] for s in self.sinyal_listesi[:15]]

    def fiyat_ayir(self, metin):
        try:
            return float(str(metin).split()[0])
        except Exception:
            return 0.0

    def kripto_buluta_kaydet(self):
        def _islem():
            try:
                import base64
                token = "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"
                url = "".join(["ht", "tps://", "api.", "git", "h", "ub", ".c", "o", "m/repos/ertungaates/mac-takip/contents/kripto_takip.json"])
                hdr = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json", "User-Agent": "Bot"}
                ctx = ssl._create_unverified_context()
                sha = None
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), context=ctx, timeout=10) as r:
                        res = json.loads(r.read().decode("utf-8"))
                        sha = res.get("sha")
                except Exception:
                    pass
                kayit = {}
                for sym, b in self.takip_edilenler.items():
                    kayit[sym] = {
                        "yon": b.get("yon", ""),
                        "giris": b.get("giris", 0),
                        "tp1": b.get("tp1", 0),
                        "tp2": b.get("tp2", 0),
                        "tp3": b.get("tp3", 0),
                        "stop": b.get("stop", 0),
                        "vurulanlar": list(b.get("vurulanlar", [])),
                        "tamamlandi": bool(b.get("tamamlandi", False))
                    }
                icerik = json.dumps({"takipteki_coinler": kayit}, ensure_ascii=False, indent=2)
                payload = {"message": "Kripto takip guncellendi", "content": base64.b64encode(icerik.encode("utf-8")).decode("utf-8")}
                if sha:
                    payload["sha"] = sha
                urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=hdr, method="PUT"), context=ctx, timeout=10)
            except Exception:
                pass
        threading.Thread(target=_islem, daemon=True).start()

    def tabloda_takip_et(self):
        secilenler = self.tablo.selection()
        if not secilenler:
            self.durum.config(text="Once tablodan takip etmek istediginiz coinleri secin!")
            return
        for satir in [self.tablo.item(i, "values") for i in secilenler]:
            c, y, f, r, t1, t2, t3, s = satir[:8]
            self.takip_edilenler[c] = {"yon": y, "giris": float(f), "tp1": self.fiyat_ayir(t1), "tp2": self.fiyat_ayir(t2), "tp3": self.fiyat_ayir(t3), "stop": self.fiyat_ayir(s), "vurulanlar": set(), "tamamlandi": False, "tg_bildirim": True, "son_durum": "TAKIPTE (OZEL)", "etiket": "takipte"}
            self.tablo_satir_durum_guncelle(c, "TAKIPTE (BULUT)", "takipte")
        self.kripto_buluta_kaydet()
        self.durum.config(text=f"{len(secilenler)} coin ({self.kaldirac_combo.get()} ATR) tablonuzda takibe alindi!")

    def metin_olustur(self):
        hedef_veriler = self.hedef_verileri_sec()
        if not hedef_veriler:
            return ""
        satirlar = [f"KRIPTO ATR ANALIZ ({self.periyot.get()} | {self.kaldirac_combo.get()}) - {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"]
        for satir in hedef_veriler:
            c, y, f, r, t1, t2, t3, s = satir[:8]
            satirlar.append(f"{c} | {y} | Giris: {f}\nTP1: {t1} | TP2: {t2} | TP3: {t3}\nStop: {s} (RSI:{r})\n")
        return "\n".join(satirlar)

    def kopyala(self):
        metin = self.metin_olustur()
        if metin:
            self.root.clipboard_clear()
            self.root.clipboard_append(metin)
            self.durum.config(text="Secilenler/Liste panoya kopyalandi!")

    def wp_gonder(self):
        icerik = self.metin_olustur()
        if icerik:
            self.root.clipboard_clear()
            self.root.clipboard_append(icerik)
            webbrowser.open("https://" + "web.whatsapp" + ".com/send?text=" + urllib.parse.quote((str(icerik).rstrip() + "\n\nYATIRIM TAVSIYESI DEGILDIR" if "YATIRIM TAVSIYESI DEGILDIR" not in str(icerik) else icerik)))
            self.tabloda_takip_et()
            self.durum.config(text="WhatsApp Web acildi & Bulut Takibine Alindi!")

    def tg_gonder(self):
        hedef_veriler = self.hedef_verileri_sec()
        icerik = self.metin_olustur()
        if not icerik:
            return
        self.btn_tg.config(state="disabled")
        try:
            if self.telegram_mesaj_at(icerik).get("ok"):
                self.kripto_buluta_kaydet()
                self.son_gonderilen = icerik
                for satir in hedef_veriler:
                    c, y, f, r, t1, t2, t3, s = satir[:8]
                    self.takip_edilenler[c] = {"yon": y, "giris": float(f), "tp1": self.fiyat_ayir(t1), "tp2": self.fiyat_ayir(t2), "tp3": self.fiyat_ayir(t3), "stop": self.fiyat_ayir(s), "vurulanlar": set(), "tamamlandi": False, "tg_bildirim": True, "son_durum": "TAKIPTE (TG)", "etiket": "takipte"}
                    self.tablo_satir_durum_guncelle(c, "TAKIPTE (TG)", "takipte")
                self.durum.config(text=f"Coin-Coine kanalina gonderildi ve {len(hedef_veriler)} coin takibe alindi!")
        except Exception as e:
            self.durum.config(text=f"Hata: {str(e)[:75]}")
        finally:
            self.btn_tg.config(state="normal")

if __name__ == "__main__":
    root = tk.Tk()
    TaramaMatrisiApp(root)
    root.mainloop()






