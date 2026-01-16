
# import padelpy
# print(padelpy.__file__)


from padelpy import from_smiles

desc = from_smiles(
    "CC(C)=CCC/C(C)=C/C=C(C)/C=C",
    descriptors=True,
    fingerprints=False,
    timeout=600
)

print(len(desc))

