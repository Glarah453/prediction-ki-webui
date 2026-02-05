
from padelpy import from_smiles
import pandas as pd
from pathlib import Path
import pandas as pd
from meeko import MoleculePreparation
from rdkit import Chem
from rdkit.Chem import AllChem
import subprocess
import os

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


# df4 = df1
# df = df4
# pdb_folder = '/content/LigandosPDB'
PDB_FOLDER = "/app/files/vocs_pdbs"

# Crear la carpeta de salida si no existe
# if not os.path.exists(pdb_folder):
#     os.makedirs(pdb_folder)

# Función para guardar PDB a partir de SMILES
def convert_smile_to_pdb(smiles, voc_id, folder=PDB_FOLDER):

    if not os.path.exists(folder):
        os.makedirs(folder)

    mol = Chem.MolFromSmiles(smiles)
    if mol is not None:
        # Verificar cuántos fragmentos tiene la molécula (sales u otros)
        frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)

        # Si hay más de un fragmento, nos quedamos con el más grande
        if len(frags) > 0:
            mol = max(frags, key=lambda frag: frag.GetNumAtoms())

        try:
            # Kekuliza, verifica las valencias, establece la aromaticidad, conjugación e hibridación
            Chem.SanitizeMol(mol)

            # Añadir hidrógenos
            mol = Chem.AddHs(mol)

            # Embebe la molécula en 2D
            AllChem.EmbedMolecule(mol)
            AllChem.UFFOptimizeMolecule(mol)

            # Guardar la molécula como archivo PDB
            pdb_filename = f'{folder}/{voc_id}.pdb'
            with open(pdb_filename, 'w') as f:
                f.write(Chem.MolToPDBBlock(mol))
            print(f"Archivo PDB guardado como {pdb_filename}")
        except Exception as e:
            print(f"Error al procesar el SMILES: {smiles} - {e}")
    else:
        print(f"Error al convertir el SMILES: {smiles}")



def convert_pdb_to_mol2():
    # Carpetas
    input_folder = "/files_3D/voc_pdbs"
    output_folder = "/files_3D/vocs_mols"

    # Crear carpeta de salida si no existe
    os.makedirs(output_folder, exist_ok=True)

    # Procesar cada archivo PDB en la carpeta
    for filename in os.listdir(input_folder):
        if filename.lower().endswith(".pdb"):
            input_path = os.path.join(input_folder, filename)
            output_name = filename.replace(".pdb", ".mol2")
            output_path = os.path.join(output_folder, output_name)

            # Comando obabel para convertir
            cmd = [
                "/app/ml/features/OpenBabel/bin/obabel",
                input_path,        # archivo PDB de entrada
                "-O", output_path, # archivo MOL2 de salida
                "-h"               # forzar agregar hidrógenos
            ]

            # Ejecutar proceso
            try:
                subprocess.run(cmd, check=True)
                print(f"✅ Convertido: {filename} → {output_name}")
            except subprocess.CalledProcessError as e:
                print(f"❌ Error convirtiendo {filename}: {e}")



def clean_and_minimize_pdb(pdb_path):
    """
    Limpia el PDB, agrega H y minimiza con RDKit.
    Devuelve un RDKit Mol o None si falla.
    """
    try:
        # Cargar como RDKit Mol
        mol = Chem.MolFromPDBFile(pdb_path, removeHs=False, sanitize=False)
        if mol is None:
            return None

        # Intentar sanitizar
        try:
            Chem.SanitizeMol(mol)
        except:
            pass  # si falla igual podemos intentar continuar

        # Agregar hidrógenos
        mol = Chem.AddHs(mol)

        # Minimización con UFF
        try:
            AllChem.UFFOptimizeMolecule(mol, maxIters=200)
        except:
            pass  # si falla seguimos igual

        return mol

    except Exception as e:
        print(f"   ⚠️ Error limpiando/minimizando: {e}")
        return None



def convert_pdb_to_pdbqt():
    input_folder = "/files_3D/voc_pdbs"
    output_folder = "/files_3D/voc_pdbqts"

    # Crear carpeta de salida
    os.makedirs(output_folder, exist_ok=True)

    success = 0
    failed = 0


    for filename in os.listdir(input_folder):
        if filename.lower().endswith(".pdb"):
            pdb_path = os.path.join(input_folder, filename)
            pdbqt_path = os.path.join(output_folder, filename.replace(".pdb", ".pdbqt"))

            try:
                print(f"\nProcesando {filename}...")

                # Preprocesamiento avanzado
                mol = clean_and_minimize_pdb(pdb_path)
                if mol is None:
                    raise ValueError("El PDB no pudo ser convertido en una molécula válida.")

                # Preparación para Meeko
                prep = MoleculePreparation()
                prep.prepare(mol)

                # Exportación a formato PDBQT
                pdbqt_string = prep.write_pdbqt_string()

                with open(pdbqt_path, "w") as f:
                    f.write(pdbqt_string)

                print(f"   ✔ Archivo convertido y optimizado → {pdbqt_path}")
                success += 1

            except Exception as e:
                print(f"   ❌ Error con {filename}: {e}")
                failed += 1

    # Resumen final
    print("\n=== RESUMEN ===")
    print(f"Archivos convertidos correctamente: {success}")
    print(f"Archivos con error: {failed}")
    print(f"PDBQT generados en: {output_folder}")






def get_route_3D_vocs(df):

    voc_folder_mols = "/files_3D/vocs_mols"
    voc_folder_pdbs = "/files_3D/vocs_pdbs"
    voc_folder_pdbqts = "/files_3D/vocs_pdbqts"

    df['voc_mol2'] = df['id'].apply(lambda x: os.path.join(voc_folder_mols, f"{x}.mol2"))
    df['voc_pdb'] = df['id'].apply(lambda x: os.path.join(voc_folder_pdbs, f"{x}.pdb"))
    df['voc_pdbqt'] = df['id'].apply(lambda x: os.path.join(voc_folder_pdbqts, f"{x}.pdbqt"))

    return df






# if __name__ == "__main__":
#     # main()
#     # Iterar sobre las filas del DataFrame
#     for index, row in df.iterrows():
#         save_pdb(row['Smiles'], row['id'], PDB_FOLDER)
