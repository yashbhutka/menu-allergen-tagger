# Menu Allergen Tagger — Streamlit

## Run in VS Code (Windows)

1. Open the `menu_allergen_tagger_streamlit` folder in VS Code.
2. Open **Terminal → New Terminal**.
3. Create and activate a virtual environment (recommended):

```powershell
python -m venv .venv
.venv\Scripts\activate
```

4. Install packages:

```powershell
pip install -r requirements.txt
```

5. Start the app:

```powershell
streamlit run app.py
```

Streamlit will open the app in your browser, usually at `http://localhost:8501`.

## Features

- Uses the supplied `menu.csv` by default.
- Allows uploading a different menu CSV from the sidebar.
- Checks required input columns.
- Generates diet, nuts, dairy, gluten, and needs_review labels.
- Shows all tags, a human review queue, and a summary dashboard.
- Downloads `tags.csv` and `review_queue.csv`.

## Output columns

`id,diet,nuts,dairy,gluten,needs_review`

For dishes sent to review, other labels are left blank.

## Design note: scaling to 50,000 dishes per week

- Validate and normalize incoming CSV/API batches; deduplicate by restaurant and dish ID; quarantine malformed records.
- Use deterministic ingredient rules for clear cases and a multilingual model to propose tags for ambiguous descriptions. Preserve evidence for every prediction.
- Optimize for allergen recall. Send short, contradictory, unfamiliar, and low-confidence cases to human review; do not infer safety from missing text.
- Give reviewers the dish, restaurant, extracted ingredient evidence, predicted labels, and review reason. Store corrections as versioned ground truth.
- Evaluate against a manually verified dataset using per-allergen precision/recall and especially false-negative rate; track review rate and performance by language and restaurant.
- Run parallel batch processing with retries, monitoring, audit logs, model/rule versioning, and periodic restaurant recipe confirmation.

## Safety and limitations

This is a keyword-based prototype, not a trained AI model or certified allergy detector. It cannot reliably identify hidden ingredients, recipe variations, spelling variants, or kitchen cross-contact. A `no` tag means no matching ingredient evidence was found in the supplied menu text; it does not guarantee that the dish is safe for an allergic customer. Human verification is required before customer-facing use.
