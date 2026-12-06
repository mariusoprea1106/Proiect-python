import customtkinter as ctk
from backend import ContBancar, autentificare


class AuthFrame(ctk.CTkFrame):
    """Ecranul de Autentificare și Înregistrare."""
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app

        ctk.CTkLabel(self, text="Aplicație Bancară", font=("Arial", 22, "bold")).pack(pady=(25, 15))

        self.tabview = ctk.CTkTabview(self, width=420, height=340)
        self.tabview.pack(pady=10, padx=20)
        self.tab_login = self.tabview.add("Autentificare")
        self.tab_register = self.tabview.add("Cont Nou")

        self._construieste_tab_login()
        self._construieste_tab_register()

        self.label_status = ctk.CTkLabel(self, text="", text_color="#e74c3c", wraplength=420)
        self.label_status.pack(pady=10)

    def _construieste_tab_login(self):
        self.login_id = ctk.CTkEntry(self.tab_login, placeholder_text="ID Cont (ex: RO21)", width=280)
        self.login_id.pack(pady=(25, 10))

        self.login_titular = ctk.CTkEntry(self.tab_login, placeholder_text="Nume Titular", width=280)
        self.login_titular.pack(pady=10)

        self.login_parola = ctk.CTkEntry(self.tab_login, placeholder_text="Parola", show="*", width=280)
        self.login_parola.pack(pady=10)

        ctk.CTkButton(self.tab_login, text="Intră în cont", width=200, command=self.on_login).pack(pady=20)

    def _construieste_tab_register(self):
        self.reg_id = ctk.CTkEntry(self.tab_register, placeholder_text="ID Cont nou (ex: RO99)", width=280)
        self.reg_id.pack(pady=(15, 8))

        self.reg_titular = ctk.CTkEntry(self.tab_register, placeholder_text="Nume Titular", width=280)
        self.reg_titular.pack(pady=8)

        self.reg_parola = ctk.CTkEntry(self.tab_register, placeholder_text="Parola (min. 8 caractere)", show="*", width=280)
        self.reg_parola.pack(pady=8)

        self.reg_sold = ctk.CTkEntry(self.tab_register, placeholder_text="Sold inițial RON (implicit 0)", width=280)
        self.reg_sold.pack(pady=8)

        ctk.CTkButton(self.tab_register, text="Creează cont", width=200, command=self.on_register).pack(pady=15)

    def on_login(self):
        try:
            cont = autentificare(
                self.app.conturi,
                self.login_id.get().strip(),
                self.login_titular.get().strip(),
                self.login_parola.get()
            )
            self.app.deschide_dashboard(cont)
        except ValueError as e:
            self.label_status.configure(text=str(e), text_color="#e74c3c")

    def on_register(self):
        try:
            id_nou = self.reg_id.get().strip()
            if any(c.id_cont == id_nou for c in self.app.conturi):
                raise ValueError("Există deja un cont cu acest ID!")

            sold_text = self.reg_sold.get().strip()
            sold_init = float(sold_text) if sold_text else 0.0

            self.label_status.configure(text="Se verifică parola prin API...", text_color="#f39c12")
            self.update()  # Forțează afișarea mesajului înainte de apelul HTTP

            cont_nou = ContBancar(
                id_cont=id_nou,
                titular=self.reg_titular.get(),
                parola=self.reg_parola.get(),
                sold_initial=sold_init
            )
            self.app.conturi.append(cont_nou)
            self.app.storage.salveaza_conturi(self.app.conturi)
            self.app.deschide_dashboard(cont_nou)
        except ValueError as e:
            self.label_status.configure(text=str(e), text_color="#e74c3c")


