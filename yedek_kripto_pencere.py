import base64, json, ssl, urllib.request
import tkinter as tk
from tkinter import ttk, messagebox

TOKEN = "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"
HOST = "api." + "git" + "h" + "ub" + "." + "c" + "o" + "m"
URL = "ht" + "tps://" + HOST + "/repos/ertungaates/mac-takip/contents/kripto_takip.json"

def canli_fiyat_cek(sembol):
    ctx = ssl._create_unverified_context()
    coin = sembol.upper().replace("USDT", "").replace("-USDT", "")
    try:
        u1 = "".join(["ht", "tps://", "api.", "kucoin", ".com/api/v1/market/orderbook/level1?symbol=", coin, "-USDT"])
        with urllib.request.urlopen(urllib.request.Request(u1, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=6) as r:
            d = json.loads(r.read().decode("utf-8"))
            p = d.get("data", {}).get("price")
            if p:
                return float(p)
    except Exception:
        pass
    try:
        u2 = "".join(["ht", "tps://", "api.", "binance", ".com/api/v3/ticker/price?symbol=", coin, "USDT"])
        with urllib.request.urlopen(urllib.request.Request(u2, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=6) as r:
            d = json.loads(r.read().decode("utf-8"))
            if "price" in d:
                return float(d["price"])
    except Exception:
        pass
    return None

def verileri_getir():
    hdr = {"Authorization": f"token {TOKEN}", "Accept": "application/vnd.github.v3+json", "User-Agent": "Bot"}
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(urllib.request.Request(URL, headers=hdr), context=ctx, timeout=12) as r:
        res = json.loads(r.read().decode("utf-8"))
    return json.loads(base64.b64decode(res["content"]).decode("utf-8"))

root = tk.Tk()
root.title("Bulutta Takipteki Coinler (Canli Fiyat & Hedefler)")
root.geometry("1040x450")
root.configure(bg="#0f172a")

ust = tk.Frame(root, bg="#1e293b", pady=10, padx=12)
ust.pack(fill="x")
tk.Label(ust, text="BULUTTA TAKIP EDILEN AKTIF KRIPTO COINLER", bg="#1e293b", fg="#f59e0b", font=("Segoe UI", 11, "bold")).pack(side="left")

style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview", background="#1e293b", foreground="#f8fafc", fieldbackground="#1e293b", rowheight=28, font=("Segoe UI", 9))
style.configure("Treeview.Heading", background="#0f172a", foreground="#38bdf8", font=("Segoe UI", 9, "bold"))

kolonlar = ("coin", "yon", "giris", "anlik", "fark", "tp1", "tp2", "tp3", "stop", "durum")
tree = ttk.Treeview(root, columns=kolonlar, show="headings")
basliklar = {
    "coin": "Coin", "yon": "Yon", "giris": "Giris", "anlik": "Canli Fiyat",
    "fark": "Kar / Zarar", "tp1": "TP1", "tp2": "TP2", "tp3": "TP3",
    "stop": "Stop", "durum": "Bulut Durumu"
}
genislik = {"coin": 95, "yon": 115, "giris": 85, "anlik": 95, "fark": 90, "tp1": 85, "tp2": 85, "tp3": 85, "stop": 85, "durum": 160}
for k in kolonlar:
    tree.heading(k, text=basliklar[k])
    tree.column(k, width=genislik[k], anchor="center")
tree.pack(fill="both", expand=True, padx=10, pady=10)

def yukle():
    for i in tree.get_children():
        tree.delete(i)
    try:
        veri = verileri_getir()
        coinler = veri.get("takipteki_coinler", {})
        for sym, b in coinler.items():
            giris = float(b.get("giris", 0))
            anlik = canli_fiyat_cek(sym) or float(b.get("son_fiyat", giris))
            yon = str(b.get("yon", "LONG")).upper()
            long_mu = "LONG" in yon or "AL" in yon
            fark = (((anlik - giris) / giris * 100) if long_mu else ((giris - anlik) / giris * 100)) if giris > 0 else 0.0
            vurulan = b.get("vurulanlar", [])
            durum_txt = "TAMAMLANDI" if b.get("tamamlandi") else ("Vurulan: " + ",".join(vurulan) if vurulan else "7/24 Aktif Takipte")
            tree.insert("", "end", values=(
                sym, yon, f"{giris:.5g}", f"{anlik:.5g}", f"%{fark:+.2f}",
                b.get("tp1", ""), b.get("tp2", ""), b.get("tp3", ""), b.get("stop", ""), durum_txt
            ))
    except Exception as e:
        messagebox.showerror("Hata", f"Veri cekilemedi: {e}")

tk.Button(ust, text="Canli Yenile", command=yukle, bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12).pack(side="right")
yukle()
root.mainloop()
