
from app.db.database import SessionLocal
from app.ml.dataset_builder import build_raw_dataset
from app.ml.preprocess import preprocess_dataset


def main():
    db = SessionLocal()

    try:
        df = build_raw_dataset(db)
        print("Dataset crudo:", df.shape)

        data = preprocess_dataset(df)

        print("X_train:", data["X_train"].shape)
        print("X_test:", data["X_test"].shape)
        print("y_train:", data["y_train"].shape)
        print("y_test:", data["y_test"].shape)

    finally:
        db.close()


if __name__ == "__main__":
    main()
