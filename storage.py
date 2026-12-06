import json
import os
from backend import ContBancar

class StorageManager:
    def __init__(self, fisier="conturi.json"):
        self.fisier = fisier

    def salveaza_conturi(self, lista_conturi: list):
        date_serializate = []
        for cont in lista_conturi:
            date_serializate.append({
                "id_cont": cont.id_cont,
                "titular": cont.titular,
                "parola": cont.parola,  # Este deja hash-uită (salt$hash)
                "sold": cont.sold,
                "istoric": cont.istoric
            })
        with open(self.fisier, "w", encoding="utf-8") as f:
            json.dump(date_serializate, f, indent=4, ensure_ascii=False)

    def incarca_conturi(self) -> list:
        if not os.path.exists(self.fisier):
            return []
        with open(self.fisier, "r", encoding="utf-8") as f:
            date = json.load(f)

        lista_conturi = []
        for item in date:
            cont = ContBancar(
                id_cont=item["id_cont"],
                titular=item["titular"],
                parola=item["parola"],
                sold_initial=item["sold"],
                istoric=item["istoric"],
                parola_este_hash=True,
                verifica_api=False
            )
            lista_conturi.append(cont)
        return lista_conturi