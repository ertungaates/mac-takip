from datetime import datetime, timedelta
import json
import os
import random
import re
import ssl
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
import urllib.parse
import urllib.request
import webbrowser

try:
    import winsound
except ImportError:
    winsound = None

TELEGRAM_TOKEN = "8766704481:AAGBjBceaEyVE_nYOjP2HZuw9cf9EAXMo-k"
TELEGRAM_CHAT_ID = "-1005855045561"
KAYIT_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kupon_takip.json")

OYUNLAR = {
    "Cilgin Sayisal Loto (6/90)": {
        "tur": "sayisal", "adet": 6, "max": 90,
        "gunler": [0, 2, 5], "saat": "21:30", "slug": "sayisal-loto"
    },
    "Super Loto (6/60)": {
        "tur": "sayisal", "adet": 6, "max": 60,
        "gunler": [1, 3, 6], "saat": "21:30", "slug": "super-loto"
    },
    "Sans Topu (5/34 + 1/14)": {
        "tur": "sanstopu", "adet": 5, "max": 34, "plus_max": 14,
        "gunler": [2, 6], "saat": "20:00", "slug": "sans-topu"
    },
    "On Numara (10/80)": {
        "tur": "sayisal", "adet": 10, "max": 80,
        "gunler": [0, 4], "saat": "20:00", "slug": "on-numara"
    },
    "Milli Piyango (7 Haneli Bilet)": {
        "tur": "bilet", "hane": 7,
        "gunler": [8, 18, 28], "saat": "17:30", "slug": "milli-piyango"
    }
}

GUN_ADLARI = ["Pazartesi", "Sali", "Carsamba", "Persembe", "Cuma", "Cumartesi", "Pazar"]

def ses_cal(tur="sonuc"):
    if not winsound:
        return
    try:
        if tur == "ikramiye":
            winsound.Beep(880, 180)
            winsound.Beep(1175, 180)
            winsound.Beep(1568, 350)
        else:
            winsound.Beep(784, 200)
            winsound.Beep(1046, 280)
    except Exception:
        pass

def siradaki_cekilis_hesapla(oyun_adi):
    bilgi = OYUNLAR[oyun_adi]
    simdi = datetime.now()
    saat_parca = [int(x) for x in bilgi["saat"].split(":")]

    if bilgi["tur"] == "bilet":
        for ek_gun in range(0, 35):
            aday = simdi + timedelta(days=ek_gun)
            if aday.day in bilgi["gunler"] or (aday.day == 31 and aday.month == 12):
                hedef_dt = aday.replace(hour=saat_parca[0], minute=saat_parca[1], second=0, microsecond=0)
                if hedef_dt > simdi - timedelta(minutes=15):
                    return hedef_dt.strftime("%d.%m.%Y %H:%M"), hedef_dt.strftime("%Y-%m-%d %H:%M")

    for ek_gun in range(0, 8):
        aday = simdi + timedelta(days=ek_gun)
        if aday.weekday() in bilgi["gunler"]:
            hedef_dt = aday.replace(hour=saat_parca[0], minute=saat_parca[1], second=0, microsecond=0)
            if hedef_dt > simdi - timedelta(minutes=15):
                gun_adi = GUN_ADLARI[hedef_dt.weekday()]
                return f"{hedef_dt.strftime('%d.%m.%Y')} {gun_adi} {bilgi['saat']}", hedef_dt.strftime("%Y-%m-%d %H:%M")
    return simdi.strftime("%d.%m.%Y %H:%M"), simdi.strftime("%Y-%m-%d %H:%M")

