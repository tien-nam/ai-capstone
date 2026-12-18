# Reproducible Online Retail Data Workflow

This project builds a complete Python workflow for auditing, cleaning, exploring, and visualizing the UCI Online Retail transaction dataset. It preserves potentially meaningful cancellations and data-quality issues in an audited master table and uses a clearly defined positive-sales view for selected analyses. No machine-learning model is trained.

## What I built

- `data_workflow.ipynb`: executable ingestion, cleaning, EDA, visualizations, and interpretation
- `module_summary.pdf`: cited written report
- `dataset/Online Retail.xlsx`: source dataset
- `requirements.txt`: reproducible Python environment

Dataset: [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), licensed CC BY 4.0.

## How to run

Use Python 3.9 or newer. From this folder, install the saved dependencies:

```bash
pip install -r requirements.txt
```

Start Jupyter, open `data_workflow.ipynb`, and select **Restart Kernel and Run All Cells**:

```bash
jupyter notebook
```

To record the active environment again after making intentional dependency changes:

```bash
pip freeze > requirements.txt
```

## Short reflections

### Where could poor cleaning introduce bias?

Deleting all rows with missing customer IDs would disproportionately remove transactions that cannot be linked to registered customers. Deleting negative quantities or cancellation invoices would hide reversals and make sales activity appear stronger. The notebook therefore retains these rows in the audited master table, adds explicit flags, and states the population used for each analysis. Duplicate-looking rows are also flagged rather than automatically removed because the available columns cannot prove that every repeated line is erroneous.

### What would change for a machine-learning workflow?

I would first define the prediction target and the time when a prediction is made. I would split training, validation, and test data before fitting learned transformations; fit imputers and encoders only on training data; prevent outcome or future information from entering features; and evaluate performance across relevant groups and time periods.

### How would the data be prepared for a neural network?

I would encode categorical variables, normalize numeric inputs using training-set statistics, convert features and labels to tensors, and create reproducible data loaders with batches. High-cardinality identifiers would not be treated as continuous measurements, and missing-value handling would be documented before training.

### How could an agent automate this workflow?

An agent could call approved functions for ingestion, schema validation, quality auditing, EDA, and report generation. It should log every action, stop or request human review when schemas or business rules are unclear, and never silently alter transaction amounts or invent missing identifiers.

## Git and GitHub

- Repository: https://github.com/tien-nam/ai-capstone
- Main branch: https://github.com/tien-nam/ai-capstone/tree/main
- Development branch: https://github.com/tien-nam/ai-capstone/tree/development

Development and testing take place on `development`. Verified changes are merged into `main`.
