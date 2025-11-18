import requests

def gerar_token(username, password, referer="https://www.arcgis.com"):
    url = "https://map.geo.sei.ba.gov.br/arcgis/tokens/generateToken"
    params = {
        'username': sandovalmedeiros,
        'password': Prodeb2021,
        'referer': referer,
        'f': 'json'
    }
    response = requests.post(url, data=params)
    response.raise_for_status()
    return response.json().get("token")
