import pandas as pd

TR = "TR"
MI = "MI"
HH = "HH"

NT_RESPONSE_CHOICES = [
    (TR, "Standard switch TR"),
    (MI, "Move in switch MI"),
    (HH, "Half hour switch HH")
]

Auckland = "Auckland"
BayOfPlenty = "BayOfPlenty"
Canterbury = "Canterbury"
Gisborne = "Gisborne"
HawkesBay = "HawkesBay"
Manawatu = "Manawatu"
Marlborough = "Marlborough"
NelsonBays = "NelsonBays"
Northland = "Northland"
Otago = "Otago"
Southland = "Southland"
Taranaki = "Taranaki"
TimaruOamaru = "TimaruOamaru"
Waikato = "Waikato"
Wairarapa = "Wairarapa"
Wanganui = "Wanganui"
Wellington = "Wellington"
WestCoast = "WestCoast"



REGION_CHOICES = [
    (Auckland, "Auckland"),
    (BayOfPlenty, "Bay of Plenty"),
    (Canterbury, "Canterbury"),
    (Gisborne, "Gisborne"),
    (HawkesBay, "Hawke's Bay"),
    (Manawatu, "Manawatu"),
    (Marlborough, "Marlborough"),
    (NelsonBays, "Nelson Bays"),
    (Northland, "Northland"),
    (Otago, "Otago"),
    (Southland, "Southland"),
    (Taranaki, "Taranaki"),
    (TimaruOamaru, "Timaru & Oamaru"),
    (Waikato, "Waikato"),
    (Wairarapa, "Wairarapa"),
    (Wanganui, "Wanganui"),
    (Wellington, "Wellington"),
    (WestCoast, "West Coast"),
]


df = pd.read_csv(r'utils/inputs/anzsic.txt', header=None, dtype=str)
ANZSIC_TYPE_CHOICES = [tuple(x) for x in df.to_numpy()]


AA = "AA"
CO = "CO"
MP = "MP"
MU = "MU"
OC = "OC"
PD = "PD"
AD = "AD"
TD = "TD"


AN_RESPONSE_CHOICES = [
    (AA, "Acknowledge and accept"),
    (CO, "Contracted customer"),
    (MP, "Metering is pre-paid"),
    (MU, "Unmetered supply"),
    (OC, "Occupied premises"),
    (PD, "Premises electrically disconnected"),
    (AD, "Advanced metering"),
    (TD, "Trader default"),
]


IN = "IN"
UA = "UA"
WS = "WS"
MI = "MI"
WP = "WP"
DF = "DF"
WR = "WR"
MG = "MG"
CE = "CE"
CX = "CX"
TD = "TD"

NW_RESPONSE_CHOICES = [
    (IN, "Invalid ICP status"),
    (UA, "Unauthorised switch"),
    (WS, "Wrong switch type"),
    (MI, "Withdrawn on metering issue"),
    (WP, "Wrong premises"),
    (DF, "Date failed"),
    (WR, "Losing trader not current trader"),
    (MG, "Temporary withdrawal code"),
    (CE, "Customer error"),
    (CX, "Customer cancellation"),
    (TD, "Trader default"),
]


GN = "GN"
EN = "EN"
SB = "SB"
LE = "LE"
SI = "SI"

RECONCILIATION_TYPE = [
    (GN, "GN Grid connected network"),
    (EN, "EN Embedded network"),
    (SB, "SB Embedded network residual load"),
    (LE, "LE Embedded network gateway"),
    (SI, "SI Shared unmetered load"),

]

IHUB = "IHUB"   # Intellihub
MTRX = "MTRX"   # Intellihub
NGCM = "NGCM"   # Vector AMS
SMCO = "SMCO"   # Vector AMS

MEP_CODES = [
    (IHUB, "IHUB"),
    (MTRX, "MTRX"),
    (NGCM, "NGCM"),
    (SMCO, "SMCO"),
]


UNET = "UNET"   # Vector Northern Network
VECT = "VECT"   # Vector Auckland Network
COUP = "COUP"   # Counties Power Network

NETWORK_CODES = [
    (UNET, "UNET"),
    (VECT, "VECT"),
    (COUP, "COUP"),
]


