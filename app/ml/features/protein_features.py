
from propy import PyPro
import pandas as pd

import os

def generate_protein_features(sequence: str) -> dict:
    """
    Genera descriptores proteicos con PyPro
    """
    try:
        des_object = PyPro.GetProDes(sequence)
        features = des_object.GetALL()

        # descriptors_dict.append(descriptors)
        #descriptors_dict["Descriptors"].append(descriptors)
        #descriptors_dict["Protein_Sequence"].append(sequence)
    except Exception as e:
        # print(f"Error al calcular descriptores para secuencia {sequence}: {e}")
        # continue
        raise ValueError(
            f"Error al calcular descriptores para la secuencia: {e}"
        )


    # df = pd.DataFrame(features)
        
    # return df.iloc[0].to_dict()

    # return df
    return features




def calculate_sequence_descriptors(sequence_list):
    # Diccionario para almacenar los descriptores de secuencias
    # descriptors_dict = {
    #     "Protein_Sequence": [],
    #     "Descriptors": []
    # }

    descriptors_dict = []

    for sequence in sequence_list:
        try:
            des_object = PyPro.GetProDes(sequence)
            descriptors = des_object.GetALL()

            descriptors_dict.append(descriptors)
            #descriptors_dict["Descriptors"].append(descriptors)
            #descriptors_dict["Protein_Sequence"].append(sequence)
        except Exception as e:
            print(f"Error al calcular descriptores para secuencia {sequence}: {e}")
            continue

    df = pd.DataFrame(descriptors_dict)

    return df










def get_route_3D_obps(df):

    obp_folder_pdbs = "/files_3D/proteins_pdbs"
    obp_folder_pdbqts = "/files_3D/proteins_pdbqts"

    df['obp_pdb'] = df['id'].apply(lambda x: os.path.join(obp_folder_pdbs, f"{x}.pdb"))
    df['obp_pdbqt'] = df['id'].apply(lambda x: os.path.join(obp_folder_pdbqts, f"{x}.pdbqt"))

    return df



def get_route_obp_pdbqt(df, voc_folder):
    # Directorios donde se encuentran las proteínas y los ligandos
    protein_folder = '/files_3D/proteins_pdbqt'
    ligand_folder = '/files_3D/LigandosPDBQT'

    # Obtener los nombres de archivos sin extensión para proteínas y ligandos
    proteins = [os.path.splitext(f)[0] for f in os.listdir(protein_folder) if f.endswith('.pdbqt')]
    ligands = [os.path.splitext(f)[0] for f in os.listdir(ligand_folder) if f.endswith('.pdbqt')]

    # Crear un DataFrame a partir de los nombres
    data = {
        'proteina': proteins,
        'id': ligands
    }

    # Asegúrate de que ambos tienen la misma longitud
    min_length = min(len(proteins), len(ligands))
    data = {
        'proteina': proteins[:min_length],
        'id': ligands[:min_length]
    }

    # Crear el DataFrame
    df = pd.DataFrame(df1)

    # Asignar las rutas de los archivos PDBQT
    df['protein_pdbqt'] = df['proteina'].apply(lambda x: os.path.join(protein_folder, f"{x}.pdbqt"))
    df['ligand_pdbqt'] = df['id'].apply(lambda x: os.path.join(ligand_folder, f"{x}.pdbqt"))

    # Mover la columna 'Binding_Affinity' al final del DataFrame
    cols = list(df.columns)
    cols.remove('Binding_Affinity')
    df = df[cols + ['Binding_Affinity']]

    # Mostrar el DataFrame con la columna movida

    # Datos unicos en la columna
    unique_protein_pdbqt_values = df['protein_pdbqt'].nunique()
    unique_ligand_pdbqt_values = df['ligand_pdbqt'].nunique()

    # Imprimir los resultados
    print(f"Hay {unique_protein_pdbqt_values} valores únicos en la columna 'protein_pdbqt'. y {unique_ligand_pdbqt_values} valores unicos en la columna 'ligand_pdbqt'")
