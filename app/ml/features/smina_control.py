import subprocess
import os
from pathlib import Path
from multiprocessing import Pool

BASE_DIR = Path.cwd()



PDB_FOLDER_VOCS = BASE_DIR / "files_3D" / "vocs_pdbs"
PDBQT_FOLDER_VOCS = BASE_DIR / "files_3D" / "vocs_pdbqts"
PDBQT_FOLDER_PROTEINS = BASE_DIR / "files_3D" / "proteins_pdbqts"
DOCKING_FOLDER_RESULTS = BASE_DIR / "files_3D" / "docking_results"
DOCKING_FOLDER_LOGS = BASE_DIR / "files_3D" / "docking_logs"





def run_smina_docking(
    path_pdbqt_obp,
    path_pdbqt_voc,
    path_pdb_voc,
    protein_id,
    voc_id,
    output_folder=DOCKING_FOLDER_RESULTS,
    log_folder=DOCKING_FOLDER_LOGS
):
    # Rutas absolutas
    protein_path = BASE_DIR / path_pdbqt_obp
    ligand_path = BASE_DIR / path_pdbqt_voc
    autobox_path = BASE_DIR / path_pdb_voc

    output_folder = Path(output_folder)
    log_folder = Path(log_folder)

    output_folder.mkdir(parents=True, exist_ok=True)
    log_folder.mkdir(parents=True, exist_ok=True)

    # 🔥 Naming correcto
    output_file = output_folder / f"{protein_id}_{voc_id}.sdf"
    log_file = log_folder / f"{protein_id}_{voc_id}.txt"

    # Ejecutable
    smina_exe = BASE_DIR / "app" / "ml" / "features" / "Smina" / "smina.static"

    # Validaciones
    if not protein_path.exists():
        print(f"❌ ERROR: No existe proteína (pdbqt) en: {protein_path}")
        return None

    if not ligand_path.exists():
        print(f"❌ ERROR: No existe ligando (pdbqt) en: {ligand_path}")
        return None

    if not autobox_path.exists():
        print(f"❌ ERROR: No existe autobox (pdb) en: {autobox_path}")
        return None

    # Comando smina
    cmd = [
        str(smina_exe),
        "-r", str(protein_path),
        "-l", str(ligand_path),
        "--autobox_ligand", str(autobox_path),
        "--seed", "42",
        "--exhaustiveness", "100",
        "--num_modes", "50",
        "-o", str(output_file),
        "--log", str(log_file),
    ]

    try:
        with open(os.devnull, 'w') as devnull:
            subprocess.run(
                cmd,
                check=True,
                stdout=devnull,
                stderr=devnull,
                shell=True
            )

        print(f"✅ ÉXITO: Docking creado en {output_file}")

        # 🔥 Ruta relativa (igual que OpenBabel)
        path_sdf = str(output_file.relative_to(BASE_DIR))
        path_log = str(log_file.relative_to(BASE_DIR))

        return path_sdf, path_log

    except Exception as e:
        print(f"❌ FALLO SUBPROCESS (smina): {e}")
        return None







pdb_autobox_folder = "/files_3D/vocs_pdbs"
output_dir = "/files_3D/docking_results"
log_dir = "/files_3D/docking_logs"

os.makedirs(output_dir, exist_ok=True)
os.makedirs(log_dir, exist_ok=True)

def docking_task(row):
    protein_pdbqt = row['protein_pdbqt']
    ligand_pdbqt = row['ligand_pdbqt']

    ligand_name = os.path.basename(ligand_pdbqt).replace('.pdbqt', '')
    autobox_ligand = os.path.join(pdb_autobox_folder, f"{ligand_name}.pdb")

    if not os.path.exists(autobox_ligand):
        print(f"❌ Archivo de autobox NO encontrado: {autobox_ligand}")
        return

    prot_id = os.path.basename(protein_pdbqt).replace(".pdbqt", "")
    output_file = os.path.join(output_dir, f"{prot_id}_{ligand_name}_docking.pdbqt")
    log_file = os.path.join(log_dir, f"log_{prot_id}_{ligand_name}.txt")

    command = f'/app/ml/features/Smina/smina.static --receptor "{protein_pdbqt}" --ligand "{ligand_pdbqt}" --autobox_ligand "{autobox_ligand}" --seed 42 --exhaustiveness 24 --num_modes 20 -o "{output_file}" --log "{log_file}"'

    print(f"🔹 Ejecutando docking: {ligand_name} → {prot_id}")
    os.system(command)



# Rutas de las carpetas donde están los PDB para autobox y donde guardar los resultados y logs
# pdb_autobox_folder = '/files_3D/vocs_pdbs'  # Carpeta que contiene los archivos PDB para autobox
# output_dir = "/files_3D/docking_results"
# log_dir = "/files_3D/docking_logs"
#
# Crear las carpetas de salida si no existen
os.makedirs(output_dir, exist_ok=True)
os.makedirs(log_dir, exist_ok=True)

# Función de docking para cada par proteína-ligando
def docking_task(row):
    protein_pdbqt = row['protein_pdbqt']
    ligand_pdbqt = row['ligand_pdbqt']

    # Buscar el archivo PDB correspondiente en la carpeta de autobox
    ligand_name = os.path.basename(ligand_pdbqt).replace('.pdbqt', '')
    autobox_ligand = os.path.join(pdb_autobox_folder, f"{ligand_name}.pdb")

    # Verificar si el archivo PDB existe
    if not os.path.exists(autobox_ligand):
        print(f"Archivo de autobox no encontrado para {ligand_name}")
        return

    # Crear nombres de archivo de salida y logs
    output_file = os.path.join(output_dir, f"{os.path.basename(protein_pdbqt).replace('.pdbqt', '')}_{ligand_name}_docking.sdf")
    log_file = os.path.join(log_dir, f"log_{os.path.basename(protein_pdbqt).replace('.pdbqt', '')}_{ligand_name}.txt")

    # Verificar rutas
    print(f"Protein: {protein_pdbqt}, Ligand: {ligand_pdbqt}, Autobox Ligand: {autobox_ligand}")
    print(f"Output File: {output_file}, Log File: {log_file}")

    # Comando para realizar docking con smina
    command = f'./smina.static -r "{protein_pdbqt}" -l "{ligand_pdbqt}" --autobox_ligand "{autobox_ligand}" --seed 42 --exhaustiveness 24 --num_modes 50 -o "{output_file}" --log "{log_file}"'
    print(f"Running command: {command}")

    # Ejecutar el comando
    os.system(command)

# Lista de parámetros para cada fila del DataFrame
params_list = [row for _, row in df.iterrows()]

# Ejecutar el docking en paralelo utilizando multiprocessing


if __name__ == "__main__":
    # main()
    # Ejecutar sin multiprocessing
    for _, row in df.iterrows():
        docking_task(row)

    with Pool() as pool:
        pool.map(docking_task, params_list)


    obabel_exe = BASE_DIR / "app" / "ml" / "features" / "Smina" / "smina.static"
