# Heavier, Not Lazier: 15 Years of America's Obesity Data

An interactive data story about adult obesity, physical activity and diet in every U.S. state, 2011 to the latest year available, built with **Python + Altair (Vega-Lite)** for SI 649 / EECS 548.

**Dataset:** CDC, *Nutrition, Physical Activity, and Obesity – Behavioral Risk Factor Surveillance System*
(<https://catalog.data.gov/dataset/nutrition-physical-activity-and-obesity-behavioral-risk-factor-surveillance-system>)

## What's in the article

| # | Visualization | Interactions | Question it answers |
|---|---|---|---|
| – | Hero strip | hover | How did the whole distribution of states shift from 2011 to the latest year? |
| 1 | Choropleth map + linked trend lines | year slider, measure radio (obesity / inactivity), click a state, hover | Where is obesity high, and how did every state change over time? |
| – | Supporting line chart | hover crosshair | Why is "people stopped exercising" not enough to explain the trend? (the paradox) |
| 2 | Scatter: behavior vs. obesity | behavior dropdown, region legend highlight, live regression + r | Do states with less activity or worse diets have more obesity? |
| 3 | Dot plot with 95% CIs, two aligned panels | dimension radio, place dropdown, U.S. reference ticks | Which groups are most affected, and is the gap bigger for inactivity or for obesity? |
| 4 | Heat map (state × year) → report card | click a row; diverging bars colored by CI-based verdict | How does my state compare with the U.S. on six indicators? |

Every number in the text is **computed from the data at build time** (`viz/stats.py`), so the prose never drifts from the charts.

## Repository layout

```
build.py                 # one command builds everything into _site/
requirements.txt
viz/
  config.py              # constants: question IDs, states/regions, palette, authors
  data.py                # download, clean, reshape -> tidy JSON tables + EDA summary
  stats.py               # numbers quoted in the article
  charts.py              # all Altair charts (shared theme)
  site.py                # template rendering + hero strip SVG
site/
  template.html          # article text with {{placeholders}}
  assets/style.css       # page design
  assets/main.js         # vega-embed + small page interactions
.github/workflows/deploy.yml   # builds & deploys to GitHub Pages on every push
reports/eda_summary.md   # auto-generated EDA facts for the written report
data/processed/*.csv     # auto-generated tidy tables (handy for the report)
```

## Deploy to GitHub Pages (no local setup needed)

1. Create a new GitHub repository and push this folder to the `main` branch:
   ```bash
   git init && git add . && git commit -m "Narrative viz article"
   git branch -M main
   git remote add origin https://github.com/<user>/<repo>.git
   git push -u origin main
   ```
2. On GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. Open the **Actions** tab. The *Build and deploy article* workflow downloads the CDC data, builds the charts and publishes the site. When it turns green, the article is live at `https://<user>.github.io/<repo>/`.
4. Test the link in a private/incognito window (the assignment requires this).

To rebuild with fresh CDC data, push any commit or click **Run workflow** in the Actions tab.

## Build and preview locally (optional)

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python build.py                 # first run downloads ~100 MB from data.cdc.gov (cached in data/raw/)
python -m http.server -d _site 8000
# open http://localhost:8000
```
`python build.py --refresh` forces a fresh download. The page must be served over HTTP (not opened as a file) because the charts load their data files.

## Customize

- Team names and title: `viz/config.py` (`AUTHORS`, `TITLE`).
- Default highlighted state (Michigan): `DEFAULT_STATE` in `viz/config.py`.
- Article text: `site/template.html`. Use `{{name}}` for any number from `viz/stats.py`.
