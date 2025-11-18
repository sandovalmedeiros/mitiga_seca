from dotenv import load_dotenv
import os
import requests
import json
import streamlit as st
from crewai import Agent, Task, Crew

# Carrega variáveis de ambiente do .env
load_dotenv()
USERNAME = os.getenv("ARCGIS_USERNAME")
PASSWORD = os.getenv("ARCGIS_PASSWORD")
PORTAL_URL = "https://map.geo.sei.ba.gov.br/portal/sharing/rest/generateToken"

# URLs dos serviços
SERVICO_0_URL = "https://map.geo.sei.ba.gov.br/arcgis/rest/services/servicos_seca/Mitigacao_Seca/FeatureServer/0/query"
SERVICO_1_URL = "https://map.geo.sei.ba.gov.br/arcgis/rest/services/servicos_seca/Mitigacao_Seca/FeatureServer/1/query"

# Geração de token via Portal federado
def gerar_token_via_portal(username, password):
    params = {
        'username': username,
        'password': password,
        'client': 'referer',
        'referer': 'https://www.arcgis.com',
        'expiration': 60,
        'f': 'json'
    }
    response = requests.post(PORTAL_URL, data=params)
    response.raise_for_status()
    token_json = response.json()
    if 'token' in token_json:
        return token_json['token']
    else:
        raise Exception(f"Erro ao gerar token: {token_json}")

def dms_para_decimal(dms):
    """
    Converte coordenadas no formato DMS para decimal.
    Exemplo de entrada: "-09° 21' 51.9336\"" ou "-09° 21 51.9336"
    """
    try:
        # Normaliza o formato da coordenada
        dms = dms.replace("º", "°").replace(",", ".").replace("S", "").replace("W", "").strip()
        dms = dms.replace("''", "").replace("\"", "").replace("'", "").strip()  # Remove símbolos extras
        
        # Substitui espaços entre graus, minutos e segundos por separadores padrão
        if "°" in dms and " " in dms:
            partes = dms.split("°")
            graus = float(partes[0])
            minutos_segundos = partes[1].strip().split(" ")
            minutos = float(minutos_segundos[0]) / 60
            segundos = float(minutos_segundos[1]) / 3600
        elif "°" in dms and "'" in dms and "\"" in dms:
            # Remove os símbolos de graus, minutos e segundos
            dms = dms.replace("°", "").replace("'", "").replace("\"", "").strip()
            # Divide em partes: graus, minutos e segundos
            partes = dms.split()
            graus = float(partes[0])
            minutos = float(partes[1]) / 60
            segundos = float(partes[2]) / 3600
        elif "°" in dms and len(dms.split("°")) == 2:  # Caso simplificado como "14°2247.5"
            partes = dms.split("°")
            graus = float(partes[0])
            minutos_segundos = float(partes[1]) / 60
            minutos = int(minutos_segundos)
            segundos = (minutos_segundos - minutos) * 60 / 3600
        else:
            raise ValueError(f"Formato de coordenada inválido: {dms}")
        
        decimal = graus + minutos + segundos
        # Ajusta o sinal para coordenadas negativas (S ou W)
        if "-" in dms or "S" in dms or "W" in dms:
            decimal = -decimal
        return decimal
    except Exception as e:
        raise ValueError(f"Erro ao converter DMS para decimal: {dms} ({e})")

# Função para consulta limitada ao serviço ArcGIS (máx. 500 feições)
def consultar_servico_arcgis(service_url, token, where_clause="1=1"):
    params = {
        'where': where_clause,
        'outFields': '*',
        'f': 'json',
        'token': token,
        'resultRecordCount': 500,
        'returnGeometry': 'true',
        'geometryType': 'esriGeometryPoint'
    }

    response = requests.get(service_url, params=params)
    dados = response.json()

    if "features" in dados:
        return dados['features']
    elif "error" in dados:
        raise Exception(f"Erro da API: {dados['error'].get('message')}")
    else:
        raise Exception(f"Resposta inesperada: {dados}")

