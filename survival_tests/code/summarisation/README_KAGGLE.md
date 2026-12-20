# Summarisation survival test on Kaggle (runs in the background)

## Once: account check
Kaggle → your profile → **Settings** → **Phone verification**. This is needed to turn on internet and the GPU in notebooks.

## 1. Upload the files as a private dataset
1. Kaggle → **Datasets** → **New Dataset**, and name it `summ-test`.
2. Drag in these files from this folder:
   - `summ_core.py`
   - `summ_data.json`
3. Optional: to keep the summaries Colab already wrote, download `MyDrive/summ_test/results` from Google Drive and also drag in its `summ_*.csv` files. The run skips those rows.
4. Keep it **Private**, then click **Create**.

## 2. Make the notebook
1. Kaggle → **Code** → **New Notebook** → **File** → **Import Notebook**, and upload `summarisation_survival_kaggle.ipynb`.
2. In the right panel:
   - **Add Input**: choose Your Datasets → `summ-test`.
   - **Accelerator**: choose **GPU T4 x2**. P100 is not suitable for vLLM.
   - **Internet**: turn **On**.

## 3. Run it in the background
1. Click **Save Version**, choose **Save & Run All (Commit)**, then **Save**.
2. You can close the browser. Kaggle runs it on its own and emails you when it finishes, if notifications are on.
3. The whole run is about 4–5 hours. A time budget stops new work after 8 hours, so the session always ends with its results saved.

## 4. Get the results
1. Open the notebook → **Versions** → the finished version → **Output**.
2. Download the `results` folder into `survey/experiment/results/summ/` on the laptop.
3. Then run: `python -I analyse_summ.py` (from `survey/experiment`).

## If the run stopped before the end
The log shows "time budget reached", or Step D shows fewer rows than expected.
1. In the notebook, **Add Input** → **Notebook Output Files** → this notebook's last version.
2. Click **Save & Run All** again. It carries over every finished row and continues.

## GPU quota
Kaggle gives about 30 free GPU hours a week. That is the commonly reported figure; Kaggle does not document it officially. The quota reportedly resets on Saturday at 00:00 UTC (05:30 India time). One full run uses about 4–5 hours of it.
