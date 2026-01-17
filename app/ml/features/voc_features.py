
from padelpy import from_smiles
import pandas as pd
from pathlib import Path


# PADEL_JAR = Path("app/ml/features/padel_descriptor/PaDEL-Descriptor.jar")


def generate_voc_features(smile: str) -> dict:
# def generate_voc_features(smile: str):
    """
    Genera descriptores PaDEL y retorna dict limpio
    """
    # df = from_smiles(smile, fingerprints=False, descriptors=True)

    # if not PADEL_JAR.exists():
    #     raise FileNotFoundError(
    #         f"No se encontró PaDEL-Descriptor.jar en {PADEL_JAR.resolve()}"
    #     )

    try:
        descriptors = from_smiles(
            smile,
            fingerprints=False,
            descriptors=True,
            # timeout=600,
            # padel_path=str(PADEL_JAR)
        )
        
        # print(descriptors.)

        return descriptors

    except Exception as e:
        raise RuntimeError(
            f"Error al calcular descriptores para el SMILES: {e}"
        )


def calculate_descriptors_for_smiles(smiles_list):
    # Diccionario para almacenar los resultados
    descriptors_list = []

    # Iterar sobre cada SMILES en la lista
    for smile in smiles_list:
        try:
            # Calcular los descriptores usando Padelpy
            descriptors = from_smiles(
                    smile, 
                    descriptors=True, 
                    fingerprints=False, 
                    # jar_path=str(PADEL_JAR)
            )
            #descriptors["SMILES"] = smile  # Añadir el SMILES al diccionario de descriptores
            descriptors_list.append(descriptors)
        except Exception as e:
            print(f"Error al calcular descriptores para SMILES {smile}: {e}")
            continue

    # Convertir la lista de descriptores a un DataFrame de pandas
    df = pd.DataFrame(descriptors_list)

    return df
