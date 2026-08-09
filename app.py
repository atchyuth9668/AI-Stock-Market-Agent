from search import search_stock
from agent import analyze_stock

company = input("Enter Company Name: ")

results = search_stock(company)

if not results:
    print("No company found.")
    exit()

print("\nMatching Companies\n")

for i, stock in enumerate(results, start=1):
    print(f"{i}. {stock['name']} ({stock['symbol']}) - {stock['exchange']}")

choice = int(input("\nSelect Company Number: "))

selected = results[choice - 1]

print("\nSelected Company")
print(selected["name"])
print(selected["symbol"])

print("\nGenerating AI Analysis...\n")

analysis = analyze_stock(selected["symbol"])

print(analysis)