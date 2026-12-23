# Student Performance Analysis and Management System

**How does a selected group compare with the whole class?** Instructors and analysts can explore 6,607 sample records, inspect the distribution of exam scores and export group statistics.

<a href="docs/review/desktop.webp"><img width="75%" src="docs/review/desktop.webp" alt="Full-sample exam score distribution with cohort size and filters"></a> <a href="docs/review/mobile.webp"><img width="22%" src="docs/review/mobile.webp" alt="Full-sample exam score distribution with cohort size and filters on a phone"></a>

*Public sample CSV analysis only. SQLite edits are separate · [Desktop](docs/review/desktop.webp) · [Mobile](docs/review/mobile.webp)*

## Two independent data paths

| Workspace | Input and behavior |
| --- | --- |
| Analysis and Visualization | pandas reads the original CSV. Filters drive the cohort metrics, Matplotlib plots and summary tables. |
| Database Management | SQLite starts from a sample copy. Adding or editing a student changes that database alone. |

A score difference is an association within this dataset. It cannot establish the effect of a teaching intervention.

## Run locally

Use Python 3.12 in an activated virtual environment from the repository root. File watching is disabled, so restart Streamlit after editing source files.

```sh
python -m pip install -r requirements.txt
python -m streamlit run student.py --server.address 127.0.0.1
```

Each session starts with a private, temporary copy of the sample dataset. For persistent storage on a trusted single-user computer, set `STUDENT_DB_PATH` to a private SQLite path outside the repository. Existing database files remain intact. Keep persistence behind the [private operator gateway](OPERATIONS.md). Every session using a persistent file can see its records. Temporary records can disappear on reload or disconnect and are excluded from backups.

Analysis and visualization always use the original CSV. Database Management edits a separate SQLite copy. Run `python -m unittest discover -s tests` to check isolated and explicitly shared sessions.

## Dataset

`StudentPerformanceFactors.csv` matches [Student Performance Factors](https://doi.org/10.5281/zenodo.18338186), published by Yu Chao under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Compare groups

The app opens on **Visualization**. Choose filters in the sidebar. The selection cards compare the group's average score, attendance and study hours with the whole dataset. Expand **Compare and download group statistics** to change the grouping and save a CSV containing counts and averages plus the median exam score. Compare group sizes before interpreting differences.

## Interface notes

The charts are drawn from the included dataset. Bar heights represent student counts. The dashed line gives the full sample mean when a subgroup is selected.

## Verify the workflow

Start with all 6,607 rows. Filter one group and compare its mean with the full-sample mean of 67.24 points. Check the count against the downloadable table. In Database Management, add a fictional record, then clear the visualization filters. The CSV count should still be 6,607.

Use the [recovery drill](OPERATIONS.md) before enabling persistent records. Keep real student data and exports private. A useful next step is to report group uncertainty alongside sample size.

### Media and license

The screenshots show this project running locally. The chart is rendered from the attributed public dataset. Its CC BY license applies to the data. Dependencies retain their own licenses. No standalone project license is included. Ask the author before redistribution.
