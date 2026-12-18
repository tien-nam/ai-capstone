# Reproducible Online Retail Data Workflow

This project audits, cleans, explores, and visualizes the [UCI Online Retail dataset](https://archive.ics.uci.edu/dataset/352/online+retail). It retains cancellations and data-quality flags in a master table and uses a separate positive-sales view for selected analyses.

- [GitHub repository](https://github.com/tien-nam/ai-capstone)
- [P01 on the development branch](https://github.com/tien-nam/ai-capstone/tree/development/p01_foundations)
- [Written report](module_summary.pdf)
- [Dataset provenance and license](DATA_SOURCE.md)

From `p01_foundations/`, activate a fresh Python 3.13 environment and run:

```sh
pip install -r requirements.txt
python prepare_dataset.py
jupyter notebook data_workflow.ipynb
```

Select **Restart Kernel and Run All Cells**. The conversion creates a local UTF-8 CSV from the workbook in `dataset/`.
