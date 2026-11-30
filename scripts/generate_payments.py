import csv
import random

amounts = [28.99, 37.99, 49.99]

with open("payments.csv", mode="w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["accountid", "year", "month", "amount"])
    for i in range(1, 151):
        acc_id = f"ACC#{1000 + i}"
        for month in range(1, 7):  # 6 miesięcy płatności dla każdego konta
            writer.writerow([acc_id, 2025, month, random.choice(amounts)])

print("Wygenerowano payments.csv (900 wierszy)")
