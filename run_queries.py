import os
import duckdb

os.makedirs('outputs', exist_ok=True)
con = duckdb.connect()
with open('outputs/query_answers.txt', 'w') as out:
    for block in open('queries.sql').read().split(';'):
        block = block.strip()
        if not block:
            continue
        title = block.splitlines()[0]
        result = con.execute(block)
        if not title.startswith('-- setup'):
            text = f"\n{title}\n{result.df().to_string(index=False)}"
            print(text)
            out.write(text + '\n')