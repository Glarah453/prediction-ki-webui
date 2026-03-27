
from mgltools_lite import prepare_ligand, prepare_receptor
from mgltools_lite.prepare_receptor import prepare_receptor
from propy import PyPro
import pandas as pd
from Bio.PDB import PDBParser, PDBIO
from openbabel import openbabel
from app.ml.features.esm_pipeline import ProteinPipeline
import os
from pathlib import Path
import subprocess
import time
import io
import gc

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

BASE_DIR = Path.cwd()

# PDB_FOLDER_PROTEINS = "/files_3D/proteins_pdbs"
# PDBQT_FOLDER_PROTEINS = "/files_3D/proteins_pdbqts"

PDB_FOLDER_PROTEINS = BASE_DIR / "files_3D" / "proteins_pdbs"
PDBQT_FOLDER_PROTEINS = BASE_DIR / "files_3D" / "proteins_pdbqts"

# Asegurar que existan
PDB_FOLDER_PROTEINS.mkdir(parents=True, exist_ok=True)
PDBQT_FOLDER_PROTEINS.mkdir(parents=True, exist_ok=True)



def convert_sequence_to_pdb(sequence, name, output_dir=PDB_FOLDER_PROTEINS):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    safe_name = name.replace(" ", "_")
    filename = f"{safe_name}.pdb"
    
    # Ruta completa para la escritura física
    full_pdb_path = output_dir / filename
    
    pipeline = ProteinPipeline(use_api=True)
    
    # El pipeline recibe la ruta completa (string)
    pdb_result = pipeline.predict(sequence, str(full_pdb_path))
    
    if full_pdb_path.exists():
        print(f"🧬 PDB generado y verificado en: {full_pdb_path}")
        # Retornamos la ruta RELATIVA para la DB
        return str(full_pdb_path.relative_to(BASE_DIR))
    else:
        if pdb_result and os.path.exists(pdb_result):
            return str(Path(pdb_result).relative_to(BASE_DIR))
        print(f"❌ Error: El archivo PDB no se encontró en {full_pdb_path}")
        return None




def convert_protein_to_pdbqt(input_pdb_path, output_folder=PDBQT_FOLDER_PROTEINS):
    # Reconstrucción de la ruta de entrada
    input_path = BASE_DIR / input_pdb_path
    
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)
    
    if not input_path.exists():
        print(f"❌ Error: No existe el PDB de entrada en {input_path}")
        return None

    filename = input_path.name
    # parser = PDBParser(QUIET=True)
    
    try:
        # structure = parser.get_structure("prot", str(input_path))
        # for model in structure:
        #     for chain in model:
        #         for residue in list(chain):
        #             if residue.get_resname().strip() == "HOH":
        #                 chain.detach_child(residue.id)
        #
        # # Ruta temporal completa
        # clean_pdb_path = output_folder / filename.replace(".pdb", "_clean.pdb")
        #
        # # Guardar PDB limpio
        # io = PDBIO()
        # io.set_structure(structure)
        # io.save(str(clean_pdb_path))
        #
        # # FIX PARA WINDOWS: Forzar limpieza de IO antes de seguir
        # del io
        #
        # # Conversión con OpenBabel
        # obConversion = openbabel.OBConversion()
        # obConversion.SetInAndOutFormats("pdb", "pdbqt")
        # mol = openbabel.OBMol()
        #
        # success = obConversion.ReadFile(mol, str(clean_pdb_path))
        # if not success:
        #     raise Exception("OpenBabel no pudo leer el PDB temporal.")

        full_pdbqt_path = output_folder / filename.replace(".pdb", ".pdbqt")
        # obConversion.WriteFile(mol, str(full_pdbqt_path))

        # # Intento de eliminación del temporal
        # if clean_pdb_path.exists():
        #     # Pequeña pausa para asegurar que OpenBabel soltó el archivo
        #     mol.Clear()
        #     del mol
        #     del obConversion
        #     time.sleep(0.2) 
        #     try:
        #         os.remove(clean_pdb_path)
        #         print(f"✅ Temporal {clean_pdb_path.name} eliminado.")
        #     except Exception as e:
        #         print(f"⚠️ No se pudo borrar el temporal (está en uso): {e}")

        prepare_receptor(input_path, full_pdbqt_path)  

        with open(full_pdbqt_path, "w") as f:
            f.write(pdbqt_string)

        # Retornar ruta relativa para la DB
        return str(full_pdbqt_path.relative_to(BASE_DIR))

    except Exception as e:
        print(f"❌ Error en conversión de proteína {filename}: {e}")
        return None





