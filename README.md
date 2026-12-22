# IronGrid Energy investor portal

Streamlit portal driven by `data/IronGrid_Integrated_Model.xlsx`.

## Put it online
1. Create a **private** GitHub repository and upload everything in this folder, including the hidden `.streamlit` folder.
2. On share.streamlit.io choose **New app**, pick the repository, and set the main file to `app.py`.
3. In the app's **Settings > Secrets**, add `team_passcode = "your-code"`. This locks the Investors page so investors cannot see who else you are approaching.

## Run it on your computer
```
pip install -r requirements.txt
streamlit run app.py
```

## Keep in mind
- **Never commit the Tracxn export.** Its licence covers internal use only. Upload it on the Investors page when you need it; it stays in that session.
- Change the model by editing the yellow cells on the Assumptions sheet, then recalculating and saving in Excel. The portal reads the inputs and rebuilds the statements.
- `python -m pytest tests -q` checks that the portal still matches the workbook.

## Layout
- `app.py` starts the app; `views/` holds the pages
- `core/engine.py` statements and DCF; `core/valuation.py` valuation methods; `core/investors.py` Tracxn parsing and fit score
- `data/market_evidence.json` listed peers and transactions; `data/investor_shortlist.csv` the shortlist
