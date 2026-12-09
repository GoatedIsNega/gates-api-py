PRESETS = {
    "GB": {
        "street": "11N Mary Slessor Square", "address2": "Unit 2",
        "city": "Dundee", "state": "SCT", "postcode": "DD4 6BW",
        "latitude": 56.4619909, "longitude": -2.8883283,
    },
    "CA": {
        "street": "11n Lane Street", "address2": "Suite 300",
        "city": "Barry's Bay", "state": "ON", "postcode": "K0J 2M0",
        "latitude": 45.4869067, "longitude": -77.6817628,
    },
    "AU": {
        "street": "94 Swanston Street", "address2": "Level 4",
        "city": "Wingham", "state": "NSW", "postcode": "2429",
        "latitude": -31.8643333, "longitude": 152.3700861,
    },
    "IN": {
        "street": "bhagirathpura indore", "address2": "Plot 45",
        "city": "indore", "state": "MP", "postcode": "452003",
        "latitude": 22.7170934, "longitude": 75.8626207,
    },
    "NZ": {
        "street": "29 Beach Road", "address2": "Unit 1",
        "city": "Auckland", "state": "AUK", "postcode": "1010",
        "latitude": -36.8446825, "longitude": 174.7668155,
    },
    "DE": {
        "street": "Friedrichstrasse 123", "address2": "",
        "city": "Berlin", "state": "BE", "postcode": "10117",
        "latitude": 52.5200, "longitude": 13.4050,
    },
    "CH": {
        "street": "Gotthardstrasse 17", "address2": "",
        "city": "Schweiz", "state": "SZ", "postcode": "6430",
        "latitude": 46.9480, "longitude": 7.4474,
    },
    "FR": {
        "street": "15 Rue de Rivoli", "address2": "",
        "city": "Paris", "state": "IDF", "postcode": "75001",
        "latitude": 48.8566, "longitude": 2.3522,
    },
    "NL": {
        "street": "Keizersgracht 520", "address2": "",
        "city": "Amsterdam", "state": "NH", "postcode": "1017 EK",
        "latitude": 52.3676, "longitude": 4.9041,
    },
    "IT": {
        "street": "Via Roma 45", "address2": "",
        "city": "Milano", "state": "MI", "postcode": "20121",
        "latitude": 45.4642, "longitude": 9.1900,
    },
    "ES": {
        "street": "Calle Gran Via 28", "address2": "",
        "city": "Madrid", "state": "M", "postcode": "28013",
        "latitude": 40.4168, "longitude": -3.7038,
    },
    "JP": {
        "street": "1-1-2 Marunouchi", "address2": "",
        "city": "Chiyoda-ku", "state": "JP-13", "postcode": "100-0005",
        "latitude": 35.6812, "longitude": 139.7671,
    },
    "SG": {
        "street": "1 Raffles Place", "address2": "#20-01",
        "city": "Singapore", "state": "", "postcode": "048616",
        "latitude": 1.2840, "longitude": 103.8510,
    },
    "AE": {
        "street": "Sheikh Zayed Road", "address2": "Office 501",
        "city": "Dubai", "state": "DU", "postcode": "00000",
        "latitude": 25.2048, "longitude": 55.2708,
    },
    "HU": {
        "street": "Vaci utca 22", "address2": "",
        "city": "Budapest", "state": "BU", "postcode": "1052",
        "latitude": 47.4979, "longitude": 19.0402,
    },
    "BG": {
        "street": "ul. Tsar Samuil 35", "address2": "",
        "city": "Sofia", "state": "SO", "postcode": "1000",
        "latitude": 42.6977, "longitude": 23.3219,
    },
    "CZ": {
        "street": "Vaclavske namesti 12", "address2": "",
        "city": "Praha", "state": "PR", "postcode": "110 00",
        "latitude": 50.0755, "longitude": 14.4378,
    },
    "PL": {
        "street": "ul. Nowy Swiat 15", "address2": "",
        "city": "Warszawa", "state": "MZ", "postcode": "00-497",
        "latitude": 52.2297, "longitude": 21.0122,
    },
    "RO": {
        "street": "Calea Victoriei 100", "address2": "",
        "city": "Bucuresti", "state": "B", "postcode": "010082",
        "latitude": 44.4268, "longitude": 26.1025,
    },
    "SE": {
        "street": "Drottninggatan 45", "address2": "",
        "city": "Stockholm", "state": "AB", "postcode": "111 21",
        "latitude": 59.3293, "longitude": 18.0686,
    },
    "NO": {
        "street": "Karl Johans gate 22", "address2": "",
        "city": "Oslo", "state": "OS", "postcode": "0159",
        "latitude": 59.9139, "longitude": 10.7522,
    },
    "DK": {
        "street": "Stroget 12", "address2": "",
        "city": "Kobenhavn", "state": "H", "postcode": "1150",
        "latitude": 55.6761, "longitude": 12.5683,
    },
    "US": {
        "street": "350 5th Ave", "address2": "Suite 4200",
        "city": "New York", "state": "NY", "postcode": "10118",
        "latitude": 40.7484, "longitude": -73.9857,
    },
}

CURRENCY_COUNTRY = {
    "GBP": "GB", "CAD": "CA", "AUD": "AU", "INR": "IN", "NZD": "NZ",
    "EUR": "DE", "USD": "US", "CHF": "CH", "JPY": "JP", "SGD": "SG",
    "AED": "AE", "HUF": "HU", "BGN": "BG", "CZK": "CZ", "PLN": "PL",
    "RON": "RO", "SEK": "SE", "NOK": "NO", "DKK": "DK",
}

TLD_COUNTRY = (
    (".us", "US"), (".uk", "GB"), (".in", "IN"), (".ca", "CA"), (".au", "AU"),
    (".de", "DE"), (".ch", "CH"), (".fr", "FR"), (".nl", "NL"), (".it", "IT"),
    (".es", "ES"), (".jp", "JP"), (".sg", "SG"), (".ae", "AE"), (".nz", "NZ"),
    (".bg", "BG"), (".hu", "HU"), (".cz", "CZ"), (".pl", "PL"), (".ro", "RO"),
    (".se", "SE"), (".no", "NO"), (".dk", "DK"),
)

FIRST = "roy"
LAST = "carson"
EMAIL = "roycarson20@gmail.com"

PHONES = {
    "US": "2125551234",
    "CA": "4165551234",
    "GB": "7911123456",
    "IN": "9876543210",
    "AU": "412345678",
    "NZ": "211234567",
    "DE": "15123456789",
    "CH": "791234567",
    "FR": "612345678",
    "NL": "612345678",
    "IT": "3123456789",
    "ES": "612345678",
    "JP": "9012345678",
    "SG": "81234567",
    "AE": "501234567",
    "HU": "201234567",
    "BG": "881234567",
    "CZ": "601123456",
    "PL": "512345678",
    "RO": "712345678",
    "SE": "701234567",
    "NO": "40123456",
    "DK": "20123456",
}


def country(currency, host, fallback):
    target = CURRENCY_COUNTRY.get((currency or "").upper())
    if not target:
        for tld, code in TLD_COUNTRY:
            if tld in host:
                target = code
                break
    target = target or fallback or "US"
    return target if target in PRESETS else "US"


def build(currency, host, fallback):
    code = country(currency, host, fallback)
    preset = dict(PRESETS[code])
    preset["country"] = code
    preset["first_name"] = FIRST
    preset["last_name"] = LAST
    preset["email"] = EMAIL
    preset["phone"] = PHONES.get(code, PHONES["US"])
    return preset
