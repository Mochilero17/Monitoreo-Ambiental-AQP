import requests

def simulate_air_quality():
    url = "https://api.openaq.org/v2/latest?country=PE&limit=1"
    data = requests.get(url).json()

    # Busca PM2.5
    for measurement in data["results"][0]["measurements"]:
        if measurement["parameter"] == "pm25":
            return measurement["value"]

    return None  # Por si no encuentra nada
def simulate_noise():
    url = "https://noise-planet.org/noisecapture-api/noise"
    data = requests.get(url).json()
    return data.get("noise", 65)  # Si falla, usa 65 dB como valor realista
