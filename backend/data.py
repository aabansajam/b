"""Static identity metadata only. Company financial metrics are intentionally absent until sourced."""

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

# (symbol, name, sector_id, market_cap_cr, pe, sector_index_weight)
STOCKS = [
    # Banking
    ("HDFCBANK.NS", "HDFC Bank", "banking",None, None),
    ("ICICIBANK.NS", "ICICI Bank", "banking",None, None),
    ("SBIN.NS", "State Bank of India", "banking",None, None),
    ("KOTAKBANK.NS", "Kotak Mahindra Bank", "banking",None, None),
    ("AXISBANK.NS", "Axis Bank", "banking",None, None),
    ("BAJFINANCE.NS", "Bajaj Finance", "banking",None, None),
    # IT
    ("TCS.NS", "Tata Consultancy Services", "it",None, None),
    ("INFY.NS", "Infosys", "it",None, None),
    ("WIPRO.NS", "Wipro", "it",None, None),
    ("HCLTECH.NS", "HCL Technologies", "it",None, None),
    ("TECHM.NS", "Tech Mahindra", "it",None, None),
    ("LTIM.NS", "LTIMindtree", "it",None, None),
    # Energy
    ("RELIANCE.NS", "Reliance Industries", "energy",None, None),
    ("ONGC.NS", "Oil & Natural Gas Corp", "energy",None, None),
    ("IOC.NS", "Indian Oil Corp", "energy",None, None),
    ("BPCL.NS", "Bharat Petroleum", "energy",None, None),
    ("ADANIGREEN.NS", "Adani Green Energy", "energy",None, None),
    # Auto
    ("TATAMOTORS.NS", "Tata Motors", "auto",None, None),
    ("MARUTI.NS", "Maruti Suzuki", "auto",None, None),
    ("M&M.NS", "Mahindra & Mahindra", "auto",None, None),
    ("BAJAJ-AUTO.NS", "Bajaj Auto", "auto",None, None),
    ("EICHERMOT.NS", "Eicher Motors", "auto",None, None),
    # Pharma
    ("SUNPHARMA.NS", "Sun Pharma", "pharma",None, None),
    ("DRREDDY.NS", "Dr Reddy's Labs", "pharma",None, None),
    ("CIPLA.NS", "Cipla", "pharma",None, None),
    ("DIVISLAB.NS", "Divi's Labs", "pharma",None, None),
    # FMCG
    ("HINDUNILVR.NS", "Hindustan Unilever", "fmcg",None, None),
    ("ITC.NS", "ITC Ltd", "fmcg",None, None),
    ("NESTLEIND.NS", "Nestle India", "fmcg",None, None),
    ("BRITANNIA.NS", "Britannia Industries", "fmcg",None, None),
    # Metals
    ("TATASTEEL.NS", "Tata Steel", "metals",None, None),
    ("JSWSTEEL.NS", "JSW Steel", "metals",None, None),
    ("HINDALCO.NS", "Hindalco Industries", "metals",None, None),
    ("COALINDIA.NS", "Coal India", "metals",None, None),
    # Infra
    ("LT.NS", "Larsen & Toubro", "infra",None, None),
    ("ULTRACEMCO.NS", "UltraTech Cement", "infra",None, None),
    ("ADANIPORTS.NS", "Adani Ports & SEZ", "infra",None, None),
    ("DLF.NS", "DLF Ltd", "infra",None, None),
    ("NTPC.NS", "NTPC Ltd", "infra",None, None),
]

STOCK_MAP = {s[0]: {"symbol": s[0], "name": s[1], "sector_id": s[2],
                    "market_cap_cr": s[3], "pe": s[4]} for s in STOCKS}

INDICES = [
    ("^NSEI", "NIFTY 50"),
    ("^BSESN", "SENSEX"),
    ("^NSEBANK", "BANK NIFTY"),
    ("^CNXIT", "NIFTY IT"),
    ("^CNXAUTO", "NIFTY AUTO"),
]
