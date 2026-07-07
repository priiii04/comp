# OTT Search Intelligence Radar V6

## What is included
- One line chart only: app search visibility
- Tamil Nadu / India
- 7 / 30 / 90 days
- Scheduled cached search collector
- Actual Google Trends related user queries per OTT app
- Top rising customer searches
- User keyword table with intent
- Search opportunities
- App visibility ranking
- Market reach/touchpoint evidence
- Competitor news table and clickable links
- Most-featured competitor ranking
- Features by news source
- Article explorer

## Setup
1. Upload every file/folder to the root of your GitHub repo. Keep `.github/workflows/refresh-trends.yml`.
2. In GitHub open Actions.
3. Open `Refresh OTT search data`.
4. Click `Run workflow` once.
5. Wait for the workflow to finish and commit files into `data/`.
6. Deploy/reboot Streamlit Community Cloud.
7. Main file path is `app.py`.

The workflow is scheduled four times daily. If collection is rate-limited, existing cached successful files are retained. Search data is Google Trends relative interest and related-query data, not absolute search volume.
