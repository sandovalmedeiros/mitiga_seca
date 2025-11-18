import arcpy
import os
import json

# Caminhos de entrada e saída
pasta_saida = os.getcwd()
geojson_entrada = os.path.join(pasta_saida, "mitigacao_seca.geojson")
gdb_saida = os.path.join(pasta_saida, "mitigacao_seca.gdb")
nome_fc = "mitigacao_seca"

# Verifica se o arquivo GeoJSON existe
if not os.path.exists(geojson_entrada):
    raise FileNotFoundError(f"Arquivo GeoJSON não encontrado: {geojson_entrada}")

# Cria a GDB se não existir
if not arcpy.Exists(gdb_saida):
    arcpy.CreateFileGDB_management(out_folder_path=pasta_saida, out_name="mitigacao_seca.gdb")
    print("GDB criada com sucesso.")

# Remove FC existente se necessário
fc_saida = os.path.join(gdb_saida, nome_fc)
if arcpy.Exists(fc_saida):
    arcpy.Delete_management(fc_saida)

# Converte o GeoJSON para Feature Class dentro da GDB
arcpy.conversion.JSONToFeatures(in_json_file=geojson_entrada, out_features=fc_saida)
print(f"Feature Class '{nome_fc}' criada com sucesso em: {gdb_saida}")
