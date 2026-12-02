"""Rebuild processed CSVs from the original user-supplied source files.

Example (PowerShell):
  python scripts/prepare_data.py --attractions "../Top Indian Places to Visit.csv" `
      --hotel-master "../hotels_master_cleaned.csv" `
      --travel-xlsx "../TravelTourData.xlsx" --output-dir data

The hotel input is the previously consolidated three-platform hotel master.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import numpy as np
import pandas as pd


def clean_text(value):
    if pd.isna(value):
        return np.nan
    value = str(value).strip().strip('"').strip().replace('\u00a0', ' ')
    if value.casefold() in {'', 'na', 'n/a', 'none', 'null', '-'}:
        return np.nan
    return re.sub(r'\s+', ' ', value)


def clean_attractions(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.drop(columns=[c for c in df.columns if str(c).lower().startswith('unnamed')], errors='ignore')
    names = {
        'Zone':'zone','State':'state','City':'city','Name':'attraction_name','Type':'attraction_type',
        'Establishment Year':'establishment_year','time needed to visit in hrs':'visit_duration_hours',
        'Google review rating':'google_rating','Entrance Fee in INR':'entrance_fee_inr',
        'Airport with 50km Radius':'airport_within_50km','Weekly Off':'weekly_off',
        'Significance':'significance','DSLR Allowed':'dslr_allowed',
        'Number of google review in lakhs':'google_reviews_lakhs','Best Time to visit':'best_time_to_visit'
    }
    df = df.rename(columns=names)
    for col in df.select_dtypes(include='object'):
        df[col] = df[col].map(clean_text)
    df['state'] = df['state'].replace({'Maharastra':'Maharashtra'})
    df['city'] = df['city'].replace({'Bangalore':'Bengaluru'})
    df['best_time_to_visit'] = df['best_time_to_visit'].replace({'All ':'All','Anytime':'All'})
    days = {'Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'}
    df.loc[~df['weekly_off'].isin(days), 'weekly_off'] = np.nan
    for col in ['visit_duration_hours','google_rating','entrance_fee_inr','google_reviews_lakhs']:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    out = []
    key = ['attraction_name','city']
    for _, group in df.groupby(key, dropna=False, sort=False):
        row = {}
        conflicts = []
        for col in df.columns:
            vals = group[col].dropna().tolist()
            unique = []
            for value in vals:
                if not any(str(value).strip().casefold() == str(old).strip().casefold() for old in unique):
                    unique.append(value)
            if col in key:
                row[col] = group.iloc[0][col]
            elif col in ['google_rating','entrance_fee_inr','visit_duration_hours','google_reviews_lakhs','weekly_off'] and len(unique) > 1:
                row[col] = np.nan
                conflicts.append(col)
            else:
                row[col] = unique[0] if unique else np.nan
        row['source_rows_merged'] = len(group)
        row['data_quality_note'] = ('Duplicate source rows consolidated; conflicting values set to missing: ' + ', '.join(conflicts)) if conflicts else ''
        out.append(row)
    result = pd.DataFrame(out)
    result.insert(0, 'attraction_id', [f'ATT-{i:04d}' for i in range(1, len(result)+1)])
    ordered = ['attraction_id','attraction_name','city','state','zone','attraction_type','significance','establishment_year','visit_duration_hours','google_rating','google_reviews_lakhs','entrance_fee_inr','best_time_to_visit','weekly_off','airport_within_50km','dslr_allowed','source_rows_merged','data_quality_note']
    return result[ordered]


def clean_hotels(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    for col in df.select_dtypes(include='object'):
        df[col] = df[col].map(lambda x: x.strip() if isinstance(x, str) else x)
    for col in ['Latitude','Longitude','Star_Rating','Rating_5_Scale','Review_Count','Price_Per_Night_INR','Tax_INR','Image_Count','Source_Records_Aggregated']:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    return df


def clean_services(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name='Adventure Tour')
    df = df.rename(columns={
        'Name of Agency':'provider_name','Address':'address','Phone':'phone','Fax':'fax','Email':'email',
        'Region':'region','City':'city','State':'state','Contact Person':'contact_person','TYPE':'service_type'
    })
    for col in df.columns:
        df[col] = df[col].map(clean_text)
    state_map = {
        'Maharastra':'Maharashtra','Tamilnadu':'Tamil Nadu','kerala':'Kerala','Orisa':'Odisha',
        'Chhatisgarh':'Chhattisgarh','Andman & Nicobar':'Andaman and Nicobar Islands',
        'Uttaranchal':'Uttarakhand','Jammu & Kashmir':'Jammu and Kashmir'
    }
    df['state'] = df['state'].replace(state_map)
    df['city'] = df['city'].replace({'BANGALORE':'Bengaluru','Bangalore':'Bengaluru','GURGAON':'Gurugram','Gurgaon':'Gurugram','NEW DELHI':'New Delhi','DELHI':'Delhi'})
    df['city'] = df['city'].map(lambda x: x.title() if isinstance(x, str) else x)
    df.insert(0, 'service_id', [f'SVC-{i:04d}' for i in range(1, len(df)+1)])
    df['source_name'] = 'Ministry of Tourism approved service providers catalogue'
    df['source_reference_year'] = 2019
    df = df.drop_duplicates(subset=list(df.columns[1:]), keep='first').reset_index(drop=True)
    df['service_id'] = [f'SVC-{i:04d}' for i in range(1, len(df)+1)]
    return df


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attractions', type=Path, required=True)
    parser.add_argument('--hotel-master', type=Path, required=True)
    parser.add_argument('--travel-xlsx', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, default=Path('data'))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    datasets = {
        'attractions_clean.csv': clean_attractions(args.attractions),
        'hotels_master_cleaned.csv': clean_hotels(args.hotel_master),
        'travel_services_clean.csv': clean_services(args.travel_xlsx),
    }
    for filename, frame in datasets.items():
        frame.to_csv(args.output_dir / filename, index=False, encoding='utf-8-sig')
        print(f'{filename}: {len(frame):,} rows x {len(frame.columns)} columns')

if __name__ == '__main__':
    main()