df_poc = pd.read_csv(r'utils/inputs/Network_supply_points_table_20200905161504.csv', header=0, skiprows=6)
networks = [i[0] for i in NETWORK_CODES]
df_poc = df_poc[df_poc['Network participant'].isin(networks) & df_poc['Current flag']==1].iloc[:,3].unique()
POC_CODES = list(zip(tuple(df_poc), tuple(df_poc)))


VECA1 = "VECA1"
VECA2 = "VECA2"
VECA3 = "VECA3"
VECA4 = "VECA4"

LOSS_CATEGORY = [
    (VECA1, "VECA1"),
    (VECA2, "VECA2"),
    (VECA3, "VECA3"),
    (VECA4, "VECA4")
]


ARCL = "ARCL"    # Auckland Network / Residential
ARUL = "ARUL"
ARHL = "ARHL"
ARHLC = "ARHLC"
ARCS = "ARCS"
ARUS = "ARUS"
ARHS = "ARHS"
ARHSC = "ARHSC"
ABSU = "ABSU"    # Auckland Network / General
ABSN = "ABSN"
ABSH = "ABSH"
ALVN = "ALVN"    # Auckland Network / Commercial
ATXN = "ATXN"
AHVN = "AHVN"
ALVT = "ALVT"
ATXT = "ATXT"
AHVT = "AHVT"
WRCL = "WRCL"    # Northern Network / Residential
WRUL = "WRUL"
WRHL = "WRHL"
WRHLC = "WRHLC"
WRCS = "WRCS"
WRUS = "WRUS"
WRHS = "WRHS"
WRHSC = "WRHSC"
WBSU = "WBSU"    # Northern Network / General
WBSN = "WBSN"
WBSH = "WBSH"
WLVN = "WLVN"    # Northern Network / Commercial
WTXN = "WTXN"
WHVN = "WHVN"
WLVH = "WLVH"
WTXH = "WTXH"
WHVH = "WHVH"
RLUC = "RLUC"   # Counties Power / Residential Low User
RSUC = "RSUC"   # Counties Power / Residential Standard User
GSUC = "GSUC"   # Counties Power / General
STRL = "STRL"   # Streetlights
LCTC = "LCTC"   # Large Commercial TOU


PRICE_CATEGORY = [
    (ARCL, "ARCL"),    # Auckland Network / Residential
    (ARUL, "ARUL"),
    (ARHL, "ARHL"),
    (ARHLC, "ARHLC"),
    (ARCS, "ARCS"),
    (ARUS, "ARUS"),
    (ARHS, "ARHS"),
    (ARHSC, "ARHSC"),
    (ABSU, "ABSU"),    # Auckland Network / General
    (ABSN, "ABSN"),
    (ABSH, "ABSH"),
    (ALVN, "ALVN"),    # Auckland Network / Commercial
    (ATXN, "ATXN"),
    (AHVN, "AHVN"),
    (ALVT, "ALVT"),
    (ATXT, "ATXT"),
    (AHVT, "AHVT"),
    (WRCL, "WRCL"),    # Northern Network / Residential
    (WRUL, "WRUL"),
    (WRHL, "WRHL"),
    (WRHLC, "WRHLC"),
    (WRCS, "WRCS"),
    (WRUS, "WRUS"),
    (WRHS, "WRHS"),
    (WRHSC, "WRHSC"),
    (WBSU, "WBSU"),    # Northern Network / General
    (WBSN, "WBSN"),
    (WBSH, "WBSH"),
    (WLVN, "WLVN"),    # Northern Network / Commercial
    (WTXN, "WTXN"),
    (WHVN, "WHVN"),
    (WLVH, "WLVH"),
    (WTXH, "WTXH"),
    (WHVH, "WHVH"),
    (RLUC, "RLUC"),   # Counties Power / Residential Low User
    (RSUC, "RSUC"),   # Counties Power / Residential Standard User
    (GSUC, "GSUC"),   # Counties Power / General
    (STRL, "STRL"),   # Streetlights
    (LCTC, "LCTC")   # Large Commercial TOU
]