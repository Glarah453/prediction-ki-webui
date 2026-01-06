
from app.db.database import engine
from app.db.models import Base

def main():
    Base.metadata.create_all(bind=engine)
    print("✔ Tablas creadas correctamente")

if __name__ == "__main__":
    main()
