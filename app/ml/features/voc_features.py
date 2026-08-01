
from mgltools_lite import prepare_ligand, prepare_receptor
from mgltools_lite.prepare_ligand import prepare_ligand
from padelpy import from_smiles
import pandas as pd
from pathlib import Path
import pandas as pd
from meeko import MoleculePreparation
from openbabel import openbabel
from rdkit import Chem
from mordred import Calculator, descriptors
from rdkit.Chem import AllChem
import subprocess
from pathlib import Path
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



def generate_voc_features_mordred(smile: str) -> dict:
    """
    Genera descriptores Mordred a partir de un SMILES y retorna un dict limpio.
    Optimizado para la plataforma de predicción de Ki.
    """
    try:
        # 1. Convertir SMILES a objeto Mol de RDKit
        mol = Chem.MolFromSmiles(smile)
        if mol is None:
            raise ValueError(f"SMILES inválido: {smile}")

        # 2. Inicializar el calculador (usamos todos los descriptores 2D)
        # Ignoramos los 3D por ahora debido a los problemas de transformación pdb/pdbqt
        calc = Calculator(descriptors, ignore_3D=True)

        # 3. Calcular descriptores
        result = calc(mol)

        # 4. Convertir a diccionario y limpiar valores no numéricos
        # Mordred a veces devuelve objetos de error si un descriptor falla; 
        # esto los convierte a NaN para que Pandas/XGBoost no fallen.
        results_dict = result.asdict()
        
        # Limpieza: Convertir errores de Mordred a None/NaN
        cleaned_dict = {
            k: (float(v) if not isinstance(v, Exception) and v is not None else None) 
            for k, v in results_dict.items()
        }

        return cleaned_dict

    except Exception as e:
        raise RuntimeError(
            f"Error al calcular descriptores Mordred para {smile}: {e}"
        )



# df4 = df1
# df = df4
BASE_DIR = Path.cwd()
# pdb_folder = '/content/LigandosPDB'
# PDB_FOLDER = "/files_3D/vocs_pdbs"
# PDB_FOLDER_VOCS = "/files_3D/vocs_pdbs"
# MOL2_FOLDER_VOCS = "/files_3D/vocs_mols"
# PDBQT_FOLDER_VOCS = "/files_3D/vocs_pdbqts"

PDB_FOLDER_VOCS = BASE_DIR / "files_3D" / "vocs_pdbs"
MOL2_FOLDER_VOCS = BASE_DIR / "files_3D" / "vocs_mols"
PDBQT_FOLDER_VOCS = BASE_DIR / "files_3D" / "vocs_pdbqts"

# Crear la carpeta de salida si no existe
# if not os.path.exists(pdb_folder):
#     os.makedirs(pdb_folder)
PDB_FOLDER_VOCS.mkdir(parents=True, exist_ok=True)
MOL2_FOLDER_VOCS.mkdir(parents=True, exist_ok=True)
PDBQT_FOLDER_VOCS.mkdir(parents=True, exist_ok=True)

# Función para guardar PDB a partir de SMILES
def convert_smile_to_pdb(smiles, voc_id, folder=PDB_FOLDER_VOCS):
    # Aseguramos que 'folder' sea un objeto Path
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    
    # Construcción de la ruta completa
    pdb_path = folder / f"{voc_id}.pdb"

    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None

    frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
    if len(frags) > 0:
        mol = max(frags, key=lambda frag: frag.GetNumAtoms())

    try:
        Chem.SanitizeMol(mol)
        mol = Chem.AddHs(mol)
        AllChem.EmbedMolecule(mol, randomSeed=42)
        AllChem.UFFOptimizeMolecule(mol)

        # Escribimos el archivo
        with open(pdb_path, 'w') as f:
            f.write(Chem.MolToPDBBlock(mol))
        
        # Esto devuelve: files_3D\vocs_pdbs\255.pdb
        # relative_path = pdb_path.relative_to(BASE_DIR)
        print(f"✅ PDB creado en: {pdb_path}")
        return str(pdb_path.relative_to(BASE_DIR))
        # return str(pdb_path) # Retornamos como string para compatibilidad
    except Exception as e:
        print(f"❌ Error PDB id {voc_id}: {e}")
        return None



def convert_pdb_to_mol2(input_pdb_path, voc_id, output_folder=MOL2_FOLDER_VOCS):
    input_path = BASE_DIR / input_pdb_path
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)
    full_mol2_path = output_folder / f"{voc_id}.mol2"
    # obabel_exe = BASE_DIR / "app" / "ml" / "features" / "OpenBabel" / "bin" / "obabel.exe"
    import shutil
    obabel_exe = shutil.which("obabel") or BASE_DIR / "app" / "ml" / "features" / "OpenBabel" / "bin" / "obabel.exe"
    
    if not input_path.exists():
        print(f"❌ ERROR: No existe el input en: {input_path}")
        return None

    cmd = [str(obabel_exe), str(input_path), "-O", str(full_mol2_path), "-h"]

    try:
        # Redirigimos stderr a os.devnull para silenciar las advertencias de OpenBabel
        with open(os.devnull, 'w') as devnull:
            subprocess.run(
                cmd, 
                check=True, 
                stdout=devnull, # También silenciamos la salida estándar si quieres
                stderr=devnull, # ESTO quita los mensajes de "WARNING" de la consola
                shell=True
            )
        
        print(f"✅ ÉXITO: MOL2 creado en {full_mol2_path}")
        return str(full_mol2_path.relative_to(BASE_DIR))
    except Exception as e:
        print(f"❌ FALLO SUBPROCESS (obabel): {e}")
        return None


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



