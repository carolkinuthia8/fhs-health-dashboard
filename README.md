# FHS Health Data Dashboard

An interactive dashboard built with Python, Streamlit, pandas and Plotly.

## Files
- `app.py` — Streamlit dashboard code
- `fhs.csv` — dataset used by the app
- `requirements.txt` — Python dependencies

## Run locally
1. Install Python.
2. Open a terminal in this folder.
3. Install packages:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the dashboard:

   ```bash
   streamlit run app.py
   ```

The app reads `fhs.csv` from the same folder as `app.py`. You can also upload a replacement CSV from the sidebar.

## Deploy on Streamlit Community Cloud
1. Create a GitHub repository.
2. Upload `app.py`, `requirements.txt`, and `fhs.csv` to the repository root.
3. Open https://share.streamlit.io/ and sign in with GitHub.
4. Select **Create app**, choose your repository and branch, and set the main file path to `app.py`.
5. Deploy.

## Important
Before making the repository public, confirm that you are permitted to publish the dataset. Do not publish identifiable or confidential participant information. This dashboard is for descriptive educational analysis and is not a clinical decision tool.
