# Student Performance Analysis and Management System

A Streamlit app for exploring student exam performance and managing student records with SQLite.

## Run locally

```sh
python -m pip install -r requirements.txt
python -m streamlit run student.py --server.address 127.0.0.1
```

Each session starts with a private, temporary copy of the sample dataset. For persistent storage on a trusted single-user computer, set `STUDENT_DB_PATH` to a private SQLite path outside the repository. Existing database files remain intact. Never enable shared storage on a public server because this teaching app has no access controls.

Analysis and visualization always use the original CSV. Database Management edits a separate SQLite copy. Run `python -m unittest discover -s tests` to check isolated and explicitly shared sessions.

## Dataset

`StudentPerformanceFactors.csv` matches [Student Performance Factors](https://doi.org/10.5281/zenodo.18338186), published by Yu Chao under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Compare groups

The app opens on **Visualization**. Choose filters in the sidebar. The selection cards compare the group's average score, attendance and study hours with the whole dataset. Expand **Compare and download group statistics** to change the grouping and save a CSV containing counts and averages plus the median exam score. Compare group sizes before interpreting differences.

## Interface notes

The charts are drawn from the included dataset. Bar heights represent student counts. The dashed line gives the full sample mean when a subgroup is selected.
