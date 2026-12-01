from sqlalchemy import create_engine, text
from app.core.config import config

engine = create_engine(config.DATABASE_URL)

try:
    with engine.begin() as connection:
        max_id = connection.execute(
            text("SELECT COALESCE(MAX(id), 0) FROM sessions")
        ).scalar_one()

        sequence = connection.execute(
            text("SELECT pg_get_serial_sequence('sessions', 'id')")
        ).scalar_one()

        if sequence is None:
            raise RuntimeError(
                "PostgreSQL no encontró una secuencia asociada a sessions.id"
            )

        connection.execute(
            text("""
                SELECT setval(
                    CAST(:sequence AS regclass),
                    :next_id,
                    false
                )
            """),
            {"sequence": sequence, "next_id": max_id + 1},
        )

        print(f"Listo. Máximo actual: {max_id}; próximo ID: {max_id + 1}")
finally:
    engine.dispose()
