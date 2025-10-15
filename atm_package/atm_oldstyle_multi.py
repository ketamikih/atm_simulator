# atm_oldstyle_multi.py
import json
import os
import hashlib
import re

DATA_FILE = "atm_data.json"

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def password_valid(password):
    if len(password) == 0 or len(password) > 25:
        return False, "Password must be 1-25 characters."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."
    return True, ""

def username_valid(username):
    if len(username) == 0 or len(username) > 25:
        return False, "Username must be 1-25 characters."
    return True, ""

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            try:
                return json.load(f)
            except Exception:
                return {}
    return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def register(data):
    print("\n--- Register new account ---")
    while True:
        username = input("Choose a username (max 25 chars): ").strip()
        if username in data:
            print("Username already exists.")
            continue
        valid, msg = username_valid(username)
        if not valid:
            print(msg)
            continue
        password = input("Choose a password (max 25 chars, must include at least one number): ")
        valid, msg = password_valid(password)
        if not valid:
            print(msg)
            continue
        confirm = input("Confirm password: ")
        if password != confirm:
            print("Passwords do not match.")
            continue
        data[username] = {
            "password_hash": hash_password(password),
            "balance": 0.0,
            "currency": "SAR"
        }
        save_data(data)
        print("Registered account for {}.".format(username))
        return username

def login(data):
    print("\n--- Login ---")
    for attempt in range(3):
        username = input("Username: ").strip()
        password = input("Password: ")
        account = data.get(username)
        if account and account.get("password_hash") == hash_password(password):
            print("Welcome back, {}.".format(username))
            return username
        else:
            print("Invalid username or password.")
    print("Too many failed attempts.")
    return None

class ATM:
    EXCHANGE_RATES = {
        "SAR": {"USD": 0.27, "EUR": 0.25, "GBP": 0.21},
        "USD": {"SAR": 3.75, "EUR": 0.92, "GBP": 0.79},
        "EUR": {"SAR": 4.00, "USD": 1.09, "GBP": 0.86},
        "GBP": {"SAR": 4.70, "USD": 1.27, "EUR": 1.16},
    }
    PRESET_AMOUNTS = [10, 50, 100]

    def __init__(self, username, data):
        self.username = username
        self.data = data
        account = data[username]
        self.balance = float(account.get("balance", 0.0))
        self.currency = account.get("currency", "SAR")
        self._persist()

    def _persist(self):
        self.data[self.username]["balance"] = self.balance
        self.data[self.username]["currency"] = self.currency
        save_data(self.data)

    def deposit(self, amount):
        if amount <= 0:
            print("Invalid deposit amount.")
            return
        self.balance += amount
        self._persist()
        print("Deposited: {:.2f} {}".format(amount, self.currency))

    def withdraw(self, amount):
        if amount <= 0:
            print("Invalid withdrawal amount.")
            return
        if amount > self.balance:
            print("Insufficient funds.")
            return
        self.balance -= amount
        self._persist()
        print("Withdrawn: {:.2f} {}".format(amount, self.currency))

    def check_balance(self):
        print("Current Balance: {:.2f} {}".format(self.balance, self.currency))

    def change_currency(self, new_currency):
        if new_currency not in self.EXCHANGE_RATES:
            print("Unsupported currency.")
            return
        if new_currency == self.currency:
            print("Already using {}".format(new_currency))
            return
        rate = self.EXCHANGE_RATES[self.currency].get(new_currency)
        if not rate:
            print("Exchange rate not available.")
            return
        self.balance *= rate
        self.currency = new_currency
        self._persist()
        print("Currency changed to {}. New balance: {:.2f} {}".format(new_currency, self.balance, self.currency))

    def change_credentials(self):
        print("\n--- Change credentials ---")
        cur_password = input("Enter current password: ")
        if hash_password(cur_password) != self.data[self.username]["password_hash"]:
            print("Incorrect password.")
            return
        new_username = input("New username (leave blank to keep current): ").strip()
        if new_username and new_username not in self.data:
            self.data[new_username] = self.data.pop(self.username)
            self.username = new_username
        new_pass = input("New password (leave blank to keep current): ")
        if new_pass:
            valid, msg = password_valid(new_pass)
            if not valid:
                print(msg)
            else:
                self.data[self.username]["password_hash"] = hash_password(new_pass)
        save_data(self.data)
        print("Credentials updated.")

def choose_amount(action):
    print("\nSelect amount to {}:".format(action))
    for idx, amt in enumerate(ATM.PRESET_AMOUNTS, start=1):
        print("{}. {}".format(idx, amt))
    print("{}. Custom amount".format(len(ATM.PRESET_AMOUNTS) + 1))
    choice = input("Enter choice (1-{}): ".format(len(ATM.PRESET_AMOUNTS) + 1))
    try:
        index = int(choice) - 1
        if 0 <= index < len(ATM.PRESET_AMOUNTS):
            return ATM.PRESET_AMOUNTS[index]
        elif index == len(ATM.PRESET_AMOUNTS):
            val = float(input("Enter custom amount: "))
            return val
    except ValueError:
        pass
    print("Invalid choice.")
    return None

def main():
    data = load_data()
    username = None
    if not data:
        username = register(data)
    else:
        while True:
            choice = input("Do you want to (1) Login or (2) Register a new account? (1/2): ")
            if choice == "1":
                username = login(data)
                if username: break
            elif choice == "2":
                username = register(data)
                break
    if not username:
        return

    atm = ATM(username, data)

    while True:
        print("\n--- ATM Menu ---")
        print("1. Deposit")
        print("2. Withdraw")
        print("3. Check Balance")
        print("4. Change Currency / Exchange")
        print("5. Change Username/Password")
        print("6. Exit")
        choice = input("Enter your choice (1-6): ").strip()
        if choice == '1':
            amt = choose_amount("deposit")
            if amt is not None:
                atm.deposit(float(amt))
        elif choice == '2':
            amt = choose_amount("withdraw")
            if amt is not None:
                atm.withdraw(float(amt))
        elif choice == '3':
            atm.check_balance()
        elif choice == '4':
            new_currency = input("Enter new currency (SAR, USD, EUR, GBP): ").upper().strip()
            atm.change_currency(new_currency)
        elif choice == '5':
            atm.change_credentials()
        elif choice == '6':
            print("Exiting ATM. Goodbye.")
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()
