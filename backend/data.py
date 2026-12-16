"""Static reference universe and sector taxonomy only. Financial facts and market prices must be sourced dynamically."""

SECTORS = [
    {"id": "banking", "name": "Banking & Finance", "icon": "Landmark",
     "description": "Public & private sector banks, NBFCs, insurance.",
     "color": "#FF9800"},
    {"id": "it", "name": "Information Technology", "icon": "Cpu",
     "description": "Software services, product companies, BPM.",
     "color": "#00E5FF"},
    {"id": "energy", "name": "Energy & Oil", "icon": "Flame",
     "description": "Oil & gas, refining, renewables.",
     "color": "#FF3333"},
    {"id": "auto", "name": "Automobiles", "icon": "Car",
     "description": "Passenger vehicles, two-wheelers, commercial.",
     "color": "#00FF00"},
    {"id": "pharma", "name": "Pharmaceuticals", "icon": "Pill",
     "description": "Generics, formulations, contract research.",
     "color": "#A78BFA"},
    {"id": "fmcg", "name": "FMCG & Consumer", "icon": "ShoppingBag",
     "description": "Fast-moving consumer goods & retail.",
     "color": "#F472B6"},
    {"id": "metals", "name": "Metals & Mining", "icon": "Mountain",
     "description": "Steel, aluminium, copper, mining.",
     "color": "#FBBF24"},
    {"id": "infra", "name": "Infrastructure", "icon": "Building2",
     "description": "Construction, cement, real estate, power.",
     "color": "#34D399"},
]

# Static lookup universe only: (provider symbol, company display name, sector id)
STOCKS = [
    # Banking
    ("HDFCBANK.NS", "HDFC Bank", "banking"),
    ("ICICIBANK.NS", "ICICI Bank", "banking"),
    ("SBIN.NS", "State Bank of India", "banking"),
    ("KOTAKBANK.NS", "Kotak Mahindra Bank", "banking"),
    ("AXISBANK.NS", "Axis Bank", "banking"),
    ("BAJFINANCE.NS", "Bajaj Finance", "banking"),
    # IT
    ("TCS.NS", "Tata Consultancy Services", "it"),
    ("INFY.NS", "Infosys", "it"),
    ("WIPRO.NS", "Wipro", "it"),
    ("HCLTECH.NS", "HCL Technologies", "it"),
    ("TECHM.NS", "Tech Mahindra", "it"),
    ("LTIM.NS", "LTIMindtree", "it"),
    # Energy
    ("RELIANCE.NS", "Reliance Industries", "energy"),
    ("ONGC.NS", "Oil & Natural Gas Corp", "energy"),
    ("IOC.NS", "Indian Oil Corp", "energy"),
    ("BPCL.NS", "Bharat Petroleum", "energy"),
    ("ADANIGREEN.NS", "Adani Green Energy", "energy"),
    # Auto
    ("TATAMOTORS.NS", "Tata Motors", "auto"),
    ("MARUTI.NS", "Maruti Suzuki", "auto"),
    ("M&M.NS", "Mahindra & Mahindra", "auto"),
    ("BAJAJ-AUTO.NS", "Bajaj Auto", "auto"),
    ("EICHERMOT.NS", "Eicher Motors", "auto"),
    # Pharma
    ("SUNPHARMA.NS", "Sun Pharma", "pharma"),
    ("DRREDDY.NS", "Dr Reddy's Labs", "pharma"),
    ("CIPLA.NS", "Cipla", "pharma"),
    ("DIVISLAB.NS", "Divi's Labs", "pharma"),
    # FMCG
    ("HINDUNILVR.NS", "Hindustan Unilever", "fmcg"),
    ("ITC.NS", "ITC Ltd", "fmcg"),
    ("NESTLEIND.NS", "Nestle India", "fmcg"),
    ("BRITANNIA.NS", "Britannia Industries", "fmcg"),
    # Metals
    ("TATASTEEL.NS", "Tata Steel", "metals"),
    ("JSWSTEEL.NS", "JSW Steel", "metals"),
    ("HINDALCO.NS", "Hindalco Industries", "metals"),
    ("COALINDIA.NS", "Coal India", "metals"),
    # Infra
    ("LT.NS", "Larsen & Toubro", "infra"),
    ("ULTRACEMCO.NS", "UltraTech Cement", "infra"),
    ("ADANIPORTS.NS", "Adani Ports & SEZ", "infra"),
    ("DLF.NS", "DLF Ltd", "infra"),
    ("NTPC.NS", "NTPC Ltd", "infra"),
]

STOCK_MAP = {s[0]: {"symbol": s[0], "name": s[1], "sector_id": s[2]} for s in STOCKS}

INDICES = [
    ("^NSEI", "NIFTY 50"),
    ("^BSESN", "SENSEX"),
    ("^NSEBANK", "BANK NIFTY"),
    ("^CNXIT", "NIFTY IT"),
    ("^CNXAUTO", "NIFTY AUTO"),
]
