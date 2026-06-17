from setuptools import setup, find_packages

setup(
    name="nordic_customer_360",
    version="0.1.0",
    description="Nordic Customer 360 — Churn Intelligence Platform",
    packages=find_packages(include=["pipeline", "pipeline.*"]),
    python_requires=">=3.10",
)
