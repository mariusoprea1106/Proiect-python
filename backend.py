import requests # "pip install requests" in terminal pt a putea fi folosit
import hashlib
import secrets
import hmac
#echipa 21
def verifica_parola_compromisa(parola: str) -> int:
    sha1_parola = hashlib.sha1(parola.encode("utf-8")).hexdigest().upper()
    prefix = sha1_parola[:5]
    sufix = sha1_parola[5:]

    try:
        raspuns = requests.get(f"https://api.pwnedpasswords.com/range/{prefix}", timeout = 5)
        raspuns.raise_for_status()
    except requests.RequestException:
        return 0

    for linie in raspuns.text.splitlines():
        sufix_api, aparitii = linie.split(":")
        if sufix_api == sufix:
            return int(aparitii)

    return 0

def hash_parola(parola: str) ->str:
    salt = secrets.token_hex(16)
    hash_cheie = hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), bytes.fromhex(salt), 100_000).hex()

    return f"{salt}${hash_cheie}"

class ContBancar:
    def __init__ (self, id_cont: str, titular: str, parola: str, sold_initial: float = 0.0, istoric: list = None, parola_este_hash: bool = False, verifica_api: bool = True):
        if not titular or not titular.strip():
            raise ValueError("Numele titularului nu poate fi gol!")
        if sold_initial < 0:
            raise ValueError("Soldul initial nu poate fi negativ!")
        if not id_cont or not id_cont.strip():
            raise ValueError("ID-ul contului nu poate fi gol!")

        self.id_cont = id_cont.strip()
        self.titular = titular.strip()
        self.sold = round(sold_initial, 2)
        self.istoric = istoric if istoric is not None else []

        if parola_este_hash:
            self.parola = parola
        else:
            if not parola or len(parola.strip()) < 8:
                raise ValueError("Parola trebuie sa aiba cel putin 8 caractere!")
            parola_curata = parola.strip()

            if verifica_api:
                aparitii = verifica_parola_compromisa(parola_curata)
                if aparitii > 0:
                    raise ValueError(f"Parola nesigura! A aparut in {aparitii} brese de date. Alege alta parola.")

            self.parola = hash_parola(parola_curata)

    def verifica_parola(self, parola_introdusa: str) -> bool:
        salt, hash_salvat = self.parola.split("$")
        hash_nou = hashlib.pbkdf2_hmac("sha256", parola_introdusa.encode("utf-8"), bytes.fromhex(salt), 100_000).hex()
        return hmac.compare_digest(hash_nou, hash_salvat)


    def depunere(self, suma: float):
        if suma <= 0:
            raise ValueError("Suma depusa trebuie sa fie mai mare decat 0!")
        self.sold = round(self.sold + suma, 2)
        mesaj_tranzactie = f"DEPUNERE: +{suma} RON"
        self.istoric.append(f"DEPUNERE: +{suma} RON")

        return mesaj_tranzactie

    def retragere(self, suma: float):
        if suma <= 0:
            raise ValueError("Suma retrasa trebuie sa fie mai mare decat 0!")

        if suma > self.sold:
            raise ValueError("Fonduri insuficiente pentru retragere!")

        self.sold = round(self.sold - suma, 2)
        mesaj_tranzactie = f"RETRAGERE: -{suma} RON"
        self.istoric.append(mesaj_tranzactie)

        return mesaj_tranzactie

    def transfer(self, cont_destinatie, suma: float):
        if self.id_cont == cont_destinatie.id_cont:
            raise ValueError("Nu se poate face transfer in acelasi cont!")
        if suma <= 0:
            raise ValueError("Suma transferata trebuie sa fie mai mare decat 0!")
        if suma > self.sold:
            raise ValueError("Fonduri insuficiente pentru transfer!")

        self.sold = round(self.sold - suma, 2)
        cont_destinatie.sold = round(cont_destinatie.sold + suma, 2)

        mesaj_sursa = f"TRANSFER TRIMIS catre {cont_destinatie.titular}: -{suma} RON"
        mesaj_dest = f"TRANSFER PRIMIT de la {self.titular}: +{suma} RON"

        self.istoric.append(mesaj_sursa)
        cont_destinatie.istoric.append(mesaj_dest)

        return mesaj_sursa, mesaj_dest


def autentificare(lista_conturi: list, id_cont_cautat: str, titular_cautat: str, parola_introdusa: str):
    #se verifica daca contul cautat se afla in lista de conturi
    for cont in lista_conturi:
        if cont.id_cont ==  id_cont_cautat and cont.titular == titular_cautat:
            if cont.verifica_parola(parola_introdusa):
                return cont
            else:
                raise ValueError("Parola introdusa este incorecta!")

    raise ValueError("Nu exista niciun cont care sa corespunda acestui ID sau titular!")

#--------------------------------------------------------------------------------------------------------------------------
#testare (sunt facute inainte de implementarea logicii de login, criptare si cautare pentru bresa de securitate)
if __name__ == "__main__":
    contul_meu = ContBancar("RO21", "Ion Popescu", 100.0)
    print(f"Cont creat pentru: {contul_meu.titular}, Sold: {contul_meu.sold} RON")

    #testare depunere + istoric
    contul_meu.depunere(50.0)
    print(f"Sold dupa depunere: {contul_meu.sold} RON")
    print(f"Istoric tranzactii: {contul_meu.istoric}")

    #testare retragere cu o suma valida
    contul_meu.retragere(30.0)
    print(f"Sold dupa retragere: {contul_meu.sold} RON")
    print(f"Istoric: {contul_meu.istoric}")

    #testare retragere cu o suma mai mare decat soldul contului
    try:
        contul_meu.retragere(500.0)
    except ValueError as eroare:
        print(f"Eroare: {eroare}")
        print(f"Soldul : {contul_meu.sold} RON")

    #transfer intre 2 conturi
    cont_destinatie = ContBancar("RO99", "Andrei Nita", 50.0)

    #se afiseaza soldul celor doua conturi inainte de transfer
    print(f"Inainte de transfer: ION {contul_meu.sold} RON || ANDREI {cont_destinatie.sold} RON")

    #se transfera 50 RON
    contul_meu.transfer(cont_destinatie, 50.0)

    print(f"Dupa transfer: ION {contul_meu.sold} RON || Andrei {cont_destinatie.sold} RON")
    print(f"Istoric ION: {contul_meu.istoric}")
    print(f"Istoric ANDREI: {cont_destinatie.istoric}")

