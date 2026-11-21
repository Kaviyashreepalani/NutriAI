from app.db.session import sync_engine
from sqlalchemy import inspect, text

with sync_engine.connect() as conn:
    res = conn.execute(text('SELECT current_database(), current_user;')).fetchone()
    print('Connected to DB:', res)
    inspector = inspect(conn)
    tables = sorted(inspector.get_table_names())
    print(f'\nTotal tables ({len(tables)}):')
    for t in tables:
        try:
            cnt = conn.execute(text(f'SELECT count(*) FROM "{t}"')).scalar()
            print(f'  {t:30} : {cnt} rows')
        except Exception as e:
            print(f'  {t:30} : Error {e}')

