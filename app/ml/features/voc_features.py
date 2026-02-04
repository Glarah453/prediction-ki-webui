
from padelpy import from_smiles
import pandas as pd
from pathlib import Path
import pandas as pd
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
def save_pdb(smiles, mol_id, folder=PDB_FOLDER):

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
            pdb_filename = f'{folder}/{mol_id}.pdb'
            with open(pdb_filename, 'w') as f:
                f.write(Chem.MolToPDBBlock(mol))
            print(f"Archivo PDB guardado como {pdb_filename}")
        except Exception as e:
            print(f"Error al procesar el SMILES: {smiles} - {e}")
    else:
        print(f"Error al convertir el SMILES: {smiles}")



def convert_pdb_to_mol2():
    # Carpetas
    input_folder = "/content/LigandosPDB"
    output_folder = "/content/LigandosMOL"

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



    def get_route_3D_vocs(df):

        voc_folder_mols = "/files_3D/vocs_mols"
        voc_folder_pdbs = "/files_3D/vocs_pdbs"
        voc_folder_pdbqts = "/files_3D/vocs_pdbqts"

        df['voc_mol2'] = df['id'].apply(lambda x: os.path.join(voc_folder_mols, f"{x}.mol2"))
        df['voc_pdb'] = df['id'].apply(lambda x: os.path.join(voc_folder_pdbs, f"{x}.pdb"))
        df['voc_pdbqt'] = df['id'].apply(lambda x: os.path.join(voc_folder_pdbqts, f"{x}.pdbqt"))

        return df



def get_route_voc_pdbqt(df, voc_folder="/app/files/vocs_pdbqts"):
    # Directorios donde se encuentran las proteínas y los ligandos
    # protein_folder = '/app/files/proteins_pdbqt'
    # voc_folder = '/app/files/vocs_pdbqts'

    # Obtener los nombres de archivos sin extensión para proteínas y ligandos
    # proteins = [os.path.splitext(f)[0] for f in os.listdir(protein_folder) if f.endswith('.pdbqt')]
    # ligands = [os.path.splitext(f)[0] for f in os.listdir(ligand_folder) if f.endswith('.pdbqt')]

    # Crear un DataFrame a partir de los nombres
    # data = {
    #     'proteina': proteins,
    #     'id': ligands
    # }
    #
    # # Asegúrate de que ambos tienen la misma longitud
    # min_length = min(len(proteins), len(ligands))
    # data = {
    #     'proteina': proteins[:min_length],
    #     'id': ligands[:min_length]
    # }

    # Crear el DataFrame
    # df = pd.DataFrame(df1)

    # Asignar las rutas de los archivos PDBQT
    # df['protein_pdbqt'] = df['proteina'].apply(lambda x: os.path.join(protein_folder, f"{x}.pdbqt"))
    df['voc_pdbqt'] = df['id'].apply(lambda x: os.path.join(voc_folder, f"{x}.pdbqt"))

    # Mover la columna 'Binding_Affinity' al final del DataFrame
    # cols = list(df.columns)
    # cols.remove('Binding_Affinity')
    # df = df[cols + ['Binding_Affinity']]

    # Mostrar el DataFrame con la columna movida

    # Datos unicos en la columna
    # unique_protein_pdbqt_values = df['protein_pdbqt'].nunique()
    # unique_ligand_pdbqt_values = df['ligand_pdbqt'].nunique()
    #
    # # Imprimir los resultados
    # print(f"Hay {unique_protein_pdbqt_values} valores únicos en la columna 'protein_pdbqt'. y {unique_ligand_pdbqt_values} valores unicos en la columna 'ligand_pdbqt'")
    return df




# if __name__ == "__main__":
#     # main()
#     # Iterar sobre las filas del DataFrame
#     for index, row in df.iterrows():
#         save_pdb(row['Smiles'], row['id'], PDB_FOLDER)
