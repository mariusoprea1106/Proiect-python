from storage import StorageManager
from gui import BankingApp

if __name__ == "__main__":
    storage = StorageManager("conturi.json")
    app = BankingApp(storage)
    app.mainloop()