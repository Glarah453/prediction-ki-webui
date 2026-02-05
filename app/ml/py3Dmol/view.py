import py3Dmol


def view_pdb():

    with open('/content/drive/MyDrive/Proyecto Plataforma/archivos/obp_pdb/GmelGOBP2.pdb', 'r') as file:
        pdb_data = file.read()

# Crear una vista 3D
    view = py3Dmol.view(width=800, height=600)
    view.addModel(pdb_data, 'pdb')
    view.setStyle({'stick': {}})
    view.zoomTo()
    view.show()




def view_voc_mol2():
    with open('/content/drive/MyDrive/Proyecto Plataforma/archivos/voc_mol2/197.mol2', 'r') as file:     #cambiar el pdb para que se observe
        pdb_data = file.read()

# Crear una vista 3D
    view = py3Dmol.view(width=800, height=600)
    view.addModel(pdb_data, 'mol2')
    view.setStyle({'stick': {}})
    view.zoomTo()
    view.show()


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
