
import pandas as pd
from pathlib import Path

# Get the main project folder
project_folder = Path(__file__).resolve().parent.parent

# Get the location of CSV files
data_folder = project_folder / "data" / "raw"

# List of CSV files
files = [
    "leads.csv",
    "activities.csv",
    "opportunities.csv",
    "orders.csv",
    "tickets.csv"
]


# Function to inspect a CSV file
def inspect_file(file_name):

    file_path = data_folder / file_name

    print("\n================================")
    print("FILE:", file_name)
    print("================================")

    # Read the CSV file
    df = pd.read_csv(file_path, dtype=str)

    # Display total rows and columns
    print("\nTotal rows and columns:", df.shape)

    # Display column names
    print("\nColumn names:")
    print(df.columns.tolist())

    # Display first five records
    print("\nFirst five records:")
    print(df.head())

    # Display missing values
    print("\nMissing values:")
    print(df.isnull().sum())

    # Display duplicate rows
    print("\nDuplicate rows:", df.duplicated().sum())

    # Display duplicate IDs
    id_column = {
        "leads.csv": "lead_id",
        "activities.csv": "activity_id",
        "opportunities.csv": "opp_id",
        "orders.csv": "order_id",
        "tickets.csv": "ticket_id"
    }

    column = id_column[file_name]

    print("\nDuplicate IDs:", df[column].duplicated().sum())


# Inspect all five files
for file in files:
    inspect_file(file)

print("\nAll files inspected successfully!")
