# Notebooks

`kaggle_agent/` holds the notebook template that is pushed to Kaggle with
`kaggle kernels push`. The workflow `.github/workflows/kaggle.yml` executes
arbitrary operator commands (from `.gga/task.json`) on a GitHub runner with the
`KAGGLE_API_TOKEN` secret, so Kaggle-side push/submit can be automated even
though this sandbox has no direct Kaggle network access.
