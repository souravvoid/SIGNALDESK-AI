"""NIFTY 50 universe fixture (demo scope; see spec FR-001).

Curated large-cap shortlist (`featured=True`) is shown first so judges
always start from symbols with reliable data.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stock:
    symbol: str
    company_name: str
    featured: bool = False

    @property
    def yfinance_symbol(self) -> str:
        return f"{self.symbol}.NS"


_RAW: list[tuple[str, str, bool]] = [
    ("RELIANCE", "Reliance Industries", True),
    ("TCS", "Tata Consultancy Services", True),
    ("HDFCBANK", "HDFC Bank", True),
    ("INFY", "Infosys", True),
    ("SBIN", "State Bank of India", True),
    ("BHARTIARTL", "Bharti Airtel", True),
    ("ICICIBANK", "ICICI Bank", True),
    ("ITC", "ITC Limited", True),
    ("HINDUNILVR", "Hindustan Unilever", True),
    ("LT", "Larsen & Toubro", True),
    ("HCLTECH", "HCL Technologies", True),
    ("SUNPHARMA", "Sun Pharmaceutical", True),
    ("TITAN", "Titan Company", True),
    ("MARUTI", "Maruti Suzuki", True),
    ("AXISBANK", "Axis Bank", True),
    ("KOTAKBANK", "Kotak Mahindra Bank", False),
    ("WIPRO", "Wipro", False),
    ("NTPC", "NTPC Limited", False),
    ("POWERGRID", "Power Grid Corporation", False),
    ("ONGC", "Oil & Natural Gas Corporation", False),
    ("COALINDIA", "Coal India", False),
    ("ULTRACEMCO", "UltraTech Cement", False),
    ("ASIANPAINT", "Asian Paints", False),
    ("BAJFINANCE", "Bajaj Finance", False),
    ("BAJAJFINSV", "Bajaj Finserv", False),
    ("TATAMOTORS", "Tata Motors (range-restricted listing)", False),
    ("HINDALCO", "Hindalco Industries", False),
    ("JSWSTEEL", "JSW Steel", False),
    ("TATASTEEL", "Tata Steel", False),
    ("GRASIM", "Grasim Industries", False),
    ("EICHERMOT", "Eicher Motors", False),
    ("HEROMOTOCO", "Hero MotoCorp", False),
    ("BRITANNIA", "Britannia Industries", False),
    ("NESTLEIND", "Nestle India", False),
    ("DRREDDY", "Dr Reddy's Laboratories", False),
    ("CIPLA", "Cipla", False),
    ("INDUSINDBK", "IndusInd Bank", False),
    ("APOLLOHOSP", "Apollo Hospitals", False),
    ("TECHM", "Tech Mahindra", False),
    ("HDFCLIFE", "HDFC Life Insurance", False),
    ("SBILIFE", "SBI Life Insurance", False),
    ("BAJAJ-AUTO", "Bajaj Auto", False),
    ("LTIM", "LTIMindtree", False),
    ("ADANIPORTS", "Adani Ports and SEZ", False),
    ("ADANIENT", "Adani Enterprises", False),
    ("TRENT", "Trent Limited", False),
    ("BEL", "Bharat Electronics", False),
    ("JIOFIN", "Jio Financial Services", False),
    ("TATACONSUM", "Tata Consumer Products", False),
    ("SBICARD", "SBI Cards and Payment Services", False),
]

STOCKS: list[Stock] = [Stock(s, n, f) for s, n, f in _RAW]
_BY_SYMBOL: dict[str, Stock] = {s.symbol: s for s in STOCKS}


def get_stock(symbol: str) -> Stock | None:
    return _BY_SYMBOL.get(symbol.upper())


def featured_stocks() -> list[Stock]:
    return [s for s in STOCKS if s.featured]
