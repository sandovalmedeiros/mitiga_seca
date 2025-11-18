#!/usr/bin/env python3
"""
Aplicação para ler arquivos GeoJSON e criar GeoDataFrames
Autor: Assistente Python
"""

import geopandas as gpd
import pandas as pd
import json
import os
from pathlib import Path
import matplotlib.pyplot as plt
from typing import Optional, Dict, Any


class GeoJSONReader:
    """
    Classe para ler arquivos GeoJSON e criar GeoDataFrames
    """
    
    def __init__(self):
        self.gdf: Optional[gpd.GeoDataFrame] = None
        self.file_path: Optional[str] = None
    
    def read_geojson(self, file_path: str) -> gpd.GeoDataFrame:
        """
        Lê um arquivo GeoJSON e retorna um GeoDataFrame
        
        Args:
            file_path (str): Caminho para o arquivo GeoJSON
            
        Returns:
            gpd.GeoDataFrame: GeoDataFrame com os dados do arquivo
            
        Raises:
            FileNotFoundError: Se o arquivo não for encontrado
            ValueError: Se o arquivo não for um GeoJSON válido
        """
        try:
            # Verifica se o arquivo existe
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Arquivo não encontrado: {file_path}")
            
            # Lê o arquivo GeoJSON
            print(f"Lendo arquivo: {file_path}")
            self.gdf = gpd.read_file(file_path)
            self.file_path = file_path
            
            print(f"✅ Arquivo carregado com sucesso!")
            print(f"📊 Total de features: {len(self.gdf)}")
            print(f"🗺️ Sistema de coordenadas: {self.gdf.crs}")
            
            return self.gdf
            
        except Exception as e:
            raise ValueError(f"Erro ao ler o arquivo GeoJSON: {str(e)}")
    
    def validate_geojson(self, file_path: str) -> bool:
        """
        Valida se o arquivo é um GeoJSON válido
        
        Args:
            file_path (str): Caminho para o arquivo
            
        Returns:
            bool: True se válido, False caso contrário
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Verifica estrutura básica do GeoJSON
            if 'type' not in data:
                return False
            
            if data['type'] not in ['FeatureCollection', 'Feature']:
                return False
            
            return True
            
        except (json.JSONDecodeError, FileNotFoundError, KeyError):
            return False
    
    def get_info(self) -> Dict[str, Any]:
        """
        Retorna informações sobre o GeoDataFrame carregado
        
        Returns:
            Dict: Dicionário com informações do GeoDataFrame
        """
        if self.gdf is None:
            return {"error": "Nenhum arquivo carregado"}
        
        info = {
            "arquivo": self.file_path,
            "total_features": len(self.gdf),
            "colunas": list(self.gdf.columns),
            "tipos_geometria": list(self.gdf.geometry.geom_type.unique()),
            "sistema_coordenadas": str(self.gdf.crs),
            "bounds": self.gdf.total_bounds.tolist(),
            "colunas_nulas": self.gdf.isnull().sum().to_dict(),
            "memoria_mb": round(self.gdf.memory_usage(deep=True).sum() / 1024 / 1024, 2)
        }
        
        return info
    
    def filter_by_attribute(self, column: str, value: Any) -> gpd.GeoDataFrame:
        """
        Filtra o GeoDataFrame por um atributo específico
        
        Args:
            column (str): Nome da coluna
            value (Any): Valor para filtrar
            
        Returns:
            gpd.GeoDataFrame: GeoDataFrame filtrado
        """
        if self.gdf is None:
            raise ValueError("Nenhum arquivo carregado")
        
        if column not in self.gdf.columns:
            raise ValueError(f"Coluna '{column}' não encontrada")
        
        filtered_gdf = self.gdf[self.gdf[column] == value].copy()
        print(f"🔍 Filtro aplicado: {len(filtered_gdf)} features encontradas")
        
        return filtered_gdf
    
    def export_to_formats(self, output_dir: str = "output") -> Dict[str, str]:
        """
        Exporta o GeoDataFrame para diferentes formatos usando SIRGAS 2000 (EPSG:4674)
        
        Args:
            output_dir (str): Diretório de saída
            
        Returns:
            Dict: Caminhos dos arquivos exportados
        """
        if self.gdf is None:
            raise ValueError("Nenhum arquivo carregado")
        
        # Cria diretório se não existir
        Path(output_dir).mkdir(exist_ok=True)
        
        base_name = Path(self.file_path).stem
        exported_files = {}
        
        try:
            # Transforma para SIRGAS 2000
            gdf_sirgas = self.gdf.to_crs(epsg=4674)
            print("✅ Dados transformados para SIRGAS 2000 (EPSG:4674)")
            
            # Shapefile
            shp_path = f"{output_dir}/{base_name}.shp"
            gdf_sirgas.to_file(shp_path)
            exported_files['shapefile'] = shp_path
            
            # GeoPackage
            gpkg_path = f"{output_dir}/{base_name}.gpkg"
            gdf_sirgas.to_file(gpkg_path, driver='GPKG')
            exported_files['geopackage'] = gpkg_path
            
            # CSV (sem geometria)
            csv_path = f"{output_dir}/{base_name}.csv"
            df_no_geom = gdf_sirgas.drop('geometry', axis=1)
            df_no_geom.to_csv(csv_path, index=False)
            exported_files['csv'] = csv_path
            
            print(f"✅ Arquivos exportados para: {output_dir}")
            
        except Exception as e:
            print(f"❌ Erro na exportação: {str(e)}")
    
        return exported_files
    
    def plot_map(self, column: Optional[str] = None, figsize: tuple = (12, 8)) -> None:
        """
        Cria um mapa dos dados
        
        Args:
            column (str, optional): Coluna para colorir o mapa
            figsize (tuple): Tamanho da figura
        """
        if self.gdf is None:
            raise ValueError("Nenhum arquivo carregado")
        
        fig, ax = plt.subplots(figsize=figsize)
        
        if column and column in self.gdf.columns:
            self.gdf.plot(column=column, ax=ax, legend=True, cmap='viridis')
            ax.set_title(f'Mapa - {column}')
        else:
            self.gdf.plot(ax=ax, color='blue', alpha=0.7)
            ax.set_title('Mapa das Features')
        
        ax.set_xlabel('Longitude')
        ax.set_ylabel('Latitude')
        plt.tight_layout()
        plt.show()

def main():
    """
    Função principal para demonstrar o uso da aplicação
    """
    print("🗺️ Aplicação GeoJSON Reader - Mitigação de Seca")
    print("=" * 60)
    
    # Cria instância do leitor
    reader = GeoJSONReader()
    
    # Arquivo específico do projeto de mitigação de seca
    geojson_file = r"C:\Curso Sandeco\Projetos\mitiga_seca\src\mitiga_seca\mitigacao_seca.geojson"
    
    # Verifica se o arquivo existe
    if not os.path.exists(geojson_file):
        print(f"❌ Arquivo não encontrado: {geojson_file}")
        print("\n💡 Verificações:")
        print("1. Confirme se o caminho está correto")
        print("2. Verifique se o arquivo existe no diretório")
        print("3. Certifique-se de ter permissões de leitura")
        
        # Cria arquivo de exemplo como fallback
        print("\n📁 Criando arquivo de exemplo para demonstração...")
        sample_file = "mitigacao_seca_exemplo.geojson"
        #create_sample_geojson(sample_file)
        geojson_file = sample_file
    
    try:
        # Valida o arquivo antes de carregar
        print(f"\n🔍 Validando arquivo: {geojson_file}")
        if reader.validate_geojson(geojson_file):
            print("✅ Arquivo GeoJSON válido")
        else:
            print("❌ Arquivo GeoJSON inválido")
            return
        
        # Lê o arquivo GeoJSON
        print("\n📖 Carregando dados de mitigação de seca...")
        gdf = reader.read_geojson(geojson_file)
        
        
        # Mostra informações específicas do projeto
        print("\n📊 Informações do Dataset de Mitigação de Seca:")
        print("-" * 50)
        info = reader.get_info()
        for key, value in info.items():
            if key == "colunas":
                print(f"{key}: {', '.join(value)}")
            elif key == "bounds":
                print(f"limites_geograficos: [{value[0]:.4f}, {value[1]:.4f}, {value[2]:.4f}, {value[3]:.4f}]")
            else:
                print(f"{key}: {value}")
        
        # Mostra estrutura dos dados
        print(f"\n📋 Estrutura dos Dados ({len(gdf)} features):")
        print("-" * 50)
        print(gdf.head())
        
        # Análise específica para dados de mitigação de seca
        print("\n🔍 Análise dos Dados de Mitigação:")
        print("-" * 50)
        
        # Verifica se existem colunas relacionadas à seca
       # possible_columns = ['tipo', 'categoria', 'status', 'prioridade', 'regiao', 'municipio', 'estado']
       # available_analysis_columns = [col for col in possible_columns if col in gdf.columns]
        
       # if available_analysis_columns:
       #     for col in available_analysis_columns:
       #         unique_values = gdf[col].unique()
       #         print(f"📈 {col}: {len(unique_values)} valores únicos")
       #         if len(unique_values) <= 10:  # Mostra valores se forem poucos
       #             print(f"   Valores: {', '.join(map(str, unique_values))}")
       #         print(f"   Distribuição:")
       #         value_counts = gdf[col].value_counts()
       #         for val, count in value_counts.head().items():
       #             print(f"     {val}: {count} features")
       #         print()
        
        # Análise geométrica
       # print("🗺️ Análise Geométrica:")
       # print("-" * 30)
       # geom_types = gdf.geometry.geom_type.value_counts()
       # for geom_type, count in geom_types.items():
       #     print(f"   {geom_type}: {count} features")
        
        # Verifica sistema de coordenadas
       # if gdf.crs:
       #     print(f"   Sistema de coordenadas: {gdf.crs}")
       #     if gdf.crs.to_epsg():
       #         print(f"   EPSG: {gdf.crs.to_epsg()}")
        
        # Exemplo de filtro se houver colunas apropriadas
       # if available_analysis_columns:
       #     first_col = available_analysis_columns[0]
       #     first_value = gdf[first_col].iloc[0]
       #     print(f"\n🔍 Exemplo de Filtro - {first_col} = '{first_value}':")
       #     print("-" * 50)
       #     try:
       #         filtered_data = reader.filter_by_attribute(first_col, first_value)
       #         print(f"Total de features filtradas: {len(filtered_data)}")
       #         if len(filtered_data) > 0:
       #             display_cols = [col for col in gdf.columns if col != 'geometry'][:5]
       #             print(filtered_data[display_cols].head())
       #     except Exception as e:
       #         print(f"Erro no filtro: {e}")
        
        # Exporta para diferentes formatos
        print("\n💾 Exportando Dados de Mitigação:")
        print("-" * 50)
        try:
            output_dir = "output_mitigacao_seca"
            exported = reader.export_to_formats(output_dir)
            for format_type, path in exported.items():
                print(f"✅ {format_type}: {path}")
        except Exception as e:
            print(f"❌ Erro na exportação: {e}")
        
        # Sugestão de visualização
       # print("\n📈 Para visualizar o mapa, descomente as linhas:")
       # print("# reader.plot_map()  # Mapa simples")
       # if available_analysis_columns:
       #     print(f"# reader.plot_map('{available_analysis_columns[0]}')  # Mapa colorido por {available_analysis_columns[0]}")
        
        # Cria mapa (descomente para visualizar)
        #    reader.plot_map()
         #   if available_analysis_columns:
        #     reader.plot_map(available_analysis_columns[0])
        
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
        print("\n🔧 Possíveis soluções:")
        print("1. Verifique se o arquivo existe no caminho especificado")
        print("2. Confirme se o arquivo é um GeoJSON válido")
        print("3. Verifique as permissões de acesso ao arquivo")
        print("4. Instale as dependências: pip install geopandas pandas matplotlib")


if __name__ == "__main__":
    main()