# def convert_pdb_to_pdbqt(input_pdb_path, voc_id, output_folder=PDBQT_FOLDER_VOCS):
#     # --- RECONSTRUCCIÓN DE RUTA INPUT ---
#     input_path = BASE_DIR / input_pdb_path
#
#     output_folder = Path(output_folder)
#     output_folder.mkdir(parents=True, exist_ok=True)
#     full_pdbqt_path = output_folder / f"{voc_id}.pdbqt"
#
#     if not input_path.exists():
#         print(f"❌ ERROR: El archivo PDB de entrada no existe: {input_path}")
#         return None
#
#     try:
#         # Pasamos la ruta COMPLETA a la función de limpieza
#         mol = clean_and_minimize_pdb(input_path)
#         if mol is None:
#             return None
#
#         prep = MoleculePreparation()
#         prep.prepare(mol)
#         pdbqt_string = prep.write_pdbqt_string()
#
#         with open(full_pdbqt_path, "w") as f:
#             f.write(pdbqt_string)
#
#         print(f"✅ PDBQT creado en: {full_pdbqt_path}")
#         return str(full_pdbqt_path.relative_to(BASE_DIR))
#     except Exception as e:
#         print(f"❌ Error PDBQT id {voc_id}: {e}")
#         return None
#

# def convert_pdb_to_pdbqt(input_pdb_path, voc_id, output_folder=PDBQT_FOLDER_VOCS):
#     print("🔴🔴🔴 ENTRANDO A convert_pdb_to_pdbqt 🔴🔴🔴")  # ← primera línea
#     # --- RECONSTRUCCIÓN DE RUTA INPUT ---
#     input_path = BASE_DIR / input_pdb_path
#
#     output_folder = Path(output_folder)
#     output_folder.mkdir(parents=True, exist_ok=True)
#     full_pdbqt_path = output_folder / f"{voc_id}.pdbqt"
#
#     if not input_path.exists():
#         print(f"❌ ERROR: El archivo PDB de entrada no existe: {input_path}")
#         return None
#
#     try:
#         # # Pasamos la ruta COMPLETA a la función de limpieza
#         # mol = clean_and_minimize_pdb(input_path)
#         # if mol is None:
#         #     return None
#         #
#         # prep = MoleculePreparation()
#         # prep.prepare(mol)
#         # pdbqt_string = prep.write_pdbqt_string()
#
#         input_path = str(input_path)
#         full_pdbqt_path = str(full_pdbqt_path)
#
#         # ✅ Esperar que el archivo esté completamente escrito
#         time.sleep(0.3)
#
#         size = os.path.getsize(input_path)
#         print(f"DEBUG tamaño archivo: {size} bytes")
#
#         if size == 0:
#             print(f"❌ Archivo PDB vacío: {input_path}")
#             return None
#
#
#         prepare_ligand(input_path, full_pdbqt_path)
#
#
#         # with open(full_pdbqt_path, "w") as f:
#         #     f.write(pdbqt_string)
#
#         print(f"✅ PDBQT creado en: {full_pdbqt_path}")
#         # return str(full_pdbqt_path.relative_to(BASE_DIR))
#         return str(Path(full_pdbqt_path).relative_to(BASE_DIR))
#     except Exception as e:
#         print(f"❌ Error PDBQT id {voc_id}: {e}")
#         return None


def convert_pdb_to_pdbqt(input_pdb_path, voc_id, output_folder=PDBQT_FOLDER_VOCS):
    input_path = BASE_DIR / input_pdb_path
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)
    full_pdbqt_path = output_folder / f"{voc_id}.pdbqt"

    if not input_path.exists():
        print(f"❌ ERROR: El archivo PDB de entrada no existe: {input_path}")
        return None

    try:
        # ✅ Convertir a str puro explícitamente
        input_str = str(input_path)
        output_str = str(full_pdbqt_path)

        ext = os.path.splitext(input_str)[1][1:].lower()

        obc = openbabel.OBConversion()
        obc.SetInAndOutFormats(ext, "pdbqt")
        mol = openbabel.OBMol()

        print(f"[1/5] Cargando ligando: {input_str}")
        obc.ReadFile(mol, input_str)  # ← str puro, sin Path

        print(f"  → Átomos: {mol.NumAtoms()}")

        mol.AddHydrogens()

        coords_missing = False
        for atom in openbabel.OBMolAtomIter(mol):
            x, y, z = atom.GetX(), atom.GetY(), atom.GetZ()
            if abs(x) < 1e-6 and abs(y) < 1e-6 and abs(z) < 1e-6:
                coords_missing = True
                break

        if coords_missing:
            print("[3/5] Faltan coordenadas → generando estructura 3D...")
            builder = openbabel.OBBuilder()
            builder.Build(mol)
        else:
            print("[3/5] Coordenadas correctas")

        print("[4/5] Calculando cargas Gasteiger...")
        charge = openbabel.OBChargeModel.FindType("gasteiger")
        charge.ComputeCharges(mol)

        print("[5/5] Escribiendo PDBQT...")
        obc.WriteFile(mol, output_str)  # ← str puro, sin Path

        print(f"✅ PDBQT creado en: {output_str}")
        return str(Path(full_pdbqt_path).relative_to(BASE_DIR))

    except Exception as e:
        print(f"❌ Error PDBQT id {voc_id}: {e}")
        return None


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