# Função para consultar ambos os serviços
def consultar_mitigacao_seca(where_clause="1=1"):
    token = gerar_token_via_portal(USERNAME, PASSWORD)
    features_servico_0 = consultar_servico_arcgis(SERVICO_0_URL, token, where_clause)
    features_servico_1 = consultar_servico_arcgis(SERVICO_1_URL, token, where_clause)
    return features_servico_0 + features_servico_1

# Streamlit Interface
st.set_page_config(page_title="Visualização GIS", layout="wide")
st.title("Consulta Mitigação da Seca - ArcGIS")

# Controle de estado para evitar reexecução desnecessária
if "features" not in st.session_state:
    st.session_state["features"] = None

if st.button("🔍 Consultar Serviços GIS"):
    with st.spinner("Consultando serviços GIS..."):
        try:
            # Consulta os serviços
            features = consultar_mitigacao_seca()
            st.session_state["features"] = features  # Armazena os dados no estado
            st.success(f"{len(features)} feições carregadas.")
        except Exception as e:
            st.error(f"Erro durante a consulta: {e}")

# Exibe os dados apenas se já foram consultados
if st.session_state["features"]:
    features = st.session_state["features"]

    # Filtra feições com geometria válida ou gera geometria a partir de atributos de longitude e latitude
    validas = []
    for f in features:
        geometry = f.get("geometry")
        attributes = f.get("attributes")
        
        # Verifica se a geometria existe e é do tipo "Point"
        if geometry and geometry.get("type") == "Point":
            validas.append(f)
        # Gera geometria manualmente a partir de atributos de longitude e latitude
        elif attributes and "longitude" in attributes and "latitude" in attributes:
            try:
                # Converte latitude e longitude para decimal
                latitude_decimal = dms_para_decimal(attributes["latitude"])
                longitude_decimal = dms_para_decimal(attributes["longitude"])
                ponto = {
                    "type": "Point",
                    "coordinates": [longitude_decimal, latitude_decimal]
                }
                validas.append({
                    "geometry": ponto,
                    "attributes": attributes
                })
            except ValueError as e:
                st.error(f"Erro ao processar feição: {e}")

    # Log para verificar as feições válidas
    st.write(f"Total de feições retornadas: {len(features)}")
    st.write(f"Total de feições válidas (com geometria 'Point' ou gerada): {len(validas)}")

    if validas:
        # Gerar GeoJSON apenas se houver feições válidas
        geojson = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": f.get("geometry", {}),
                    "properties": f.get("attributes", {})
                } for f in validas
            ]
        }

        geojson_path = "mitigacao_seca.geojson"

        if st.button("💾 Salvar como GeoJSON"):
            with open(geojson_path, "w", encoding="utf-8") as f:
                json.dump(geojson, f, ensure_ascii=False, indent=2)
            st.success("Arquivo GeoJSON salvo com sucesso.")
    else:
        st.error("Nenhuma feição válida encontrada para salvar no GeoJSON.")

    # Exportar para GDB usando arcpy
    if st.button("📁 Exportar para Geodatabase (GDB)"):
        try:
            import arcpy
            pasta_saida = os.getcwd()
            gdb_saida = os.path.join(pasta_saida, "mitigacao_seca.gdb")
            nome_fc = "mitigacao_seca"

            if not arcpy.Exists(gdb_saida):
                arcpy.CreateFileGDB_management(out_folder_path=pasta_saida, out_name="mitigacao_seca.gdb")

            fc_saida = os.path.join(gdb_saida, nome_fc)
            if arcpy.Exists(fc_saida):
                arcpy.Delete_management(fc_saida)

            if os.path.exists(geojson_path) and os.path.getsize(geojson_path) > 0:
                arcpy.conversion.JSONToFeatures(in_json_file=geojson_path, out_features=fc_saida)
                st.success(f"Feature Class '{nome_fc}' exportada para: {gdb_saida}")
            else:
                st.error("Arquivo GeoJSON está vazio ou não existe.")
        except Exception as ex:
            st.error(f"Erro ao exportar para GDB: {ex}")
