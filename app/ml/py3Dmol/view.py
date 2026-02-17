from pathlib import Path
import py3Dmol


# def view_pdb(filename):
#
#     # Obtener la raíz del proyecto
#     # BASE_DIR = Path(__file__).resolve().parent
#     BASE_DIR = Path(__file__).resolve().parents[3]
#
#     # Construir la ruta correctamente
#     # pdb_path = BASE_DIR / "files_3D" / "proteins_pdbs" / filename
#     # print(BASE_DIR)
#     pdb_path = BASE_DIR + filename


def view_pdb(path_from_db):

    BASE_DIR = Path.cwd()

    # Extraer solo la parte relativa a files_3D
    parts = Path(path_from_db).parts

    if "files_3D" in parts:
        idx = parts.index("files_3D")
        relative_path = Path(*parts[idx:])  # desde files_3D hacia abajo
    else:
        # fallback: solo el nombre
        relative_path = Path("files_3D/proteins_pdbs") / Path(path_from_db).name

    pdb_path = BASE_DIR / relative_path

    print(pdb_path)

    with open(pdb_path, 'r') as file:
        pdb_data = file.read()

# Crear una vista 3D
    view = py3Dmol.view(width=800, height=600)
    view.addModel(pdb_data, 'pdb')
    view.setStyle({'stick': {}})
    view.zoomTo()
    # view.show()
    return view._make_html()




def view_voc_mol2(path_from_db):

    # BASE_DIR = Path(__file__).resolve().parent
    BASE_DIR = Path.cwd()

    # Extraer solo la parte relativa a files_3D
    parts = Path(path_from_db).parts

    if "files_3D" in parts:
        idx = parts.index("files_3D")
        relative_path = Path(*parts[idx:])  # desde files_3D hacia abajo
    else:
        # fallback: solo el nombre
        relative_path = Path("files_3D/vocs_mols") / Path(path_from_db).name

    mol2_path = BASE_DIR / relative_path

    with open(mol2_path, 'r') as file:     #cambiar el pdb para que se observe
        pdb_data = file.read()

# Crear una vista 3D
    view = py3Dmol.view(width=800, height=600)
    view.addModel(pdb_data, 'mol2')
    view.setStyle({'stick': {}})
    view.zoomTo()
    # view.show()

    return view._make_html()


def view_docking_obp_voc():
    v = py3Dmol.view()
    v.addModel(open('/content/pdb/LbotPBP1.pdb').read())
    v.setStyle({'cartoon':{},'stick':{'radius':.1}})
    v.addModel(open('/content/LigandosMOL/197.mol2').read())
    v.setStyle({'model':1},{'stick':{'colorscheme':'redCarbon','radius':.125}})
    v.addModelsAsFrames(open('/content/DockingResults/LbotPBP1_197_docking.sdf').read())
    v.setStyle({'model':2},{'stick':{'colorscheme':'greenCarbon'}})
    v.animate({'interval':100})
    v.zoomTo({'model':1})
    v.rotate(180)
    return view._make_html()
