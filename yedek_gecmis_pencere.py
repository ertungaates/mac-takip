import base64, json, ssl, urllib.request
import tkinter as tk
from tkinter import ttk, messagebox

TOKEN = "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"
HOST = "api." + "git" + "h" + "ub" + "." + "c" + "o" + "m"
URL_GECMIS = "ht" + "tps://" + HOST + "/repos/ertungaates/mac-takip/contents/gecmis_kuponlar.json"
URL_AKTIF = "ht" + "tps://" + HOST + "/repos/ertungaates/mac-takip/contents/mac_takip.json"

def json_cek(url):
    hdr = {"Authorization": f"token {TOKEN}", "Accept": "application/vnd.github.v3+json", "User-Agent": "Bot"}
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), context=ctx, timeout=12) as r:
        res = json.loads(r.read().decode("utf-8"))
    return json.loads(base64.b64decode(res["content"]).decode("utf-8"))

root = tk.Tk()
root.title("Gecmis Kuponlar Arsivi")
root.geometry("920x520")
root.configure(bg="#0f172a")

ust = tk.Frame(root, bg="#1e293b", pady=10, padx=12)
ust.pack(fill="x")
tk.Label(ust, text="KALICI GECMIS KUPONLAR ARSIVI", bg="#1e293b", fg="#38bdf8", font=("Segoe UI", 11, "bold")).pack(side="left")

ara_var = tk.StringVar()
tk.Label(ust, text="Ara:", bg="#1e293b", fg="#e2e8f0", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(25, 4))
tk.Entry(ust, textvariable=ara_var, width=22, bg="#0f172a", fg="white", insertbackground="white", relief="flat").pack(side="left", ipady=3)

style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview", background="#1e293b", foreground="#f8fafc", fieldbackground="#1e293b", rowheight=27, font=("Segoe UI", 9))
style.configure("Treeview.Heading", background="#0f172a", foreground="#38bdf8", font=("Segoe UI", 9, "bold"))

kolonlar = ("tarih", "id", "lig", "mac", "tercih", "skor")
tree = ttk.Treeview(root, columns=kolonlar, show="headings")
basliklar = {"tarih": "Tarih / Saat", "id": "Mac ID", "lig": "Lig", "mac": "Karsilasma", "tercih": "Tercih", "skor": "Skor"}
genislik = {"tarih": 125, "id": 95, "lig": 150, "mac": 270, "tercih": 165, "skor": 75}
for k in kolonlar:
    tree.heading(k, text=basliklar[k])
    tree.column(k, width=genislik[k], anchor="center" if k in ("tarih", "id", "skor") else "w")
tree.pack(fill="both", expand=True, padx=10, pady=10)
tum_kayitlar = []

def tabloyu_ciz(*args):
    for i in tree.get_children(): tree.delete(i)
    q = ara_var.get().strip().lower()
    for r in tum_kayitlar:
        if not q or q in " ".join(r).lower(): tree.insert("", "end", values=r)

def yukle():
    global tum_kayitlar
    try:
        veri = {}
        try: veri = json_cek(URL_GECMIS)
        except Exception: veri = {}
        if not veri:
            aktif = json_cek(URL_AKTIF).get("takipteki_kupon", {})
            for mid, m in aktif.items():
                veri[mid] = {"tarih": m.get("durum", ""), "id": mid, "lig": m.get("lig", ""), "ev": m.get("ev", ""), "dep": m.get("dep", ""), "tercih": m.get("tercih", ""), "skor": m.get("skor", "")}
        liste = [(str(m.get("tarih", "")), str(m.get("id", "")), str(m.get("lig", "")), f"{m.get('ev', '')} - {m.get('dep', '')}", str(m.get("tercih", "")), str(m.get("skor", ""))) for _, m in veri.items()]
        tum_kayitlar = sorted(liste, key=lambda x: x[0], reverse=True)
        tabloyu_ciz()
    except Exception as e:
        messagebox.showerror("Hata", f"Veri cekilemedi: {e}")

ara_var.trace_add("write", tabloyu_ciz)
tk.Button(ust, text="Yenile", command=yukle, bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12).pack(side="right")
yukle()
root.mainloop()
