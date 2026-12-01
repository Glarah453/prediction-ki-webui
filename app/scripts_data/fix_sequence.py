from sqlalchemy import create_engine, text
from app.core.config import config

engine = create_engine(config.DATABASE_URL)
updated = []

try:
    with engine.begin() as connection:
        columns = connection.execute(text("""
            SELECT
                n.nspname AS schema_name,
                c.relname AS table_name,
                a.attname AS column_name,
                pg_get_serial_sequence(
                    format('%I.%I', n.nspname, c.relname),
                    a.attname
                ) AS sequence_name
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_attribute a ON a.attrelid = c.oid
            WHERE c.relkind IN ('r', 'p')
              AND n.nspname NOT IN ('pg_catalog', 'information_schema')
              AND n.nspname NOT LIKE 'pg_toast%'
              AND a.attnum > 0
              AND NOT a.attisdropped
              AND pg_get_serial_sequence(
                    format('%I.%I', n.nspname, c.relname),
                    a.attname
                  ) IS NOT NULL
            ORDER BY n.nspname, c.relname, a.attname
        """)).mappings().all()

        quote = engine.dialect.identifier_preparer

        for row in columns:
            table = (
                f"{quote.quote_schema(row['schema_name'])}."
                f"{quote.quote(row['table_name'])}"
            )
            column = quote.quote(row["column_name"])

            # Bloquea escrituras en esta tabla mientras se ajusta su contador.
            connection.execute(text(
                f"LOCK TABLE {table} IN SHARE ROW EXCLUSIVE MODE"
            ))

            max_id = connection.execute(text(
                f"SELECT COALESCE(MAX({column}), 0) FROM {table}"
            )).scalar_one()

            sequence_state = connection.execute(
                text("""
                    SELECT ps.last_value, ps.increment_by
                    FROM pg_sequences AS ps
                    WHERE to_regclass(
                        format('%I.%I', ps.schemaname, ps.sequencename)
                    ) = CAST(:sequence_name AS regclass)
                """),
                {"sequence_name": row["sequence_name"]},
            ).first()

            last_value = sequence_state.last_value if sequence_state else None
            increment = sequence_state.increment_by if sequence_state else 1

            # Toma el mayor entre el ID guardado y el valor ya alcanzado
            # por la secuencia; así no hace retroceder el contador.
            next_id = max(max_id, last_value or 0) + increment

            connection.execute(
                text("""
                    SELECT setval(
                        CAST(:sequence_name AS regclass),
                        :next_id,
                        false
                    )
                """),
                {
                    "sequence_name": row["sequence_name"],
                    "next_id": next_id,
                },
            )

            updated.append(
                f"{row['schema_name']}.{row['table_name']}."
                f"{row['column_name']} -> próximo ID {next_id}"
            )

    print("\n".join(updated))
finally:
    engine.dispose()
