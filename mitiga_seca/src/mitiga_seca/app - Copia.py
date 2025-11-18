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

# Função para consulta limitada ao serviço ArcGIS (máx. 500 feições)
def consultar_mitigacao_seca(where_clause="1=1"):
    token = gerar_token_via_portal(USERNAME, PASSWORD)
    layer_url = "https://map.geo.sei.ba.gov.br/arcgis/rest/services/servicos_seca/Mitigacao_Seca/FeatureServer/0/query"
    
    params = {
        'where': where_clause,
        'outFields': '*',
        'f': 'json',
        'token': token,
        'resultRecordCount': 500,
        'returnGeometry': 'true',
        'geometryType': 'esriGeometryPoint'
    }

    response = requests.get(layer_url, params=params)
    dados = response.json()

    if "features" in dados:
        return dados['features']
    elif "error" in dados:
        raise Exception(f"Erro da API: {dados['error'].get('message')}")
    else:
        raise Exception(f"Resposta inesperada: {dados}")

# Streamlit Interface
st.set_page_config(page_title="Visualização GIS", layout="wide")
st.title("Consulta Mitigação da Seca - ArcGIS")

with st.spinner("Consultando serviço GIS..."):
    try:
        features = consultar_mitigacao_seca()
        validas = [f for f in features if f.get("geometry")]
        st.success(f"{len(features)} feições carregadas. {len(validas)} com geometria válida.")

        # Visualização simplificada
        atributos = [f['attributes'] for f in validas]
        st.subheader("Atributos das feições com geometria")
        st.dataframe(atributos[:10])

        # Opção para salvar como GeoJSON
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

                arcpy.conversion.JSONToFeatures(in_json_file=geojson_path, out_features=fc_saida)
                st.success(f"Feature Class '{nome_fc}' exportada para: {gdb_saida}")

            except Exception as ex:
                st.error(f"Erro ao exportar para GDB: {ex}")

    except Exception as e:
        st.error(f"Erro durante a consulta: {e}")
