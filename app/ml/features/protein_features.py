
from propy import PyPro
import pandas as pd
from Bio.PDB import PDBParser, PDBIO
from openbabel import openbabel
from app.ml.features.esm_pipeline import ProteinPipeline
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


def convert_sequence_to_pdb(sequence, name, output_dir):
    # === 3. Ejecutar predicciones con el pipeline ===

    pipeline = ProteinPipeline(use_api=True)

    # resultados = pipeline.predict_multiple(
    #     sequences_dict=sequences_dict,
    #     output_dir=output_dir
    # )
    #
    pdb_file = pipeline.predict(sequence, "test.pdb")

    print("\n🧬 Predicciones finalizadas.")
    print(f"Archivos PDB guardados en: {output_dir}")


def convert_pdb_to_pdbqt():
    input_folder = "/files_3D/obp_pdb"
    output_folder = "/files_3D/obp_pdbqt"
    os.makedirs(output_folder, exist_ok=True)

    parser = PDBParser(QUIET=True)

    for file in os.listdir(input_folder):
        if file.endswith(".pdb"):
            structure = parser.get_structure("prot", os.path.join(input_folder, file))

            # Eliminar agua
            for model in structure:
                for chain in model:
                    for residue in list(chain):
                        if residue.get_resname().strip() == "HOH":
                            chain.detach_child(residue.id)

            # Guardar PDB limpio
            clean_pdb = os.path.join(output_folder, file.replace(".pdb", "_clean.pdb"))
            io = PDBIO()
            io.set_structure(structure)
            io.save(clean_pdb)

            # Convertir a pdbqt
            obConversion = openbabel.OBConversion()
            obConversion.SetInAndOutFormats("pdb", "pdbqt")
            mol = openbabel.OBMol()
            obConversion.ReadFile(mol, clean_pdb)

            pdbqt_path = clean_pdb.replace("_clean.pdb", ".pdbqt")
            obConversion.WriteFile(mol, pdbqt_path)

            print("✔", pdbqt_path)



def delete_pdb_clean():
    
    directory = "/files_3D/protein_pdbqt"

    deleted_count = 0
    for filename in os.listdir(directory):
        if "clean" in filename.lower():
            file_path = os.path.join(directory, filename)
            try:
                os.remove(file_path)
                print(f"🗑️ Eliminado: {filename}")
                deleted_count += 1
            except OSError as e:
                print(f"❌ Error al eliminar {filename}: {e}")

    print(f"\nTotal de archivos eliminados: {deleted_count}")

# Optionally, recount remaining files
    remaining_files = [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]
    print(f"Total de archivos restantes en '{directory}': {len(remaining_files)}")







def get_route_3D_obps(df):

    obp_folder_pdbs = "/files_3D/proteins_pdbs"
    obp_folder_pdbqts = "/files_3D/proteins_pdbqts"

    df['obp_pdb'] = df['id'].apply(lambda x: os.path.join(obp_folder_pdbs, f"{x}.pdb"))
    df['obp_pdbqt'] = df['id'].apply(lambda x: os.path.join(obp_folder_pdbqts, f"{x}.pdbqt"))

    return df



