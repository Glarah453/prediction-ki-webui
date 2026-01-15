
from padelpy import from_smiles
import pandas as pd


def generate_voc_features(smile: str) -> dict:
    """
    Genera descriptores PaDEL y retorna dict limpio
    """
    # df = from_smiles(smile, fingerprints=False, descriptors=True)

    try:
            # Calcular los descriptores usando Padelpy
        df = from_smiles(smile, fingerprints=False, descriptors=True)
        #descriptors["SMILES"] = smile  # Añadir el SMILES al diccionario de descriptores
    except Exception as e:
        print(f"Error al calcular descriptores para SMILES {smile}: {e}")
        continue

    # eliminar columnas con 0 (opcional, si ya lo definiste así)
    # df = df.loc[:, (df != 0).any(axis=0)]

    # df = pd.DataFrame(descriptors_list)

    return df.iloc[0].to_dict()
    # return df


def calculate_descriptors_for_smiles(smiles_list):
    # Diccionario para almacenar los resultados
    descriptors_list = []

    # Iterar sobre cada SMILES en la lista
    for smile in smiles_list:
        try:
            # Calcular los descriptores usando Padelpy
            descriptors = from_smiles(smile, descriptors=True, fingerprints=False)
            #descriptors["SMILES"] = smile  # Añadir el SMILES al diccionario de descriptores
            descriptors_list.append(descriptors)
        except Exception as e:
            print(f"Error al calcular descriptores para SMILES {smile}: {e}")
            continue

    # Convertir la lista de descriptores a un DataFrame de pandas
    df = pd.DataFrame(descriptors_list)

    return df