#
# def convert_protein_to_pdbqt(input_pdb_path, output_folder=PDBQT_FOLDER_PROTEINS):
#     # Reconstrucción de la ruta de entrada
#     input_path = BASE_DIR / input_pdb_path
#
#     output_folder = Path(output_folder)
#     output_folder.mkdir(parents=True, exist_ok=True)
#
#     if not input_path.exists():
#         print(f"❌ Error: No existe el PDB de entrada en {input_path}")
#         return None
#
#     filename = input_path.name
#     parser = PDBParser(QUIET=True)
#
#     try:
#         structure = parser.get_structure("prot", str(input_path))
#         for model in structure:
#             for chain in model:
#                 for residue in list(chain):
#                     if residue.get_resname().strip() == "HOH":
#                         chain.detach_child(residue.id)
#
#         # Ruta temporal completa
#         clean_pdb_path = output_folder / filename.replace(".pdb", "_clean.pdb")
#
#         # Guardar PDB limpio
#         io = PDBIO()
#         io.set_structure(structure)
#         io.save(str(clean_pdb_path))
#
#         # FIX PARA WINDOWS: Forzar limpieza de IO antes de seguir
#         del io
#
#         # Conversión con OpenBabel
#         obConversion = openbabel.OBConversion()
#         obConversion.SetInAndOutFormats("pdb", "pdbqt")
#         mol = openbabel.OBMol()
#
#         success = obConversion.ReadFile(mol, str(clean_pdb_path))
#         if not success:
#             raise Exception("OpenBabel no pudo leer el PDB temporal.")
#
#         full_pdbqt_path = output_folder / filename.replace(".pdb", ".pdbqt")
#         obConversion.WriteFile(mol, str(full_pdbqt_path))
#
#         # Intento de eliminación del temporal
#         if clean_pdb_path.exists():
#             # Pequeña pausa para asegurar que OpenBabel soltó el archivo
#             mol.Clear()
#             del mol
#             del obConversion
#             time.sleep(0.2) 
#             try:
#                 os.remove(clean_pdb_path)
#                 print(f"✅ Temporal {clean_pdb_path.name} eliminado.")
#             except Exception as e:
#                 print(f"⚠️ No se pudo borrar el temporal (está en uso): {e}")
#
#         # Retornar ruta relativa para la DB
#         return str(full_pdbqt_path.relative_to(BASE_DIR))
#
#     except Exception as e:
#         print(f"❌ Error en conversión de proteína {filename}: {e}")
#         return None

def delete_pdb_clean():
    # Usamos la ruta del proyecto: C:\Users\admin\Documents\14_PROYECTO_PREDICCION_KI_WEBUI\files_3D\proteins_pdbqts
    directory = PDBQT_FOLDER_PROTEINS 
    
    # 1. Forzamos a Python a liberar objetos huérfanos que puedan tener el archivo abierto
    gc.collect()
    time.sleep(1) # Un segundo de respiro para el sistema de archivos de Windows

    print(f"\n🧹 Limpiando temporales en: {directory}")
    deleted_count = 0

    if not directory.exists():
        return

    for file_path in directory.iterdir():
        if file_path.is_file() and "clean" in file_path.name.lower():
            # Intentamos borrar hasta 3 veces si falla por estar "en uso"
            for intento in range(3):
                try:
                    file_path.unlink()
                    print(f"🗑️ Eliminado con éxito: {file_path.name}")
                    deleted_count += 1
                    break 
                except PermissionError:
                    if intento < 2:
                        time.sleep(0.5) # Esperar un poco antes de reintentar
                    else:
                        print(f"❌ Imposible borrar {file_path.name}: Sigue bloqueado por Windows.")

    print(f"Total eliminados: {deleted_count}")




def get_route_3D_obps(df):

    obp_folder_pdbs = "/files_3D/proteins_pdbs"
    obp_folder_pdbqts = "/files_3D/proteins_pdbqts"

    df['obp_pdb'] = df['id'].apply(lambda x: os.path.join(obp_folder_pdbs, f"{x}.pdb"))
    df['obp_pdbqt'] = df['id'].apply(lambda x: os.path.join(obp_folder_pdbqts, f"{x}.pdbqt"))

    return df



