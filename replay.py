import pandas as pd
from scaler import pods_needed

df = pd.read_csv("data/run_20261228_1727.csv").iloc[12:-12].copy()

df["decision"] = df["rps"].apply(pods_needed)       # based on traffic now
df["needed_later"] = df["decision"].shift(-6)       # pods needed 30 s later
df = df.dropna()
df["needed_later"] = df["needed_later"].astype(int)

short = (df["decision"] < df["needed_later"]).sum()

print(df[["time", "rps", "decision", "needed_later"]].head(12).to_string(index=False))
print("rows:", len(df))
print("too few pods for 30 s later:", short)