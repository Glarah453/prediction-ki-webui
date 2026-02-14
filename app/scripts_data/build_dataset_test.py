
from app.db.database import SessionLocal
from app.ml.datasets.dataset_builder import build_raw_dataset, build_raw_dataset_smina
# from app.ml.preprocess import preprocess_dataset
import pandas as pd


def main():
    db = SessionLocal()

    try:
        # df = build_raw_dataset(db)
        df = build_raw_dataset_smina(db)
        print("Dataset crudo:", df.shape)
        print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel("dataset_smina_proccesed.xlsx")
        print("Dataset Guardado.....")

    finally:
        db.close()


if __name__ == "__main__":
    main()