class DashboardFrame(ctk.CTkFrame):
    """Panoul principal după autentificare."""
    def __init__(self, master, app, cont: ContBancar):
        super().__init__(master)
        self.app = app
        self.cont = cont

        # Header: Bun venit + Buton Deconectare
        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=20, pady=(15, 10))

        ctk.CTkLabel(
            header, text=f"{cont.titular} ({cont.id_cont})", font=("Arial", 16, "bold")
        ).pack(side="left", padx=10, pady=8)

        ctk.CTkButton(
            header, text="Deconectare", width=110, fg_color="#c0392b", hover_color="#962d22",
            command=self.app.deschide_auth
        ).pack(side="right", padx=10, pady=8)

        # Sold curent
        self.label_sold = ctk.CTkLabel(self, text=f"Sold curent: {self.cont.sold:.2f} RON", font=("Arial", 24, "bold"), text_color="#2ecc71")
        self.label_sold.pack(pady=10)

        # Tab-uri operațiuni
        self.tabview = ctk.CTkTabview(self, width=520, height=160)
        self.tabview.pack(padx=20, pady=5)
        self.tab_dep = self.tabview.add("Depunere")
        self.tab_ret = self.tabview.add("Retragere")
        self.tab_tr = self.tabview.add("Transfer")

        self._construieste_operatiuni()

        # Mesaj feedback operațiune
        self.label_feedback = ctk.CTkLabel(self, text="", font=("Arial", 13))
        self.label_feedback.pack(pady=5)

        # Istoric tranzacții
        self.scroll_istoric = ctk.CTkScrollableFrame(self, label_text="Istoric Tranzacții", height=160)
        self.scroll_istoric.pack(fill="both", expand=True, padx=20, pady=(5, 15))
        self._actualizeaza_interfata()

    def _construieste_operatiuni(self):
        # Depunere
        self.entry_dep = ctk.CTkEntry(self.tab_dep, placeholder_text="Sumă de depus (RON)", width=220)
        self.entry_dep.pack(pady=12)
        ctk.CTkButton(self.tab_dep, text="Depune", command=self.on_depunere).pack()

        # Retragere
        self.entry_ret = ctk.CTkEntry(self.tab_ret, placeholder_text="Sumă de retras (RON)", width=220)
        self.entry_ret.pack(pady=12)
        ctk.CTkButton(self.tab_ret, text="Retrage", command=self.on_retragere).pack()

        # Transfer
        alte_conturi = [f"{c.id_cont} - {c.titular}" for c in self.app.conturi if c.id_cont != self.cont.id_cont]
        self.combo_dest = ctk.CTkComboBox(
            self.tab_tr, values=alte_conturi if alte_conturi else ["Niciun alt cont disponibil"], width=250
        )
        self.combo_dest.pack(pady=(8, 6))

        row_tr = ctk.CTkFrame(self.tab_tr, fg_color="transparent")
        row_tr.pack(pady=4)
        self.entry_tr = ctk.CTkEntry(row_tr, placeholder_text="Sumă (RON)", width=150)
        self.entry_tr.pack(side="left", padx=5)
        ctk.CTkButton(row_tr, text="Transferă", width=110, command=self.on_transfer).pack(side="left", padx=5)

    def on_depunere(self):
        try:
            suma = float(self.entry_dep.get())
            mesaj = self.cont.depunere(suma)
            self.entry_dep.delete(0, "end")
            self._salveaza_si_actualizeaza(mesaj, "#2ecc71")
        except ValueError as e:
            self.label_feedback.configure(text=f"Eroare: {e}", text_color="#e74c3c")

    def on_retragere(self):
        try:
            suma = float(self.entry_ret.get())
            mesaj = self.cont.retragere(suma)
            self.entry_ret.delete(0, "end")
            self._salveaza_si_actualizeaza(mesaj, "#2ecc71")
        except ValueError as e:
            self.label_feedback.configure(text=f"Eroare: {e}", text_color="#e74c3c")

    def on_transfer(self):
        try:
            selectie = self.combo_dest.get()
            if " - " not in selectie:
                raise ValueError("Selectează un cont destinație valid!")
            id_dest = selectie.split(" - ")[0]
            cont_dest = next((c for c in self.app.conturi if c.id_cont == id_dest), None)
            if not cont_dest:
                raise ValueError("Contul destinație nu a fost găsit!")

            suma = float(self.entry_tr.get())
            mesaj_sursa, _ = self.cont.transfer(cont_dest, suma)
            self.entry_tr.delete(0, "end")
            self._salveaza_si_actualizeaza(mesaj_sursa, "#2ecc71")
        except ValueError as e:
            self.label_feedback.configure(text=f"Eroare: {e}", text_color="#e74c3c")

    def _salveaza_si_actualizeaza(self, mesaj: str, culoare: str):
        self.app.storage.salveaza_conturi(self.app.conturi)
        self.label_feedback.configure(text=mesaj, text_color=culoare)
        self._actualizeaza_interfata()

    def _actualizeaza_interfata(self):
        self.label_sold.configure(text=f"Sold curent: {self.cont.sold:.2f} RON")
        for widget in self.scroll_istoric.winfo_children():
            widget.destroy()

        if not self.cont.istoric:
            ctk.CTkLabel(self.scroll_istoric, text="Nicio tranzacție înregistrată.", text_color="gray").pack(pady=10)
        else:
            for tranzactie in reversed(self.cont.istoric):  # Cele mai recente sus
                ctk.CTkLabel(self.scroll_istoric, text=f"• {tranzactie}", anchor="w").pack(fill="x", padx=8, pady=2)


class BankingApp(ctk.CTk):
    """Fereastra principală care comută între ecrane."""
    def __init__(self, storage_manager):
        super().__init__()
        self.storage = storage_manager
        self.conturi = self.storage.incarca_conturi()

        self.title("Sistem Bancar - Proiect PCLP3")
        self.geometry("600x560")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.frame_curent = None
        self.deschide_auth()

    def _schimba_frame(self, frame_nou):
        if self.frame_curent is not None:
            self.frame_curent.destroy()
        self.frame_curent = frame_nou
        self.frame_curent.pack(fill="both", expand=True)

    def deschide_auth(self):
        self._schimba_frame(AuthFrame(self, self))

    def deschide_dashboard(self, cont: ContBancar):
        self._schimba_frame(DashboardFrame(self, self, cont))