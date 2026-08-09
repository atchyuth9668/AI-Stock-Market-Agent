import yfinance as yf


def search_company(company_name, market):
    """
    Search for companies by name and filter by market.

    Parameters:
        company_name (str): Company name entered by user
        market (str): "India" or "USA"

    Returns:
        list: Company names in the format
              Company Name (SYMBOL)
    """

    try:
        search = yf.Search(company_name)

        if not search.quotes:
            return []

        companies = []

        for stock in search.quotes:

            symbol = stock.get("symbol", "")
            name = (
                stock.get("shortname")
                or stock.get("longname")
                or symbol
            )

            exchange = (stock.get("exchange") or "").upper()

            # India filter
            if market == "India":
                if symbol.endswith(".NS") or symbol.endswith(".BO"):
                    companies.append(f"{name} ({symbol})")

            # USA filter
            elif market == "USA":
                if not symbol.endswith(".NS") and not symbol.endswith(".BO"):
                    companies.append(f"{name} ({symbol})")

        # Remove duplicates
        companies = list(dict.fromkeys(companies))

        return companies

    except Exception as e:
        print("Search Error:", e)
        return []