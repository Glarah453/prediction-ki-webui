
from propy import PyPro
import pandas as pd


def generate_protein_features(sequence: str) -> dict:
    """
    Genera descriptores proteicos con PyPro
    """
    # protein = PyPro()
    # protein.ReadProteinSequence(sequence)
    #
    # features = {}
    #
    # features.update(protein.GetAAComp())
    # features.update(protein.GetDPComp())
    # features.update(protein.GetTPComp())
    # features.update(protein.GetMoreauBrotoAuto())
    # features.update(protein.GetGearyAuto())
    # features.update(protein.GetMoranAuto())
    #
    # # elimina valores cero si quieres
    # features = {k: v for k, v in features.items() if v != 0}

    try:
        des_object = PyPro.GetProDes(sequence)
        features = des_object.GetALL()

        # descriptors_dict.append(descriptors)
        #descriptors_dict["Descriptors"].append(descriptors)
        #descriptors_dict["Protein_Sequence"].append(sequence)
    except Exception as e:
        print(f"Error al calcular descriptores para secuencia {sequence}: {e}")
        continue


    df = pd.DataFrame(features)
        
    return df.iloc[0].to_dict()

    # return df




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
