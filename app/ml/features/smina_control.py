import subprocess
import os
from pathlib import Path
from openbabel import pybel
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
    protein_name,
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
    output_file = output_folder / f"{protein_name}_{voc_id}.sdf"
    log_file = log_folder / f"{protein_name}_{voc_id}.txt"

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



def extract_sdf_descriptors(
    sdf_path,
    protein_id,
    voc_id
):
    # Ruta absoluta
    full_path = BASE_DIR / sdf_path

    if not full_path.exists():
        print(f"❌ ERROR: No existe archivo SDF en: {full_path}")
        return None

    try:
        mol = next(pybel.readfile("sdf", str(full_path)))
    except StopIteration:
        print(f"❌ ERROR: Archivo vacío o inválido: {full_path}")
        return None
    except Exception as e:
        print(f"❌ ERROR leyendo SDF: {e}")
        return None

    try:
        descriptores = mol.calcdesc()

        # Extras (igual que tu script)
        descriptores["Masa_molecular"] = mol.molwt
        descriptores["Carga"] = mol.charge

        # 🔥 Metadata útil para DB / trazabilidad
        # descriptores["protein_id"] = protein_id
        # descriptores["voc_id"] = voc_id
        # descriptores["archivo"] = str(sdf_path)

        return descriptores

    except Exception as e:
        print(f"❌ ERROR calculando descriptores: {e}")
        return None





def extract_smina_log_data(
    log_path,
    protein_id,
    voc_id
):
    full_path = BASE_DIR / log_path

    if not full_path.exists():
        print(f"❌ ERROR: No existe log en: {full_path}")
        return None

    mode_pattern = re.compile(r'^\s*(\d+)\s+(-?\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)')

    modes, affinities, rmsd_lb, rmsd_ub = [], [], [], []

    try:
        with open(full_path, 'r') as file:
            for line in file:
                m = mode_pattern.match(line)
                if m:
                    modes.append(int(m.group(1)))
                    affinities.append(float(m.group(2)))
                    rmsd_lb.append(float(m.group(3)))
                    rmsd_ub.append(float(m.group(4)))
    except Exception as e:
        print(f"❌ ERROR leyendo log: {e}")
        return None

    if not modes:
        print(f"⚠️ WARNING: No se encontraron datos en {full_path}")
        return None

    # 🔥 Transformación estilo tu DataFrame → dict plano
    data = {}

    for i in range(len(modes)):
        prefix = f"Fila {i+1} -"
        data[prefix + 'Mode'] = modes[i]
        data[prefix + 'Affinity (kcal/mol)'] = affinities[i]
        data[prefix + 'RMSD l.b.'] = rmsd_lb[i]
        data[prefix + 'RMSD u.b.'] = rmsd_ub[i]

    # 🔥 Metadata (clave para tu pipeline)
    # data["protein_id"] = protein_id
    # data["voc_id"] = voc_id
    # data["log_path"] = str(log_path)

    # data["best_affinity"] = min(affinities)

    return data
