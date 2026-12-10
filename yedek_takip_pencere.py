import base64, json, ssl, urllib.request
import tkinter as tk
from tkinter import ttk, messagebox

TOKEN = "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"
HOST = "api." + "git" + "h" + "ub" + "." + "c" + "o" + "m"
URL = "ht" + "tps://" + HOST + "/repos/ertungaates/mac-takip/contents/mac_takip.json"

def verileri_getir():
    hdr = {"Authorization": f"token {TOKEN}", "Accept": "application/vnd.github.v3+json", "User-Agent": "Bot"}
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(urllib.request.Request(URL, headers=hdr), context=ctx, timeout=12) as r:
        res = json.loads(r.read().decode("utf-8"))
    return json.loads(base64.b64decode(res["content"]).decode("utf-8"))

root = tk.Tk()
root.title("Bulutta Takipteki Kupon Maclari")
root.geometry("900x450")
root.configure(bg="#0f172a")

ust = tk.Frame(root, bg="#1e293b", pady=10, padx=12)
ust.pack(fill="x")
tk.Label(ust, text="BULUTTA TAKIP EDILEN AKTIF KUPON MACLARI", bg="#1e293b", fg="#22c55e", font=("Segoe UI", 11, "bold")).pack(side="left")

style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview", background="#1e293b", foreground="#f8fafc", fieldbackground="#1e293b", rowheight=27, font=("Segoe UI", 9))
style.configure("Treeview.Heading", background="#0f172a", foreground="#38bdf8", font=("Segoe UI", 9, "bold"))

kolonlar = ("id", "lig", "mac", "skor", "durum", "tercih")
tree = ttk.Treeview(root, columns=kolonlar, show="headings")
basliklar = {"id": "Mac ID", "lig": "Lig", "mac": "Karsilasma", "skor": "Skor", "durum": "Durum", "tercih": "Tercih"}
genislik = {"id": 95, "lig": 150, "mac": 275, "skor": 75, "durum": 115, "tercih": 155}
for k in kolonlar:
    tree.heading(k, text=basliklar[k])
    tree.column(k, width=genislik[k], anchor="center" if k in ("id", "skor", "durum") else "w")
tree.pack(fill="both", expand=True, padx=10, pady=10)

def yukle():
    for i in tree.get_children(): tree.delete(i)
    try:
        veri = verileri_getir()
        kupon = veri.get("takipteki_kupon", {})
        skorlar = veri.get("son_skorlar", {})
        for mid, m in kupon.items():
            sk = skorlar.get(mid)
            skor_txt = f"{sk[0]}-{sk[1]}" if sk else m.get("skor", "v")
            durum_txt = "BITTI" if (sk and sk[2] == "post") else ("CANLI" if (sk and sk[2] == "in") else m.get("durum", ""))
            tree.insert("", "end", values=(mid, m.get("lig", ""), f"{m.get('ev', '')} - {m.get('dep', '')}", skor_txt, durum_txt, m.get("tercih", "")))
    except Exception as e:
        messagebox.showerror("Hata", f"Veri cekilemedi: {e}")

tk.Button(ust, text="Yenile", command=yukle, bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12).pack(side="right")
yukle()
root.mainloop()
