import os

pdb_autobox_folder = "/app/files/vocs_pdbs"
output_dir = "/app/files/docking_results"
log_dir = "/app/files/docking_logs"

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


if __name__ == "__main__":
    # main()
    # Ejecutar sin multiprocessing
    for _, row in df.iterrows():
        docking_task(row)
