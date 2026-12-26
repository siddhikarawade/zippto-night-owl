# Zippto Night Owl

Are Zippto's midnight-to-4 AM orders making or losing money?

- **Live dashboard:** https://zippto-night-owl-s9qhjvvslbstgnyhwf43vu.streamlit.app/
- **Report:** https://github.com/siddhikarawade/zippto-night-owl/blob/main/REPORT.md

## Result
Night orders lose ₹21.52 each, while day orders earn ₹97.17. Free delivery raised night orders by 14.85% on average, but the lift faded to about 0% by week 8.

## Files
| File | Purpose |
|---|---|
| `clean.py` | Cleans the raw orders |
| `queries.sql`, `run_queries.py` | 12 questions and unit economics |
| `experiment.py` | Free delivery vs control |
| `app.py` | Streamlit dashboard |
| `outputs/` | Saved results |

## Run
The raw `orders.csv` is not in the repo. Add it to `data/` first.

```
pip install -r requirements.txt
python clean.py
python run_queries.py
python experiment.py
python -m streamlit run app.py
```
