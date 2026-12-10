# Student Performance Analysis and Management System

A Streamlit app for exploring student exam performance and managing student records with SQLite.

## Run locally

```sh
python -m pip install -r requirements.txt
python -m streamlit run student.py
```

The app creates `student_performance.db` from the supplied CSV on first run.

## Dataset

`StudentPerformanceFactors.csv` matches [Student Performance Factors](https://doi.org/10.5281/zenodo.18338186), published by Yu Chao under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
