"""Run from the repo root with the dataset CSVs in ./data"""
import duckdb, pathlib
con = duckdb.connect('zippto.duckdb')
for f in sorted(pathlib.Path('sql').glob('*.sql')):
    for st in con.extract_statements(f.read_text()):
        res = con.execute(st)
        if f.name.startswith('03'):
            print(st.query.strip().splitlines()[0]); print(res.df().to_string(index=False), '\n')
