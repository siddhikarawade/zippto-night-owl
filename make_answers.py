# puts the answer table (with each query) into REPORT.md
answers = [
    '316,981',
    'Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853',
    '16.89%',
    'Night ₹475.08; day ₹575.30',
    'Night 80.31%; day 66.58%',
    'Night -₹21.52; day ₹97.17',
    'Hyderabad (-₹52.14)',
    '85.72%',
    'Night 2.72%; day 1.81%',
    '3,702',
    '102,224',
    'Free 0.7467; control 0.6501; lift 14.85%',
]

blocks = open('queries.sql', encoding='utf-8').read().split(';')
queries = [b.strip().split('\n', 1)[1] for b in blocks if b.strip().startswith('-- Q')]
assert len(queries) == 12

table = '| # | Answer | Query |\n|---|---|---|\n'
for i, (answer, query) in enumerate(zip(answers, queries), 1):
    table += f"| {i} | {answer} | `{' '.join(query.split())}` |\n"

report = open('REPORT.md', encoding='utf-8').read()
open('REPORT.md', 'w', encoding='utf-8').write(report.replace('{ANSWER_TABLE}', table))
