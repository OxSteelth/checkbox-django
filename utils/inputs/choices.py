import pandas as pd
import os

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

anzsic_path = os.path.join(os.path.dirname(__file__), r'StaticDataTableANZSIC Codes20220831175640.csv')

df = pd.read_csv(anzsic_path, header=0, dtype=str)
ANZSIC_TYPE_CHOICES = [tuple([x, str(x) + ' - ' + str(y)]) for x,y in df.iloc[:,:2].to_numpy()]
ANZSIC_TYPE_CHOICES = sorted(ANZSIC_TYPE_CHOICES, key=lambda x: x[0])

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
COUP = "COUP"   # Intellihub
MTRX = "MTRX"   # Intellihub
NGCM = "NGCM"   # Vector AMS
SMCO = "SMCO"   # Vector AMS

MEP_CODES = [
    (IHUB, "IHUB"),
    (COUP, "COUP"),
    (MTRX, "MTRX"),
    (NGCM, "NGCM"),
    (SMCO, "SMCO"),
]


UNET = "UNET"   # Vector Northern Network
VECT = "VECT"   # Vector Auckland Network
COUP = "COUP"   # Counties Power Network

NETWORK_CODES = [
    (UNET, "Vector Networks Northern"),
    (VECT, "Vector Networks Auckland"),
    (COUP, "Counties Energy"),
]

VECA1 = "VECA1"
VECA2 = "VECA2"
VECA3 = "VECA3"
VECA4 = "VECA4"

KWH = "KWH"
KW = "KW"
KVAH = "KVAH"
KVA = "KVA"
KVARH = "KVARH"
KVAR = "KVAR"
CON = "CON"
ICP = "ICP"



UOM_CHOICES = [
    (KWH, "KWH"),
    (KW, "KW"),
    (KVAH, "KVAH"),
    (KVA, "KVA"),
    (KVARH, "KVARH"),
    (KVAR, "KVAR"),
    (CON, "CON"),
    (ICP, "ICP"),
]


# Choices for network pricing models

ICPHHAB = "ICPHHAB"
ICPMMRM = "ICPMMRM"
ICPHH = "ICPHH"
CUSIN = "CUSIN"

FILE_TYPES = [
    (ICPHHAB, "As Billed (for HHR ICPs)"),
    (ICPMMRM, "Replacement RM normalised (for MM ICPs)"),
    (ICPHH, "ICPHHR"),
    (CUSIN, "Customer Information Listing"),
]

I = "I"
R = "R"
X = "X"

FILE_STATUS = [
    (I, "Initial"),
    (R, "Replacement"),
    (X, "Replace only ICPs contained in file"),
]

RD = "RD"
ES = "ES"
RV = "RV"
FL = "FL"
UB = "UB"

METER_READ_STATUS = [
    (RD, "Read"),
    (ES, "Estimate"),
    (RV, "Reversal"),
    (FL, "Final"),
    (UB, "Unbilled"),
]

F = "F"
V = "V"

FIXED_VARIABLE = [
    (F, "Fixed"),
    (V, "Variable")
]

F = "F"
E = "E"

READING_TYPE = [
    (F, "Final"),
    (E, "Estimate")
]

# Register Content Codes
IN = "IN"
UN = "UN"
CN = "CN"
D = "D"
N = "N"
EG = "EG"
KVAH30 = "7302"
KWH30 = "7304"
KVARH30 = "7306"
KVAH5 = "7052"
KWH5 = "7054"
KVARH5 = "7056"

RCC = [
    (IN,"Inclusive"),
    (UN,"Uncontrolled"),
    (CN,"Controlled"),
    (D,"Day"),
    (N,"Night"),
    (EG,"Embedded Generation"),
    (KVAH30,"30 minute recorded channel kVAh"),
    (KWH30,"30 minute recorded channel kWh"),
    (KVARH30,"30 minute recorded channel kVArh"),
    (KVAH5,"5 minute recorded channel kVAh"),
    (KWH5,"5 minute recorded channel kWh"),
    (KVARH5,"5 minute recorded channel kVArh"),
]

NT = "NT"
AN = "AN"
CS = "CS"
RR = "RR"
NW = "NW"
AW = "AW"
AC = "AC"

SWITCHTYPES = [
    (NT, "Switch notification"),
    (AN, "Switch acknowledgement"),
    (CS, "Complete switch"),
    (RR, "Replace switch reading"),
    (NW, "Make withdrawal request"),
    (AW, "Acknowledge withdrawal request"),
    (AC, "Acknowledge switch read request"),
]


SWITCH_BREACH_TYPES = [
    ('AN','AN delivery'),
    ('CS','CS received after an AN'),
    ('T2','CS received after an NT'),
    ('E2','CS Event Date'),
    ('RR','RR delivery'),
    ('AC','AC delivery'),
    ('NW','NW delivery before switch completion'),
    ('NA','NW delivery after switch completion'),
    ('AW','AW delivery'),
    ('SR','NW after initial withdrawal rejection'),
    ('ET','AN Expected Transfer Date'),
    ('PT','NT Proposed Transfer Date'),
    ('WR','Switch completion after withdrawal rejection'),
    ('MN','MN delivery'),
]