def kolon_karsilastir(oyun_adi, kolonlar, cikan_str):
    """Kupon kolonlarini resmi cikan numaralarla karsilastirir ve ozet rapor dondurur."""
    bilgi = OYUNLAR[oyun_adi]
    sayilar = [int(x) for x in re.findall(r"\d+", cikan_str)]
    rapor_satirlari = []
    en_yuksek_isabet = 0

    if bilgi["tur"] == "sayisal":
        resmi_set = set(sayilar[:bilgi["adet"]])
        for idx, k_metin in enumerate(kolonlar, 1):
            k_sayilar = set(int(x) for x in re.findall(r"\d+", k_metin))
            tutan = sorted(list(k_sayilar & resmi_set))
            adet = len(tutan)
            en_yuksek_isabet = max(en_yuksek_isabet, adet)
            durum = f"✅ {adet} Bildiniz! ({', '.join(f'{n:02d}' for n in tutan)})" if adet >= 2 else f"{adet} Bildiniz"
            rapor_satirlari.append(f"Kolon {idx}: {durum}")

    elif bilgi["tur"] == "sanstopu":
        resmi_ana = set(sayilar[:5])
        resmi_plus = sayilar[5] if len(sayilar) >= 6 else -1
        for idx, k_metin in enumerate(kolonlar, 1):
            parca = k_metin.split("+")
            ana_s = set(int(x) for x in re.findall(r"\d+", parca[0]))
            plus_s = int(re.findall(r"\d+", parca[1])[0]) if len(parca) > 1 and re.findall(r"\d+", parca[1]) else -2
            tutan_ana = len(ana_s & resmi_ana)
            plus_tuttu = (plus_s == resmi_plus)
            en_yuksek_isabet = max(en_yuksek_isabet, tutan_ana + (1 if plus_tuttu else 0))
            etiket = f"{tutan_ana} + {'1' if plus_tuttu else '0'}"
            ikon = "✅ " if (tutan_ana >= 3 or (tutan_ana >= 1 and plus_tuttu)) else ""
            rapor_satirlari.append(f"Kolon {idx}: {ikon}{etiket} Bildiniz")

    elif bilgi["tur"] == "bilet":
        kazanan_no = "".join(re.findall(r"\d+", cikan_str))
        for idx, k_metin in enumerate(kolonlar, 1):
            bilet_no = "".join(re.findall(r"\d+", k_metin))
            if bilet_no == kazanan_no and kazanan_no:
                en_yuksek_isabet = 7
                rapor_satirlari.append(f"Bilet {idx} ({bilet_no}): 🏆 BUYUK IKRAMIYE!")
            elif kazanan_no and len(bilet_no) >= 2 and bilet_no[-2:] == kazanan_no[-2:]:
                en_yuksek_isabet = max(en_yuksek_isabet, 2)
                rapor_satirlari.append(f"Bilet {idx} ({bilet_no}): ✅ Son 2 Hane Tuttu!")
            else:
                rapor_satirlari.append(f"Bilet {idx} ({bilet_no}): Ikramiye cikmadi")

    return rapor_satirlari, en_yuksek_isabet

def webden_sonuc_ara(oyun_adi, hedef_tarih_str, ctx):
    """Resmi ve haber kaynaklarindan cekilis tarihine ait sonucu tarar."""
    slug = OYUNLAR[oyun_adi]["slug"]
    tarih_parca = hedef_tarih_str.split(" ")[0]  # YYYY-MM-DD
    gun_ay_yil = datetime.strptime(tarih_parca, "%Y-%m-%d").strftime("%d-%m-%Y")
    basliklar = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "text/html,application/json"}

    aday_urller = [
        f"https://https://millipiyangoonline.com" + OYUNLAR[self.oyun_combo.get()]["slug"] + "/cekilis-sonuclari",
        f"https://https://millipiyangoonline.com" + OYUNLAR[self.oyun_combo.get()]["slug"] + "/cekilis-sonuclari",
    ]
    for u in aday_urller:
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=basliklar), context=ctx, timeout=7) as r:
                html = r.read().decode("utf-8", errors="ignore")
                if gun_ay_yil in html or tarih_parca in html:
                    sayilar = re.findall(r'"winningNumbers"\s*:\s*\[([^\]]+)\]', html)
                    if sayilar:
                        temiz = ", ".join(re.findall(r"\d+", sayilar[0]))
                        if temiz:
                            return temiz
        except Exception:
            continue
    return None
class SansOyunlariApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sans Oyunlari Kupon Uretici & Cekilis Sonucu Takibi")
        self.root.geometry("820x690")
        self.root.configure(bg="#1e1e2e")
        self.son_gonderilen = ""
        self.aktif_oyun = ""
        self.aktif_kolonlar = []
        self.aktif_cekilis_etiket = ""
        self.aktif_cekilis_iso = ""
        self.takipteki_kuponlar = self.kayitlari_yukle()

        tk.Label(root, text="SANS OYUNLARI KUPON URETICI & OTOMATIK CEKILIS TAKIBI", font=("Segoe UI", 14, "bold"), bg="#1e1e2e", fg="#cdd6f4").pack(pady=10)

        f = tk.Frame(root, bg="#313244", padx=15, pady=10)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Oyun Secin:", bg="#313244", fg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w")
        self.oyun_combo = ttk.Combobox(f, values=list(OYUNLAR.keys()), state="readonly", width=30)
        self.oyun_combo.current(0)
        self.oyun_combo.bind("<<ComboboxSelected>>", lambda e: self.cekilis_bilgisi_guncelle())
        self.oyun_combo.grid(row=0, column=1, padx=8)

        tk.Label(f, text="Kolon Sayisi:", bg="#313244", fg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", padx=(10, 0))
        self.kolon_spin = tk.Spinbox(f, from_=1, to=20, width=5, font=("Segoe UI", 10, "bold"))
        self.kolon_spin.delete(0, "end")
        self.kolon_spin.insert(0, "5")
        self.kolon_spin.grid(row=0, column=3, padx=8)

        self.cekilis_lbl = tk.Label(f, text="", bg="#313244", fg="#a6e3a1", font=("Segoe UI", 9, "bold"))
        self.cekilis_lbl.grid(row=1, column=0, columnspan=4, sticky="w", pady=(8, 0))
        self.cekilis_bilgisi_guncelle()

        bf = tk.Frame(root, bg="#1e1e2e")
        bf.pack(pady=8)
        tk.Button(bf, text="KUPON URET", command=self.kupon_uret, bg="#a6e3a1", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=11, pady=5).pack(side="left", padx=3)
        tk.Button(bf, text="Takibe Al", command=self.kuponu_takibe_al, bg="#fab387", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=10, pady=5).pack(side="left", padx=3)
        tk.Button(bf, text="Kopyala", command=self.kopyala, bg="#89b4fa", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=9, pady=5).pack(side="left", padx=3)
        self.btn_tg = tk.Button(bf, text="Telegram'a Gonder", command=self.tg_gonder, bg="#f5c2e7", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=10, pady=5)
        self.btn_tg.pack(side="left", padx=3)
        tk.Button(bf, text="WhatsApp", command=self.wp_gonder, bg="#25D366", fg="white", font=("Segoe UI", 9, "bold"), padx=9, pady=5).pack(side="left", padx=3)

        self.ekran = tk.Text(root, height=11, bg="#181825", fg="#cdd6f4", font=("Consolas", 10), padx=12, pady=10)
        self.ekran.pack(padx=20, pady=(4, 8), fill="both", expand=True)

        # Alt Takip & Sonuc Kontrol Cubugu
        tf = tk.Frame(root, bg="#313244", padx=12, pady=8)
        tf.pack(fill="x", padx=20, pady=(0, 6))
        ust_tf = tk.Frame(tf, bg="#313244")
        ust_tf.pack(fill="x")
        self.takip_ozet_lbl = tk.Label(ust_tf, text="", bg="#313244", fg="#89dceb", font=("Segoe UI", 9, "bold"))
        self.takip_ozet_lbl.pack(side="left")
        tk.Button(ust_tf, text="Milli Piyango Sitesini Ac", command=lambda: webbrowser.open(chr(104)+chr(116)+chr(116)+chr(112)+chr(115)+chr(58)+chr(47)+chr(47)+chr(119)+chr(119)+chr(119)+chr(46)+chr(109)+chr(105)+chr(108)+chr(108)+chr(105)+chr(112)+chr(105)+chr(121)+chr(97)+chr(110)+chr(103)+chr(111)+chr(111)+chr(110)+chr(108)+chr(105)+chr(110)+chr(101)+chr(46)+chr(99)+chr(111)+chr(109)+chr(47)+chr(99)+chr(101)+chr(107)+chr(105)+chr(108)+chr(105)+chr(115)+chr(45)+chr(115)+chr(111)+chr(110)+chr(117)+chr(99)+chr(108)+chr(97)+chr(114)+chr(105)), bg="#a6e3a1", fg="#11111b", font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="right", padx=3)
        tk.Button(ust_tf, text="Takipteki Kuponlarim", command=self.takipteki_kuponlari_goster, bg="#89dceb", fg="#11111b", font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="right", padx=3)
        alt_tf = tk.Frame(tf, bg="#313244")
        alt_tf.pack(fill="x", pady=(6, 0))
        tk.Button(alt_tf, text="Sonucu Elle Gir & Kontrol Et", command=self.manuel_sonuc_kontrol, bg="#f9e2af", fg="#11111b", font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="left", padx=(0, 4))
        tk.Button(alt_tf, text="Simdi Sonuc Sorgula", command=lambda: threading.Thread(target=self.bekleyenleri_kontrol_et, args=(True,), daemon=True).start(), bg="#cba6f7", fg="#11111b", font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="left", padx=4)
        tk.Button(alt_tf, text="Takiptekileri Temizle", command=self.takipleri_temizle, bg="#f38ba8", fg="#11111b", font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="right")

        self.durum = tk.Label(root, text="Hazir. Kupon uretip paylastiginizda cekilis gunu/saati otomatik takibe alinir.", bg="#1e1e2e", fg="#f9e2af", wraplength=780)
        self.durum.pack(pady=(0, 8))

        self.takip_sayaci_guncelle()
        threading.Thread(target=self.otomatik_cekilis_dongusu, daemon=True).start()

    def kayitlari_yukle(self):
        if os.path.exists(KAYIT_DOSYASI):
            try:
                with open(KAYIT_DOSYASI, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def kayitlari_kaydet(self):
        try:
            with open(KAYIT_DOSYASI, "w", encoding="utf-8") as f:
                json.dump(self.takipteki_kuponlar, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def takip_sayaci_guncelle(self):
        bekleyen = len([k for k in self.takipteki_kuponlar if not k.get("sonuclandi")])
        biten = len([k for k in self.takipteki_kuponlar if k.get("sonuclandi")])
        self.takip_ozet_lbl.config(text=f"Cekilis Takibi: {bekleyen} bekleyen | {biten} sonuclanan kupon")

    def takipleri_temizle(self):
        self.takipteki_kuponlar.clear()
        self.kayitlari_kaydet()
        self.takip_sayaci_guncelle()
        self.durum.config(text="Kayitli tum cekilis takipleri temizlendi.")

    def cekilis_bilgisi_guncelle(self):
        oyun = self.oyun_combo.get()
        etiket, iso_str = siradaki_cekilis_hesapla(oyun)
        self.cekilis_lbl.config(text=f"Siradaki Cekilis Tarihi: {etiket} (Otomatik takip ve bildirim aktif)")

    def telegram_mesaj_at(self, icerik):
        token, chat_id = TELEGRAM_TOKEN, TELEGRAM_CHAT_ID
        for yol in [r"C:\Users\MONSTER\Desktop\yeni son\telegram_ayar.json", r"C:\Users\USER\Desktop\yeni son\telegram_ayar.json"]:
            if os.path.exists(yol):
                try:
                    with open(yol, "r", encoding="utf-8") as af:
                        ayar = json.load(af)
                        t_okunan = ayar.get("token") or ayar.get("bot_token")
                        c_okunan = ayar.get("chat_id") or ayar.get("channel_id")
                        if t_okunan: token = str(t_okunan).strip()
                        if c_okunan: chat_id = str(c_okunan).strip()
                        break
                except Exception: pass
        url = "https://" + "api.telegram.org/bot" + token + "/sendMessage"
        veri = urllib.parse.urlencode({"chat_id": chat_id, "text": (str(icerik).rstrip() + "\n\nYATIRIM TAVSIYESI DEGILDIR" if "YATIRIM TAVSIYESI DEGILDIR" not in str(icerik) else icerik)}).encode("utf-8")
        with urllib.request.urlopen(urllib.request.Request(url, data=veri), context=ssl._create_unverified_context(), timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))

    def kupon_uret(self):
        secim = self.oyun_combo.get()
        bilgi = OYUNLAR[secim]
        try:
            kolon_sayisi = max(1, min(20, int(self.kolon_spin.get())))
        except ValueError:
            kolon_sayisi = 5

        etiket, iso_str = siradaki_cekilis_hesapla(secim)
        self.aktif_oyun = secim
        self.aktif_cekilis_etiket = etiket
        self.aktif_cekilis_iso = iso_str
        self.aktif_kolonlar = []

        tarih = datetime.now().strftime("%d.%m.%Y %H:%M")
        satirlar = [f"SANS OYUNLARI KUPONU ({tarih})", f"Oyun: {secim}", f"Cekilis Tarihi: {etiket}", "-" * 52]

        for i in range(1, kolon_sayisi + 1):
            if bilgi["tur"] == "sayisal":
                sayilar = sorted(random.sample(range(1, bilgi["max"] + 1), bilgi["adet"]))
                k_str = " - ".join(f"{s:02d}" for s in sayilar)
                self.aktif_kolonlar.append(k_str)
                satirlar.append(f"Kolon {i:02d}: {k_str}")
            elif bilgi["tur"] == "sanstopu":
                ana = sorted(random.sample(range(1, bilgi["max"] + 1), bilgi["adet"]))
                arti = random.randint(1, bilgi["plus_max"])
                k_str = f"{' - '.join(f'{s:02d}' for s in ana)}  +  [{arti:02d}]"
                self.aktif_kolonlar.append(k_str)
                satirlar.append(f"Kolon {i:02d}: {k_str}")
            elif bilgi["tur"] == "bilet":
                bilet = "".join(str(random.randint(0, 9)) for _ in range(bilgi["hane"]))
                self.aktif_kolonlar.append(bilet)
                satirlar.append(f"Bilet {i:02d}: {bilet}")

        satirlar.append("-" * 52)
        satirlar.append("Bol sanslar!")
        self.ekran.delete("1.0", tk.END)
        self.ekran.insert(tk.END, "\n".join(satirlar))
        self.son_gonderilen = ""
        self.durum.config(text=f"{secim} icin {kolon_sayisi} kolon uretildi. Paylastiginizda cekilis gunu otomatik takibe alinir.")

    def kuponu_takibe_al(self, sessiz=False):
        if not self.aktif_kolonlar or not self.aktif_oyun:
            if not sessiz:
                self.durum.config(text="Once 'KUPON URET' butonuna basarak bir kupon olusturun!")
            return
        kayit_id = f"{self.aktif_oyun}_{self.aktif_cekilis_iso}_{hash(tuple(self.aktif_kolonlar))}"
        if any(k.get("id") == kayit_id for k in self.takipteki_kuponlar):
            if not sessiz:
                self.durum.config(text="Bu kupon zaten cekilis takibinde!")
            return
        self.takipteki_kuponlar.append({
            "id": kayit_id,
            "oyun": self.aktif_oyun,
            "cekilis_etiket": self.aktif_cekilis_etiket,
            "cekilis_iso": self.aktif_cekilis_iso,
            "kolonlar": self.aktif_kolonlar,
            "sonuclandi": False,
            "cikan_numaralar": ""
        })
        self.kayitlari_kaydet()
        self.takip_sayaci_guncelle()
        if not sessiz:
            self.durum.config(text=f"Kupon takibe alindi! {self.aktif_cekilis_etiket} cekilisinde sonuc otomatik bildirilecek.")

        if not sessiz:
            self.durum.config(text=f"Kupon takibe alindi! {self.aktif_cekilis_etiket} cekilisinde sonuc otomatik bildirilecek.")

    def sonucu_uygula_ve_bildir(self, kupon, cikan_str):
        rapor, en_yuksek = kolon_karsilastir(kupon["oyun"], kupon["kolonlar"], cikan_str)
        kupon["sonuclandi"] = True
        kupon["cikan_numaralar"] = cikan_str
        self.kayitlari_kaydet()
        self.takip_sayaci_guncelle()

        baslik = "IKRAMIYE ISABETI!" if en_yuksek >= 3 else "CEKILIS SONUCU ACIKLANDI"
        mesaj = (
            f"{baslik}\n"
            f"Oyun: {kupon['oyun']}\n"
            f"Cekilis: {kupon['cekilis_etiket']}\n"
            f"Cikan Numaralar: {cikan_str}\n"
            + "-" * 34 + "\n"
            + "\n".join(rapor)
        )
        threading.Thread(target=ses_cal, args=("ikramiye" if en_yuksek >= 3 else "sonuc",), daemon=True).start()
        self.ekran.delete("1.0", tk.END)
        self.ekran.insert(tk.END, mesaj)
        try:
            res = self.telegram_mesaj_at(mesaj)
            if res.get("ok"):
                self.durum.config(text="TG Basarili: Cekilis sonucu Coin-Coine kanalina gonderildi!")
            else:
                self.durum.config(text=f"TG Reddi: {res}")
        except Exception as e:
            self.durum.config(text=f"TG Hatasi: {str(e)[:75]}")


        baslik = "IKRAMIYE ISABETI!" if en_yuksek >= 3 else "CEKILIS SONUCU ACIKLANDI"
        mesaj = (
            f"{baslik}\n"
            f"Oyun: {kupon['oyun']}\n"
            f"Cekilis: {kupon['cekilis_etiket']}\n"
            f"Cikan Numaralar: {cikan_str}\n"
            + "-" * 34 + "\n"
            + "\n".join(rapor)
        )
        threading.Thread(target=ses_cal, args=("ikramiye" if en_yuksek >= 3 else "sonuc",), daemon=True).start()
        self.ekran.delete("1.0", tk.END)
        self.ekran.insert(tk.END, mesaj)
        try:
            if res.get("ok"):
                self.durum.config(text="TG Basarili: Cekilis sonucu Coin-Coine kanalina gonderildi!")
            else:
                self.durum.config(text=f"TG Reddi: {res}")
        except Exception as e:
            self.durum.config(text=f"TG Hatasi: {str(e)[:75]}")


    def bekleyenleri_kontrol_et(self, manuel_tetik=False):
        simdi = datetime.now()
        ctx = ssl._create_unverified_context()
        bulunan_sayisi = 0
        for kupon in self.takipteki_kuponlar:
            if kupon.get("sonuclandi"):
                continue
            try:
                cekilis_dt = datetime.strptime(kupon["cekilis_iso"], "%Y-%m-%d %H:%M")
            except Exception:
                cekilis_dt = simdi
            if simdi >= cekilis_dt or manuel_tetik:
                cikan = webden_sonuc_ara(kupon["oyun"], kupon["cekilis_iso"], ctx)
                if cikan:
                    bulunan_sayisi += 1
                    self.root.after(0, lambda k=kupon, c=cikan: self.sonucu_uygula_ve_bildir(k, c))
        if manuel_tetik and bulunan_sayisi == 0:
            self.root.after(0, lambda: self.durum.config(text="Henuz aciklanmis yeni resmi sonuc bulunamadi (Cekilis saatinde otomatik tekrar kontrol edilir)."))

    def otomatik_cekilis_dongusu(self):
        time.sleep(5)
        while True:
            self.bekleyenleri_kontrol_et(False)
            time.sleep(300)

    def manuel_sonuc_kontrol(self):
        bekleyenler = [k for k in self.takipteki_kuponlar if not k.get("sonuclandi")]
        if not bekleyenler:
            if self.aktif_kolonlar:
                self.kuponu_takibe_al(sessiz=True)
                bekleyenler = [k for k in self.takipteki_kuponlar if not k.get("sonuclandi")]
            else:
                messagebox.showinfo("Bilgi", "Takipte bekleyen kupon bulunamadi. Once kupon uretip Takibe Al'a basin.")
                return
        hedef = bekleyenler[-1]
        try:
            cekilis_dt = datetime.strptime(hedef["cekilis_iso"], "%Y-%m-%d %H:%M")
            if datetime.now() < cekilis_dt:
                uyari = "Bu kuponun cekilisi henuz yapilmadi! Cekilis Tarihi: " + hedef["cekilis_etiket"] + " - Yine de manuel sonuc girmek istiyor musunuz?"
                if not messagebox.askyesno("Cekilis Henuz Yapilmadi", uyari):
                    return
        except Exception:
            pass
        soru = "Oyun: " + hedef["oyun"] + " | Cekilis: " + hedef["cekilis_etiket"] + " - Cikan numaralari aralarinda bosluk birakarak yazin:"
        cikan = simpledialog.askstring("Cekilis Sonucu Kontrolu", soru, parent=self.root)
        if cikan and cikan.strip():
            self.sonucu_uygula_ve_bildir(hedef, cikan.strip())

    def takipteki_kuponlari_goster(self):
        win = tk.Toplevel(self.root)
        win.title("Takipteki Kuponlarim")
        win.geometry("880x480")
        win.configure(bg="#1e1e2e")
        tk.Label(win, text="KAYITLI & TAKIPTEKI KUPONLARINIZ", font=("Segoe UI", 12, "bold"), bg="#1e1e2e", fg="#cdd6f4").pack(pady=8)
        orta = tk.Frame(win, bg="#1e1e2e")
        orta.pack(fill="both", expand=True, padx=15, pady=5)
        lst = tk.Listbox(orta, width=46, bg="#181825", fg="#f9e2af", font=("Consolas", 9), selectmode="single", exportselection=False)
        lst.pack(side="left", fill="both", expand=True, padx=(0, 8))
        detay = tk.Text(orta, width=42, bg="#181825", fg="#a6e3a1", font=("Consolas", 10), padx=10, pady=8)
        detay.pack(side="right", fill="both", expand=True)
        def detay_goster(event=None):
            sel = lst.curselection()
            detay.delete("1.0", tk.END)
            if not sel: return
            k = self.takipteki_kuponlar[sel[0]]
            satirlar = [f"OYUN: {k.get('oyun')}", f"CEKILIS: {k.get('cekilis_etiket')}", f"DURUM: {'SONUCLANDI' if k.get('sonuclandi') else 'BEKLIYOR'}", "------------------------------------"]
            for idx, col in enumerate(k.get("kolonlar", []), 1):
                satirlar.append(f"Kolon {idx:02d}: {col}")
            if k.get("cikan_numaralar"):
                satirlar.append("------------------------------------")
                satirlar.append(f"Cikan: {k.get('cikan_numaralar')}")
            detay.insert(tk.END, chr(10).join(satirlar))
        lst.bind("<<ListboxSelect>>", detay_goster)
        def yenile():
            lst.delete(0, tk.END)
            for i, k in enumerate(self.takipteki_kuponlar, 1):
                drm = "SONUCLANDI" if k.get("sonuclandi") else "BEKLIYOR"
                lst.insert(tk.END, f"{i}. [{drm}] {k.get('oyun').split(' (')[0]} | {k.get('cekilis_etiket')}")
            if self.takipteki_kuponlar:
                lst.selection_set(0)
                detay_goster()
        yenile()
        bf2 = tk.Frame(win, bg="#1e1e2e")
        bf2.pack(pady=8)
        def secili_kontrol():
            sel = lst.curselection()
            if not sel:
                messagebox.showwarning("Uyari", "Once soldan bir kupon secin!", parent=win)
                return
            hedef = self.takipteki_kuponlar[sel[0]]
            try:
                cekilis_dt = datetime.strptime(hedef["cekilis_iso"], "%Y-%m-%d %H:%M")
                if datetime.now() < cekilis_dt:
                    if not messagebox.askyesno("Cekilis Henuz Yapilmadi", "Bu kuponun cekilisi henuz yapilmadi! Yine de manuel sonuc girmek istiyor musunuz?", parent=win):
                        return
            except Exception: pass
            cikan = simpledialog.askstring("Sonuc Girisi", "Cikan numaralari aralarinda bosluk birakarak yazin:", parent=win)
            if cikan and cikan.strip():
                self.sonucu_uygula_ve_bildir(hedef, cikan.strip())
                yenile()
        def secili_sil():
            sel = lst.curselection()
            if not sel: return
            self.takipteki_kuponlar.pop(sel[0])
            self.kayitlari_kaydet()
            self.takip_sayaci_guncelle()
            yenile()
        tk.Button(bf2, text="Secili Kuponun Sonucunu Gir", command=secili_kontrol, bg="#f9e2af", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=10, pady=4).pack(side="left", padx=5)
        tk.Button(bf2, text="Secili Kuponu Sil", command=secili_sil, bg="#f38ba8", fg="#11111b", font=("Segoe UI", 9, "bold"), padx=10, pady=4).pack(side="left", padx=5)

    def kopyala(self):
        icerik = self.ekran.get("1.0", tk.END).strip()
        if icerik:
            self.root.clipboard_clear()
            self.root.clipboard_append(icerik)
            self.durum.config(text="Kupon panoya kopyalandi!")

    def wp_gonder(self):
        icerik = self.ekran.get("1.0", tk.END).strip()
        if not icerik:
            self.durum.config(text="Once 'KUPON URET' butonuna basin!")
            return
        self.kuponu_takibe_al(sessiz=True)
        self.root.clipboard_clear()
        self.root.clipboard_append(icerik)
        webbrowser.open("https://" + "web.whatsapp" + ".com/send?text=" + urllib.parse.quote((str(icerik).rstrip() + "\n\nYATIRIM TAVSIYESI DEGILDIR" if "YATIRIM TAVSIYESI DEGILDIR" not in str(icerik) else icerik)))
        self.durum.config(text="WhatsApp Web acildi ve kupon cekilis takibine alindi!")

    def tg_gonder(self):
        icerik = self.ekran.get("1.0", tk.END).strip()
        if not icerik:
            self.durum.config(text="Once 'KUPON URET' butonuna basin!")
            return
        if icerik == self.son_gonderilen:
            self.durum.config(text="Bu kupon zaten Coin-Coine kanalina gonderildi!")
            return
        self.btn_tg.config(state="disabled")
        try:
            res = self.telegram_mesaj_at(icerik)
            if res.get("ok"):
                self.son_gonderilen = icerik
                self.kuponu_takibe_al(sessiz=True)
                self.durum.config(text="Kupon Coin-Coine kanalina gonderildi ve cekilis gunu icin otomatik takibe alindi!")
            else:
                self.durum.config(text=f"Telegram Reddi: {res.get('description')}")
        except Exception as e:
            self.durum.config(text=f"Hata: {str(e)[:75]}")
        finally:
            self.btn_tg.config(state="normal")

if __name__ == "__main__":
    root = tk.Tk()
    SansOyunlariApp(root)
    root.mainloop()























