import os
from multiprocessing import Pool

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
